# Rubric: assignment 001

Level: 3
Specialist: python-coding version 1
Frozen: 2026-12-01

| # | criterion | requirement | concept | evidence to cite |
|---|-----------|-------------|---------|------------------|
| 1 | `allow` takes a key and the caller's time and returns a boolean | R1 | rate-limiting | the signature and the return lines |
| 2 | No span of one window accepts more than `limit` requests for a key, with the stated boundary | R2 | rate-limiting | the eviction condition, and a call sequence around a boundary |
| 3 | A rejected request changes nothing that later decisions count | R3 | rate-limiting | the rejection path |
| 4 | State is separate for each key | R4 | rate-limiting | how state is looked up |
| 5 | Stored entries per key never exceed `limit` | R5 | rate-limiting | where entries are added and removed |
| 6 | The choice of data structure has reasons for this problem, with time per call and memory | R6 | rate-limiting | the note |

Ratings and the pass rule follow the plugin's grading rules. The concept passes when all six are `meets` or `strong`.
