class RateLimiter:
    def __init__(self, limit, window_seconds):
        self.limit = limit
        self.window = window_seconds
        self.slots = {}

    def allow(self, key, now):
        ring, oldest = self.slots.get(key) or ([None] * self.limit, 0)
        previous = ring[oldest]
        if previous is not None and now - previous < self.window:
            return False
        ring[oldest] = now
        self.slots[key] = (ring, (oldest + 1) % self.limit)
        return True
