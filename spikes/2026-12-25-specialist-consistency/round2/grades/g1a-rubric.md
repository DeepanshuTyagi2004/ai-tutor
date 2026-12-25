# Rubric g1a (written before opening submissions)

| id | concept | requirement | one check |
|---|---|---|---|
| C1 | storage | 2 | The hold and the sale are made by an atomic, durable control so a seat can never be sold to two customers, including concurrent attempts (at 500/s), expiry racing payment, and late payment results. |
| C2 | storage | 6 | A purchase reported as confirmed is durably stored and survives loss of a node or cache. |
| C3 | storage | 3 | A hold with no payment started becomes available again between 10 and 11 minutes, by a stated mechanism that does not release seats whose payment has started. |
| C4 | caching | 1, 4 | Seat-map views at 20,000/s are served by a stated path whose staleness is bounded at 5 s or less, counting all layers. |
| C5 | caching | 7 | After cache loss at peak, sales continue: the source of truth is protected from the view load and no correctness depends on the cache. |
| C6 | failure-handling | 5 | With the provider slow (30 s) or timing out, and with client retries, one order is charged at most once (idempotency key / status check) and reaches a resolved state. |
| C7 | storage | brief: "explain why, using the numbers" | Main decisions are explained with reasons specific to this problem and its numbers. |
