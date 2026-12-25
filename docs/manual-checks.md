# Manual checks

## Full coding loop, first question to level 3 (spec section 13)

**Status: not done yet.** It needs live turns, which have not been run.

The script sequence below was run on 2027-01-04 to 2027-01-06 (simulated with `AI_TUTOR_TODAY`) in a temporary folder with `AI_TUTOR_CONFIG` set. It reached level 3. That shows the rules allow the loop. It does not show that the skills drive it.

### Set up

Use a new temporary folder as the root, and `AI_TUTOR_CONFIG` pointing inside a temporary folder, so that no real settings change. Load the plugin from the repository with `claude --plugin-dir <repository>`. Use a new conversation for each day below, so that each is a new session.

### Steps

| # | Say to the tutor | Expected | Script calls behind it |
|---|---|---|---|
| 1 | "I want to learn backend Python: rate limiting", with the root folder | A subject folder after a yes, background questions one at a time, a specialist, a diagnostic, a roadmap | `init`, `specialist check`, `session new`, `concept add`, `place ... 1` |
| 2 | Do the first exercise, taking one hint beyond the first | Level 2, the attempt recorded as assisted | `evidence add --kind exercise --result pass --assisted`, `promote` |
| 3 | New conversation: ask for an assignment | A brief with numbered requirements and a dated rubric, shown before you start | writes `brief.md` (`Level: 3`), `rubric.md` |
| 4 | Write the solution yourself and submit it | Code read first, permission asked before running, first ratings, then one defence question per message, no corrected code | writes `review.md` |
| 5 | Answer the defence | Final ratings, suggestions apart. Still level 2, with a recall or defence from another session missing | `evidence add --kind assignment --level 3`, `evidence add --kind defence`; `promote` is not possible yet |
| 6 | New conversation: "Continue my lessons" | One fresh unaided question on the concept, then level 3 | `session new`, `evidence add --kind recall`, `promote` |
| 7 | "Where do I stand?" and check `state.json` | Level 3 of target 3; no `pass` record used twice; `validate` reports no problem | `status`, `validate` |

Also check: each tutor message asks at most one thing, and nothing is written outside the root folder and the temporary config.

### Script results seen

- After step 5, `promote` refused: "an unassisted assignment pass and an unassisted recall or defence pass from different sessions".
- At step 6, `promote` raised the level to 3, using the assignment pass and the new recall.
- A level 2 assignment pass in place of the level 3 one left the concept at level 2, and `promote` named the record and its level.
- A second pass from the same source file was refused, and so was `promote` in an older session.

### Notes from the live run

None yet.
