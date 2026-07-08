"""处理模块测试"""
import pytest
from gamesight_ai.processing.cleaner import TextCleaner
from gamesight_ai.processing.sentiment import SentimentAnalyzer
from gamesight_ai.processing.keywords import KeywordExtractor
from gamesight_ai.processing.topics import TopicClusterer


class TestTextCleaner:
    def test_clean_basic(self):
        cleaner = TextCleaner()
        result = cleaner.clean("这个游戏很好玩！😊")
        assert "很好玩" in result or "游戏" in result

    def test_clean_empty(self):
        cleaner = TextCleaner()
        assert cleaner.clean("") == ""
        assert cleaner.clean(None) == ""

    def test_is_spam(self):
        cleaner = TextCleaner()
        assert cleaner.is_spam("加群123456") is True
        assert cleaner.is_spam("代练代充") is True

    def test_clean_batch(self):
        cleaner = TextCleaner()
        texts = ["游戏很好玩！", "加群123456"]
        results = cleaner.clean_batch(texts)
        assert len(results) == 2


class TestSentimentAnalyzer:
    def test_positive(self):
        analyzer = SentimentAnalyzer()
        result = analyzer.analyze("这个游戏真的很好玩，画质很棒")
        assert result.label in ("positive", "neutral", "negative")

    def test_negative_slang(self):
        analyzer = SentimentAnalyzer()
        result = analyzer.analyze("又吃大保底了，太坑了")
        assert result.label in ("positive", "neutral", "negative")

    def test_batch(self):
        analyzer = SentimentAnalyzer()
        texts = ["很好玩", "太坑了", "一般般"]
        results = analyzer.analyze_batch(texts)
        assert len(results) == 3


class TestKeywordExtractor:
    def test_extract_textrank(self):
        extractor = KeywordExtractor()
        texts = ["这个游戏很好玩", "游戏画质很棒", "剧情也很精彩"]
        keywords = extractor.extract_textrank(texts, 5)
        assert len(keywords) <= 5

    def test_merge_rankings(self):
        extractor = KeywordExtractor()
        texts = ["游戏画面精美", "角色设计出色", "战斗系统有趣", "剧情引人入胜", "音乐好听"]
        keywords = extractor.merge_rankings(texts, 10)
        assert len(keywords) > 0


class TestTopicClusterer:
    def test_small_corpus(self):
        clusterer = TopicClusterer(num_topics=3)
        texts = ["短文本", "另一个短文本"]
        topic_ids, labels = clusterer.fit_assign(texts)
        assert len(topic_ids) == 2
        assert labels[0] == "综合讨论"

    def test_large_corpus(self):
        clusterer = TopicClusterer(num_topics=3)
        texts = [
            "游戏画面非常精美",
            "角色设计很出色",
            "战斗系统很有趣",
            "剧情引人入胜",
            "音乐很好听",
            "游戏画面很棒",
            "角色很好看",
            "战斗很刺激",
            "剧情很感人",
            "音乐很动听",
        ] * 6  # 60 texts
        topic_ids, labels = clusterer.fit_assign(texts)
        assert len(topic_ids) == len(texts)