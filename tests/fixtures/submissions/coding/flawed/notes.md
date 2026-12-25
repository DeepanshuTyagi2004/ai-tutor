# Design note

**Choice.** One `(window number, count)` pair per key. Compared with a log of timestamps this is strictly better: it needs no eviction loop and no list that grows with traffic.

**Guarantee.** The counter resets exactly when a new window begins, so no window can ever admit more than `limit` requests.

**Cost.** O(1) time per call, two integers of memory per key, so O(keys) in total. Rejected calls leave the count unchanged.
