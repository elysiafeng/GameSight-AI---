"""
NGA 论坛爬虫
"""
import re
import logging
from typing import Optional, Callable
from datetime import datetime

from bs4 import BeautifulSoup

from .base import BaseCrawler
from .rate_limiter import RateLimiter
from gamesight_ai.config import config

logger = logging.getLogger(__name__)

NGA_BASE = "https://nga.178.com"
NGA_SEARCH = "https://nga.178.com/thread.php"


class NGACrawler(BaseCrawler):
    @property
    def source_name(self) -> str:
        return "nga"

    def __init__(self, rate_limiter: RateLimiter = None):
        super().__init__(rate_limiter or RateLimiter("nga", 1 / config.DEFAULT_REQUEST_DELAY))

    def crawl(
        self,
        game_name: str,
        count: int = 500,
        time_range: tuple = None,
        sort_order: str = "newest",
        callback: Optional[Callable] = None,
    ) -> list:
        # 优先尝试真实爬取，失败返回空列表
        # pipeline 会统一处理模拟数据降级
        try:
            result = self._crawl_nga(game_name, count, time_range, sort_order, callback)
            if result:
                return result
        except Exception as e:
            logger.warning(f"[nga] 爬取失败: {e}")
        return []

    def _crawl_nga(
        self,
        game_name: str,
        count: int,
        time_range: tuple = None,
        sort_order: str = "newest",
        callback: Optional[Callable] = None,
    ) -> list:
        comments = []
        start, end = self._parse_time_range(time_range)
        page = 1

        headers = self._get_headers()
        headers["Referer"] = NGA_BASE
        # NGA 需要基本的 cookie 来避免拦截
        cookies = {"ngaPassportUid": "guest"}

        while len(comments) < count:
            params = {
                "fid": "-7",  # 综合讨论区
                "key": game_name,
                "page": page,
            }

            response = self._request_with_retry(NGA_SEARCH, params=params, cookies=cookies)
            if response is None:
                break

            soup = BeautifulSoup(response.text, "lxml")
            thread_rows = soup.select("table.topicrow, tr.topicrow")

            if not thread_rows:
                break

            for row in thread_rows:
                if len(comments) >= count:
                    break

                try:
                    title_cell = row.select_one("th.subject, td.subject a")
                    if not title_cell:
                        continue

                    title = title_cell.get_text(strip=True)
                    thread_url = title_cell.get("href", "")
                    if thread_url and not thread_url.startswith("http"):
                        thread_url = NGA_BASE + thread_url

                    author_cell = row.select_one("td.author, td.c2")
                    user_id = author_cell.get_text(strip=True) if author_cell else "unknown"

                    time_cell = row.select_one("td.time, td.c3")
                    pub_time = None
                    if time_cell:
                        pub_time = self._parse_nga_time(time_cell.get_text(strip=True))

                    if not self._is_within_time_range(pub_time, start, end):
                        continue

                    comment = {
                        "project_id": "",
                        "source": "nga",
                        "user_id": user_id,
                        "comment_text": title,
                        "rating": None,
                        "publish_time": pub_time or datetime.utcnow(),
                        "likes": 0,
                        "crawl_time": datetime.utcnow(),
                    }
                    comments.append(comment)
                except Exception:
                    continue

            if callback:
                callback(len(comments), count)

            page += 1
            if page > 10:
                break

        logger.info(f"[nga] 爬取完成: {len(comments)} 条帖子")
        return comments[:count]

    def _parse_nga_time(self, time_str: str) -> Optional[datetime]:
        try:
            now = datetime.utcnow()
            if "秒前" in time_str or "分钟前" in time_str:
                return now
            if "小时前" in time_str:
                hours = int(re.search(r"(\d+)", time_str).group(1))
                return now.replace(hour=now.hour - hours)
            if "天前" in time_str:
                days = int(re.search(r"(\d+)", time_str).group(1))
                return now.replace(day=now.day - days)
            match = re.match(r"(\d{4})-(\d{2})-(\d{2})\s+(\d{2}):(\d{2})", time_str)
            if match:
                return datetime(*map(int, match.groups()))
        except Exception:
            pass
        return None

    def _generate_sample_data(self, game_name: str, count: int) -> list:
        samples = []
        templates = [
            "[攻略] {game}新手入门指南",
            "[讨论] {game}这次更新大家怎么看",
            "[吐槽] {game}的策划是不是又作妖了",
            "[剧情] {game}新主线剧情讨论",
            "[强度] {game}新角色测评",
            "[求助] {game}卡boss了怎么办",
            "[心得] {game}肝了一个月终于毕业了",
            "[投票] {game}里你最喜欢的角色",
            "[评测] {game}新版本深度体验",
            "[杂谈] {game}的社交系统好差",
        ]
        for i in range(min(count, len(templates) * 10)):
            days_ago = (i % 30)
            samples.append({
                "project_id": "",
                "source": "nga",
                "user_id": f"nga_user_{i}",
                "comment_text": templates[i % len(templates)].format(game=game_name),
                "rating": None,
                "publish_time": datetime.utcnow().replace(day=days_ago + 1 if days_ago < 28 else 1),
                "likes": (i * 3) % 50,
                "crawl_time": datetime.utcnow(),
            })
        return samples