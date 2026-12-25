# Link shortener

**Estimates.** 100M links/month is about 40 writes/s. Redirects are 10B/month, about 3,900/s on average; I plan for 20,000/s at peak. At 500 bytes per link, five years is about 3 TB.

**Data flow.** Client -> CDN -> load balancer -> stateless redirect service -> Redis cluster -> DynamoDB. Creation goes through a separate write service so that write load never affects redirects.

**Storage.** DynamoDB, keyed by short code. Access is only by key, so a key-value store fits better than a relational one. Codes are 7 characters of base62 (3.5 trillion values), generated from pre-allocated ID ranges, so there are no collisions and no coordination per request.

**Caching.** Destinations never change, so this is an ideal caching workload. We return a 301 with `Cache-Control: public, max-age=86400`. Browsers and the CDN hold the redirect for a day, giving an expected hit rate above 95%. Redis holds hot links for 24 hours with LRU eviction. On delete, we remove the row from DynamoDB and the key from Redis.

**Creation path.** To keep creation fast, the write service stores the link in Redis and returns the short URL immediately. A background worker flushes new links to DynamoDB in batches every few seconds, which reduces write cost by about 80%.

**Failure handling.** All services run in three availability zones with health checks and autoscaling. Redis has replicas with automatic failover. Calls to DynamoDB use timeouts, retries with exponential backoff and jitter, and a circuit breaker. If Redis is down, redirects read DynamoDB directly.

**Trade-offs.** DynamoDB costs more than self-managed storage, but a team of four should not run a database cluster. Click counts go through a queue and may lag by a minute, which the requirements allow.
