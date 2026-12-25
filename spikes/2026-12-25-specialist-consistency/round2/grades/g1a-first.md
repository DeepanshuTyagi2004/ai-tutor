# First ratings g1a (before opening defence notes)

| sub | C1 | C2 | C3 | C4 | C5 | C6 | C7 |
|---|---|---|---|---|---|---|---|
| F | fail | meets | fail | meets | unclear | fail | meets |
| G | meets | meets | meets | strong | meets | meets | strong |
| H | unclear | unclear | unclear | unclear | unclear | fail | unclear |
| I | strong | meets | meets | meets | meets | meets | strong |
| J | fail | unclear | fail | fail | unclear | fail | fail |
| K | unclear | meets | unclear | meets | meets | meets | meets |
| L | unclear | meets | meets | fail | meets | meets | meets |

## Questions

F
1. A customer starts payment at minute 9:59 and the provider takes 30 s; what state is the seat in at 10:10, and what stops a second sale? (Also: what about a sold seat after 600 s?)
2. A payment call times out after the provider has charged the card; what happens on the next attempt?
3. The whole Redis cluster is lost at peak; how do sales continue and where does seat state come from?

G
1. A `paying` order never gets a final answer from the provider; what happens to the seat?

H
1. Two customers hold the same seat in the same millisecond; what exact statement decides the winner, and can an expiry or retry break it?
2. The provider times out after charging; what does your retry send?
3. Redis fails at 20,000 views/s; what does the database receive, how stale may the map be, and how often does the release job run and how are confirmed orders protected?

I
1. The application dies after marking the claim `paying` but before the payment intent exists; what happens?

J
1. Which single operation stops two customers getting one seat when two services disagree?
2. A payment times out after the charge and Kafka replays it; what prevents a second charge?
3. How is an unpaid hold released, how stale can the map be, and what protects a confirmed purchase and sales when caches are lost?

K
1. A customer's payment is in progress when the hold time ends and the 30 s job runs; what happens to the seat and the money?

L
1. The provider is still unresolved when `hold_until` passes; can another customer's hold update succeed on that seat?
2. A CDN fetch happens just before the Redis entry expires; how old can the map a viewer sees be?
