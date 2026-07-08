"""
竞品对比分析器
"""
import logging
from dataclasses import dataclass
from typing import Optional

from .llm_client import LLMClient, LLMNotAvailableError
from . import prompts
from .analyzer import AIInsights
from gamesight_ai.storage.repository import Repository

logger = logging.getLogger(__name__)


@dataclass
class ComparisonResult:
    game_a: str
    game_b: str
    analysis: str
    a_sentiment: dict
    b_sentiment: dict
    llm_used: bool = False


class GameComparator:
    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm = llm_client or LLMClient()
        self.repo = Repository()

    def compare(self, project_a_id: str, project_b_id: str) -> ComparisonResult:
        a_project = self.repo.get_project(project_a_id)
        b_project = self.repo.get_project(project_b_id)

        a_name = a_project.name if a_project else "游戏A"
        b_name = b_project.name if b_project else "游戏B"

        a_sentiment = self.repo.get_sentiment_stats(project_a_id)
        b_sentiment = self.repo.get_sentiment_stats(project_b_id)

        a_processed = self.repo.get_processed_by_project(project_a_id)
        b_processed = self.repo.get_processed_by_project(project_b_id)

        a_keywords = []
        for p in a_processed:
            if p.keywords:
                import json
                try:
                    a_keywords.extend(json.loads(p.keywords))
                except (json.JSONDecodeError, TypeError):
                    pass

        b_keywords = []
        for p in b_processed:
            if p.keywords:
                import json
                try:
                    b_keywords.extend(json.loads(p.keywords))
                except (json.JSONDecodeError, TypeError):
                    pass

        if self.llm.is_available:
            try:
                analysis = self._llm_compare(a_name, b_name, a_sentiment, b_sentiment, a_keywords, b_keywords)
                return ComparisonResult(
                    game_a=a_name, game_b=b_name,
                    analysis=analysis, a_sentiment=a_sentiment,
                    b_sentiment=b_sentiment, llm_used=True,
                )
            except LLMNotAvailableError:
                pass

        return self._fallback_compare(a_name, b_name, a_sentiment, b_sentiment)

    def _llm_compare(self, a_name, b_name, a_sentiment, b_sentiment, a_keywords, b_keywords) -> str:
        user_prompt = prompts.build_comparison_prompt(
            a_name, b_name, a_sentiment, b_sentiment, a_keywords, b_keywords,
        )
        return self.llm.chat(prompts.SYSTEM_PROMPT, user_prompt, temperature=0.5)

    def _fallback_compare(self, a_name: str, b_name: str, a_sentiment: dict, b_sentiment: dict) -> ComparisonResult:
        analysis = (
            f"## 《{a_name}》vs《{b_name}》舆情对比\n\n"
            f"### 情感分布\n"
            f"- 《{a_name}》：正面 {a_sentiment.get('positive_pct', 0)}% / "
            f"负面 {a_sentiment.get('negative_pct', 0)}% / "
            f"中性 {a_sentiment.get('neutral_pct', 0)}%\n"
            f"- 《{b_name}》：正面 {b_sentiment.get('positive_pct', 0)}% / "
            f"负面 {b_sentiment.get('negative_pct', 0)}% / "
            f"中性 {b_sentiment.get('neutral_pct', 0)}%\n\n"
            f"*以上为 NLP 自动生成的基础数据对比。如需深度分析，请配置 LLM API Key。*"
        )
        return ComparisonResult(
            game_a=a_name, game_b=b_name,
            analysis=analysis, a_sentiment=a_sentiment,
            b_sentiment=b_sentiment, llm_used=False,
        )