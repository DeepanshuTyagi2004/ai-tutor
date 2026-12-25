# Link shortener

**Estimates.** There will be many more reads than writes (100:1), a few thousand redirects per second.

**Data flow.** User -> load balancer -> app servers -> Redis -> database.

**Storage.** I would use a key-value database such as DynamoDB because we look links up by short code. The code is a base62 string made from a unique ID. The link is saved to the database before we return it.

**Caching.** Redis in front of the database, because most requests are for popular links. I set a TTL of 60 seconds so deleted links go away. When a link is deleted we also delete it from the cache.

**Failure handling.** Run several app servers behind the load balancer so one can fail. Redis and the database have replicas. If Redis fails, we go to the database. Use retries for failed requests.

**Trade-offs.** A cache makes reads faster but can be stale. NoSQL scales better but has fewer query features than SQL.
