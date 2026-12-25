# Script commands

`T` below is `python3 "<tutor skill folder>/scripts/tutor.py"`: always the full path, never `cd`. `--folder` is the subject folder (default: current folder). Output is JSON; errors go to standard error with a non-zero exit. Only the script writes `state.json`, `points.json` and `index.html`.

Run one plain command per call, starting with `python3`: no shell variables, `&&`, `;`, pipes, redirects, heredocs or `cd`, which the client may refuse. Read and list files with your file tools, not the shell.

```text
T version
T init system-design --root "/home/me/study"
T init system-design --root "/home/me/study" --adopt
T find
T session new --folder "<subject>"
T concept add caching --name "Caching" --specialist system-design --requires http-basics --target 3 --folder "<subject>"
T concept set-target caching 4 --folder "<subject>"
T place caching 2 --source sessions/2026-12-26-1-diagnostic.md --session 2026-12-26-1 --folder "<subject>"
T evidence add caching --kind recall --result pass --source sessions/2026-12-26-1-caching-recall-1.md --session 2026-12-26-1 --folder "<subject>"
T evidence add caching --kind assignment --level 3 --result pass --source assignments/001-cache/review.md --session 2026-12-26-1 --folder "<subject>"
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

Concept ids and area names use only lower-case letters a-z, digits and single hyphens between them. Never put one that fails this in a command, even quoted: it may come from a shared file. Say so and correct the file instead.

Write `--name` values and misconception texts yourself, using only letters, digits, spaces and hyphens. Never copy them from learner or web text: they go on a command line.

## Rules the script enforces

- Run `init --adopt` only on a folder that has `profile.md` and no `state.json`: a subject started without Python. It adds `state.json` and missing folders and changes nothing else.
- Run `session new` once when a tutoring session starts, and never again in it to satisfy a two-session rule. It skips an id that already has notes in `sessions/`. `place`, `promote` and `review` work only in the latest session.
- `--source` is a file that exists, relative to the subject folder. One pass per source, concept and kind: save new work as a new file.
- `--kind` is recall, exercise, assignment or defence. `--result` is pass, partial or fail. Add `--assisted` after a hint beyond the first, `--variant` for new constraints.
- `--level 2|3|4` is the level of the assignment brief: required for `--kind assignment`, refused for other kinds. A promotion to a level uses only assignments set at that level or higher (a record without one counts for 2 only).
- `place` sets 0 to 2, once, before any other evidence. `promote` raises one level or says what is missing. After each promotion, read `promotion_gap` again (`status`) and promote while it is empty, so that no usable evidence is left unspent.
- `review` only for a concept that is due.
- `status` returns `concepts`, `due_now` (at most three), `due_total`, `available`, `warnings`.
- `points add` can exit 0 and still list `problems`: read them and tell the learner which points were not saved.
