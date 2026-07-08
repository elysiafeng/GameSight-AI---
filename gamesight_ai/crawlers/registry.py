"""
爬虫注册中心
"""
import logging
from typing import Dict, List, Optional

from .base import BaseCrawler
from .taptap import TapTapCrawler
from .bilibili import BilibiliCrawler
from .nga import NGACrawler

logger = logging.getLogger(__name__)


class CrawlerRegistry:
    def __init__(self):
        self._crawlers: Dict[str, BaseCrawler] = {}
        self._enabled: Dict[str, bool] = {}
        self._register_defaults()

    def _register_defaults(self):
        self.register("taptap", TapTapCrawler())
        self.register("bilibili", BilibiliCrawler())
        self.register("nga", NGACrawler())

    def register(self, name: str, crawler: BaseCrawler):
        self._crawlers[name] = crawler
        self._enabled[name] = True
        logger.info(f"注册爬虫: {name}")

    def enable(self, name: str):
        if name in self._crawlers:
            self._enabled[name] = True

    def disable(self, name: str):
        if name in self._crawlers:
            self._enabled[name] = False

    def is_enabled(self, name: str) -> bool:
        return self._enabled.get(name, False)

    def get(self, name: str) -> Optional[BaseCrawler]:
        return self._crawlers.get(name)

    def get_active(self) -> List[BaseCrawler]:
        return [c for name, c in self._crawlers.items() if self._enabled.get(name, False)]

    def list_all(self) -> Dict[str, bool]:
        return dict(self._enabled)