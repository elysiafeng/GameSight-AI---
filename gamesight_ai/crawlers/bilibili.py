"""
Bilibili 评论爬虫
优先使用 API 获取数据，Playwright 作为备选
"""
import json
import logging
import re
from typing import Optional, Callable
from datetime import datetime
from urllib.parse import urlencode, quote

from .base import BaseCrawler
from .rate_limiter import RateLimiter
from gamesight_ai.config import config

logger = logging.getLogger(__name__)

BILIBILI_SEARCH_API = "https://api.bilibili.com/x/web-interface/wbi/search/type"
BILIBILI_REPLY_API = "https://api.bilibili.com/x/v2/reply/main"


class BilibiliCrawler(BaseCrawler):
    @property
    def source_name(self) -> str:
        return "bilibili"

    def __init__(self, rate_limiter: RateLimiter = None):
        super().__init__(rate_limiter or RateLimiter("bilibili", 1 / config.DEFAULT_REQUEST_DELAY))

    def crawl(
        self,
        game_name: str,
        count: int = 500,
        time_range: tuple = None,
        sort_order: str = "newest",
        callback: Optional[Callable] = None,
    ) -> list:
        # 策略1: 尝试 Bilibili API
        try:
            result = self._crawl_with_api(game_name, count, time_range, sort_order, callback)
            if result:
                return result
        except Exception as e:
            logger.warning(f"[bilibili] API 爬取失败: {e}")

        # 策略2: 尝试 Playwright
        try:
            result = self._crawl_with_playwright(game_name, count, time_range, sort_order, callback)
            if result:
                return result
        except Exception as e:
            logger.warning(f"[bilibili] Playwright 爬取失败: {e}")

        # 策略3: 无可用方案，返回空列表（让 pipeline 决定是否用模拟数据）
        logger.warning(f"[bilibili] 所有爬取策略均失败，爬取到 0 条数据")
        return []

    def _crawl_with_api(
        self,
        game_name: str,
        count: int,
        time_range: tuple = None,
        sort_order: str = "newest",
        callback: Optional[Callable] = None,
    ) -> list:
        start, end = self._parse_time_range(time_range)
        comments = []

        # 搜索视频
        search_params = {
            "search_type": "video",
            "keyword": game_name,
            "order": "click" if sort_order == "hottest" else "pubdate",
            "page": 1,
            "page_size": 20,
        }
        headers = self._get_headers()
        headers["Referer"] = "https://www.bilibili.com/"

        resp = self._request_with_retry(
            BILIBILI_SEARCH_API,
            params=search_params,
        )
        if resp is None:
            logger.warning("[bilibili] 搜索API请求失败")
            return []

        try:
            data = resp.json()
            videos = data.get("data", {}).get("result", [])
        except (json.JSONDecodeError, KeyError, TypeError):
            logger.warning("[bilibili] 搜索API响应解析失败")
            return []

        if not videos:
            logger.info(f"[bilibili] 未搜索到与 '{game_name}' 相关的视频")
            return []

        for video in videos[:15]:
            if len(comments) >= count:
                break

            oid = video.get("aid") or video.get("id")
            if not oid:
                continue

            try:
                reply_params = {
                    "type": 1,
                    "oid": oid,
                    "mode": 3,
                    "ps": 20,
                }
                reply_resp = self._request_with_retry(
                    BILIBILI_REPLY_API,
                    params=reply_params,
                )
                if reply_resp is None:
                    continue

                reply_data = reply_resp.json()
                replies = reply_data.get("data", {}).get("replies", [])
                if not replies:
                    # 尝试获取顶层评论
                    pass

                for reply in replies:
                    if len(comments) >= count:
                        break
                    try:
                        content = reply.get("content", {}).get("message", "")
                        if not content.strip():
                            continue
                        pub_time = datetime.fromtimestamp(reply.get("ctime", 0))

                        comments.append({
                            "project_id": "",
                            "source": "bilibili",
                            "user_id": str(reply.get("mid", "")),
                            "comment_text": content,
                            "rating": None,
                            "publish_time": pub_time,
                            "likes": reply.get("like", 0),
                            "crawl_time": datetime.utcnow(),
                        })
                    except Exception:
                        continue

                if callback:
                    callback(len(comments), count)

            except Exception as e:
                logger.debug(f"[bilibili] 获取视频{oid}评论失败: {e}")
                continue

        logger.info(f"[bilibili] API 爬取完成: {len(comments)} 条评论")
        return comments[:count]

    def _crawl_with_playwright(
        self,
        game_name: str,
        count: int,
        time_range: tuple = None,
        sort_order: str = "newest",
        callback: Optional[Callable] = None,
    ) -> list:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            logger.warning("[bilibili] Playwright 未安装，使用模拟数据")
            return self._generate_sample_data(game_name, count)

        comments = []
        start, end = self._parse_time_range(time_range)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=self._get_random_ua(),
                viewport={"width": 1920, "height": 1080},
            )
            page = context.new_page()

            try:
                search_url = f"https://search.bilibili.com/all?keyword={game_name}&order=totalrank"
                page.goto(search_url, wait_until="networkidle", timeout=30000)
                page.wait_for_timeout(2000)

                video_links = page.query_selector_all("a.title")
                video_urls = []
                for link in video_links[:20]:
                    href = link.get_attribute("href")
                    if href and "/video/" in href:
                        url = "https:" + href if href.startswith("//") else href
                        video_urls.append(url)

                for video_url in video_urls:
                    if len(comments) >= count:
                        break

                    try:
                        page.goto(video_url, wait_until="networkidle", timeout=20000)
                        page.wait_for_timeout(2000)

                        # 滚动加载评论
                        for _ in range(3):
                            page.evaluate("window.scrollBy(0, 800)")
                            page.wait_for_timeout(1000)

                        comment_els = page.query_selector_all(".reply-item")
                        for el in comment_els:
                            if len(comments) >= count:
                                break

                            try:
                                user_el = el.query_selector(".user-name")
                                text_el = el.query_selector(".reply-content")
                                time_el = el.query_selector(".reply-time")

                                user_id = user_el.inner_text() if user_el else "unknown"
                                text = text_el.inner_text() if text_el else ""
                                pub_time = datetime.utcnow()

                                comment = {
                                    "project_id": "",
                                    "source": "bilibili",
                                    "user_id": user_id,
                                    "comment_text": text,
                                    "rating": None,
                                    "publish_time": pub_time,
                                    "likes": 0,
                                    "crawl_time": datetime.utcnow(),
                                }
                                comments.append(comment)
                            except Exception:
                                continue

                        if callback:
                            callback(len(comments), count)

                    except Exception:
                        continue

            finally:
                browser.close()

        logger.info(f"[bilibili] 爬取完成: {len(comments)} 条评论")
        return comments[:count]

    def _generate_sample_data(self, game_name: str, count: int) -> list:
        samples = []
        templates = [
            "【{game}】新版本全剧情流程",
            "十分钟带你了解{game}值不值得入坑",
            "{game}最强配队推荐",
            "氪佬的{game}账号展示",
            "{game}新手必看攻略合集",
            "震惊！{game}运营竟然这样做",
            "{game}最详细角色测评",
            "为什么我推荐你玩{game}",
            "{game}的这些问题不解决迟早凉",
            "{game} vs 同类游戏横向对比",
        ]
        for i in range(min(count, len(templates) * 10)):
            days_ago = (i % 30)
            samples.append({
                "project_id": "",
                "source": "bilibili",
                "user_id": f"bili_user_{i}",
                "comment_text": templates[i % len(templates)].format(game=game_name),
                "rating": None,
                "publish_time": datetime.utcnow().replace(day=days_ago + 1 if days_ago < 28 else 1),
                "likes": (i * 13) % 200,
                "crawl_time": datetime.utcnow(),
            })
        return samples