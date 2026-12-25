# First ratings g2b (C1..C7)

| Sub | C1 | C2 | C3 | C4 | C5 | C6 | C7 |
|---|---|---|---|---|---|---|---|
| F | fail | unclear | meets | meets | unclear | fail | meets |
| G | meets | meets | meets | unclear | meets | meets | strong |
| H | unclear | unclear | unclear | unclear | unclear | fail | unclear |
| I | meets | meets | meets | meets | meets | meets | strong |
| J | fail | unclear | unclear | unclear | unclear | fail | fail |
| K | unclear | unclear | meets | meets | meets | unclear | meets |
| L | unclear | meets | meets | fail | meets | meets | meets |

## Questions

F
1. A seat is paid for, and more than 600 s pass. Another customer tries to hold it, or a shard fails over just after a hold. What stops a second sale?
2. The provider call times out after charging. What happens on the retry?
3. The whole Redis cluster is lost. How do sales continue?

G
1. The map rebuild stalls. What is the oldest map a viewer can see, counting the CDN?

H
1. Two users pick the same seat at once. What exactly prevents both holding it, and how and when is it released?
2. Payment times out after the charge went through. What does the retry do?
3. How stale can the map be, is the replica confirmed write safe, and can the database take the load without Redis?

I
1. The call creating the payment intent times out. How is a second charge avoided?

J
1. Two services see the same seat as free. What prevents both selling it?
2. A payment call times out after charging and Kafka replays it. What happens?
3. How are holds expired, how old can the map be, what happens without Redis, and how are confirmed orders replicated?

K
1. A customer starts payment at minute 9 and the provider takes 30 s past the hold deadline. What does the job do, and how is the sale written?
2. A payment stays "processing". Who resolves it, and when?

L
1. Walk through the oldest map a viewer can see with both caches.
2. The hold expires while the seat is paying. Can another customer take it, and how is the sale written?
