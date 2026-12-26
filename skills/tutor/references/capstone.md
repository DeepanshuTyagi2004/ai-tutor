# Capstone

One optional task from their goal that no single concept can do alone. It changes no level or review date and blocks nothing. Never call it a level or a promise about a job.

## Offer it

The output of `status` or `promote` names this file when the capstone is ready and not passed. If `## Capstone` in `roadmap.md` has an `Offered` or `Declined` line, do not offer it unless they ask. Otherwise offer it once, in one line, as optional, and add `- Offered <YYYY-MM-DD>` under that heading. A no changes that line to `- Declined <YYYY-MM-DD>`.

## Set it

`## Capstone` holds its name and the concepts it joins, two or more, all in the numbered list. Set it right after the roadmap is approved, if it has that heading. An older course: at the offer or when they ask. `T` and the session are as in `state.md`; write the name yourself, with only letters, digits, spaces and hyphens.

```text
T capstone set "<name>" --concepts <concept> <concept> --session 2026-12-26-1 --folder "<subject>"
```

Until there is an attempt, the same command replaces it: after a yes, do so when a named concept is set aside, or it stays missing. In a course with pages whose `course.js` draws no capstone card, add one (`course-home.md`).

## The brief

While `missing` lists concepts, say which are below target and write no brief. Otherwise it is an assignment (`ai-tutor:assign`) with `Capstone: yes` in place of `Level` and `Variant`, whose choice of concepts and levels does not apply:

- one problem from their goal, using all the named concepts;
- five to seven requirements, of which at least one **cannot be met by any single concept**, marked with every concept it joins: `[<concept id>, <concept id>]`;
- as mastery requirement, the two passes below, and that no level changes.

`rubric.md` says `Level: capstone`, and the row of a joining requirement names all its concepts. Help and voiding as in any assignment.

## Grade it

Use the rubric and rules of `grading.md` in `ai-tutor:review`, with two results in place of one per concept:

- **Integration:** `pass` when every joining requirement meets and no other fails; otherwise `partial` if any criterion met, else `fail`.
- **Defence:** ask at least two questions about how the parts affect each other: what in one part changes when another does, and what breaks first. `pass` when they answer these correctly without help; otherwise `partial` if one was, else `fail`.

## Record it

Never `evidence add` or `promote` for it. Save the whole review, then:

```text
T capstone record --integration pass --defence partial --source assignments/<nnn>-<name>/review.md --session 2026-12-26-1 --folder "<subject>"
```

Put the two real results in, this attempt's review file, and `--assisted` for an attempt that `review` counts as assisted. A failed or assisted attempt is recorded too. Then add `Recorded: <session id>` to that file. If `state.json` already has that file under `capstone.attempts`, do not record it again. Voided, or refused by the script: say why and add `Recorded: none`.

After a fail, say which joint broke and let them revise. A resubmission after being told is assisted and does not pass, so then offer a new problem.

Without Python or in chat-only mode: do it, record nothing (`Recorded: none`), and call the result practice.
