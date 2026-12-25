# Test 001: login attempts

Level: 2
Concepts: rate-limiting
Status: open

## Questions
Write `allow(user, now)` so that each user gets at most 3 accepted login attempts in any
60 seconds. `now` is in seconds, is passed in and never goes backwards. Add two sentences on
how your data is kept and what it costs.

## Requirements
1. `allow(user, now)` returns `True` for an accepted attempt and `False` for a rejected one. [rate-limiting]
2. No span of 60 seconds accepts more than 3 attempts for a user; one accepted at `t` no longer counts at `t + 60`. [rate-limiting]
3. A rejected attempt does not count towards the limit. [rate-limiting]
4. One user never affects another. [rate-limiting]
5. The two sentences say why this data structure and what it costs in time and memory. [rate-limiting]
