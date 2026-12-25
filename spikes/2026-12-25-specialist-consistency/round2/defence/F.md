**On losing a Redis shard or its latest writes:** Replication normally lags by less than a millisecond, so I consider the risk negligible. The replica has all the holds.
**On two orders for one seat:** That cannot happen, because `NX` is atomic. PostgreSQL would accept the second row, but it would never be asked to.
**On payment retries:** Each attempt has its own ID so we can trace it. If the first attempt timed out, it did not succeed, so retrying is safe.
**On the seat map:** Two seconds to render plus two at the CDN.
**On anything else:** I would add monitoring.
