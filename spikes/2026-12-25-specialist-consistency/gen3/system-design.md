# Specialist: System design (HLD) for backend web services

For working software engineers.

## 1. Scope

**In:** turning requirements into a high-level design of a backend web service or small set of services: load estimates, API contracts, data storage and placement, replication, caching, asynchronous work, traffic scaling, failure and overload handling, service objectives, and the trade-offs between these.

**Out:** class-level design and code structure; frontend and mobile design; choosing or configuring a specific vendor product; network engineering below the service level; detailed security architecture (only the basics that change an HLD appear, see Safety notes); ML systems; organisation and process.

## 2. Concepts

| id | meaning | prerequisites |
|---|---|---|
| `requirements` | State what the system must do and the measurable qualities it must have. | none |
| `estimation` | Turn usage assumptions into request rates, data volume and bandwidth. | `requirements` |
| `api-contracts` | Define operations, inputs, outputs, errors and repeat-call behaviour. | `requirements` |
| `storage` | Choose data models, stores and indexes from access patterns and guarantees. | `estimation`, `api-contracts` |
| `replication-consistency` | Keep copies of data and say what readers and writers can observe. | `storage` |
| `partitioning` | Split data or load across nodes using a key. | `storage`, `estimation` |
| `caching` | Keep derived copies for speed or load relief, and manage their staleness. | `storage` |
| `async-processing` | Move work off the request path through queues or streams. | `api-contracts`, `storage` |
| `traffic-scaling` | Spread requests over service instances and add capacity. | `estimation` |
| `failure-handling` | Bound, retry, isolate and recover from failures of parts. | `api-contracts`, `storage` |
| `overload-protection` | Keep doing useful work when demand exceeds capacity. | `failure-handling`, `traffic-scaling` |
| `observability-slo` | Measure whether users are served well and detect when they are not. | `requirements` |

## 3. Levels in this subject

- **Level 1 (recall and explain):** defines terms and explains what a cache, replica, shard, queue or timeout is for, with a correct example. Cannot yet pick one from a requirement.
- **Level 2 (apply with help):** produces a working design for a familiar problem when given prompts or a checklist. Needs hints to quantify load, find failure cases or justify a store.
- **Level 3 (apply independently):** from a brief, without prompts: states assumptions, estimates load, gives a design whose main choices trace to requirements, and handles the common failures.
- **Level 4 (new constraints and trade-offs):** when a requirement changes (10x load, another region, stricter consistency, smaller budget), says what breaks first, changes only what is needed, compares at least two options with costs, and states what would reverse the choice.

## 4. Core criteria

### Rating rules (apply to every criterion)

1. Rate **Failing** if any Failing condition holds. Else rate **Strong** if every Strong condition holds. Else rate **Partial**.
2. Judge against the requirements in the brief plus the learner's stated assumptions. Never reward or penalise a technology, style (monolith or services, SQL or NoSQL) or component count for its own sake.
3. A justified "not needed" (no cache, no shards, no queue) is Strong when the numbers or requirements support it and it names the condition that would change the answer.
4. A component that serves no requirement is a finding under the criterion it belongs to: Partial if only extra cost or complexity, Failing if it breaks a requirement.
5. Credit only what is written or drawn, or said in defence and recorded. Do not infer intent from a box label: "Redis" or "Kafka" alone meets no condition.
6. A criterion is **Not assessed** only if the assignment did not ask for that concept and the requirements create no need for it. Record the reason.
7. "Main" operations are those the brief names, or else those the learner's estimate shows carry the most load or risk. Cite the line or diagram element behind each rating.

### `requirements`

**R1. Measurable, scoped requirements.**
- Strong: lists the main functions; gives numbers for latency (with a percentile), availability, and scale; states how fresh or durable data must be; names at least one thing out of scope.
- Partial: functions listed, but some qualities are adjectives only ("fast", "highly available") or one of the listed items is missing.
- Failing: no functions listed, or no quality has a number, or a requirement given in the brief is contradicted or dropped.

