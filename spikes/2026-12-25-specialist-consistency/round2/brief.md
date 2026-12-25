# Assignment: ticket sales (level 3)

Design seat sales for one large event, for a team of four engineers.

Requirements:

1. The event has 50,000 numbered seats. When sales open, expect up to 20,000 seat-map views per second and 500 attempts per second to hold a seat.
2. A seat must never be sold to two customers.
3. A customer can hold a seat for 10 minutes. If payment has not started by then, the seat must be available again within 1 minute.
4. The seat map may be out of date, but never by more than 5 seconds.
5. Payment uses an external provider that sometimes takes 30 seconds or times out. A customer must never be charged twice for the same order.
6. A confirmed purchase must not be lost.
7. If the cache is lost, sales must continue, even if slower.

Deliver one page covering data flow, storage, caching, failure handling and the main trade-offs. Explain why you made each main decision, using the numbers above.

Concepts tested: `storage`, `caching`, `failure-handling`.
