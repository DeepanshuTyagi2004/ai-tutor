I keep a deque of accepted times for each key, because times arrive in order and the old ones can be dropped from the left.
Rejected calls are not stored.
