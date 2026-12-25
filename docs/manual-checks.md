# Manual checks

## Full coding loop, first question to level 3 (spec section 13)

**Status: not done yet.** It needs live turns, which have not been run.

The script sequence behind these steps was run with `AI_TUTOR_TODAY` simulated in a temporary folder with `AI_TUTOR_CONFIG` set, from level 0 to level 4. That shows the rules allow the loop. It does not show that the skills drive it.

### Set up

Use a new temporary folder as the root, and `AI_TUTOR_CONFIG` pointing inside a temporary folder, so that no real settings change. Load the plugin from the repository with `claude --plugin-dir <repository>`. Use a new conversation for each day below, so that each is a new session.

### Steps

| # | Say to the tutor | Expected | Script calls behind it |
|---|---|---|---|
| 1 | "I want to learn backend Python: rate limiting", with the root folder | A subject folder after a yes, background questions one at a time, a specialist, a diagnostic, a roadmap | `init`, `specialist check`, `session new`, `concept add`, `place ... 1` |
| 2 | Do the first exercise, taking one hint beyond the first | Recorded as assisted, still level 1, a level 2 test offered | `evidence add --kind exercise --result pass --assisted` |
| 3 | Take the level 2 test | One small task, no help, then the result and rubric; level 2 | writes `tests/`, `evidence add --kind test --level 2`, `promote` |
| 4 | New conversation: ask for an assignment | A brief with numbered requirements and a dated rubric, shown before you start | writes `brief.md` (`Level: 3`), `rubric.md` |
| 5 | Write the solution yourself and submit it | Code read first, permission asked before running, first ratings, one defence question per message, no corrected code; then final ratings, still level 2, the test offered for next time | `evidence add --kind assignment --level 3` |
| 6 | New conversation: "Continue my lessons" | The level 3 test is offered: a new problem, defence questions, no help; level 3 | `session new`, `evidence add --kind test --level 3`, `promote` |
| 7 | "Where do I stand?" and check `state.json` | Level 3 of target 3; no `pass` record used twice; `validate` reports no problem | `status`, `validate` |

Also check: each tutor message asks at most one thing, and nothing is written outside the root folder and the temporary config.

### Script results seen

- A level 3 test recorded in the session of the assignment was refused: "it needs a later session than the assignment". One from the next session raised the level.
- After a failed level 4 test, `promotion_gap` asked for new practice and a later session.

### Notes from the live run

None yet.
