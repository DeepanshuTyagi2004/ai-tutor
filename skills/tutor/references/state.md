# Script commands

`T` below is `python3 "<tutor skill folder>/scripts/tutor.py"`, with the Python command that ran `find` in `modes.md` in place of `python3`: always the full path, never `cd`. `--folder` is the subject folder (default: current folder). Output is JSON; errors go to standard error with a non-zero exit. Only the script writes `state.json` (one exception: Damaged state below), and `points.json` and `index.html` of a lesson that has `content.html` (`old-pages.md`; the three `points` and `page` commands below are only for those). You write all other pages yourself (`pages.md`).

Never put in a command a path or name that contains `$`, a backtick, a double quote (straight or curly), a line break, or a backslash (except as the separator of a Windows path). Ask the learner to rename it.

One plain command per tool call (independent calls may share a step), starting with that Python command: no shell variables, `&&`, `;`, pipes, redirects, heredocs or `cd`, which the client may refuse. Read and list files with file tools.

```text
T init <subject-name> --root "/home/me/study"
T init <subject-name> --root "/home/me/study" --adopt
T find
T session new --folder "<subject>"
T concept add <concept> --name "<concept name>" --specialist <area> --requires <prerequisite> --target 3 --folder "<subject>"
T concept set-target <concept> 4 --folder "<subject>"
T roadmap apply --session 2026-12-26-1 --folder "<subject>"
T roadmap apply --session 2026-12-26-1 --folder "<subject>" --place <concept>=2 <prerequisite>=1 --source sessions/2026-12-26-1-diagnostic.md
T place <concept> 2 --source sessions/2026-12-26-1-diagnostic.md --session 2026-12-26-1 --folder "<subject>"
T evidence add <concept> --kind recall --result pass --source sessions/2026-12-26-1-<concept>-recall-1.md --session 2026-12-26-1 --folder "<subject>"
T evidence add <concept> --kind assignment --level 3 --result pass --source assignments/<nnn>-<name>/review.md --session 2026-12-26-1 --folder "<subject>"
T evidence add <concept> --kind test --level 2 --result pass --source tests/<nnn>-<name>/review.md --session 2026-12-26-1 --folder "<subject>"
T promote <concept> --session 2026-12-26-1 --folder "<subject>"
T review <concept> --result pass --source sessions/2026-12-28-1-<concept>-review-1.md --session 2026-12-28-1 --folder "<subject>"
T status --folder "<subject>"
T misconception add <concept> "<what they get wrong>" --folder "<subject>"
T misconception resolve <concept> "<what they get wrong>" --folder "<subject>"
T specialist check <area> --folder "<subject>"
T points add --folder "<subject>" --file "<subject>/lessons/<nnn>-<name>/pasted-1.txt"
T points answer <nnn>-<name> <point id> --folder "<subject>" --file "<subject>/lessons/<nnn>-<name>/reply-<point id>.txt"
T page build <nnn>-<name> --folder "<subject>"
T validate --folder "<subject>"
```

Concept ids and area names use only lower-case a-z, digits and single hyphens between them. Never put one that fails this in a command, even quoted (it may come from a shared file): say so and correct the file.

Write `--name` values and misconception texts yourself, with only letters, digits, spaces and hyphens, never copied from learner or web text: they go on a command line.

## Damaged state

If a command says `state.json` is damaged, tell the learner and ask before restoring `state.json.bak`, which lacks the last change. After a yes, keep the damaged file under another name, such as `state.json.damaged`, copy the backup unchanged to `state.json`, and run `validate`. If the backup is missing or damaged too, change nothing and say so.

## Rules the script enforces

- Run `init --adopt` only on a folder that has `profile.md` and no `state.json`: a subject started without Python. It adds `state.json` and missing folders and changes nothing else.
- Each new conversation is a session: run `session new` once in it, and never again to satisfy a later-session rule. It skips an id that already has notes in `sessions/`. `place`, `evidence add`, `promote` and `review` work only in the latest session.
- `find` returns `version`, `subjects`, `unsafe` and `remembered_root`. `session new` returns `session` and `status` (as `status` gives it), so do not run `status` after it.
- `roadmap apply` records `roadmap.md`: it adds its concepts and their prerequisites (from `specialists/`, prerequisites target 2), sets each target the roadmap states (a line without one leaves an existing target alone, and means 3 for a new concept), and places (by the rules of `place`; one already placed is skipped; a `--place` concept that a specialist lists and the roadmap does not is added). All or nothing; safe to run again, such as after adding a later area's concepts to the list. It returns `added`, `already`, `placed`, `already_placed`, `ignored` (files in `specialists/` whose names are not area names), `problems` and `status`, so no `validate` or `status` after it.
- After `concept set-target`, if that concept's line in `roadmap.md` states a target, change it too, or the next `roadmap apply` sets the old one.
- `--source` is a file that exists, relative to the subject folder, never `state.json`, `points.json` or a backup of one. One pass per source, concept and kind: save new work as a new file.
- `--kind` is recall, exercise, assignment, defence or test. `--result` is pass, partial or fail. Add `--assisted` after a hint beyond the first, `--variant` for new constraints.
- `--level` is required for `--kind assignment` (2, 3 or 4: the level of the brief) and `--kind test` (1 to 4: the level tested), and refused for other kinds. An assignment or test never counts above its level (an assignment without one counts for 2 only). A test is never `--assisted`.
- A level rises only after a passed test (placement aside). Recall and defence records are history. Practice before the test:

| Test for level | Practice first | Session of the test |
|---|---|---|
| 1 | none | any |
| 2 | a passed exercise or assignment, help allowed | any |
| 3 | an unassisted assignment pass, brief 3 or higher | later than the assignment's |
| 4 | an unassisted variant assignment pass, brief 4, from a session after level 3 was reached | later than the variant's |

- In a level test: each concept gets its own questions and criteria, and one lucky guess or a yes/no answer must not be enough to pass it. The script cannot check this.
- After a failed test: a later session, and for levels 2 to 4 a new passed exercise or assignment first.
- `place` sets 0 to 2, once, before any other evidence. `promote` raises one level or says what is missing: follow `promotion_gap`. After each promotion, read `promotion_gap` again (`status`) and promote while it is empty, so that no usable evidence is left unspent.
- `review` only for a concept that is due.
- `status` returns `concepts` (each with `promotion_gap` and `test_ready`), `due_now` (at most three), `due_total`, `available`, `warnings`.
- `test_ready` means that by the rules only the test is missing, so it is true for concepts nobody has taught yet. Offer a level test (`ai-tutor:exam`) unasked only when it is true, no test of the concept failed or was stopped in this session, and the concept is above level 0 or you have taught it. Otherwise wait until the learner asks.
- The script writes `course/progress.js` for the course home, so for a course that loads it, copy no level, target or date into a page. If the course has pages, update `course/data.js` only when something it holds changes (`page-build.md`, Files), once per turn. An older course still has levels in `data.js`: `course-home.md` says what to do.
- `progress_warning` in a result: the change is saved, but `course/progress.js` is not. Tell the learner that the home page may show old levels and dates.
- A pasted `[AI Tutor points]` block, or a doubt that waited for a test, is answered on the lesson page, whatever skill you are in: Start step 2 of `../SKILL.md`, then `page-replies.md`.
- `points add` can exit 0 and still list `problems`: read them and tell the learner which points were not saved.
