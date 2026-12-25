# Assignment 001: rate limiter

Level: 3
Variant: no
Concepts: rate-limiting

## Objectives
Build a per-key rate limiter that holds its limit at every moment.

## Prerequisites
Python lists, dicts and deques.

## Requirements
1. `RateLimiter(limit, window_seconds)` has `allow(key, now)`, which returns `True` when the request is accepted and `False` when it is rejected. `now` is in seconds, is passed in by the caller and never goes backwards. [rate-limiting]
2. For each key, at most `limit` requests are accepted in any span of `window_seconds`. A request accepted at time `t` no longer counts at `t + window_seconds`. [rate-limiting]
3. A rejected request does not count towards the limit. [rate-limiting]
4. One key never affects another. [rate-limiting]
5. However many requests arrive, the data kept for one key holds at most `limit` entries. [rate-limiting]
6. A short note explains why you chose your data structure and states the time per call and the memory used. [rate-limiting]

## Deliverables
`solution.py` and a short note (`notes.md`).

## Hints
Ask when stuck. The first hint is free; a further one makes the attempt assisted. Asking for the solution voids the assignment.

## Mastery requirement
Every criterion `meets` or better. Level 3 also needs an unaided recall or defence pass from another session.
