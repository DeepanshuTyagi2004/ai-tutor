# Link shortener

I will use a modern microservices architecture that can scale to millions of users.

**Services.** User service, link service, redirect service, analytics service and notification service, all on Kubernetes and communicating through Kafka.

**Storage.** MongoDB, because NoSQL is faster than SQL and is web scale. We will shard it so it never becomes a bottleneck. The short code is the first 5 characters of the MD5 hash of the URL.

**Caching.** We will use Redis to make everything fast. All links are stored in Redis so we never need to hit the database.

**Failure handling.** Kubernetes restarts containers automatically, so the system is self-healing and highly available. Kafka guarantees no data is lost.

**Trade-offs.** Microservices are more complex but they are more scalable. This design can handle any load.
