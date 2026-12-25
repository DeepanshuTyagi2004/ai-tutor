# Rubric: link shortener (level 3)

Core criteria from gen2/system-design.md: S1, S2, H1, H2, F1, F2, F3. Its rating rules apply: any failing condition gives fail; else all strong conditions give strong; else partial. A component left out with a reason based on a requirement or number is strong. A component added with no requirement or number behind it blocks strong.

Reference figures: 100M links/month is about 39 writes/s average; 100x redirects is about 3,900/s average, higher at peak; 1.2B links/year (about 0.6 TB/year at 500 B each).

## storage

### S1 Access patterns
- Strong: data entities with keys; create, redirect, delete and any click counting each map to a primary key or named index; code generation gives unique keys; no scan of growing data.
- Partial: entities and stores given, but some operation's lookup, index or key uniqueness is missing.
- Fail: no data model, or a frequent operation needs a full scan of growing data with no plan.

### S2 Choice and durability
- Strong: each store is justified by a need of this problem (size, rate, query shape, durability) with one cost named; an acknowledged link is durable on loss of a node (replication mode stated and consistent with no loss).
- Partial: justified only by general claims, or no cost named, or durability/failover behaviour vague.
- Fail: store cannot meet a stated need (e.g. single copy, asynchronous replication with zero loss claimed or acknowledged links losable, or cannot hold the growth).

## caching

### H1 Justification and freshness
- Strong: what is cached, key, read and write path, expiry or invalidation, a numeric expected benefit (hit rate, load or latency), and every cache layer is shown to stop serving a deleted link within 60 s, including when an invalidation is lost.
- Partial: cache placed with TTL or invalidation incomplete, or benefit unquantified.
- Fail: stale data would break the 60 s deletion requirement (any layer), or cache is the only copy of data that must not be lost.

### H2 Miss and outage
- Strong: load on the source when the cache is cold or down is stated and bounded (coalescing, limits, shedding, warming, or source sized for it with numbers).
- Partial: outage mentioned with fallback to the database and no capacity check.
- Fail: source cannot carry the uncached peak by the submission's own numbers, with no protection; also fail if cache miss or outage is not considered at all while the design depends on the cache.

## failure-handling

### F1 Failure walk-through
- Strong: for each component on the create, redirect and delete paths, including a slow dependency: user-visible effect and response; no unaddressed single point of failure against 99.99% redirects / 99.9% creation; delete still takes effect within 60 s under the failure.
- Partial: some components covered, or only total crashes.
- Fail: no failure discussion, or a single point of failure that clearly breaks a stated target.

### F2 Remote calls
- Strong: timeouts on remote calls; retries bounded, with backoff and jitter, only where safe to repeat, not multiplied across layers.
- Partial: timeouts or retries mentioned with conditions missing, or not mentioned at all (no harmful retry shown).
- Fail: retries of non-idempotent operations that can cause harm, or unlimited retries.

### F3 Overload
- Strong: says what is rejected, delayed or degraded above capacity and which work has priority.
- Partial: relies on autoscaling, headroom or a generic rate limit, with no priority or behaviour described.
- Fail: overload or spikes not considered at all.
