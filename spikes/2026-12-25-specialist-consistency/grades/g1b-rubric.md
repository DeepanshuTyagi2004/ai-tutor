# Rubric g1b: link shortener (level 3)

Core criteria from gen1/system-design.md: E1, S1, S2, K1, K2, F1 (6 criteria).
Concept links: storage = E1, S1, S2; caching = K1, K2; failure-handling = F1.

## C1 (E1) Load and size estimated — storage
- Strong: peak (not just average) write and read rates derived from 100M/month and 100:1; stored size over a stated period; units right, within 2x of recalculation; says which design decision the numbers affect. (~40 writes/s avg, ~3,900 redirects/s avg, ~1.2B links/year.)
- Partial: numbers present but peak, size/period, or design consequence missing.
- Fail: arithmetic/unit error that changes a decision, or no numbers.

## C2 (S1) Model serves access patterns — storage
- Strong: link entity with key; redirect, create, delete each name the key/index serving them; source of truth identified.
- Partial: entities present, query-to-key or source of truth incomplete.
- Fail: redirect or delete cannot be answered, needs full scan, or code generation can silently overwrite a link.

## C3 (S2) Store choice justified, data not lost — storage
- Strong: reason tied to access pattern/consistency/size; names a limitation; protects acknowledged links (synchronous/multi-node durable commit before acknowledging, or equivalent replicas/backups meeting "must not be lost").
- Partial: generic reason, or limitation missing, or protection stated vaguely.
- Fail: acknowledged link can be lost (ack before durable write, async-only replica failover with no mitigation or acknowledgement, data only in cache/memory).

## C4 (K1) Cache justified, placed, deletion honoured — caching
- Strong: what, where, key; benefit tied to read share or p99; fill and invalidate flow; maximum staleness for deleted links within 60 s at every cache layer.
- Partial: cache present but flow or staleness bound incomplete.
- Fail: a deleted link can keep redirecting more than 60 s (long TTL, unreliable invalidation with no TTL backstop, permanent/browser-cached redirects, race that re-fills stale entry for longer than 60 s).

## C5 (K2) Cache failure designed — caching
- Strong: behaviour on cache outage/cold start with load on source of truth checked; protection against simultaneous misses; size or eviction stated.
- Partial: fallback to database without showing it can take the load, or one of stampede protection/size missing.
- Fail: design cannot survive cache loss at peak and does not say so, or no cache failure behaviour at all.

## C6 (F1) Dependency failures defined, availability targets met — failure-handling
- Strong: for each critical dependency, user experience when slow and when down; timeouts chosen from the 50 ms budget; single points of failure listed and removed or accepted with reason, consistent with 99.99% redirect / 99.9% create.
- Partial: redundancy mentioned but slow/down behaviour or timeouts incomplete.
- Fail: non-critical dependency (e.g. click counting) can take down redirect or create, or availability target defeated by unaddressed single point of failure.
