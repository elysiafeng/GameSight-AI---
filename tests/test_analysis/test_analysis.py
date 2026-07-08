"""分析模块测试"""
import pytest
from gamesight_ai.analysis.llm_client import LLMClient, LLMNotAvailableError
from gamesight_ai.analysis.analyzer import AIAnalyzer, AIInsights
from gamesight_ai.analysis import prompts


class TestLLMClient:
    def test_not_available_without_key(self):
        client = LLMClient(api_key="")
        assert not client.is_available

    def test_chat_raises_without_key(self):
        client = LLMClient(api_key="")
        with pytest.raises(LLMNotAvailableError):
            client.chat("test", "test")


class TestAIAnalyzer:
    def test_fallback_analyze(self):
        analyzer = AIAnalyzer(LLMClient(api_key=""))
        data = {
            "total": 100,
            "sentiment": {"positive": 60, "negative": 20, "neutral": 20, "positive_pct": 60.0, "negative_pct": 20.0, "neutral_pct": 20.0},
            "keywords": [("画面", 0.8), ("剧情", 0.7), ("抽卡", 0.5)],
            "topic_labels": {0: "游戏体验"},
        }
        insights = analyzer._fallback_analyze("测试游戏", data)
        assert insights.highlights
        assert insights.pain_points
        assert not insights.llm_used


class TestPrompts:
    def test_build_highlights_prompt(self):
        prompt = prompts.build_highlights_prompt(
            "测试游戏", [("画面", 0.8)], ["很好玩"], 60.0, 100
        )
        assert "测试游戏" in prompt
        assert "画面" in prompt

    def test_build_comparison_prompt(self):
        prompt = prompts.build_comparison_prompt(
            "游戏A", "游戏B",
            {"positive_pct": 60, "negative_pct": 20},
            {"positive_pct": 50, "negative_pct": 30},
            [("画面", 0.8)], [("玩法", 0.7)],
        )
        assert "游戏A" in prompt
        assert "游戏B" in prompt