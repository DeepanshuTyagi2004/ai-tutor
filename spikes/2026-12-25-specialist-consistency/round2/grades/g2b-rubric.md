# Rubric g2b

| # | Concept | Brief req | Check |
|---|---|---|---|
| C1 | storage | 2 | Hold and sale are atomic and guarded, so no seat can be sold to two customers, including expiry/late-payment races. |
| C2 | storage | 3 | Unpaid hold (no payment started) is available again within 1 minute after 10 minutes; payment-started holds are handled so they neither vanish wrongly nor stay stuck. |
| C3 | storage | 6 | A confirmed purchase is durably stored and survives loss of a node. |
| C4 | caching | 1, 4 | Seat-map path carries 20,000 views/s and data is never more than 5 s old. |
| C5 | failure-handling | 7, 1 | On cache loss sales continue: the fallback carries or bounds the load so holds still work. |
| C6 | failure-handling | 5 | Slow or timed-out payment (and retries/crash) cannot charge a customer twice for one order, and the outcome gets resolved. |
| C7 | storage | brief: explain decisions | Main decisions are explained with reasons tied to this problem's numbers. |
