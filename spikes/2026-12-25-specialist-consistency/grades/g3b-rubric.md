# Rubric: link shortener (level 3), written before reading submissions

Core criteria from gen3/system-design.md (S1, S2, K1, K2, F1, F2). Rate Failing if any failing condition holds, else Strong if all strong conditions hold, else Partial.

## storage

**S1. Fit to access patterns and volume.**
- Strong: main reads and writes identified (resolve code, create, delete, click count); records with keys; each main query served by a named key or index; data volume estimated (100M/month over a stated period, no error over 2x); store choice justified by those patterns, volume and guarantees.
- Partial: a model exists, but a main query has no efficient path, volume is missing or unused, or store is justified only by reputation.
- Failing: no data model, a main function cannot be served, full scans needed, or estimated data exceeds the chosen store with no plan.

**S2. Correctness and durability of writes.**
- Strong: names what enforces short-code uniqueness under concurrent creates; names source of truth for link and deletion state; creation acknowledged only after a durable write that survives loss of one node (replication mode stated).
- Partial: uniqueness or durable acknowledgement stated vaguely or only one of them covered.
- Failing: codes can collide and overwrite, or an acknowledged link can be lost on single node loss, or two copies can each be written with no reconciliation rule.

## caching

**K1. Justification and shape.**
- Strong: names what is cached, key, location(s), hit and miss path, and the load or latency number improved (about 4k/s average redirects, peak above that; p99 50 ms).
- Partial: cache on a sensible read path without key, miss behaviour or expected benefit. A justified "no cache" is Strong.
- Failing: cache is the only copy of required data, or users can be served wrong data.

**K2. Deletion staleness and cache failure.**
- Strong: every cache layer (in-process, shared, CDN, browser via redirect status/headers) stops serving a deleted link within 60 s, with mechanism (TTL at most 60 s, or invalidation with a bounded fallback) including write ordering / refill race or replica lag; says what happens with cache empty or down and whether the store can take that load.
- Partial: covers 60 s bound or cache loss but not both, or the bound has a gap (race, replica lag, lost invalidation with a long but secondary path not fully shown).
- Failing: a deleted link can keep redirecting beyond 60 s by design (e.g. permanent 301 with no cache control, long TTL with no or unreliable invalidation), or design depends on cache for capacity and ignores its loss.

## failure-handling

**F1. Dependency failures.**
- Strong: for each remote dependency on redirect and create paths, gives timeout and caller action; retries bounded with backoff/jitter, one layer, safe only (repeat create after lost reply handled); non-essential parts (click counting) cannot break redirects.
- Partial: timeouts or retries named but bounds, fallback or a main dependency missing; or only fallbacks described without timeouts.
- Failing: no timeouts, retries or dependency-failure behaviour at all; unbounded/stacked retries; unsafe write retries; or a non-essential dependency can take down redirects or creation.

Note: "no timeouts" in the guide is a failing condition; a submission naming no timeout on any main-path dependency is Failing.

**F2. Component loss and recovery.**
- Strong: walks through loss of each stateful component and zone (region if needed for 99.99%): impact, detection, recovery, consistent with 99.99% redirect / 99.9% create; states backup and restore for links.
- Partial: redundancy drawn but impact, detection, recovery or backup not explained.
- Failing: a single failure breaks an availability or durability target and is not acknowledged.
