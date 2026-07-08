"""
令牌桶限速器
"""
import time
import threading


class RateLimiter:
    def __init__(self, domain: str, requests_per_second: float = 0.33):
        self.domain = domain
        self.rate = requests_per_second
        self.tokens = 1.0
        self.max_tokens = 1.0
        self.lock = threading.Lock()
        self.last_refill = time.monotonic()

    def acquire(self) -> bool:
        with self.lock:
            now = time.monotonic()
            elapsed = now - self.last_refill
            self.tokens = min(self.max_tokens, self.tokens + elapsed * self.rate)
            self.last_refill = now

            if self.tokens >= 1.0:
                self.tokens -= 1.0
                return True

            wait_time = (1.0 - self.tokens) / self.rate
            time.sleep(wait_time)
            self.tokens = 0.0
            self.last_refill = time.monotonic()
            return True