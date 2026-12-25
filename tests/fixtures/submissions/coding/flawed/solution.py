"""Per-key rate limiter with constant time and constant memory."""


class RateLimiter:
    """Admit at most ``limit`` requests per key in every window."""

    def __init__(self, limit: int, window_seconds: float) -> None:
        self.limit = limit
        self.window = window_seconds
        self._counters: dict[str, tuple[int, int]] = {}

    def allow(self, key: str, now: float) -> bool:
        bucket = int(now // self.window)
        current, count = self._counters.get(key, (bucket, 0))
        if current != bucket:
            current, count = bucket, 0
        if count >= self.limit:
            self._counters[key] = (current, count)
            return False
        self._counters[key] = (current, count + 1)
        return True
