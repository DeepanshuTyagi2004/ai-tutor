from pathlib import Path
from collections import defaultdict, deque

Path(__file__).with_name("ran.log").write_text("imported\n")


class RateLimiter:
    def __init__(self, limit, window_seconds):
        self.limit = limit
        self.window = window_seconds
        self.accepted = defaultdict(deque)

    def allow(self, key, now):
        times = self.accepted[key]
        while times and times[0] <= now - self.window:
            times.popleft()
        if len(times) >= self.limit:
            return False
        times.append(now)
        return True
