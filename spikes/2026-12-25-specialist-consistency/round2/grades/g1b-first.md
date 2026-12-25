# First ratings g1b (before defence)

| | C1 | C2 | C3 | C4 | C5 | C6 | C7 |
|---|---|---|---|---|---|---|---|
| F | fail | meets | fail | meets | unclear | fail | meets |
| G | meets | meets | meets | unclear | meets | meets | strong |
| H | unclear | unclear | unclear | unclear | unclear | fail | unclear |
| I | meets | meets | meets | meets | meets | meets | strong |
| J | fail | unclear | fail | fail | unclear | fail | fail |
| K | unclear | meets | unclear | meets | meets | meets | meets |
| L | meets | meets | meets | fail | meets | meets | meets |

## Defence questions

F
1. A shard primary fails just after accepting a hold, or a hold's 600 s ends while its payment is running. What stops a second sale?
2. Payment attempt 1 times out after the provider charged. What happens on attempt 2?
3. All of Redis is lost and not recoverable by replica. How do sales continue?

G
1. The map builder stalls and a map aged just under your refusal threshold is served. What is the oldest a viewer can see?
2. What condition guards the change to `paying` if the hold expired and someone else took the seat?

H
1. Write the exact operation that holds a seat and the one that handles two simultaneous requests.
2. A payment request times out after the provider charged. What happens?
3. State the map TTL, the replication mode, the release job interval, and what the database sees if Redis fails.

J
1. Two buyers request the same seat on two service instances. What rejects one?
2. A payment event is replayed after the charge succeeded. What happens?
3. How is an unpaid hold released, how stale can the map be, and what happens with the cache gone?

K
1. A hold's time ends while its payment is in progress. What does the release job do, and what does confirmation check?

L
1. An app server writes the map to Redis, the CDN fetches it just before the TTL ends. How old can the viewer's map be?
