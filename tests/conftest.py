"""测试共享 fixtures"""
import pytest
import tempfile
import os
from datetime import datetime
from pathlib import Path


@pytest.fixture
def temp_dir():
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


@pytest.fixture
def sample_raw_comments():
    return [
        {
            "project_id": "test-project",
            "source": "taptap",
            "user_id": f"user_{i}",
            "comment_text": text,
            "rating": (i % 5) + 1,
            "publish_time": datetime.utcnow(),
            "likes": i * 10,
            "crawl_time": datetime.utcnow(),
        }
        for i, text in enumerate([
            "这个游戏真的很好玩，画质和剧情都很棒",
            "今天抽卡又吃大保底了，太坑了",
            "新版本更新了什么？",
            "日常好无聊，长草期太长了",
            "终于出货了，欧皇附体！",
            "这游戏太肝了，劝退",
            "氪金体验太差了，快改改",
            "BGM真的好听，吹爆",
            "求大佬带带",
            "这游戏是神作，必玩",
        ])
    }


@pytest.fixture
def sample_cleaned_texts():
    return [
        "这个游戏真的很好玩 画质和剧情都很棒",
        "今天抽卡又吃大保底了 太坑了",
        "新版本更新了什么",
        "日常好无聊 长草期太长了",
        "终于出货了 欧皇附体",
        "这游戏太肝了 劝退",
        "氪金体验太差了 快改改",
        "BGM真的好听 吹爆",
        "求大佬带带",
        "这游戏是神作 必玩",
    ]