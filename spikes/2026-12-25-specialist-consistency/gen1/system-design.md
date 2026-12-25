# Specialist: System design (HLD) for backend web services

## 1. Scope

For working software engineers.

**In:** turning a problem into requirements; load and data estimates; service APIs; storage and data model; consistency and replication; partitioning; caching; asynchronous processing; scaling and traffic distribution; failure handling; overload protection; service objectives and observability; stating trade-offs.

**Out:** class or method design (LLD); framework and language code; frontend and mobile design; machine-learning system specifics; detailed security architecture, compliance, networking internals and cost modelling (mention only when a requirement depends on them); operating a particular vendor's product.

No architecture is preferred. A single service with one database is correct when it meets the requirements.

## 2. Concepts

| id | meaning | prerequisites |
|---|---|---|
| `requirements` | Functions, measurable qualities, limits and non-goals | none |
| `estimation` | Rough peak rates, data size and growth, with shown arithmetic | requirements |
| `api-design` | Operations, inputs, outputs, errors and retry behaviour | requirements |
| `storage` | Data model and store choice driven by access patterns | estimation, api-design |
| `consistency` | Replication, staleness, transactions and concurrent writes | storage |
| `partitioning` | Splitting data or load across nodes by a key | storage, estimation |
| `caching` | Keeping copies of data to cut latency or load | storage, consistency |
| `scaling` | Instances, state placement, load balancing and bottlenecks | estimation |
| `async-messaging` | Queues, events and background work | api-design, consistency |
| `failure-handling` | Behaviour when a part is slow, wrong or down | scaling, consistency |
| `overload-protection` | Staying useful when demand exceeds capacity | failure-handling, estimation |
| `observability` | Service indicators, objectives and alerting | requirements, failure-handling |

## 3. Levels in this subject

- **1:** Explains a concept in own words with a correct example. Reads a diagram and says what each part does.
- **2:** Produces a workable design for a familiar problem when prompted with questions or a template. Fixes gaps once they are pointed out.
- **3:** Unprompted, turns a short brief into a design that meets its stated requirements, names the main bottleneck and failure cases, and gives a reason for each major choice.
- **4:** When a requirement changes (10x load, stricter consistency, new region, smaller budget or team), says what breaks, what changes, what it costs and how to migrate; defends rejected options with the conditions under which they would win.

## 4. Core criteria

### How to rate (apply in this order)

1. Rate against the requirements in the brief plus the assumptions the learner wrote down. Never rate by resemblance to a reference architecture, or by product names.
2. Count only what is written or drawn in the submission. Spoken or later explanations count only in a recorded defence, rated separately.
3. **Failing** if any "Fail" condition is true, or the topic is absent although a requirement depends on it.
4. **Strong** if every lettered check is met and no Fail condition is true.
5. **Partial** otherwise.
6. If no requirement needs the concept and the learner says so with a reason tied to a requirement or number, rate **Strong**. If no requirement needs it and it is silent, mark **Not assessed**. Adding an unneeded component fails only if it breaks a requirement; otherwise note it under `requirements` check R2b.
7. Cite the line or diagram element that supports each rating.

### requirements
**R1 Requirements are testable.** (a) lists the core user operations; (b) gives a number for at least latency and availability, or for the qualities the brief stresses; (c) states at least one non-goal; (d) labels invented values as assumptions.
- Strong: all four. Partial: operations listed, but a, b, c or d incomplete. Fail: a requirement in the brief is missing or contradicted; or no requirements are written.

**R2 Choices trace to requirements.** (a) each major component links to a requirement or estimate; (b) no component lacks such a link; (c) at least two decisions name a rejected option and why.
- Strong: all three. Partial: some links or only one alternative. Fail: components listed with no reasons.

### estimation
**E1 Load and size estimated.** (a) peak read and write rates, each derived from stated inputs; (b) stored data size over a stated period; (c) units correct and results within 2x of a recalculation from the same inputs; (d) says which design decision the numbers affect.
- Strong: all four. Partial: numbers present but a, b or d missing. Fail: an arithmetic or unit error that would change a decision; or capacity claims with no numbers where the brief gives scale.

### api-design
**A1 Contract covers the core operations.** (a) every core operation has inputs, outputs and caller; (b) error cases, separating retryable from permanent; (c) large result sets are bounded (pagination or limit).
- Strong: all three. Partial: operations present, b or c missing. Fail: a core operation has no path through the API.

**A2 Retries are safe.** (a) each operation with side effects says what happens when it is sent twice; (b) the mechanism is concrete (request key, unique constraint, conditional write); (c) says how long the key or record is kept or why it is naturally idempotent.
- Strong: all three. Partial: idempotency named without a mechanism. Fail: a retried request can double-charge, double-create or lose data where the brief forbids it.

