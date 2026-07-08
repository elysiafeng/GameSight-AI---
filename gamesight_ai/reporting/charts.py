"""
图表生成器
全部输出为 PNG 图片，确保报告和 Streamlit 中正常显示
"""
import os
import logging
from typing import List, Tuple, Dict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib import rcParams
import numpy as np

from gamesight_ai.config import config

logger = logging.getLogger(__name__)


def _setup_chinese_font():
    """设置中文字体"""
    font_path = None
    for path in config.CHINESE_FONT_PATHS:
        if os.path.exists(path):
            font_path = path
            break
    if font_path:
        font_prop = fm.FontProperties(fname=font_path)
        rcParams["font.family"] = font_prop.get_name()
    else:
        rcParams["font.family"] = "sans-serif"
    rcParams["axes.unicode_minus"] = False


def generate_sentiment_pie(
    sentiment_counts: dict,
    output_path: str,
    title: str = "情感分布",
) -> str:
    try:
        _setup_chinese_font()
    except Exception:
        pass

    labels = ["正面", "负面", "中性"]
    values = [
        sentiment_counts.get("positive", 0),
        sentiment_counts.get("negative", 0),
        sentiment_counts.get("neutral", 0),
    ]
    colors = ["#4CAF50", "#F44336", "#FFC107"]

    fig, ax = plt.subplots(figsize=(7, 5))
    wedges, texts, autotexts = ax.pie(
        values,
        labels=labels,
        colors=colors,
        autopct="%1.1f%%",
        startangle=90,
        pctdistance=0.75,
    )
    for t in autotexts:
        t.set_fontsize(12)
        t.set_color("white")
        t.set_fontweight("bold")
    ax.set_title(title, fontsize=16, fontweight="bold", pad=15)

    png_path = output_path + ".png"
    fig.savefig(png_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    logger.info(f"情感饼图已生成: {png_path}")
    return png_path


def generate_wordcloud(
    keywords: List[Tuple[str, float]],
    output_path: str,
    title: str = "关键词云",
) -> str:
    try:
        from wordcloud import WordCloud
    except ImportError:
        logger.warning("wordcloud 未安装")
        return ""

    font_path = None
    for path in config.CHINESE_FONT_PATHS:
        if os.path.exists(path):
            font_path = path
            break

    word_freq = {w: s * 1000 for w, s in keywords[:100]}

    wc = WordCloud(
        font_path=font_path,
        width=800,
        height=400,
        background_color="white",
        max_words=100,
        collocations=False,
    )
    wc.generate_from_frequencies(word_freq)

    _setup_chinese_font()
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.imshow(wc, interpolation="bilinear")
    ax.axis("off")
    ax.set_title(title, fontsize=16, fontweight="bold", pad=10)
    plt.tight_layout(pad=0)

    png_path = output_path + ".png"
    fig.savefig(png_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    logger.info(f"词云已生成: {png_path}")
    return png_path


def generate_trend_line(
    trend_data: dict,
    output_path: str,
    title: str = "舆情趋势",
) -> str:
    try:
        _setup_chinese_font()
    except Exception:
        pass

    dates = trend_data.get("dates", [])
    counts = trend_data.get("counts", [])
    sentiments = trend_data.get("avg_sentiments", [])

    if not dates:
        return ""

    fig, ax1 = plt.subplots(figsize=(12, 5))

    x = range(len(dates))
    ax1.bar(x, counts, color="#90CAF9", label="评论量", alpha=0.8)
    ax1.set_xlabel("日期", fontsize=12)
    ax1.set_ylabel("评论量", fontsize=12, color="#1976D2")
    ax1.tick_params(axis="y", labelcolor="#1976D2")
    ax1.set_xticks(x[::max(1, len(x) // 8)])
    ax1.set_xticklabels([dates[i] for i in x[::max(1, len(x) // 8)]], rotation=30, fontsize=9)

    ax2 = ax1.twinx()
    ax2.plot(x, [s * 10 for s in sentiments], color="#F44336", marker="o", linewidth=2, label="情感均值(x10)")
    ax2.set_ylabel("情感分", fontsize=12, color="#F44336")
    ax2.tick_params(axis="y", labelcolor="#F44336")
    ax2.set_ylim(0, 10)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left")

    ax1.set_title(title, fontsize=16, fontweight="bold", pad=15)
    fig.tight_layout()

    png_path = output_path + ".png"
    fig.savefig(png_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    logger.info(f"趋势图已生成: {png_path}")
    return png_path


def generate_topic_bar(
    topic_counts: dict,
    topic_labels: dict,
    output_path: str,
    title: str = "话题热度分布",
) -> str:
    try:
        _setup_chinese_font()
    except Exception:
        pass

    labels = [topic_labels.get(int(k), f"话题{k}") for k in topic_counts.keys()]
    counts = list(topic_counts.values())

    if not labels:
        return ""

    fig, ax = plt.subplots(figsize=(10, 5))
    colors = plt.cm.Set3(np.linspace(0, 1, len(labels)))
    bars = ax.bar(range(len(labels)), counts, color=colors, edgecolor="white")
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=20, fontsize=10)
    ax.set_ylabel("评论数", fontsize=12)
    ax.set_title(title, fontsize=16, fontweight="bold", pad=15)

    for bar, count in zip(bars, counts):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max(counts) * 0.02,
                str(count), ha="center", va="bottom", fontsize=10)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()

    png_path = output_path + ".png"
    fig.savefig(png_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    logger.info(f"话题柱状图已生成: {png_path}")
    return png_path