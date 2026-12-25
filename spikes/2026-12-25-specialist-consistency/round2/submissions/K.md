# Ticket sales

**Data flow.** Browser -> load balancer -> app servers. App servers use Redis for the seat map and PostgreSQL for everything else.

**Storage.** PostgreSQL, because selling a seat needs a transaction, and 50,000 seats with 500 attempts/s is small for one database. `seats(id, status, hold_until, order_id)`. To hold a seat: `UPDATE seats SET status='held', ... WHERE id=? AND status='free'`, and check that one row changed. If zero rows changed, someone else has it. A job runs every 30 seconds and frees held seats whose time is over, so seats return within the minute. There is a synchronous replica, so a confirmed order is on two machines.

**Caching.** The seat map is in Redis with a 3 second TTL. That turns 20,000 reads per second into about one database read every 3 seconds. It can be 3 seconds old, which is inside the limit. Browsers are told not to cache it. Holding a seat always goes to PostgreSQL, so an old map cannot cause a double sale.

**Failure handling.** If Redis is down, each app server keeps its own copy of the map in memory for 3 seconds and loads it from PostgreSQL, so sales continue. Payments use the order ID as the idempotency key, so retrying after a timeout does not charge twice. If a payment is still unknown, the order shows "processing".

**Trade-offs.** One PostgreSQL primary is a bottleneck in theory, but not at this size. The 3 second map means that some users click on seats that are already gone.