### storage
**S1 Model serves the access patterns.** (a) main entities with keys; (b) each frequent query names the key or index that serves it; (c) the source of truth for each entity is identified.
- Strong: all three. Partial: entities present, b or c incomplete. Fail: a core query cannot be answered, or needs a full scan at the estimated size.

**S2 Store choice is justified.** (a) reason refers to access pattern, consistency need or estimated size; (b) names one limitation of the choice; (c) says how data is protected from loss (backup or replicas) to the durability required.
- Strong: all three. Partial: reason is generic or b or c missing. Fail: the store cannot provide a required guarantee, or durable data lives only in a cache or process memory.

### consistency
**C1 Staleness and ordering are decided per operation.** (a) says which reads may be stale and by how much; (b) says where reading your own write is required and how it is achieved; (c) replication mode and what can be lost on failover.
- Strong: all three. Partial: "strong" or "eventual" stated without per-operation effect. Fail: a path can return stale data where the brief requires current data.

**C2 Concurrent writes are safe.** (a) identifies at least one real race; (b) gives the control (transaction, lock, version check, single writer, constraint); (c) multi-store updates say how partial completion is repaired.
- Strong: all that apply. Partial: race named, control vague. Fail: a required invariant (no oversell, unique name, balance) can be broken.

### partitioning
**P1 Need and key are sound.** (a) need is shown from size or rate against one node's assumed limit; (b) key matches the most frequent query; (c) hot keys and skew addressed; (d) says what happens to cross-partition queries and to rebalancing.
- Strong: all four. Partial: key chosen, c or d missing. Fail: key concentrates load on one partition, or a frequent query must hit every partition without acknowledgement.

### caching
**K1 Cache is justified and placed.** (a) names what is cached, where, and its key; (b) expected benefit tied to read share, repeat access or latency target; (c) read and write flow (who fills, who invalidates); (d) maximum staleness, via TTL or invalidation, allowed by the requirements.
- Strong: all four. Partial: component drawn with c or d missing. Fail: cached data can be stale or visible to the wrong user where the brief forbids it.

**K2 Cache failure is designed.** (a) behaviour on cache outage or cold start, with the load on the source of truth; (b) protection against many simultaneous misses (request coalescing, staggered expiry, serve-stale or load limit); (c) size or eviction stated.
- Strong: all three. Partial: "fall back to database" without checking it can take the load. Fail: the design cannot survive cache loss at peak and does not say so.

### scaling
**L1 Capacity grows where needed.** (a) says where state lives and which parts are stateless; (b) names the first bottleneck at projected load with a number; (c) gives the next step for that bottleneck; (d) traffic distribution and unhealthy-instance removal.
- Strong: all four. Partial: "add more servers" without b or c. Fail: instances hold state that is lost or misrouted when replicated, or stated peak cannot be served.

### async-messaging
**M1 Delivery behaviour is handled.** (a) why the work is asynchronous and what the user sees meanwhile; (b) duplicate and out-of-order delivery effects; (c) retry limit and where poison messages go; (d) behaviour when consumers fall behind.
- Strong: all four. Partial: queue drawn, two or more of a-d answered. Fail: accepted work can be silently lost, or processing assumes exactly-once with no mechanism.

### failure-handling
**F1 Dependency failures have defined behaviour.** (a) for each critical dependency, what the user experiences when it is slow and when it is down; (b) timeouts on remote calls, chosen from the latency budget or downstream percentile; (c) single points of failure listed, each removed or accepted with a reason.
- Strong: all three. Partial: redundancy mentioned but a or b incomplete. Fail: one non-critical dependency can take down a core operation, or a stated availability target is defeated by an unaddressed single point of failure.

**F2 Retries do not amplify failure.** (a) bounded attempts with backoff and jitter; (b) retries at one layer, or multiplication is limited by a budget; (c) only transient errors on idempotent operations are retried.
- Strong: all three. Partial: "retry with backoff" only. Fail: unbounded or immediate retries, or retried side effects that are not idempotent.

### overload-protection
**O1 Excess demand is bounded.** (a) a limit on rate, concurrency or queue length, with where it sits; (b) what is rejected or degraded first and what is protected; (c) client response to rejection; (d) how the limit is validated, for example load testing to failure.
- Strong: all four. Partial: rate limit named only. Fail: queues or concurrency grow without bound under a stated spike.

### observability
**V1 Success is measurable.** (a) indicators for core user operations, including success rate and a latency percentile; (b) objective with target and time window; (c) alerts tied to user impact; (d) one signal per main risk (for example queue lag, cache hit rate, replica lag).
- Strong: all four. Partial: tools or machine metrics listed without targets. Fail: no way to tell a required quality is being missed.

