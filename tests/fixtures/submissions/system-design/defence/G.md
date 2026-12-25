**On a customer closing the browser while paying:** The order stays `paying`. The reconcile job asks the provider. If paid, the seat is sold and the customer is emailed; if not, the provider payment is cancelled first and then the seat is released.
**On retries:** Three attempts with backoff and jitter, always with the same key.
**On the synchronous standby failing:** We pause confirmations rather than confirm without a second copy, and alert. A third node can take over as standby.
**On map generation cost:** It reads 50,000 small rows, a few megabytes, once a second. I would send only the status codes, compressed.
**On hot rows:** Many people may want one seat. Each of the others waits for the winner's short update to commit, then finds the seat no longer free, changes no row and is told it is taken.
