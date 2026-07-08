"""
报告生成器
Jinja2 模板 + Markdown → HTML/PDF
"""
import os
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from jinja2 import Environment, FileSystemLoader

from gamesight_ai.config import config
from .charts import (
    generate_sentiment_pie,
    generate_wordcloud,
    generate_trend_line,
    generate_topic_bar,
)

logger = logging.getLogger(__name__)


class ReportGenerator:
    def __init__(self, template_dir: Optional[str] = None, output_dir: Optional[str] = None):
        template_dir = template_dir or str(Path(__file__).parent / "templates")
        self.output_dir = Path(output_dir or config.DATA_DIR)
        self._env = Environment(loader=FileSystemLoader(template_dir))

    def generate(self, project_id: str, game_name: str, data: dict) -> str:
        project_dir = self.output_dir / "projects" / project_id
        chart_dir = project_dir / "charts"
        report_dir = project_dir / "reports"
        chart_dir.mkdir(parents=True, exist_ok=True)
        report_dir.mkdir(parents=True, exist_ok=True)

        # 生成图表
        chart_paths = self._generate_charts(data, str(chart_dir))

        # 构建模板上下文
        context = {
            "game_name": game_name,
            "generated_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
            "total_comments": data.get("total", 0),
            "sources": data.get("sources", "未知"),
            "sentiment": data.get("sentiment", {}),
            "keywords": data.get("keywords", []),
            "topic_labels": data.get("topic_labels", {}),
            "insights": data.get("insights", type("obj", (object,), {
                "highlights": "", "pain_points": "", "spending_intent": "",
                "risk_alerts": "", "optimization_suggestions": "",
            })()),
            "llm_used": data.get("llm_used", False),
            "chart_dir": f"../charts",
        }

        # 如果是嵌套对象，转为字典
        insights = data.get("insights")
        if insights and hasattr(insights, "__dict__"):
            context["insights"] = insights

        # 渲染 Markdown
        md_content = self._render_markdown("report.md.j2", context)

        # 保存 Markdown
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        md_path = report_dir / f"report_{timestamp}.md"
        md_path.write_text(md_content, encoding="utf-8")

        # 尝试生成 HTML
        html_path = self._markdown_to_html(md_content, report_dir, timestamp)

        return str(md_path)

    def _generate_charts(self, data: dict, chart_dir: str) -> dict:
        paths = {}

        sentiment = data.get("sentiment", {})
        if sentiment:
            path = generate_sentiment_pie(sentiment, os.path.join(chart_dir, "sentiment_pie"))
            if path:
                paths["sentiment_pie"] = path

        keywords = data.get("keywords", [])
        if keywords:
            path = generate_wordcloud(keywords, os.path.join(chart_dir, "wordcloud"))
            if path:
                paths["wordcloud"] = path

        trends = data.get("daily_trends", {})
        if trends.get("dates"):
            path = generate_trend_line(trends, os.path.join(chart_dir, "trend_line"))
            if path:
                paths["trend_line"] = path

        topic_counts = data.get("topic_distribution", {})
        topic_labels = data.get("topic_labels", {})
        if topic_counts:
            path = generate_topic_bar(topic_counts, topic_labels, os.path.join(chart_dir, "topic_bar"))
            if path:
                paths["topic_bar"] = path

        return paths

    def _render_markdown(self, template_name: str, context: dict) -> str:
        template = self._env.get_template(template_name)
        return template.render(**context)

    def _markdown_to_html(self, md_content: str, report_dir: Path, timestamp: str) -> Optional[str]:
        try:
            import markdown
            html = markdown.markdown(md_content, extensions=["tables", "fenced_code", "codehilite"])

            html_template = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>GameSight AI 分析报告</title>
<style>
body {{ font-family: "Microsoft YaHei", "SimHei", sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; color: #333; }}
h1 {{ border-bottom: 2px solid #4A90D9; padding-bottom: 10px; }}
h2 {{ color: #4A90D9; margin-top: 30px; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
th {{ background-color: #4A90D9; color: white; }}
img {{ max-width: 100%; }}
blockquote {{ border-left: 4px solid #4A90D9; padding-left: 16px; color: #666; }}
</style>
</head>
<body>
{html}
</body>
</html>"""

            html_path = report_dir / f"report_{timestamp}.html"
            html_path.write_text(html_template, encoding="utf-8")
            logger.info(f"HTML 报告已生成: {html_path}")
            return str(html_path)
        except ImportError:
            logger.warning("markdown 库未安装，跳过 HTML 生成")
        except Exception as e:
            logger.warning(f"HTML 生成失败: {e}")
        return None