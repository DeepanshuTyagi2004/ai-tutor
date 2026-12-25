**On the hold ending while a payment is running:** When payment starts I set the seat to `paying`. The job only frees `held` seats, so it is left alone.
**On "processing" orders:** A job asks the provider for the status every minute until it is paid or failed. Then the seat is sold or freed.
**On many requests missing the cache together:** One request takes a short lock and rebuilds the map. The others wait briefly for it.
**On the primary failing:** The replica is promoted. Buying stops for a short time. I would rather stop than sell a seat twice.
**On numbers I left out:** I did not estimate the map size. It is probably a few hundred kilobytes, and I would compress it.
