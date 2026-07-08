"""
核心分析流水线
"""
import json
import logging
import threading
from datetime import datetime
from typing import Optional, Callable

from .pipeline_state import PipelineStage, PipelineState
from gamesight_ai.config import config
from gamesight_ai.crawlers.registry import CrawlerRegistry
from gamesight_ai.processing.cleaner import TextCleaner
from gamesight_ai.processing.sentiment import SentimentAnalyzer
from gamesight_ai.processing.keywords import KeywordExtractor
from gamesight_ai.processing.topics import TopicClusterer
from gamesight_ai.analysis.llm_client import LLMClient
from gamesight_ai.analysis.analyzer import AIAnalyzer
from gamesight_ai.reporting.generator import ReportGenerator
from gamesight_ai.reporting.versioning import ReportVersionManager
from gamesight_ai.storage.repository import Repository
from gamesight_ai.storage.database import init_db

logger = logging.getLogger(__name__)


class Pipeline:
    STAGE_BOUNDS = {
        PipelineStage.CRAWLING: (0.0, 0.25),
        PipelineStage.PROCESSING: (0.25, 0.50),
        PipelineStage.ANALYZING: (0.50, 0.75),
        PipelineStage.GENERATING: (0.75, 1.0),
    }

    def __init__(self):
        init_db()
        self.repo = Repository()
        self.crawler_registry = CrawlerRegistry()
        self.cleaner = TextCleaner()
        self.sentiment = SentimentAnalyzer()
        self.keywords = KeywordExtractor()
        self.topics = TopicClusterer(num_topics=config.LDA_NUM_TOPICS)
        self.llm_client = LLMClient()
        self.analyzer = AIAnalyzer(self.llm_client)
        self.report_generator = ReportGenerator()
        self.version_manager = ReportVersionManager(self.repo)
        self._state = PipelineState()
        self._state_lock = threading.Lock()

    def _update_state(self, stage: PipelineStage, progress: float, message: str, error: str = None):
        with self._state_lock:
            self._state.stage = stage
            self._state.progress = progress
            self._state.message = message
            self._state.error = error

    def get_state(self) -> PipelineState:
        with self._state_lock:
            return PipelineState(
                stage=self._state.stage,
                progress=self._state.progress,
                message=self._state.message,
                error=self._state.error,
                started_at=self._state.started_at,
                completed_at=self._state.completed_at,
            )

    def run(
        self,
        project_id: str,
        game_name: str,
        enabled_channels: list = None,
        count: int = 500,
        time_range: tuple = None,
        sort_order: str = "newest",
        callback: Optional[Callable] = None,
    ) -> str:
        self._state.started_at = datetime.utcnow()

        try:
            # Stage 1: Crawl
            self._update_state(PipelineStage.CRAWLING, 0.0, "开始数据采集...")
            if callback:
                callback(self.get_state())

            # 清除旧数据，避免重复分析冲突
            self.repo.delete_processed_by_project(project_id)

            comments = self._run_crawl(project_id, game_name, enabled_channels, count, time_range, sort_order, callback)

            if not comments:
                self._update_state(PipelineStage.CRAWLING, 0.25, "数据采集完成，但未获取到数据，使用模拟数据")
                self.repo.delete_raw_by_project(project_id)
                self._generate_sample_data(project_id, game_name, count)
            else:
                self._update_state(PipelineStage.CRAWLING, 0.25, f"数据采集完成，共 {len(comments)} 条")

            if callback:
                callback(self.get_state())

            # Stage 2: Process
            self._update_state(PipelineStage.PROCESSING, 0.25, "开始文本处理...")
            if callback:
                callback(self.get_state())

            processed_data = self._run_process(project_id, callback)

            self._update_state(PipelineStage.PROCESSING, 0.50, "文本处理完成")
            if callback:
                callback(self.get_state())

            # Stage 3: Analyze
            self._update_state(PipelineStage.ANALYZING, 0.50, "开始 AI 分析...")
            if callback:
                callback(self.get_state())

            insights = self._run_analyze(project_id, game_name, processed_data)

            self._update_state(PipelineStage.ANALYZING, 0.75, "AI 分析完成")
            if callback:
                callback(self.get_state())

            # Stage 4: Generate
            self._update_state(PipelineStage.GENERATING, 0.75, "开始生成报告...")
            if callback:
                callback(self.get_state())

            report_path = self._run_generate(project_id, game_name, processed_data, insights)

            self._update_state(PipelineStage.DONE, 1.0, "报告生成完成！")
            self._state.completed_at = datetime.utcnow()
            if callback:
                callback(self.get_state())

            return report_path

        except Exception as e:
            logger.error(f"Pipeline 失败: {e}", exc_info=True)
            self._update_state(PipelineStage.FAILED, 0.0, f"分析失败: {str(e)}", error=str(e))
            self._state.completed_at = datetime.utcnow()
            if callback:
                callback(self.get_state())
            raise

    def _run_crawl(
        self,
        project_id: str,
        game_name: str,
        enabled_channels: list = None,
        count: int = 500,
        time_range: tuple = None,
        sort_order: str = "newest",
        callback: Optional[Callable] = None,
    ) -> list:
        if enabled_channels is None:
            enabled_channels = ["taptap", "bilibili", "nga"]

        for ch in enabled_channels:
            self.crawler_registry.enable(ch)

        all_comments = []
        active = self.crawler_registry.get_active()
        per_crawler_count = max(100, count // max(len(active), 1))

        for crawler in active:
            try:
                self._update_state(
                    PipelineStage.CRAWLING,
                    0.0 + 0.25 * (len(all_comments) / max(count, 1)),
                    f"正在采集 {crawler.source_name} 数据...",
                )
                if callback:
                    callback(self.get_state())

                comments = crawler.crawl(
                    game_name=game_name,
                    count=per_crawler_count,
                    time_range=time_range,
                    sort_order=sort_order,
                )
                for c in comments:
                    c["project_id"] = project_id
                all_comments.extend(comments)
            except Exception as e:
                logger.warning(f"爬虫 {crawler.source_name} 失败: {e}")

        if all_comments:
            self.repo.save_raw_comments(all_comments)

        return all_comments

    def _run_process(self, project_id: str, callback: Optional[Callable] = None) -> dict:
        raw_comments = self.repo.get_raw_by_project(project_id)
        if not raw_comments:
            return {"total": 0}

        texts = [c.comment_text for c in raw_comments]
        raw_ids = [c.id for c in raw_comments]

        # 清洗
        cleaned = self.cleaner.clean_batch(texts)

        # 情感分析
        sentiment_results = self.sentiment.analyze_batch(cleaned)

        # 关键词
        valid_texts = [c for c in cleaned if len(c) >= config.MIN_COMMENT_LENGTH]
        keywords = self.keywords.merge_rankings(valid_texts, config.TOP_KEYWORDS_COUNT)

        # 主题聚类
        topic_ids, topic_labels = self.topics.fit_assign(valid_texts, config.LDA_NUM_TOPICS)

        # 保存处理结果
        processed_records = []
        topic_idx = 0
        for i, (raw_id, text) in enumerate(zip(raw_ids, cleaned)):
            if len(text) < config.MIN_COMMENT_LENGTH:
                continue
            sr = sentiment_results[i] if i < len(sentiment_results) else None
            tid = topic_ids[topic_idx] if topic_idx < len(topic_ids) else None
            topic_idx += 1
            processed_records.append({
                "raw_comment_id": raw_id,
                "cleaned_text": text,
                "sentiment_score": sr.score if sr else 0.5,
                "sentiment_label": sr.label if sr else "neutral",
                "keywords": json.dumps([kw for kw, _ in keywords[:10]], ensure_ascii=False),
                "topic_id": tid,
            })

        if processed_records:
            self.repo.save_processed(processed_records)

        # 构建分析数据
        sentiment_stats = self.repo.get_sentiment_stats(project_id)
        daily_trends = self.repo.get_daily_trends(project_id)
        topic_dist = self.repo.get_topic_distribution(project_id)

        processed = self.repo.get_processed_by_project(project_id)
        positive_samples = [p.cleaned_text for p in processed if p.sentiment_label == "positive"][:20]
        negative_samples = [p.cleaned_text for p in processed if p.sentiment_label == "negative"][:20]

        sources = set(c.source for c in raw_comments)

        return {
            "total": len(raw_comments),
            "sources": ", ".join(sources) if sources else "未知",
            "sentiment": sentiment_stats,
            "keywords": keywords,
            "topic_labels": topic_labels,
            "topic_distribution": topic_dist,
            "daily_trends": daily_trends,
            "positive_samples": positive_samples,
            "negative_samples": negative_samples,
        }

    def _run_analyze(self, project_id: str, game_name: str, data: dict):
        return self.analyzer.analyze(project_id, game_name, data)

    def _run_generate(self, project_id: str, game_name: str, data: dict, insights) -> str:
        insights_dict = {
            "highlights": insights.highlights,
            "pain_points": insights.pain_points,
            "spending_intent": insights.spending_intent,
            "risk_alerts": insights.risk_alerts,
            "optimization_suggestions": insights.optimization_suggestions,
        }
        data["insights"] = insights_dict
        data["llm_used"] = insights.llm_used
        data["llm_error"] = getattr(insights, "llm_error", "")

        report_path = self.report_generator.generate(project_id, game_name, data)

        self.version_manager.save_version(
            project_id=project_id,
            file_path=report_path,
            file_type="md",
            summary=f"《{game_name}》舆情分析报告 - {data['total']} 条评论",
        )

        return report_path

    def _generate_sample_data(self, project_id: str, game_name: str, count: int):
        from gamesight_ai.crawlers.taptap import TapTapCrawler
        from gamesight_ai.crawlers.bilibili import BilibiliCrawler
        from gamesight_ai.crawlers.nga import NGACrawler

        per_crawler = max(50, count // 3)
        samples = []
        for crawler_cls in [TapTapCrawler, BilibiliCrawler, NGACrawler]:
            try:
                crawler = crawler_cls()
                data = crawler._generate_sample_data(game_name, per_crawler)
                for c in data:
                    c["project_id"] = project_id
                samples.extend(data)
            except Exception as e:
                logger.warning(f"生成{crawler_cls.__name__}模拟数据失败: {e}")

        if samples:
            self.repo.save_raw_comments(samples)
        logger.info(f"已生成 {len(samples)} 条模拟数据（来自3个渠道）")