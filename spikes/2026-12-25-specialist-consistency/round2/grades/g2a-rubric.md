# Rubric g2a (written before reading submissions)

| id | concept | brief req | check |
|---|---|---|---|
| K1 | storage | 2 | A named mechanism makes it impossible for two customers to be sold the same seat, including concurrent attempts, at about 500 hold attempts/s, and including late payment success after hold expiry. |
| K2 | storage | 3 | A hold lasts 10 minutes; if payment has not started, the seat is available again within 1 minute. Payment-started holds are not released unsafely. |
| K3 | storage | 6 | A confirmed purchase is in durable storage that survives loss of the primary node. |
| K4 | caching | 1, 4 | The seat map serves 20,000 views/s and is never more than 5 s out of date. |
| K5 | caching | 7 | If the cache is lost, sales continue: the source is protected or sized for the load, and no sale state depends on the cache. |
| K6 | failure-handling | 5 | Slow or timed-out payment calls never charge a customer twice for one order; unknown outcomes are resolved. |
| K7 | storage (reasoning) | all | Main decisions are explained with reasons specific to this problem and its numbers. |
