"""
文本清洗器
"""
import re
import logging
from typing import List

from gamesight_ai.config import config

logger = logging.getLogger(__name__)


class TextCleaner:
    def __init__(self, stopwords_path: str = None, ad_patterns_path: str = None):
        self._stopwords = self._load_stopwords(stopwords_path)
        self._ad_patterns = self._load_ad_patterns(ad_patterns_path)
        self._init_opencc()

    def _init_opencc(self):
        try:
            from opencc import OpenCC
            self._opencc = OpenCC("t2s")
        except ImportError:
            logger.warning("opencc 未安装，繁简转换不可用")
            self._opencc = None

    def _load_stopwords(self, path: str = None) -> set:
        path = path or str(config.RESOURCES_DIR / "stopwords.txt")
        try:
            with open(path, "r", encoding="utf-8") as f:
                return {line.strip() for line in f if line.strip()}
        except FileNotFoundError:
            logger.warning(f"停用词文件未找到: {path}")
            return set()

    def _load_ad_patterns(self, path: str = None) -> list:
        path = path or str(config.RESOURCES_DIR / "ad_patterns.txt")
        try:
            with open(path, "r", encoding="utf-8") as f:
                return [re.compile(line.strip()) for line in f if line.strip()]
        except FileNotFoundError:
            logger.warning(f"广告过滤文件未找到: {path}")
            return []

    def clean(self, text: str) -> str:
        if not text or not isinstance(text, str):
            return ""

        # 去除 emoji
        try:
            import emoji
            text = emoji.replace_emoji(text, "")
        except ImportError:
            pass

        # 去除 URL
        text = re.sub(r"http[s]?://\S+", "", text)

        # 去除 HTML 标签
        text = re.sub(r"<[^>]+>", "", text)

        # 去除常见中文表情符号
        emoticon_patterns = [
            r"\(╯°□°\)╯︵\s*┻━┻",
            r"[Qq][Aa][Qq]",
            r"[Tt][Aa][Tt]",
            r"[hH]+[hH]*",
            r"233+",
            r"[wW]+[wW]*",
        ]
        for pattern in emoticon_patterns:
            text = re.sub(pattern, "", text)

        # 繁体转简体
        if self._opencc:
            try:
                text = self._opencc.convert(text)
            except Exception:
                pass

        # 去除特殊字符，保留中文、英文、数字
        text = re.sub(r"[^\u4e00-\u9fa5a-zA-Z0-9\s]", " ", text)

        # 规范化空白
        text = re.sub(r"\s+", " ", text).strip()

        # 去除停用词
        if self._stopwords:
            words = text.split()
            words = [w for w in words if w not in self._stopwords and len(w) > 1]
            text = " ".join(words)

        return text

    def clean_batch(self, texts: List[str]) -> List[str]:
        return [self.clean(t) for t in texts]

    def is_spam(self, text: str) -> bool:
        if not text:
            return True
        for pattern in self._ad_patterns:
            if pattern.search(text):
                return True
        return False

    def is_valid(self, text: str) -> bool:
        cleaned = self.clean(text)
        return len(cleaned) >= config.MIN_COMMENT_LENGTH