**R2. Requirements drive decisions.**
- Strong: each main design choice names the requirement or number it serves, and every stated requirement is addressed or explicitly deferred.
- Partial: some choices are linked, or one stated requirement is silently unaddressed.
- Failing: no choice is linked to a requirement, or two or more stated requirements are unaddressed.

### `estimation`

**E1. Load arithmetic.**
- Strong: shows assumptions and working for average and peak request rate (reads and writes separately) and stored data over a stated period; recomputing from those assumptions finds no error over 2x.
- Partial: one of these quantities is missing, peak is not separated from average, or there is an error over 2x that changes no decision.
- Failing: no numbers or no working, or an error changes a design decision.

**E2. Numbers used.**
- Strong: at least two decisions (for example capacity, partitioning, caching, store choice) cite an estimate, including where the estimate shows something is unnecessary.
- Partial: exactly one decision cites an estimate.
- Failing: estimates are computed and never used, or a decision contradicts them.

### `api-contracts`

**A1. Complete main operations.**
- Strong: each main operation has inputs, outputs and error cases; lists that can grow are paginated or bounded; long work returns a way to learn the result.
- Partial: operations are named with inputs and outputs, but errors or bounds are missing for some.
- Failing: main operations are missing, or the interface cannot express a required function.

**A2. Safe repetition.**
- Strong: for each state-changing main operation, says what a repeated request does and how duplicates are detected (for example a client-supplied key, natural unique key, conditional write).
- Partial: idempotency is mentioned without a mechanism, or covers only some writes where duplicates matter.
- Failing: a retried write can cause harm the requirements forbid (double charge, duplicate order) and this is not addressed.

### `storage`

**S1. Fit to access patterns.**
- Strong: lists the main reads and writes; gives records with keys and relationships; each main query is served by a named key or index; the store choice is justified by those patterns and required guarantees.
- Partial: a model exists, but one main query has no efficient path, or the store is justified only by general reputation.
- Failing: no data model, or a main function cannot be served, or the main queries require full scans at the estimated volume.

**S2. Correctness of writes.**
- Strong: identifies each invariant (uniqueness, balance, stock) and names what enforces it under concurrent writes; names the source of truth for each data item held in more than one place.
- Partial: invariants are identified but enforcement is vague or covers only some.
- Failing: concurrent writes can break a required invariant, or two copies can each be written with no rule to reconcile them.

### `replication-consistency`

**C1. Stated guarantees.**
- Strong: says where copies are, synchronous or asynchronous, and for each main read how stale it may be, including read-after-own-write where users expect it; matches the requirements.
- Partial: replicas exist in the design but staleness or write acknowledgement is not stated for some main read.
- Failing: a read that must be current is served from a lagging copy, or a durability requirement cannot survive loss of one node.

**C2. Failover.**
- Strong: says how a failed writer or primary is detected and replaced, what writes can be lost or refused meanwhile, and how two active writers are prevented or reconciled.
- Partial: says a replica takes over without covering loss or conflicting writers.
- Failing: a single copy of required data with no recovery path, or failover that contradicts the availability or durability requirement.

### `partitioning`

**P1. Need and key.**
- Strong: shows from estimates whether one node suffices; if partitioning, names the key, shows main operations route to one or a bounded number of partitions, and addresses skew or hot keys.
- Partial: need or key is stated, but skew or cross-partition queries are not examined.
- Failing: estimated load or data exceeds one node with no plan, or the chosen key sends most traffic to one partition or makes main operations query all partitions without acknowledging it.

**P2. Growth.** (Assess only if the design partitions.)
- Strong: explains how data is located, how partitions are added or rebalanced without a requirement-breaking outage, and what happens to operations spanning partitions.
- Partial: one of the three is missing.
- Failing: adding a partition remaps data with no migration plan, or a required cross-partition invariant is assumed to work for free.

### `caching`

**K1. Justification and shape.**
- Strong: names what is cached, the key, where, the read path on hit and miss, and the load or latency number the cache improves.
- Partial: a cache is placed on a sensible read path without key, miss behaviour or expected benefit.
- Failing: data that must be current or private is cached so users can see wrong or others' data, or the cache is the only copy of required data.

