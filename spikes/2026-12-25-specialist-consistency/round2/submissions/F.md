# Ticket sales

**Data flow.** CDN -> API gateway -> seat service -> Redis cluster; order service -> PostgreSQL; payment worker -> provider.

**Storage.** Holds need very low latency at 500/s with bursts, so Redis owns seat state. `SET seat:{id} {customer} NX EX 600` is atomic, so two customers can never hold the same seat, and the 600 s expiry releases abandoned seats exactly on time with no cleanup job. Redis runs as three shards, each with an asynchronous replica and automatic failover. When payment succeeds, the order service inserts a row into `orders (id, seat_id, customer_id, paid_at)` in PostgreSQL. `seat_id` has a normal index for fast lookup. We do not repeat the seat check there, because Redis has already guaranteed it and a second check would add contention at the busiest moment.

**Caching.** The seat map is rendered from Redis every 2 s and cached at the CDN for 2 s, so it is at most 4 s old. 20,000 views/s then cost the origin almost nothing.

**Failure handling.** If a Redis shard fails, its replica is promoted in under 10 s and sales continue. Payment calls time out after 10 s and are retried three times with exponential backoff and jitter; each attempt is a new payment request with its own request ID so that attempts can be traced separately. PostgreSQL has a synchronous standby, so confirmed purchases survive a server loss.

**Trade-offs.** Redis as the owner of seat state is less traditional than a relational lock, but row locks would become a hot spot at 500 attempts/s. The team operates two data stores, which is manageable with managed services.
