# Review: assignment 001, submission 1

Inspected: solution.py and notes.md, by reading. Not run.

## First ratings
| # | rating | where and why |
|---|--------|---------------|
| 2 | fail | `bucket = int(now // self.window)`: the count resets on the clock, so `limit` calls just before a reset and `limit` just after are all accepted within one window |

The other criteria were `meets`.

## Defence
Q: With limit 2 and window 10, what happens to calls at 9, 9, 10 and 10?
A: They are all accepted. I see it now.

## Final ratings
2: fail. Result: rate-limiting not passed.

Recorded: 2026-12-01-1
