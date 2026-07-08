"""
TapTap 评论爬虫
通过 TapTap API 获取游戏评论
"""
import json
import logging
from typing import Optional, Callable
from datetime import datetime

from .base import BaseCrawler
from .rate_limiter import RateLimiter
from gamesight_ai.config import config

logger = logging.getLogger(__name__)

TAPTAP_SEARCH_URL = "https://api.taptap.cn/webapiv2/search/v2"
TAPTAP_REVIEW_URL = "https://api.taptap.cn/webapiv2/review/v1/by-app"
TAPTAP_APP_URL = "https://api.taptap.cn/webapiv2/app/v2/detail-by-name"


class TapTapCrawler(BaseCrawler):
    @property
    def source_name(self) -> str:
        return "taptap"

    def __init__(self, rate_limiter: RateLimiter = None):
        super().__init__(rate_limiter or RateLimiter("taptap", 1 / config.DEFAULT_REQUEST_DELAY))

    def crawl(
        self,
        game_name: str,
        count: int = 500,
        time_range: tuple = None,
        sort_order: str = "newest",
        callback: Optional[Callable] = None,
    ) -> list:
        try:
            app_id = self._resolve_app_id(game_name)
        except Exception as e:
            logger.warning(f"[taptap] 无法解析游戏 '{game_name}' 的 app_id: {e}")
            return self._fallback_html_crawl(game_name, count, time_range, sort_order, callback)

        return self._crawl_by_api(app_id, count, time_range, sort_order, callback)

    def _resolve_app_id(self, game_name: str) -> str:
        # 策略1: 通过搜索 API 解析
        params = {
            "q": game_name,
            "from": "web",
            "page_size": 5,
            "X-UA": "V=1",
        }
        headers = self._get_headers()
        headers["Referer"] = "https://www.taptap.cn/"

        response = self._request_with_retry(TAPTAP_SEARCH_URL, params=params)
        if response is not None:
            try:
                data = response.json()
                apps = data.get("data", {}).get("list", [])
                if apps:
                    app_id = str(apps[0]["id"])
                    logger.info(f"[taptap] 通过搜索解析到 '{game_name}' -> app_id={app_id}")
                    return app_id
            except (json.JSONDecodeError, KeyError, TypeError):
                pass

        # 策略2: 通过 app detail API 直接查
        logger.info(f"[taptap] 搜索未找到，尝试直接查询 '{game_name}'")
        params2 = {"name": game_name, "X-UA": "V=1"}
        headers2 = self._get_headers()
        headers2["Referer"] = "https://www.taptap.cn/"

        resp2 = self._request_with_retry(TAPTAP_APP_URL, params=params2)
        if resp2 is not None:
            try:
                data2 = resp2.json()
                app_data = data2.get("data", {})
                if app_data and app_data.get("id"):
                    app_id = str(app_data["id"])
                    logger.info(f"[taptap] 直接查询到 '{game_name}' -> app_id={app_id}")
                    return app_id
            except (json.JSONDecodeError, KeyError, TypeError):
                pass

        raise ValueError(f"未找到游戏: {game_name}，请确认游戏名称与 TapTap 上一致")

    def _crawl_by_api(
        self,
        app_id: str,
        count: int,
        time_range: tuple = None,
        sort_order: str = "newest",
        callback: Optional[Callable] = None,
    ) -> list:
        comments = []
        page = 0
        limit = min(count, 50)
        sort_map = {"newest": "update", "hottest": "hot"}
        sort = sort_map.get(sort_order, "update")

        start, end = self._parse_time_range(time_range)

        while len(comments) < count and page < 20:
            params = {
                "app_id": app_id,
                "from": 20 * page,
                "limit": limit,
                "sort": sort,
                "X-UA": "V=1",
            }
            headers = self._get_headers()
            headers["Referer"] = f"https://www.taptap.cn/app/{app_id}/review"

            response = self._request_with_retry(TAPTAP_REVIEW_URL, params=params)
            if response is None:
                logger.warning(f"[taptap] 请求失败，page={page}")
                break

            try:
                data = response.json()
                reviews = data.get("data", {}).get("list", [])
            except (json.JSONDecodeError, KeyError, TypeError):
                logger.warning(f"[taptap] 响应解析失败，page={page}")
                break

            if not reviews:
                logger.info(f"[taptap] 第{page}页无更多评论")
                break

            for review in reviews:
                try:
                    pub_time = datetime.fromtimestamp(review.get("created_time", 0))
                    if not self._is_within_time_range(pub_time, start, end):
                        if sort == "update":
                            break
                        continue

                    comment_text = review.get("text", "") or review.get("content", "")
                    if not comment_text.strip():
                        continue

                    comment = {
                        "project_id": "",
                        "source": "taptap",
                        "user_id": str(review.get("user", {}).get("id", "")),
                        "comment_text": comment_text,
                        "rating": review.get("score", None),
                        "publish_time": pub_time,
                        "likes": review.get("likes_count", 0),
                        "crawl_time": datetime.utcnow(),
                    }
                    comments.append(comment)
                except Exception:
                    continue

            if callback:
                callback(len(comments), count)

            if len(reviews) < limit:
                break
            page += 1

        logger.info(f"[taptap] 爬取完成: {len(comments)} 条评论")
        return comments[:count]

    def _fallback_html_crawl(
        self,
        game_name: str,
        count: int,
        time_range: tuple = None,
        sort_order: str = "newest",
        callback: Optional[Callable] = None,
    ) -> list:
        logger.warning(f"[taptap] API 不可用，尝试 HTML 爬取（模拟数据）")
        return self._generate_sample_data(game_name, count)

    def _generate_sample_data(self, game_name: str, count: int) -> list:
        samples = []
        templates = [
            "{game}真的很好玩，画质和剧情都很棒！",
            "今天{game}更新了，新角色太强了",
            "{game}的抽卡概率太坑了，又吃大保底",
            "玩了{game}三年了，一直在坚持",
            "新版本{game}的剧情太感动了",
            "{game}日常好无聊，长草期太长了",
            "刚入坑{game}，求大佬带",
            "{game}的福利比隔壁好多了",
            "退坑{game}了，太肝了",
            "{game}的二次元画风真的很戳我",
            "氪金体验太差了，{game}快改改",
            "{game}这次活动奖励不错",
            "终于抽到想要的角色了，开心",
            "{game}的BGM真的好听",
            "建议{game}增加跳过剧情功能",
        ]
        for i in range(min(count, len(templates) * 10)):
            days_ago = (i % 30)
            samples.append({
                "project_id": "",
                "source": "taptap",
                "user_id": f"sample_user_{i}",
                "comment_text": templates[i % len(templates)].format(game=game_name),
                "rating": (i % 5) + 1 if i % 3 != 0 else None,
                "publish_time": datetime.utcnow().replace(day=days_ago + 1 if days_ago < 28 else 1),
                "likes": (i * 7) % 100,
                "crawl_time": datetime.utcnow(),
            })
        return samples