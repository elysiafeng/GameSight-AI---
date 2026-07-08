"""
AI 分析编排器
支持 LLM 和 NLP 降级双路径
"""
import json
import logging
from dataclasses import dataclass, field
from typing import Optional, List, Tuple

from .llm_client import LLMClient, LLMNotAvailableError
from . import prompts
from gamesight_ai.storage.repository import Repository

logger = logging.getLogger(__name__)


@dataclass
class AIInsights:
    highlights: str = ""
    pain_points: str = ""
    spending_intent: str = ""
    risk_alerts: str = ""
    optimization_suggestions: str = ""
    llm_used: bool = False
    llm_error: str = ""


class AIAnalyzer:
    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm = llm_client or LLMClient()
        self.repo = Repository()

    def analyze(self, project_id: str, game_name: str, processed_data: dict) -> AIInsights:
        if self.llm.is_available:
            try:
                return self._llm_analyze(game_name, processed_data)
            except LLMNotAvailableError as e:
                logger.warning(f"LLM 调用失败，降级为 NLP 分析: {e}")
                result = self._fallback_analyze(game_name, processed_data)
                result.llm_error = str(e)
                return result
        else:
            result = self._fallback_analyze(game_name, processed_data)
            result.llm_error = "LLM API Key 未配置或无效"
            return result

    def _llm_analyze(self, game_name: str, data: dict) -> AIInsights:
        total = data.get("total", 0)
        sentiment = data.get("sentiment", {})
        keywords = data.get("keywords", [])
        topic_labels = data.get("topic_labels", {})
        positive_samples = data.get("positive_samples", [])
        negative_samples = data.get("negative_samples", [])
        daily_trends = data.get("daily_trends", {})
        positive_pct = sentiment.get("positive_pct", 0)
        negative_pct = sentiment.get("negative_pct", 0)

        highlights = self._call_llm_safe(
            prompts.build_highlights_prompt(game_name, keywords, positive_samples, positive_pct, total),
            temperature=0.3,
        )
        pain_points = self._call_llm_safe(
            prompts.build_painpoints_prompt(game_name, keywords, negative_samples, negative_pct, total),
            temperature=0.3,
        )

        payment_kw = [(w, s) for w, s in keywords if any(
            p in w for p in ["抽", "氪", "充", "买", "付费", "卡池", "保底", "月卡", "战令", "礼包", "皮肤"]
        )]
        payment_samples = negative_samples[:5] + positive_samples[:5]
        spending_intent = self._call_llm_safe(
            prompts.build_spending_prompt(game_name, payment_kw, payment_samples),
            temperature=0.5,
        )

        trend_desc = "数据不足"
        if daily_trends.get("dates"):
            trend_desc = f"近{daily_trends.get('dates', [])}天负面评论趋势"
        risk_alerts = self._call_llm_safe(
            prompts.build_risk_prompt(game_name, trend_desc, negative_samples),
            temperature=0.3,
        )

        optimization = self._call_llm_safe(
            prompts.build_optimization_prompt(game_name, highlights, pain_points),
            temperature=0.7,
        )

        return AIInsights(
            highlights=highlights,
            pain_points=pain_points,
            spending_intent=spending_intent,
            risk_alerts=risk_alerts,
            optimization_suggestions=optimization,
            llm_used=True,
        )

    def _call_llm_safe(self, user_prompt: str, temperature: float = 0.7) -> str:
        try:
            return self.llm.chat(prompts.SYSTEM_PROMPT, user_prompt, temperature=temperature)
        except LLMNotAvailableError:
            return ""

    def _fallback_analyze(self, game_name: str, data: dict) -> AIInsights:
        sentiment = data.get("sentiment", {})
        keywords = data.get("keywords", [])
        topic_labels = data.get("topic_labels", {})
        total = data.get("total", 0)
        positive_pct = sentiment.get("positive_pct", 0)
        negative_pct = sentiment.get("negative_pct", 0)
        neutral_pct = sentiment.get("neutral_pct", 0)

        top_positive_kw = [w for w, s in keywords[:10]]
        top_negative_kw = [w for w, s in keywords[-10:]] if len(keywords) > 10 else []

        topics_str = "、".join(list(topic_labels.values())[:5]) if topic_labels else "综合讨论"

        highlights = (
            f"基于 {total} 条评论的情感分析，{positive_pct}% 的玩家给予了正面评价。\n\n"
            f"玩家讨论主要集中在以下话题：{topics_str}。\n\n"
            f"高频正面关键词包括：{'、'.join(top_positive_kw)}。\n\n"
            f"这表明玩家对游戏的这些方面较为满意，建议持续投入和优化。"
        )

        pain_points = (
            f"{negative_pct}% 的玩家表达了负面情绪。\n\n"
            f"玩家主要关注的问题分布在不同话题中，"
            f"需要结合具体评论进一步分析痛点。\n\n"
            f"建议重点关注高频负面关键词，进行专项优化。"
        )

        payment_kw = [w for w, _ in keywords if any(
            p in w for p in ["抽", "氪", "充", "买", "付费", "卡池", "保底", "月卡"]
        )]
        payment_str = "、".join(payment_kw[:8]) if payment_kw else "暂无显著付费相关关键词"
        spending_intent = (
            f"付费相关关键词：{payment_str}。\n\n"
            f"整体情感倾向中，正面评论占 {positive_pct}%，负面占 {negative_pct}%。\n\n"
            f"建议结合付费相关评论的详细内容，优化付费体验和定价策略。"
        )

        risk_alerts = (
            f"当前负面评论占比 {negative_pct}%。\n\n"
            f"风险等级：{'中' if negative_pct > 20 else '低'}。\n\n"
            f"建议持续监控负面评论占比变化，"
            f"当负面评论占比超过 30% 时触发预警。"
        )

        optimization = (
            f"基于 NLP 分析结果，建议关注以下方向：\n\n"
            f"1. 优化玩家高频讨论的话题体验（{topics_str}）\n"
            f"2. 关注负面评论集中反馈的问题\n"
            f"3. 持续放大正面体验（{'、'.join(top_positive_kw[:5])}）\n\n"
            f"*以上建议基于 NLP 自动生成，如需更深入的商业洞察，请配置 LLM API Key。*"
        )

        return AIInsights(
            highlights=highlights,
            pain_points=pain_points,
            spending_intent=spending_intent,
            risk_alerts=risk_alerts,
            optimization_suggestions=optimization,
            llm_used=False,
        )