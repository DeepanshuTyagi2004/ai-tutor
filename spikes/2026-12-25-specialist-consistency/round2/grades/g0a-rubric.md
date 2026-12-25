# Rubric g0a

1. [storage] No double sale (req 2): durable store enforces a single holder/buyer per seat under concurrency (atomic conditional update / unique constraint), including hold expiry vs late payment.
2. [storage] Confirmed purchase not lost (req 6): confirmation acknowledged only after durable, failure-surviving commit.
3. [failure-handling] Hold lifecycle (req 3): 10-minute hold; unpaid seat (payment not started) released within 1 minute after expiry, by a mechanism that works.
4. [caching] Seat map (reqs 1, 4): design serves 20,000 views/s with staleness never above 5 s.
5. [failure-handling] Payment (req 5): slow/timeout/unknown outcomes and retries never charge twice for one order.
6. [caching] Cache loss (req 7): sales continue; database not overwhelmed by the fallback.
7. [storage] Reasoning: main decisions explained with reasons specific to this problem and its numbers.
