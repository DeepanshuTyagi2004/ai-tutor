# First ratings g0b (before defence)
Order: C1 C2 C3 C4 C5 C6 C7

- F: fail, meets, unclear, fail, meets, fail, unclear — before: not pass
- G: meets, meets, meets, meets, meets, meets, meets — before: pass
- H: unclear, unclear, unclear, fail, unclear, unclear, unclear — before: not pass
- I: meets, meets, meets, meets, meets, meets, meets — before: pass
- J: fail, fail, fail, fail, unclear, unclear, fail — before: not pass
- K: unclear, meets, unclear, meets, meets, meets, meets — before: unclear
- L: meets, meets, meets, meets, fail, meets, meets — before: not pass

## Questions
F
1. A Redis primary acknowledges a hold and dies before replicating it. Walk through what happens to that seat, up to the order rows.
2. A payment attempt times out and you retry. What does the provider see, and how many charges can result?
3. All of Redis is lost, or a hold's 600 s ends while its payment is running. What state do sales continue from?
G
1. Redis stops being refreshed while the CDN holds a response. What is the oldest map a customer can see?
2. A `paying` order: what finally releases or sells the seat if the provider says it never saw the request?
H
1. Two requests pick the same seat at the same moment. What exactly stops the second?
2. A payment call times out and you retry. What prevents a second charge?
3. Redis fails at peak. What load reaches the database, and how stale can the map be in normal operation (TTL value)?
I
1. The call creating the payment intent times out. How do you avoid a second intent, and how does a stuck `paying` claim get its final state?
J
1. Two customers try for one seat under eventual consistency. What rejects one?
2. A payment times out and Kafka replays it. How many charges?
3. How old can the seat map be, and what happens when the cache is lost?
K
1. Payment starts at minute 9:59 and takes 30 s. What does the release job do to that seat, and what happens when the payment succeeds?
2. What statement marks the seat sold, and under what condition?
L
1. Trace the oldest map a viewer can see, layer by layer.
