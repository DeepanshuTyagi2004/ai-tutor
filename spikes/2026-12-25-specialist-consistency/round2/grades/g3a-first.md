# First ratings g3a (before defence)

| | S1 | S2 | F1 | F2 | K1 | K2 | R1 |
|---|---|---|---|---|---|---|---|
| F | fail | meets | unclear | fail | meets | unclear | meets |
| G | meets | meets | meets | meets | meets | meets | meets |
| H | unclear | unclear | unclear | fail | unclear | unclear | unclear |
| I | meets | meets | meets | meets | meets | meets | meets |
| J | fail | unclear | unclear | fail | unclear | unclear | fail |
| K | unclear | meets | unclear | unclear | meets | meets | meets |
| L | meets | meets | meets | meets | fail | meets | meets |

## Questions
F: 1) A Redis shard primary fails just after accepting a hold, or a sold seat's key reaches 600 s. What stops a second sale? 2) The provider takes 30 s and your call is retried. What does the customer's card see? 3) The hold reaches 10 minutes while payment is running. What happens?
G: 1) The map servers lose Redis and the CDN together. What load reaches the database? 2) The provider never returns a final answer for an order. What happens to the seat?
H: 1) Two people click the same seat in the same millisecond. Which statement decides? 2) A payment call times out and you retry. How many charges can result? 3) Redis is down at peak. What reaches the database, and how stale can the map be?
I: 1) The expiry job stops at peak. Are seats free within a minute? 2) Creating the payment intent times out. What happens?
J: 1) Two services see different status for one seat and both sell it. What prevents that? 2) A payment call times out after the charge succeeded, then the event replays. What happens? 3) When is an unpaid seat released?
K: 1) The hold time ends while payment is still running. What does the job do? 2) An order shows "processing". What moves it on? 3) How is the seat marked sold, under what condition?
L: 1) What is the oldest map a browser can receive? Add up the path. 2) Can another customer take a seat marked paying after hold_until?
