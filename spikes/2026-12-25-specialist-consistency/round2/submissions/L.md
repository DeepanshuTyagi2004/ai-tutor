# Ticket sales

**Data flow.** Browser -> CDN -> app servers -> Redis -> PostgreSQL for the map. Holds and purchases go from the app servers straight to PostgreSQL.

**Storage.** PostgreSQL holds one row per seat, because 50,000 rows and 500 attempts/s fit on one primary and I need a strict guarantee. A hold is a conditional update that succeeds only if the seat is free or its unpaid hold has expired, so exactly one customer wins and expired seats can be taken at once. Confirmed orders are committed to a synchronous standby before the customer sees success.

**Caching.** The map gets 20,000 views/s and is the same for everyone. App servers build it from PostgreSQL and store it in Redis with a 5 s TTL. The CDN in front also caches the response for 5 s, which takes almost all the traffic away from us. Browsers may not store it. Both layers use 5 s, so the map stays within the 5 s limit. Holds never trust the map.

**Failure handling.** If Redis is lost, app servers build the map themselves, and the CDN still absorbs most views, so PostgreSQL sees only a few reads per second. The seat is marked `paying` before we call the provider. The order ID is sent as the idempotency key, so a retry after a timeout returns the first charge. A job checks unresolved payments every minute until the provider gives a final answer. If the primary fails, buying pauses for about 30 s while the standby takes over.

**Trade-offs.** I accept a short pause in sales on failover instead of any risk of double selling. The map is slightly old, in exchange for a database that stays almost idle.
