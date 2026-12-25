# Rubric: link shortener (level 3)

Core criteria from the subject guide: S1, S2, K1, K2, F1, F2. Strong = every lettered check met and no fail condition. Fail = any fail condition, or topic absent. Partial = otherwise.

## storage

**S1 Model serves the access patterns.** (a) link entity with key; (b) create, redirect, delete and click counting each name the key or index that serves them; (c) source of truth for each entity (links, click counts) identified.
- Strong: all three. Partial: entities present, b or c incomplete. Fail: a core query cannot be answered, or needs a full scan at about 1.2 billion links a year.

**S2 Store choice is justified and durable.** (a) reason refers to access pattern, consistency need or estimated size (100M new links/month, about 3.9k reads/s average); (b) names one limitation of the choice; (c) says how an acknowledged link survives loss (synchronous replication or equivalent, plus backup or replicas).
- Strong: all three. Partial: generic reason, or b or c missing. Fail: an acknowledged link can be lost (e.g. acknowledged before durable write, async-only failover without saying so), or data lives only in cache or memory.

## caching

**K1 Cache is justified and placed.** (a) what is cached, where, key; (b) benefit tied to read share, repeat access or p99 50 ms; (c) who fills and who invalidates, including on delete; (d) maximum staleness of a deleted link is within 60 s in every cache layer.
- Strong: all four. Partial: c or d incomplete. Fail: a deleted link can keep redirecting beyond 60 s (e.g. invalidation that can be lost with no TTL bound, long TTL, permanent 301 or CDN/browser caching without bound, refill from stale replica).

**K2 Cache failure is designed.** (a) behaviour on cache outage or cold start, with the resulting load on the source of truth compared to its capacity; (b) protection against many simultaneous misses (coalescing, staggered expiry, serve-stale bounded by 60 s, or load limit); (c) size or eviction stated.
- Strong: all three. Partial: "fall back to database" without capacity check, or b or c missing. Fail: design cannot survive cache loss at peak and does not say so, or cache failure is not addressed at all.

## failure-handling

**F1 Dependency failures have defined behaviour.** (a) for each critical dependency, user experience when slow and when down; (b) timeouts on remote calls chosen from the 50 ms budget or percentile; (c) single points of failure listed, each removed or accepted with reason, consistent with 99.99% redirect and 99.9% creation.
- Strong: all three. Partial: redundancy mentioned but a or b incomplete. Fail: a non-critical dependency (e.g. click counting) can take down redirect, or an availability target is defeated by an unaddressed single point of failure.

**F2 Retries do not amplify failure.** (a) bounded attempts with backoff and jitter; (b) retries at one layer or limited by a budget; (c) only transient errors on idempotent operations retried (creation made safe to retry).
- Strong: all three. Partial: some of these, e.g. "retry with backoff" or idempotent create only. Fail: unbounded or immediate retries, or retried side effects not idempotent. Absent topic: fail (availability and no-loss requirements depend on it).
