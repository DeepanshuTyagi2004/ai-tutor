# Assignment: link shortener (level 3)

Design a link shortener for a team of four engineers.

Requirements:

- 100 million new links per month; 100 redirects for each new link.
- Redirect p99 under 50 ms, measured at the service.
- A link's destination never changes. A link can be deleted, for example because it is malicious. A deleted link must stop redirecting everywhere within 60 seconds.
- Redirects 99.99% available; link creation 99.9% available.
- A link must not be lost after the user has been told it was created.
- Click counts may be approximate.

Deliver one page covering estimates, data flow, storage, caching, failure handling and the main trade-offs.

Concepts tested: `storage`, `caching`, `failure-handling`.
