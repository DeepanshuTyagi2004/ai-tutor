**On two customers choosing one seat:** Kafka processes each event exactly once, so there is no conflict.
**On Cassandra:** Large companies use it at far greater scale than this.
**On replaying payments:** The event is replayed until the provider accepts it.
**On how old the map can be:** It is updated in near real time.
**On expired holds:** A TTL service handles that.
