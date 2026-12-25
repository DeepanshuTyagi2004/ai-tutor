Each key has a ring of `limit` slots holding the times of the last `limit` accepted calls. The next slot to write is the oldest one.
A call is allowed only if that oldest accepted call has left the window: if it is still inside, all `limit` calls are.
No eviction loop is needed. Each call is O(1) in the worst case, and memory is exactly `limit` slots per active key. A rejected call writes nothing.