## 5. Assignment types

| type | accepted submission |
|---|---|
| Design from a brief | Document (about 2-5 pages) plus at least one diagram: photo, image, Mermaid or ASCII |
| Review a flawed design | List of problems, each with violated requirement, consequence and fix |
| Change of requirement | Delta: what breaks, what changes, cost, migration and rollback |
| Trade-off note | Two or more options, decision, conditions that would reverse it |
| Failure walk-through | Timeline for one fault: detection, user impact, mitigation, recovery |

Each brief must state functions, scale, and the qualities that matter. State which criteria it assesses; rate only those.

## 6. Ways to check work

- **Trace:** follow one read and one write through every component; missing paths show up.
- **Recalculate** estimates from the learner's own inputs.
- **Fault injection on paper:** remove or slow one component at a time, including the cache and the queue.
- **Retry and race replay:** send each write twice; run two conflicting writes together.
- **Requirement matrix:** each requirement against the element that meets it.
- **Spot check** claims about a named product in its official documentation before relying on them.

**Cannot be verified from a design:** real latency, throughput, availability or cost; correct implementation; team ability to operate it; behaviour of failover or recovery never exercised. Report these as unverified, not as met. Authorship cannot be established from the document; use a defence.

## 7. Defence prompts

- Which requirement would you drop to remove your most complex component?
- What fails first at 10x peak, and how would you know?
- The cache is empty at peak. Walk through the next two minutes.
- A client times out after the server committed. What happens next?
- Name data a user could see as stale, and for how long.
- What did you reject, and when would it be the better choice?
- How would you move from today's design to this one without downtime?
- Which of your numbers is most uncertain, and what changes if it is 5x wrong?

## 8. Interview questions by level

**Level 1**
- What is the difference between latency and throughput?
- What does cache-aside do on a read and on a write?
- Why must a retried operation be idempotent?

**Level 2**
- Design a URL shortener given these rates and this read/write mix. Start with the schema.
- This endpoint is slow under read load. What would you measure, then try?
- Choose a partition key for a messaging app and name one hot-key risk.

**Level 3**
- Design a notification service that must not lose accepted messages.
- Design ticket booking where a seat is never sold twice.
- A downstream payment provider becomes slow. Design what your service does.

**Level 4**
- Your single-region service must now survive a region loss. What consistency do you give up or pay for?
- One tenant now produces half the traffic. Redesign with a migration plan.
- Halve the infrastructure cost while keeping the latency objective. Defend what you weaken.

## 9. Common misconceptions

- A cache always helps. It adds staleness and a new failure mode, and can hide an under-sized store.
- More retries mean more reliability. During overload they add load, multiplied across layers.
- Replicas are backups. Deletion and corruption replicate too.
- Adding app servers scales the system. The bottleneck is often shared state.
- Sharding is the first step for growth. Check indexes, queries and a single node's headroom first.
- A queue removes overload. It defers it; backlog and delay grow while arrivals exceed processing.
- Exactly-once delivery can be assumed. Design consumers to tolerate duplicates.
- Average latency describes user experience. Tail percentiles can be far worse.
- Microservices or NoSQL are inherently scalable.

## 10. Safety notes

- Ask learners to anonymise work designs: no customer data, credentials, internal hostnames or confidential architecture.
- Run load tests and fault injection only on systems the learner owns or is authorised to test, preferably outside production.
- For designs holding personal, payment or health data, say that security and legal review are needed; a rating here does not certify either.
- A strong rating means the design answers the brief on paper, not that it is production-ready.

## 11. Sources

- Google SRE Book, "Addressing Cascading Failures": https://sre.google/sre-book/addressing-cascading-failures/ - retry budgets, deadlines, load shedding, degradation, testing to failure.
- Google SRE Book, "Service Level Objectives": https://sre.google/sre-book/service-level-objectives/ - indicators, objectives, percentiles.
- Amazon Builders' Library, "Timeouts, retries, and backoff with jitter": https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter - timeout choice, single-layer retries, idempotency.
- Amazon Builders' Library, "Caching challenges and strategies": https://builder.aws.com/content/3K9TeXp6strMiJ4vhakpRD7BQWO/caching-challenges-and-strategies - cache outage, cold start, coalescing, TTL.
- Azure Architecture Center, "Cache-Aside pattern": https://learn.microsoft.com/en-us/azure/architecture/patterns/cache-aside - fill and invalidation order, staleness, when not to cache.
- Azure Well-Architected, "Data partitioning recommendations": https://learn.microsoft.com/en-us/azure/architecture/best-practices/data-partitioning - partition strategies, keys, hot partitions, rebalancing.
