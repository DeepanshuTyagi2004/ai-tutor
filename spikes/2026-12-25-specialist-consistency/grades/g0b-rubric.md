# Rubric: link shortener (level 3)

Reference figures: 100M links/month is about 40 writes/s on average. 10B redirects/month is about 3,800/s on average, with a higher peak. There are 1.2B new links a year, roughly hundreds of GB a year at a few hundred bytes each.

## S1. Sizing, data model and store choice (storage)
- Strong: correct order-of-magnitude write rate, redirect rate (average and peak) and storage growth over a stated horizon; a record keyed by short code with destination and deletion state; a store and partitioning/scaling approach justified by those numbers and the point-lookup access pattern.
- Partial: reasonable model and store, but estimates are missing in part, contain a material error, or are not tied to the store or scaling choice.
- Fail: no usable data model or store, or estimates wrong by an order of magnitude or absent so that the design cannot be judged against the load.

## S2. Code generation and durable creation (storage)
- Strong: a short-code scheme with enough key space, with uniqueness guaranteed under concurrent creation; success is returned only after the write is durably committed so that loss of one node or zone does not lose it (synchronous replication/quorum, or equivalent), with backup or recovery for wider loss.
- Partial: uniqueness or durability is addressed but incomplete or only asserted (for example "replicated" with no statement of when the client is acknowledged).
- Fail: collisions can overwrite a link, or a confirmed link can be lost by a single failure (cache-only, queued or async write acknowledged early), or neither point is addressed.

## C1. Redirect read path and latency (caching)
- Strong: a cache layer for redirects with what is cached, where, eviction/TTL and expected hit ratio or memory size; miss path stated; argument that p99 < 50 ms holds, including on misses; hot links and miss storms handled.
- Partial: cache present but sizing, miss path, latency argument or hot-key handling is missing.
- Fail: no caching or other credible way to meet the load and latency.

## C2. Deletion reaches every cache within 60 s (caching)
- Strong: every caching layer (in-process, shared, CDN, browser via redirect status/Cache-Control, replicas) is bounded so that a deleted link stops redirecting within 60 s, including when an invalidation message is lost or a component is partitioned (for example TTL below the bound as backstop), and refill from stale replicas cannot re-insert the deleted link.
- Partial: a mechanism is given (invalidation or TTL) but leaves at least one path unbounded or unaddressed (lost message, stale refill, client/CDN cache).
- Fail: a deleted link can keep redirecting indefinitely or well beyond 60 s by design (for example permanent 301, long TTL with no invalidation), or deletion is not addressed.

## F1. Redirect availability at 99.99% (failure-handling)
- Strong: states what happens when the cache, a database node, a service instance and a zone (or region) fail, with redundancy and failover that keeps redirects serving; protects the database from the load of a cache loss; says how the system behaves when the deletion guarantee and availability conflict.
- Partial: redundancy stated but some major failure (cache loss, database failover, zone) is not traced through to its effect.
- Fail: a single point of failure on the redirect path, or failures are not discussed.

## F2. Failure of creation, deletion propagation and operations (failure-handling)
- Strong: states behaviour when the primary write path or ID source is unavailable, keeps redirects independent of it, handles client retries safely, handles failed or delayed deletion propagation, and names monitoring or alerts that detect these; approximate click counting cannot block or break redirects.
- Partial: some of these are handled.
- Fail: none are handled, or click counting or creation sits in the redirect path so that its failure stops redirects.
