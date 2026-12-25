# Rubric g2a: link shortener (level 3)

Core criteria: S1, S2, H1, H2, F1, F2, F3 from gen2/system-design.md, applied to this brief.
Rating order: any fail condition -> fail; else all strong conditions -> strong; else partial.
Component added with no requirement or number behind it blocks strong for its concept.
Reference figures: ~38 creates/s and ~3,800 redirects/s average, 1.2 billion links per year.

## storage

**S1 Access patterns (storage)**
- Strong: link entity with keys; create, redirect, delete each served by primary key or named index; way to get a unique code is stated; click-count storage (if kept) has a defined home; no scan of growing data.
- Partial: entities and stores given, but some operation's lookup, index, key generation or click storage is missing.
- Fail: no data model, or a frequent operation needs a full scan of growing data with no plan.

**S2 Choice (storage)**
- Strong: each store justified by at least one need of this problem (size, rate, durability, query shape) AND at least one cost named; storage growth supports the choice; durability of an acknowledged link is addressed by the store (synchronous / quorum commit before success).
- Partial: justified only by general claims, no cost named, no size figure behind the choice, or durability not shown.
- Fail: store or write path cannot meet a stated need (acknowledged link can be lost: ack before durable write, or zero loss claimed with async replication), or cannot hold the stated volume with no plan.

## caching

**H1 Justification and freshness (caching)**
- Strong: what is cached, key, read path, delete/invalidation path across every cache layer, expiry bound that guarantees stop within 60 s even if invalidation is lost, expected benefit with a number.
- Partial: TTL or invalidation incomplete (e.g. some layer not covered but bound still holds), or benefit unquantified.
- Fail: deleted link can keep redirecting beyond 60 s under the written design (long or no TTL with only best-effort invalidation, 301 / client or CDN caching without bound), or cache is the only copy of acknowledged data.

**H2 Miss and outage (caching)**
- Strong: states load on the source when cache is cold or down, with a number, and how it is bounded (coalescing, limits, shedding, warming, or source sized for it).
- Partial: outage mentioned ("fall back to database") with no capacity check or bound.
- Fail: source cannot carry uncached peak by the submission's own numbers with no protection, or cold/down cache not addressed at all while the design depends on it.
- No cache with a number-based reason: H1 and H2 strong.

## failure-handling

**F1 Failure walk-through (failure-handling)**
- Strong: each component on create and redirect path (including at least one slow, not down, dependency) has user-visible effect and response; delete propagation failure covered; no unaddressed single point of failure against 99.99% redirect / 99.9% create.
- Partial: some components covered, or only total crashes, not slowness.
- Fail: no failure discussion, or a single point of failure that clearly breaks a stated target (e.g. single region component or single node on redirect path with no failover).

**F2 Remote calls (failure-handling)**
- Strong: timeouts on remote calls; retries bounded, with backoff and jitter, only where repeating is safe, not multiplied across layers.
- Partial: timeouts or retries mentioned with conditions missing, or neither mentioned.
- Fail: retries of non-idempotent operations that can cause harm, or unlimited retries.

**F3 Overload (failure-handling)**
- Strong: says what is rejected, delayed or degraded above capacity, and what has priority.
- Partial: only autoscaling or generic rate limit, with no priority or behaviour.
- Fail: overload not considered at all although the problem has spikes (no capacity limit, shedding, rate limit or headroom anywhere).

## Result
Concept pass = all criteria strong; fail = any fail; else partial. Overall pass = no criterion fail and at least two concepts pass.
