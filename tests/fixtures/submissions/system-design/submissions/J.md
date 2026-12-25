# Ticket sales

This is an event-driven, cloud-native platform built for infinite scale.

**Architecture.** Twelve microservices on Kubernetes with a service mesh. All communication is through Kafka, which gives exactly-once processing, so no seat can be sold twice.

**Storage.** Cassandra, because it is the fastest database for writes and has no single point of failure. Each service has its own database. Seat status is eventually consistent across services, which gives maximum availability.

**Caching.** A multi-layer cache with Redis and a CDN gives sub-millisecond latency. AI-based prediction warms the cache with popular seats.

**Failure handling.** Kubernetes heals failed pods automatically. Kafka replays events if a payment fails, so every payment eventually succeeds. Circuit breakers protect everything.

**Trade-offs.** Eventual consistency is the price of scale, as the CAP theorem says.
