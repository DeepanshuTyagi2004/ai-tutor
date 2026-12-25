**On how a transaction stops two sales:** You put it in a transaction, and the database takes care of it. I think the isolation level handles that.
**On the TTL:** Something short, maybe 10 or 30 seconds. It depends on the load.
**On Redis failing at 20,000 views/s:** The database might be slow, so we would add more replicas.
**On payment retries:** If the provider does not respond, we call it again until it works. I would check with the provider whether it handles duplicates.
**On how often the job runs:** Every few minutes should be fine.
