# Ticket sales

**Data flow.** Seat map: browser -> CDN -> map service -> Redis -> PostgreSQL. Hold and buy: browser -> waiting room -> sales service -> PostgreSQL. Payment: sales service -> provider, with results by webhook and by polling.

**Storage.** PostgreSQL owns every seat. There are only 50,000 rows and 500 attempts/s, which one primary handles easily, so I chose correctness over scale-out. Each seat has one row: `status, holder, hold_until, order_id`. A hold is one conditional update: set the holder where the seat is free, or where it is held, past `hold_until` and has no payment started. The row lock lets exactly one customer win. Because the condition checks `hold_until`, an expired seat is available immediately, with no dependence on a cleanup job. The sale changes the same row to `sold` in the transaction that confirms the order. The primary commits to a synchronous standby before we tell the customer, so a confirmed purchase survives losing the primary.

**Caching.** 20,000 views/s must not reach the database. The map service rebuilds the full map once per second from PostgreSQL into Redis, with its build time. The CDN caches it for 2 s and browsers may not store it. If a map is more than 2.5 s old, the service refuses to serve it and shows "updating". The worst case is 2.5 s at the service plus 2 s at the CDN, 4.5 s plus transfer, under 5 s. The map is only a hint: the conditional update decides whether a seat is free.

**Failure handling.**
- Redis lost: each of the six map servers builds its own copy once per second, so the database sees six reads per second, not 20,000.
- Provider slow: the order is saved as `paying` before the call, which also keeps the seat. The order ID is the provider's idempotency key, so any retry returns the original charge. After a timeout the result is unknown, not failed: we query the provider until it is known.
- Payment result arrives while we are down: a job reconciles every `paying` order each minute.
- Primary lost: holds and purchases stop for about 30 s during promotion. I accept that over the risk of selling a seat twice.

**Trade-offs.** A single writer limits scale, but a venue cannot grow to need more. The waiting room makes some customers wait, and protects the hold path if demand is ten times the estimate.