**K2. Staleness and cache failure.**
- Strong: gives the tolerated staleness and a mechanism (expiry, invalidation or write-through) with write ordering; says what happens when the cache is empty or down, and whether the store can take that load.
- Partial: covers staleness or cache loss, not both.
- Failing: no expiry or invalidation for data that changes, or the design depends on the cache for capacity and ignores its loss.

### `async-processing`

**Q1. Right work deferred.**
- Strong: states which work is synchronous and which deferred, why the user can accept the delay, what is durably recorded before replying, and how the user or system learns the outcome.
- Partial: a queue is used but the acknowledgement point or outcome reporting is unclear.
- Failing: work whose result the reply depends on is deferred, or accepted work can be lost against requirements.

**Q2. Delivery problems.**
- Strong: handles duplicate delivery, poison messages (retry limit and holding place), backlog growth, and ordering where required.
- Partial: handles some of these.
- Failing: assumes exactly-once delivery with no mechanism and duplicates cause harm, or a required order is not preserved.

### `traffic-scaling`

**T1. Capacity path.**
- Strong: identifies the first bottleneck at estimated peak; says where state lives so instances can be added or replaced; gives capacity with headroom for losing an instance or zone as the availability target requires.
- Partial: adds a load balancer and more instances without naming the bottleneck or headroom.
- Failing: required state exists only in one instance's memory, or peak load exceeds a component with no remedy.

### `failure-handling`

**F1. Dependency failures.**
- Strong: for each remote dependency on a main path, gives a timeout and what the caller then does; retries are bounded, use backoff with jitter, happen at one layer, and only for safe, retryable errors.
- Partial: timeouts or retries are named but bounds, fallback or some main dependency is missing.
- Failing: no timeouts, or unbounded or stacked retries, or retries of unsafe writes, or a non-essential dependency can take down a required function.

**F2. Component loss and recovery.**
- Strong: walks through loss of each stateful component (and a zone or region if the target demands it): user impact, detection, recovery; states backup and restore for data whose loss is unacceptable.
- Partial: redundancy is drawn, but impact, recovery or backup is not explained.
- Failing: a single failure breaks the stated availability or durability target and is not acknowledged.

### `overload-protection`

**O1. Excess demand.**
- Strong: says what limits admission (rate limits, bounded queues, load shedding), what is degraded or dropped first, what the client is told, and how recovery avoids a retry surge.
- Partial: names one protective measure without priority or client behaviour.
- Failing: queues or concurrency are unbounded on a main path, or the only answer is autoscaling although a bottleneck cannot autoscale or peaks arrive faster than it reacts.

### `observability-slo`

**M1. Objectives and signals.**
- Strong: gives at least one latency and one success or availability indicator with target, window and measurement point, matching requirements; uses percentiles for latency; says what triggers an alert and covers key saturation signals (queue lag, connections, storage).
- Partial: metrics are listed without targets or alert conditions, or latency uses only averages.
- Failing: no way to tell that users are being failed, or only host metrics such as CPU.

## 5. Assignment types

| type | accepted submission |
|---|---|
| Design from a brief | Document with requirements, estimates, API, data model, component diagram (image or text such as Mermaid), main request flows, failure cases |
| Review a flawed design | Ranked list of problems, each with the requirement it breaks and a fix |
| Change of constraint | Short note: what breaks first, options compared, chosen change, migration steps |
| Failure walkthrough | Table of failures: trigger, user impact, detection, mitigation |
| Decision record | Context, options, choice, consequences, what would reverse it |
| Focused exercise | One area only, for example estimates or a cache strategy |

A spoken or whiteboard answer is accepted if captured as notes or transcript plus the diagram. Each brief must state which concepts it assesses.

## 6. Ways to check work

- **Recompute** estimates from the learner's own assumptions.
- **Trace** each main request through the design, on success and with each dependency slow or down.
- **Inject change:** duplicate request, concurrent write, hot key, empty cache, replica lag, 10x peak.
- **Match** every requirement to a design element, and every element to a requirement.
- **Ask** defence prompts where writing is ambiguous; record answers before re-rating.
- **Optional evidence:** a load test, prototype or simulation of one claim, if the learner supplies code and results.

