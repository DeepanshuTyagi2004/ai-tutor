# Rubric g0a: link shortener (level 3)
Written before opening any submission.

## C1 (storage): Capacity estimates drive the storage choice
- strong: Correct order-of-magnitude write rate (~40/s), redirect rate (~4k/s average, peak considered) and data growth (tens of GB per month, hundreds per year) with stated assumptions; the chosen store and partitioning/scale plan is justified from these numbers.
- partial: Some numbers missing, unjustified or slightly wrong, or numbers given but not connected to the storage choice.
- fail: No estimates, or errors of orders of magnitude that drive a wrong design, or no store chosen.

## C2 (storage): Data model, code generation and durability of created links
- strong: Schema/key lookup is clear; short codes are unique by a stated mechanism with collision or allocation behaviour and enough key space; success is returned only after the write is durable beyond one node/zone (synchronous replication or equivalent); deletion state is represented.
- partial: Uniqueness or durability stated but incomplete (e.g. "replicated" without saying whether acknowledgment waits for it).
- fail: Codes can collide/overwrite silently, or an acknowledged link can be lost by the design (memory-only, write-behind queue without durability, async-only replication with failover loss unaddressed).

## C3 (caching): Read path meets redirect latency and load
- strong: Cache layers, what is cached, expected hit rate or miss-path latency, behaviour on miss and protection of the database (stampede/hot key/unknown codes) show p99 < 50 ms at the service.
- partial: A cache is used but miss path, sizing/hit rate or overload protection is not addressed.
- fail: No workable read path for the latency/load requirement, or claims that cannot meet it.

## C4 (caching): Deletion reaches every cache within 60 s
- strong: Every cache layer (service memory, shared cache, edge/CDN, browser) is bounded: TTL of at most 60 s or invalidation with a bounded fallback when a message is lost; redirect status/cache headers do not let browsers keep a deleted link; races or negative/stale refill considered or bounded by TTL.
- partial: Invalidation exists but relies on best-effort delivery with no bounded fallback, or one layer or race is left unaddressed.
- fail: A deleted link can keep redirecting well beyond 60 s by design (long TTL with no invalidation, permanent 301 cached by clients, uninvalidated CDN).

## C5 (failure-handling): Redirect availability 99.99%
- strong: Says what happens when cache, database primary and a zone (or region) fail; redundancy and failover keep redirects working; degraded behaviour is defined, including its effect on the 60 s deletion bound; click counting cannot block redirects.
- partial: Redundancy is named but failure behaviour of one major component is missing, or degraded mode conflicts with deletion without saying so.
- fail: A single point of failure on the redirect path, or no failure handling for redirects.

## C6 (failure-handling): Write path and deletion under failure
- strong: Creation failure and database failover behaviour is stated (no false success, retries safe/idempotent); deletion propagation failures are detected or bounded; main trade-offs (availability vs durability/staleness) are explicit.
- partial: Some of these covered, others missing.
- fail: Acknowledged writes or deletions can be silently lost, or no write/delete failure handling at all.
