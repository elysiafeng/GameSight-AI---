"""爬虫测试"""
import pytest
from unittest.mock import Mock, patch
from gamesight_ai.crawlers.rate_limiter import RateLimiter
from gamesight_ai.crawlers.taptap import TapTapCrawler
from gamesight_ai.crawlers.nga import NGACrawler
from gamesight_ai.crawlers.bilibili import BilibiliCrawler
from gamesight_ai.crawlers.registry import CrawlerRegistry


class TestRateLimiter:
    def test_acquire_returns_true(self):
        rl = RateLimiter("test", 10.0)
        assert rl.acquire() is True

    def test_rate_limiting(self):
        rl = RateLimiter("test", 0.1)
        import time
        start = time.monotonic()
        rl.acquire()
        rl.acquire()
        elapsed = time.monotonic() - start
        assert elapsed >= 0.1


class TestTapTapCrawler:
    def test_source_name(self):
        crawler = TapTapCrawler()
        assert crawler.source_name == "taptap"

    def test_generate_sample_data(self):
        crawler = TapTapCrawler()
        samples = crawler._generate_sample_data("测试游戏", 10)
        assert len(samples) == 10
        assert samples[0]["source"] == "taptap"
        assert "project_id" in samples[0]


class TestNGACrawler:
    def test_source_name(self):
        crawler = NGACrawler()
        assert crawler.source_name == "nga"

    def test_parse_nga_time(self):
        crawler = NGACrawler()
        result = crawler._parse_nga_time("2024-01-15 12:30")
        assert result is not None


class TestBilibiliCrawler:
    def test_source_name(self):
        crawler = BilibiliCrawler()
        assert crawler.source_name == "bilibili"

    def test_generate_sample_data(self):
        crawler = BilibiliCrawler()
        samples = crawler._generate_sample_data("测试游戏", 10)
        assert len(samples) == 10
        assert samples[0]["source"] == "bilibili"


class TestCrawlerRegistry:
    def test_default_crawlers(self):
        registry = CrawlerRegistry()
        assert registry.is_enabled("taptap")
        assert registry.is_enabled("bilibili")
        assert registry.is_enabled("nga")

    def test_enable_disable(self):
        registry = CrawlerRegistry()
        registry.disable("taptap")
        assert not registry.is_enabled("taptap")
        registry.enable("taptap")
        assert registry.is_enabled("taptap")

    def test_get_active(self):
        registry = CrawlerRegistry()
        registry.disable("bilibili")
        registry.disable("nga")
        active = registry.get_active()
        assert len(active) == 1
        assert active[0].source_name == "taptap"