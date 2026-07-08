"""
爬虫抽象基类
"""
import random
import time
import logging
from abc import ABC, abstractmethod
from typing import Optional, Callable
from datetime import datetime, timedelta
from urllib.robotparser import RobotFileParser
from urllib.parse import urlparse

import requests

from .rate_limiter import RateLimiter
from gamesight_ai.config import config

logger = logging.getLogger(__name__)


class BaseCrawler(ABC):
    def __init__(self, rate_limiter: RateLimiter = None):
        self.rate_limiter = rate_limiter or RateLimiter(self.source_name, 1 / config.DEFAULT_REQUEST_DELAY)
        self._user_agents = self._load_user_agents()

    @property
    @abstractmethod
    def source_name(self) -> str:
        ...

    @abstractmethod
    def crawl(
        self,
        game_name: str,
        count: int = 500,
        time_range: tuple = None,
        sort_order: str = "newest",
        callback: Optional[Callable] = None,
    ) -> list:
        ...

    def _load_user_agents(self) -> list:
        ua_path = config.RESOURCES_DIR / "user_agents.txt"
        if ua_path.exists():
            return [line.strip() for line in ua_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        return ["Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"]

    def _get_random_ua(self) -> str:
        return random.choice(self._user_agents)

    def _get_headers(self) -> dict:
        return {
            "User-Agent": self._get_random_ua(),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
        }

    def _request_with_retry(self, url: str, method: str = "GET", **kwargs) -> Optional[requests.Response]:
        for attempt in range(config.MAX_RETRIES):
            try:
                self.rate_limiter.acquire()
                kwargs.setdefault("headers", self._get_headers())
                kwargs.setdefault("timeout", config.REQUEST_TIMEOUT)
                response = requests.request(method, url, **kwargs)

                if response.status_code == 429:
                    wait = (2 ** attempt) * 3
                    logger.warning(f"[{self.source_name}] 429 rate limited, waiting {wait}s")
                    time.sleep(wait)
                    continue

                if response.status_code == 403:
                    logger.warning(f"[{self.source_name}] 403 forbidden: {url}")
                    return None

                if response.status_code >= 500:
                    time.sleep(2)
                    continue

                response.raise_for_status()
                return response

            except requests.RequestException as e:
                logger.warning(f"[{self.source_name}] Request attempt {attempt + 1} failed: {e}")
                if attempt < config.MAX_RETRIES - 1:
                    time.sleep(2 ** attempt)
        return None

    def check_robots_txt(self, base_url: str) -> bool:
        try:
            parsed = urlparse(base_url)
            robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
            rp = RobotFileParser()
            rp.set_url(robots_url)
            rp.read()
            allowed = rp.can_fetch(self._get_random_ua(), base_url)
            if not allowed:
                logger.warning(f"[{self.source_name}] robots.txt disallows: {base_url}")
            return allowed
        except Exception:
            return True

    def _parse_time_range(self, time_range: tuple = None) -> tuple:
        if time_range is None:
            return None, None
        if isinstance(time_range[0], str):
            return time_range
        start = time_range[0]
        end = time_range[1] if len(time_range) > 1 else datetime.utcnow()
        return start, end

    def _is_within_time_range(self, dt: datetime, start, end) -> bool:
        if start is None and end is None:
            return True
        if start and dt < start:
            return False
        if end and dt > end:
            return False
        return True