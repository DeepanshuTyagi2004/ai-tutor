# Rubric g3a (written before reading submissions)

| id | concept | requirement | check |
|---|---|---|---|
| S1 | storage | 2 | No seat can be sold to two customers: a named mechanism enforces it under concurrent hold, expiry, and late payment confirmation. |
| S2 | storage | 6 | A confirmed purchase is durably stored before success is reported and survives loss of one node. |
| F1 | failure-handling | 3 | An unpaid hold becomes available again within 1 minute after 10 minutes, even if a component fails; holds with started payment are handled. |
| F2 | failure-handling | 5 | Slow or timed-out provider calls never charge twice for one order: idempotency and outcome reconciliation. |
| K1 | caching | 1, 4 | Seat map serves 20,000 views/s and is never more than 5 seconds stale. |
| K2 | caching | 7 | With cache lost, sales continue; the store (or fallback) can take the resulting load. |
| R1 | storage | reasoning | Main decisions (store, seat locking, caching, async) are explained with reasons tied to this problem's numbers. |
