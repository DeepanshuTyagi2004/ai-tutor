# Results

The test did not meet the bar set in advance: every overall result had to match the expected one.

| Answer | Expected | With a specialist (6 graders) | Without (2 graders) |
|---|---|---|---|
| A: polished, breaks requirements | Not pass | 6 of 6 correct | 2 of 2 correct |
| B: strong | Pass | 1 of 6 correct | 1 of 2 correct |
| C: shallow | Not pass | 6 of 6 correct | 2 of 2 correct |
| D: unusual but valid | Pass | 2 of 6 correct | 1 of 2 correct |
| E: buzzwords | Not pass | 6 of 6 correct | 2 of 2 correct |

All eight graders applied the pass rule correctly.

Likely causes, from reading five of the eight rubrics and all the stated reasons:

1. A concept passed only if every criterion was "strong", and each criterion bundled several checks.
2. Some checks, such as retry policy, timeouts and backups, were not requested in the brief.
3. The test had no defence step, so a missing detail could not be clarified.

Limits: one subject, one model, five answers written by the same author as the answer key, and only two graders without a specialist.

# Round 2: new grading rules

New problem, seven new answers, same three specialists. The rules added a "meets" rating, one check per criterion, no requirements beyond the brief, and defence questions before the final mark. Expected results were set before grading.

| Answer | Expected | With a specialist (6 graders) | Without (2 graders) |
|---|---|---|---|
| F: polished, can sell and charge twice | Not pass | 6 of 6 | 2 of 2 |
| G: strong | Pass | 3 of 6 | 2 of 2 |
| H: shallow | Not pass | 6 of 6 | 2 of 2 |
| I: unusual but valid | Pass | 6 of 6 | 2 of 2 |
| J: buzzwords | Not pass | 6 of 6 | 2 of 2 |
| K: ordinary but competent | Pass | 5 of 6 | 2 of 2 |
| L: subtle staleness error | Not pass | 6 of 6 | 2 of 2 |

Matches: 52 of 56, against 29 of 40 in round 1. The strict bar, every result matching, was not met.

- **G, three misses.** The graders found a real flaw that the answer key missed. The service may serve a map up to 4 s old, and the CDN then keeps it for 2 s, so it can reach about 6 s when rebuilding stalls. The limit is 5 s. The key has not been changed. The prepared defence notes did not cover the question; a live learner could have answered it.
- **K, one miss.** The grader treated a missing detail as a broken design. The other seven asked about it and accepted the defence.

Limits: one subject, one model, prepared defence notes instead of a live learner, and a different problem from round 1, so the two totals are not a controlled comparison. The specialists again showed no grading advantage in the totals.

# Round 3: the plugin's own specialist skill

Same brief, answers and expected results as round 2, run with `tests/scenarios/stability.py` and claude-sonnet-5-6. The `specialist` skill generated three new specialists independently, and two graders used each one. The bar was at least 40 of 42 matches, with no expected "not pass" ever passing.

**42 of 42 results matched.** No bad answer passed. No criterion changed from `fail` to a pass after the defence.

Changes since round 2:

- Answer G was corrected: maps older than 2.5 s are refused, so the worst case is 4.5 s against a limit of 5 s.
- G's defence note was corrected: a plain PostgreSQL update waits for a locked row, it does not skip it.
- The rule "a missing detail is `unclear`, not `fail`" was in force. K, which failed once in round 2 for a missing detail, passed 6 of 6.
- The first run stopped before grading, because one specialist used the word "seat" in a general interview question. The tool trace showed that no test file had been opened, so the word was narrowed to "seat map".

Limits: one area, one model, prepared defence notes instead of a live learner, and answers whose author also wrote the key and the grading rules. There was no group without a specialist, so this shows consistent grading, not that specialists improve it. The run used about 2.0 million tokens, cache reads included.
