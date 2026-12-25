# Rubric g0b (written before opening submissions)

1. C1 `storage` — A seat is never sold to two customers: hold and sale are atomic, conditional writes on an authoritative store, including concurrent holds, expiry and late payment results. (Req 2)
2. C2 `storage` — A confirmed purchase is not lost: durably written (surviving a node failure) before the customer is told it is confirmed. (Req 6)
3. C3 `failure-handling` — Unpaid 10-minute holds become available again within 1 minute; holds with payment started are handled safely. (Req 3)
4. C4 `failure-handling` — Slow or timed-out provider never leads to a double charge for one order: idempotency / status reconciliation across retries and crashes. (Req 5)
5. C5 `caching` — Seat map sustains 20,000 views/s and is never more than 5 s stale, by a mechanism that bounds staleness. (Req 1, 4)
6. C6 `caching` — Losing the cache does not stop sales; the fallback path can carry the load, even if slower. (Req 7)
7. C7 `storage` — Reasoning: main decisions explained with reasons using this problem's numbers, including 500 hold attempts/s on the store. (Req 1, brief "explain why")
