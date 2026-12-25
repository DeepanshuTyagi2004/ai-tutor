# Ticket sales

**Data flow.** Users -> load balancer -> web servers -> Redis -> SQL database. A payment service talks to the provider.

**Storage.** I would use a SQL database because it supports transactions, so a seat is not sold twice. There is a seats table and an orders table. When someone picks a seat we mark it as held.

**Caching.** Use Redis for the seat map because it is read a lot. Set a short TTL so the map is fresh.

**Failure handling.** The database has a replica. If Redis fails we read from the database. If payment fails we retry it. A background job releases old holds.

**Trade-offs.** SQL is safer but slower than NoSQL. Caching is faster but can be stale.
