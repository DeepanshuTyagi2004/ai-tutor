# First ratings g0a (C1 no-double-sale, C2 durable, C3 hold release, C4 map freshness, C5 payment, C6 cache loss, C7 reasoning)

## F
C1 fail, C2 meets, C3 meets, C4 meets, C5 fail, C6 fail, C7 meets. Before defence: not pass.
Q1 What happens to seat ownership if a shard's primary dies just after accepting a hold, or a payment is still running at second 600?
Q2 How does the provider know a retried attempt is the same charge?
Q3 If all of Redis is lost, how do sales continue?

## G
C1 meets, C2 meets, C3 meets, C4 meets, C5 meets, C6 meets, C7 meets. Before defence: pass.
Q1 If rebuilding stops, how old can the map be that a browser receives from the CDN?
Q2 How does a payment confirmation treat a seat in `paying`?

## H
C1 unclear, C2 unclear, C3 unclear, C4 unclear, C5 fail, C6 unclear, C7 unclear. Before defence: not pass.
Q1 What exactly prevents two customers marking the same seat held?
Q2 What stops a retried payment charging again?
Q3 What TTL, hold-job interval and replica commit mode, and can the database take the reads?

## I
C1 meets, C2 meets, C3 meets, C4 meets, C5 meets, C6 meets, C7 meets. Before defence: pass.
Q1 What happens if creating the payment intent times out?
Q2 Can the expiry job free a seat that is being paid?

## J
C1 fail, C2 unclear, C3 unclear, C4 unclear, C5 fail, C6 unclear, C7 fail. Before defence: not pass.
Q1 How do two concurrent holds on one seat get resolved?
Q2 What prevents a replayed payment event charging again?
Q3 What are the hold release, map age and cache-loss behaviour?

## K
C1 unclear, C2 meets, C3 meets, C4 meets, C5 meets, C6 meets, C7 meets. Before defence: unclear.
Q1 A customer starts paying at 9:59; what does the expiry job do to the seat, and what happens when the payment succeeds later?
Q2 How is an unknown payment resolved?

## L
C1 meets, C2 meets, C3 meets, C4 fail, C5 meets, C6 meets, C7 meets. Before defence: not pass.
Q1 What is the oldest map a customer can see, adding up both layers?
Q2 Can a hold take a seat marked paying?
