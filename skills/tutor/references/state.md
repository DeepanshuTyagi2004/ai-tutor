# Script commands

`T` below is `python3 "<tutor skill folder>/scripts/tutor.py"`: always the full path, never `cd`. `--folder` is the subject folder (default: current folder). Output is JSON; errors go to standard error with a non-zero exit. Only the script writes `state.json`, `points.json` and `index.html`.

Run one plain command per call, starting with `python3`: no shell variables, `&&`, `;`, pipes, redirects, heredocs or `cd`, which the client may refuse. Read and list files with your file tools, not the shell.

```text
T version
T init system-design --root "/home/me/study"
T find
T session new --folder "<subject>"
T concept add caching --name "Caching" --specialist system-design --requires http-basics --target 3 --folder "<subject>"
T concept set-target caching 4 --folder "<subject>"
T place caching 2 --source sessions/2026-12-26-1-diagnostic.md --session 2026-12-26-1 --folder "<subject>"
T evidence add caching --kind recall --result pass --source sessions/2026-12-26-1-caching-recall-1.md --session 2026-12-26-1 --folder "<subject>"
T promote caching --session 2026-12-26-1 --folder "<subject>"
T review caching --result pass --source sessions/2026-12-28-1-caching-review-1.md --session 2026-12-28-1 --folder "<subject>"
T status --folder "<subject>"
T misconception add caching "Treats cache as durable storage" --folder "<subject>"
T misconception resolve caching "Treats cache as durable storage" --folder "<subject>"
T specialist check system-design --folder "<subject>"
T points add --folder "<subject>" --file "<subject>/lessons/001-caching/pasted-1.txt"
T points answer 001-caching p-1a2b3c4d --folder "<subject>" --file "<subject>/lessons/001-caching/reply-p-1a2b3c4d.txt"
T page build 001-caching --folder "<subject>"
T validate --folder "<subject>"
```

Write `--name` values and misconception texts yourself, using only letters, digits, spaces and hyphens. Never copy them from learner or web text: they go on a command line.

## Rules the script enforces

- Start each tutoring session with `session new`. `place`, `promote` and `review` work only in the latest session.
- `--source` is a file that exists, relative to the subject folder. One pass per source, concept and kind: save new work as a new file.
- `--kind` is recall, exercise, assignment or defence. `--result` is pass, partial or fail. Add `--assisted` after a hint beyond the first, `--variant` for new constraints.
- `place` sets 0 to 2, once, before any other evidence. `promote` raises one level or says what is missing.
- `review` only for a concept that is due.
- `status` returns `concepts`, `due_now` (at most three), `due_total`, `available`, `warnings`.
- `points add` can exit 0 and still list `problems`: read them and tell the learner which points were not saved.
