"""
全局配置管理
"""
import os
from pathlib import Path
from dataclasses import dataclass, field
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# 显式加载项目根目录下的 .env 文件
load_dotenv(BASE_DIR / ".env")


@dataclass
class Config:
    # Paths
    BASE_DIR: Path = BASE_DIR
    DATA_DIR: Path = field(default_factory=lambda: Path(os.getenv("DATA_DIR", str(BASE_DIR / "data"))))
    DB_PATH: Path = field(default_factory=lambda: Path(os.getenv("DB_PATH", str(BASE_DIR / "data" / "db" / "gamesight.db"))))
    RESOURCES_DIR: Path = field(default_factory=lambda: BASE_DIR / "resources")

    # Crawler defaults
    DEFAULT_REQUEST_DELAY: float = 3.0
    MAX_RETRIES: int = 3
    REQUEST_TIMEOUT: int = 30

    # Processing defaults
    MAX_COMMENTS_PER_SOURCE: int = 500
    LDA_NUM_TOPICS: int = 5
    TOP_KEYWORDS_COUNT: int = 50
    MIN_COMMENT_LENGTH: int = 3

    # LLM
    LLM_API_KEY: str = field(default_factory=lambda: os.getenv("LLM_API_KEY", ""))
    LLM_BASE_URL: str = field(default_factory=lambda: os.getenv("LLM_BASE_URL", "https://api.deepseek.com"))
    LLM_MODEL: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "deepseek-chat"))

    # Report
    REPORT_RETENTION_DAYS: int = 30

    # Sentiment thresholds
    SENTIMENT_POSITIVE_THRESHOLD: float = 0.6
    SENTIMENT_NEGATIVE_THRESHOLD: float = 0.4

    # Chinese font path for chart rendering
    CHINESE_FONT_PATHS: list = field(default_factory=lambda: [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simsun.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
    ])

    def __post_init__(self):
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    @property
    def llm_available(self) -> bool:
        return bool(self.LLM_API_KEY)


config = Config()