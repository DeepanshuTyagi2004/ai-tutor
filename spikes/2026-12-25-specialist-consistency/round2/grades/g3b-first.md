# First ratings g3b (before defence)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| F | fail | meets | meets | meets | fail | fail | unclear |
| G | meets | meets | meets | unclear | meets | meets | meets |
| H | unclear | unclear | unclear | unclear | unclear | unclear | unclear |
| I | meets | meets | meets | meets | meets | meets | strong |
| J | fail | unclear | unclear | unclear | unclear | fail | fail |
| K | fail | meets | meets | meets | meets | meets | meets |
| L | unclear | meets | meets | fail | meets | meets | meets |

## Notes
- F: async Redis replica can lose a hold; PostgreSQL has no uniqueness check; sold seat key still expires at 600 s; Redis loss has no fallback; each retry is a new payment request.
- G: map refused only above 4 s, then CDN may hold it 2 s more.
- K: expiry job frees held seats with no paying state.
- L: Redis 5 s TTL plus CDN 5 s TTL gives up to about 10 s.

## Questions
F:
1. A shard's primary dies just after it accepts a hold. What happens to that seat afterwards?
2. A seat was paid for an hour ago. What happens when another customer tries to hold it, and why?
3. A payment call times out after 10 s and you retry. What does the provider see, and what can the customer be charged?

G:
1. Map rebuilding slows down. What is the oldest seat data a customer can see on screen?

H:
1. Two customers pick one seat at the same moment. What exactly happens in the database?
2. A payment call times out and you retry. What stops or allows a second charge?
3. Redis fails at sales open. What load reaches the database, and what age can the map have?

I: none.

J:
1. Two customers try the same seat at once. Walk through what each service sees.
2. A payment times out and the event is replayed. What happens at the provider?
3. A customer holds a seat and never pays; the cache is also lost. What happens?

K:
1. A customer starts payment at minute 9:59 and the provider takes 30 s. What happens to the seat?

L:
1. A payment is still running when the 10 minutes end and another customer clicks the seat. What happens?
2. Follow one seat change until a browser shows it. What is the longest that can take?
