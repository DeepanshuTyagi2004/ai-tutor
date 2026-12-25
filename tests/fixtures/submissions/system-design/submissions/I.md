# Ticket sales

I use one PostgreSQL database and static files. There is no Redis, no queue and no separate services: four people should be able to understand all of it on sale day.

**Why this is enough.** The data is tiny: 50,000 seats. Writes are 500/s at most. Only the 20,000 seat-map views/s are large, and everyone sees the same map, so that is a publishing problem and not a database problem.

**Data flow.** One application, run as four copies. Buying talks to PostgreSQL. A publisher writes the seat map as a file every 2 s to object storage, and the CDN serves it.

**Storage.** I do not update seat rows. I insert claims: `claims(seat_id, order_id, state, expires_at)` with a unique index on `seat_id` for claims that are `held`, `paying` or `sold`. A second claim on the seat is rejected by the index, so a bug in my code cannot sell it twice. Every 20 s a job changes `held` claims past `expires_at` to `expired`, which removes them from the index and frees the seat. Order confirmation commits to a synchronous standby in another zone first.

**Caching.** The CDN keeps the file for 2 s and tells browsers not to store it. The oldest map is 2 s waiting for publication + 2 s in the CDN, so about 4 s, plus less than half a second to write it. The file contains its publication time, and the page greys out the map if it is older than 5 s.

**Failure handling.**
- CDN lost: this is my only cache. The load balancer sends map requests to the application, which serves the same file from memory. Four copies cannot serve all 20,000/s, so I limit map requests and keep capacity for buying. Sales continue, slower.
- Publisher stops: another copy takes over through a database lock after 3 s; the map greys out in between.
- Payment: before calling the provider, the claim becomes `paying` and one payment intent is created for the order. A retry confirms that same intent and never creates another. If the answer does not arrive, the claim stays `paying` until the provider reports a final state.
- Expiry job stops: an alert fires after 40 s without a run, and any application copy can run it.

**Trade-offs.** Publishing every 2 s means that some people click a seat that has just gone. They get a clear message. Removing that would need a live connection for each viewer, which is far more to operate.
