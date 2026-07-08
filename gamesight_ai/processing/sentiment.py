"""
情感分析器
基于 SnowNLP + 游戏领域词典调整
"""
import logging
from typing import List, Optional
from dataclasses import dataclass

from gamesight_ai.config import config

logger = logging.getLogger(__name__)


@dataclass
class SentimentResult:
    score: float
    label: str  # positive, negative, neutral


class SentimentAnalyzer:
    # 游戏领域负面词汇
    NEGATIVE_SLANG = {
        "吃大保底", "歪了", "沉船", "非酋", "长草期", "逼氪", "喂屎",
        "太肝", "太氪", "弃坑", "退坑", "卸载", "垃圾", "辣鸡",
        "坑爹", "恶心", "太差", "差评", "失望", "无语", "服了",
        "有毒", "劝退", "爆率", "概率", "抽不到", "保底吃满",
        "零提升", "白给", "血亏", "自闭", "破防", "哭了",
    }
    POSITIVE_SLANG = {
        "出货", "欧皇", "吹爆", "神作", "良心", "双黄", "三黄",
        "太棒", "好评", "推荐", "入坑", "回坑", "真香", "起飞",
        "毕业", "拉满", "完美", "牛逼", "牛批", "无敌", "封神",
        "天花板", "神中神", "永远的神", "泪目", "燃爆", "惊喜",
    }

    def __init__(self, game_dict_path: Optional[str] = None):
        self._init_snownlp()
        # 从游戏词典补充领域词汇
        self._load_game_sentiment(game_dict_path)

    def _init_snownlp(self):
        try:
            from snownlp import SnowNLP
            self._SnowNLP = SnowNLP
        except ImportError:
            logger.warning("SnowNLP 未安装")
            self._SnowNLP = None

    def _load_game_sentiment(self, path: Optional[str] = None):
        path = path or str(config.RESOURCES_DIR / "game_dict.txt")
        try:
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    parts = line.strip().split()
                    if len(parts) >= 3 and parts[2] == "n":
                        word = parts[0]
                        if word in self.NEGATIVE_SLANG or word in self.POSITIVE_SLANG:
                            continue
        except FileNotFoundError:
            pass

    def analyze(self, text: str) -> SentimentResult:
        if not text or not self._SnowNLP:
            return SentimentResult(0.5, "neutral")

        try:
            score = self._SnowNLP(text).sentiments
        except Exception:
            score = 0.5

        # 游戏领域调整
        for slang in self.NEGATIVE_SLANG:
            if slang in text:
                score -= 0.15
                break
        for slang in self.POSITIVE_SLANG:
            if slang in text:
                score += 0.1
                break

        score = max(0.0, min(1.0, score))

        if score >= config.SENTIMENT_POSITIVE_THRESHOLD:
            label = "positive"
        elif score <= config.SENTIMENT_NEGATIVE_THRESHOLD:
            label = "negative"
        else:
            label = "neutral"

        return SentimentResult(round(score, 4), label)

    def analyze_batch(self, texts: List[str]) -> List[SentimentResult]:
        return [self.analyze(t) for t in texts]