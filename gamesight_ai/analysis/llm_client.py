"""
LLM 客户端
OpenAI 兼容接口（DeepSeek / GPT-4o-mini）
"""
import logging
from typing import Optional

from gamesight_ai.config import config

logger = logging.getLogger(__name__)


class LLMNotAvailableError(Exception):
    pass


class LLMClient:
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
    ):
        self.api_key = api_key or config.LLM_API_KEY
        self.base_url = base_url or config.LLM_BASE_URL
        self.model = model or config.LLM_MODEL
        self._client = None

        if self.api_key:
            self._init_client()

    def _init_client(self):
        try:
            from openai import OpenAI
            self._client = OpenAI(api_key=self.api_key, base_url=self.base_url)
            logger.info(f"LLM 客户端初始化: {self.base_url} / {self.model}")
        except ImportError:
            logger.warning("openai 库未安装")
            self._client = None
        except Exception as e:
            logger.warning(f"LLM 客户端初始化失败: {e}")
            self._client = None

    @property
    def is_available(self) -> bool:
        return self._client is not None and bool(self.api_key)

    def chat(self, system_prompt: str, user_prompt: str, temperature: float = 0.7, max_tokens: int = 2000) -> str:
        if not self.is_available:
            raise LLMNotAvailableError("LLM 不可用，请检查 API Key 配置")

        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"LLM 调用失败: {e}")
            raise LLMNotAvailableError(f"LLM 调用失败: {e}")