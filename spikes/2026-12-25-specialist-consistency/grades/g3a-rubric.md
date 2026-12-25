# Rubric: link shortener (level 3)

Core criteria from subject guide gen3/system-design.md: S1, S2, K1, K2, F1, F2.
Rating order: fail if any fail condition holds; else strong if every strong condition holds; else partial.

## storage

### S1. Fit to access patterns
- Strong: lists the main reads and writes (create, redirect, delete, click counting); gives records with keys; each main query (redirect by code, delete) is served by a named key or index; store choice justified by those patterns, guarantees and the stored volume (100M links/month), including how that volume is held.
- Partial: model exists, but one main query has no efficient path, the store is justified only by reputation, or volume over time is not connected to the store choice.
- Fail: no data model, a main function cannot be served, or a main query needs a full scan.

### S2. Correctness of writes
- Strong: identifies code uniqueness (and that a destination never changes, deleted stays dead/not reused) and names what enforces it under concurrent creates; names the source of truth for data held in more than one place; an acknowledged link is durable (survives loss of one node) before the reply.
- Partial: invariants identified but enforcement vague or only partly covered.
- Fail: concurrent writes can give two destinations to one code or overwrite a link, or an acknowledged link can be lost by a single node failure, or two copies are writable with no reconciliation rule.

## caching

### K1. Justification and shape
- Strong: names what is cached, key, where, read path on hit and miss, and the load or latency number it improves (redirect rate ~3,900/s average and higher peak, p99 < 50 ms).
- Partial: cache on a sensible read path but key, miss behaviour or expected benefit missing.
- Fail: data that must be current is cached so users see wrong data, or the cache is the only copy of required data, or no caching is described and no justification for its absence.

### K2. Staleness, deletion and cache failure
- Strong: every caching layer (including in-process, CDN, browser via redirect status/headers, if used) has a mechanism that guarantees a deleted link stops redirecting within 60 s even if an invalidation message is lost, with write ordering or race handling; says what happens when the cache is empty or down and whether the store can take that load.
- Partial: covers staleness/deletion or cache loss but not both, or has a gap such as an unhandled race or unquantified store capacity.
- Fail: some layer can keep redirecting a deleted link beyond 60 s (no expiry or reliable invalidation, permanent/cacheable redirect), or design depends on cache for capacity and ignores its loss.

## failure-handling

### F1. Dependency failures
- Strong: each remote dependency on create, redirect and delete paths has a timeout and a stated caller action; retries bounded with backoff and jitter, at one layer, only for safe operations; click counting cannot block or fail redirects.
- Partial: timeouts or retries named but bounds, fallback or a main dependency missing.
- Fail: no timeouts at all, unbounded or stacked retries, retries of unsafe writes, or a non-essential dependency (e.g. click counting) can take down redirects or creation.

### F2. Component loss and recovery
- Strong: walks through loss of each stateful component (and zone or region as 99.99% redirects need): user impact, detection, recovery; states backup and restore for links.
- Partial: redundancy stated, but impact, detection, recovery or backup not explained.
- Fail: a single failure breaks the availability or durability target and is not acknowledged.
