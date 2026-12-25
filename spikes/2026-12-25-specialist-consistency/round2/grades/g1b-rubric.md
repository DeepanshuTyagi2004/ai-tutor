# Rubric g1b

| id | concept | requirement | check |
|---|---|---|---|
| C1 | storage | 2 | No seat can be sold to two customers: hold, payment start, confirm and expiry are atomic/conditional, including late payment results after a hold expired or was reassigned. |
| C2 | storage | 6 | A confirmed purchase is durably stored before the customer is told it succeeded, and survives loss of one node. |
| C3 | storage | 3 | A hold without started payment is available again within 1 minute after 10 minutes; a hold with payment started is not wrongly released. |
| C4 | caching | 1, 4 | Seat map serves 20,000 views/s and is never more than 5 s stale (sum of all cache layers). |
| C5 | caching | 7, 1 | On cache loss, sales continue: view load on the source is bounded so the hold/purchase path still works. |
| C6 | failure-handling | 5 | Slow or timed-out payment never double charges an order: idempotency key, unknown outcome resolved by query/webhook before any new attempt. |
| C7 | storage | brief (explain main decisions) | Main decisions are explained with reasons using this problem's numbers. |
