# Link shortener

**Estimates.** 100M/month = ~40 writes/s. 10B redirects/month = ~3,900/s average, ~20,000/s at 5x peak. 500 B per link -> 50 GB/month, ~3 TB in five years.

**Data flow.** Redirect: load balancer -> redirect service -> Redis -> DynamoDB on a miss. Create: load balancer -> link service -> DynamoDB. Clicks: redirect service -> in-memory buffer -> queue -> hourly aggregates.

**Storage.** DynamoDB keyed by short code. Every read is a single-key lookup and there are no joins, so I give up ad hoc queries for managed scaling, which suits four engineers. Codes are 7 random base62 characters, written with a "must not exist" condition; on a collision, retry with a new code. We confirm creation only after DynamoDB acknowledges the conditional write, so a confirmed link is durable across zones.

**Caching.** Redis cache-aside with a 45 s TTL. Delete marks the row as deleted, then removes the Redis key. If that removal fails, or a concurrent miss writes back an old value, the TTL still bounds staleness at 45 s, inside the 60 s limit. For that reason misses use strongly consistent reads. We send 302 with `Cache-Control: no-store`, because a browser or CDN copy cannot be recalled. The cost is that every click reaches us; 20,000/s of small lookups is affordable. Unknown codes are cached for 5 s to absorb scans. Concurrent misses for one hot link are merged into one read per instance.

**Failure handling.**
- Redis down: read DynamoDB directly with a 20 ms timeout. DynamoDB on-demand capacity is pre-warmed for full peak, and we test this quarterly, because otherwise losing the cache would take down the database.
- DynamoDB unavailable in the region: creation fails with a clear error. Redirects keep working for cached links for up to 45 s only. I do not extend the TTL, because that would break the deletion rule. To reach 99.99%, a second region has a replica; replication lag is monitored, and deletes are written to both regions.
- Queue down: drop click events. Counts may be approximate; redirects must not wait.
- One zone lost: services run in three zones at under 60% load each.

**Trade-offs.** A short TTL lowers the hit rate compared with a day-long one, but the deletion rule decides it. The second region costs roughly twice the storage; I would remove it if 99.9% were acceptable.
