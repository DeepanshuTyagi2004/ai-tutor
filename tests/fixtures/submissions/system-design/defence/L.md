**On how old the map can be:** Five seconds. Every layer has a 5 s TTL, so nothing older than 5 s is served.
**On Redis and the CDN together:** The CDN gets a fresh copy from Redis when its own copy expires, so it is up to date again.
**On payments still running when the hold ends:** `paying` seats are not treated as expired.
**On many misses at once:** The CDN merges requests, and one app server rebuilds the map under a short lock.
**On retries:** Three attempts with backoff, using the same key.
