I keep a deque of accepted times for each key. Times arrive in order, so the expired ones are always at the left.
Rejected calls are not stored, so a key never holds more than `limit` entries.
Each call is O(1) amortised, because every time is added and removed once. Memory is O(keys x limit).