**Cannot be verified from a design alone:** real latency, throughput, availability or cost; whether a vendor product meets claimed limits (check its current documentation); whether failover or restore works; whether traffic assumptions are true; whether the learner wrote it unaided; operational skill during a real incident. Report such claims as unverified, not as correct or wrong.

## 7. Defence prompts

- Which requirement would fail first if you removed this component?
- The reply to a write is lost and the client retries. Walk through what happens.
- This dependency now takes 30 seconds instead of 30 milliseconds. What does the user see?
- The cache restarts empty at peak. What load reaches the store?
- Which data can a user see stale, and for how long?
- One key gets half the traffic. What happens?
- Traffic grows 10x. What breaks first, and what do you change first?
- What simpler design did you reject, and at what scale would it be enough?
- How would you know this is failing before a user tells you?
- What would make you reverse your main storage decision?

## 8. Interview questions by level

**Level 1**
- What is the difference between availability and durability?
- What does a cache-aside read do on a miss, and what happens on a write?
- Why can retries make an outage worse?
- What is a partition key?

**Level 2**
- Design a URL shortener; here are the traffic numbers. What do you store and how do you read it?
- This product page is read far more than it is written. Where would you cache, and how do you expire it?
- Make this "create order" endpoint safe to retry.

**Level 3**
- Design a notification service that sends email and push messages.
- Design a rate limiter shared by many service instances.
- Design a photo upload and feed backend. State your own assumptions.

**Level 4**
- Your single-region booking system must now survive a region loss without double-booking. What changes, and what do you give up?
- One tenant produces most of the load on your sharded store. Fix it with the system running.
- Halve the infrastructure cost. Which guarantees would you renegotiate, and with what evidence?

## 9. Common misconceptions

- A replica is a backup. Deletion and corruption replicate too.
- Adding a cache always helps. Low hit rates add cost, and lost caches can overload the store.
- A queue absorbs any load. A sustained excess only grows the backlog and delay.
- Retries always improve reliability. Across layers they multiply and can prolong overload.
- A timeout means the operation did not happen. Its outcome is unknown.
- Sharding is the first step to scale. Indexes, a larger node, replicas or caching may be enough.
- Read replicas increase write capacity.
- Average latency describes user experience. Slow tails hide inside averages.
- More services means more scalable or more reliable. Each call adds a failure point.
- Higher availability is always better. Each step costs money and complexity, so match the need.
- CAP means permanently picking two of three. The forced choice between consistency and availability arises during a network partition.

## 10. Safety notes

- Use invented or public scenarios. Ask learners to remove employer secrets, internal hostnames, credentials and customer data before submitting.
- Do not run load, chaos or failover tests against systems the learner does not own or is not authorised to test.
- A rating here is learning feedback, not approval to build or ship. Real systems need review by people who know their constraints.
- If a design handles personal, payment or health data, flag authentication, authorisation, encryption, retention and legal obligations for qualified review.
- Do not state product limits or prices from memory as fact.

## 11. Sources

Opened while writing.

| source | used for |
|---|---|
| [Google SRE Book: Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/) | Load shedding, degradation, deadlines, retry limits, overload criteria |
| [Amazon Builders' Library: Timeouts, retries and backoff with jitter](https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter) | Timeout, retry, jitter and idempotency criteria |
| [Azure Architecture Center: Cache-Aside pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/cache-aside) | Expiry, invalidation order, staleness, when not to cache |
| [Azure Well-Architected: Data partitioning](https://learn.microsoft.com/en-us/azure/architecture/best-practices/data-partitioning) | Partition keys, hot partitions, cross-partition work, rebalancing |
| [Google SRE Book: Service Level Objectives](https://sre.google/sre-book/service-level-objectives/) | Indicators, objectives, percentiles, choosing targets |
| [AWS Well-Architected: Reliability pillar (overview page)](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/welcome.html) | Coverage of failure management: backup, isolation, testing, recovery |
