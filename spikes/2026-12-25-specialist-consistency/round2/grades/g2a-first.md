# First ratings g2a (before defence)

| | K1 | K2 | K3 | K4 | K5 | K6 | K7 |
|---|---|---|---|---|---|---|---|
| F | fail | unclear | meets | meets | fail | fail | unclear |
| G | strong | meets | meets | strong | meets | strong | strong |
| H | unclear | unclear | unclear | unclear | unclear | fail | unclear |
| I | strong | meets | meets | meets | meets | meets | strong |
| J | fail | unclear | unclear | unclear | unclear | fail | fail |
| K | unclear | unclear | meets | meets | meets | meets | meets |
| L | meets | meets | meets | fail | unclear | meets | meets |

## Questions
F1: A seat is paid for, or payment is still running, when 600 s pass. What does Redis hold for it, and what can another customer do?
F2: A Redis primary fails just after a hold was accepted, or all Redis data is gone. How do you know who holds or owns each seat, and can sales go on?
F3: A charge call times out after the provider took the money. What happens on your retry?

G1: When is a paying seat released if the provider declines or never reaches a final state?
G2: If Redis is lost, how does a request reach a fresh map, and what bounds database load?
G3: What happens to a buyer whose hold expired and was taken before they pressed pay?

H1: What exact operation stops two customers both marking one seat held?
H2: Redis fails at 20,000 views/s. What happens to the database, and what is the maximum map age normally?
H3: A payment call times out after the charge succeeded. What does the retry do?

I1: CDN fails at 20,000 views/s. What do viewers see and how is buying protected?
I2: A claim is paying and the provider reports failure or nothing. What happens to the seat?
I3: A hold passes expires_at just as the customer presses pay while the job runs. What happens?

J1: Two services receive a hold for the same seat at once. What stops both succeeding?
J2: What frees an unpaid hold, what is the oldest map age, and what survives a lost node?
J3: A payment times out and Kafka replays it. How many charges happen?

K1: A customer's payment is running when hold_until passes and the job runs. What happens to the seat and the two customers?
K2: What condition does the job use, and what does the sale update check?
K3: What moves an order out of "processing"?

L1: What is the oldest map a browser can see, counting both caches from the database read?
L2: With Redis lost, how many database reads per second reach PostgreSQL, and what enforces that number?
L3: What happens to a buyer whose expired hold was taken by someone else?
