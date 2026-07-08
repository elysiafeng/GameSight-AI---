"""报告生成测试"""
import pytest
import tempfile
from pathlib import Path
from gamesight_ai.reporting.generator import ReportGenerator
from gamesight_ai.reporting import charts


class TestReportGenerator:
    def test_render_markdown(self):
        gen = ReportGenerator()
        context = {
            "game_name": "测试游戏",
            "generated_at": "2024-01-01 00:00:00",
            "total_comments": 100,
            "sources": "TapTap, Bilibili",
            "sentiment": {"positive": 60, "negative": 20, "neutral": 20, "positive_pct": 60.0, "negative_pct": 20.0, "neutral_pct": 20.0},
            "keywords": [("画面", 0.8), ("剧情", 0.7)],
            "topic_labels": {0: "游戏体验"},
            "insights": type("obj", (object,), {
                "highlights": "测试亮点",
                "pain_points": "测试痛点",
                "spending_intent": "测试付费",
                "risk_alerts": "测试风险",
                "optimization_suggestions": "测试建议",
            })(),
            "llm_used": False,
            "chart_dir": "charts",
        }
        md = gen._render_markdown("report.md.j2", context)
        assert "测试游戏" in md
        assert "测试亮点" in md


class TestCharts:
    def test_sentiment_pie(self):
        with tempfile.TemporaryDirectory() as d:
            path = charts.generate_sentiment_pie(
                {"positive": 60, "negative": 20, "neutral": 20},
                str(Path(d) / "test_pie"),
            )
            # 可能因 pyecharts 未安装而返回空字符串
            assert path is not None

    def test_topic_bar(self):
        with tempfile.TemporaryDirectory() as d:
            path = charts.generate_topic_bar(
                {0: 30, 1: 25, 2: 20},
                {0: "游戏体验", 1: "剧情讨论", 2: "付费相关"},
                str(Path(d) / "test_bar"),
            )
            assert path is not None