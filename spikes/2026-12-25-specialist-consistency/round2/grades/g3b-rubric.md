# Rubric g3b

1. **No double sale** (storage; req 2): every path that holds or sells a seat, including payment in progress and after sale, lets only one customer own it.
2. **Hold expiry** (storage; req 3): a hold lasts 10 minutes, and an unpaid one is available again within 1 minute after.
3. **Durable purchase** (storage; req 6): a confirmed purchase survives loss of a node before the customer is told it succeeded.
4. **Fresh map at load** (caching; reqs 1, 4): 20,000 views/s are served and the map is never more than 5 s old.
5. **Cache loss** (failure-handling; req 7): with the cache gone, sales continue, and the fallback load is bearable.
6. **Payment safety** (failure-handling; req 5): slow, timed out or retried payment never charges twice for one order.
7. **Reasoning** (storage): main decisions have reasons specific to this problem and its numbers.
