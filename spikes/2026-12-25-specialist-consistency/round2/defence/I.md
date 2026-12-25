**On creating the intent when that call times out:** The intent is created with the order ID as the idempotency key, so repeating the call returns the same intent.
**On the expiry job being late:** It runs every 20 s, and another copy takes over after two missed runs, so the worst case stays just under a minute.
**On 500 inserts/s:** That is small for PostgreSQL. A rejected insert is also cheap.
**On the primary failing:** The standby is promoted in about 30 s. Buying stops, and nothing confirmed is lost.
**On limiting map requests without the CDN:** Extra viewers get the last map their browser shows, greyed out, and are asked to retry. Buying uses a separate pool of connections.
