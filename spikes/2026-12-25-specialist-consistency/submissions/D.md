# Link shortener

I use PostgreSQL and no separate cache service. Four engineers should run as few systems as possible, and the numbers allow it.

**Estimates.** ~40 writes/s; ~3,900 redirects/s average, ~20,000/s peak; ~3 TB after five years.

**Data flow.** Redirect: load balancer -> one of 10 app servers -> in-process cache -> a PostgreSQL read replica. Create and delete go to the primary.

**Storage.** One table, primary key on the short code, partitioned by code hash so that index maintenance stays manageable at 3 TB. A primary-key lookup is a few page reads. The primary has one synchronous standby in another zone, and we confirm creation only after commit, so losing the primary does not lose a confirmed link. Codes are random with a unique constraint and a retry.

**Caching.** Each app server keeps 1 million entries in memory (about 600 MB) with a 30 s TTL. Clicks are concentrated on recent popular links; I assume a 70% hit rate, which leaves about 6,000 lookups/s at peak across three replicas, or 2,000/s each. Even at 0% the replicas would see about 6,700/s each, which is within what I would load-test before launch. There is no invalidation message: a deleted link disappears after at most 30 s of cache plus replica lag. A replica more than 15 s behind is removed from the pool, so the worst case is about 45 s. Responses are 302 with `no-store`, so nothing outside our control keeps a copy.

**Failure handling.**
- App server lost: others take over; its cache refills within seconds.
- Replica lost: two remain and can carry the peak, as above.
- All replicas too far behind: read from the primary, and shed creation traffic first, since redirects have the higher target.
- Primary lost: the standby is promoted in about 30-60 s. Creation is unavailable for that time, which fits 99.9%. Redirects continue from replicas. Deletes also wait during failover, so the 60 s limit starts when a delete is accepted; I would state this to the abuse team.
- Clicks are counted in memory and flushed every 10 s. A crash loses up to 10 s of counts, which is allowed.

**Trade-offs.** This gives up easy horizontal write scaling. At 40 writes/s that is far away; I would revisit it at about 50 times this volume. A shared cache would raise the hit rate, but adds a system to operate and an invalidation path that can fail.
