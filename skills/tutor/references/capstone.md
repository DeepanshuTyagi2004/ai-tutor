# Capstone

One optional task from their goal that no single concept can do alone. It changes no level or review date and blocks nothing. Never call it a level or a promise about a job.

## Waiting results

If `## Capstone` in `roadmap.md` has a `Waiting` line and the output names this file, first record the review it names (below) without grading again. Change its `Recorded: waiting` to `Recorded: <session id>`, remove the `Waiting` line and tell them.

## Offer it

The output of `status` or `promote` names this file when the capstone is ready and not passed. If `## Capstone` in `roadmap.md` has an `Offered` or `Declined` line, do not offer it unless they ask. Otherwise offer it once, in one line, as optional, after step 4 of Resume (`tutor`) and never beside another ask, and add `- Offered <YYYY-MM-DD>` under that heading. A no changes that line to `- Declined <YYYY-MM-DD>`. From `ai-tutor:progress`, which only reports, never offer or record.

## Set it

If `warnings` from the status, or `problems` from `validate`, name the capstone, it is damaged, not unset: tell them, do not set it, change nothing in it, and go on teaching.

`## Capstone` holds its name and the concepts it joins, two or more, all in the numbered list. Set it right after the roadmap is approved, if it has that heading. An older or adopted course with none set: set it on finding that, first agreeing the joined concepts with them if the roadmap does not name them. `T` and the session are as in `state.md`; write the name yourself, with only letters, digits, spaces and hyphens.

```text
T capstone set "<name>" --concepts <concept> <concept> --session 2026-12-26-1 --folder "<subject>"
```

A named concept that is set aside or dropped still counts when it is at its target, as they have shown it. Below target it stays missing until they bring it back. While there is no attempt, replace the capstone after a yes: run the command again, update `## Capstone` and remove any old `Offered`, `Declined` or `Waiting` line. After an attempt it cannot be replaced, so tell them.

In a course with pages whose home does not show the capstone, add it (`course-home.md`); a home with the old look gets it only after their yes to the new one.

## The brief

While `missing` lists concepts, say which are below target and write no brief. Otherwise it is an assignment (`ai-tutor:assign`) with `Capstone: yes` in place of `Level` and `Variant`, whose choice of concepts and levels does not apply:

- one problem from their goal, using all the named concepts (when `roadmap.md` defines `## Course project` and it still fits their current goal, integrate its milestones into the finished project; otherwise use a standalone problem from their goal and named concepts);
- five to seven requirements. A joining one is marked with every concept it joins: `[<concept id>, <concept id>]`. Every named concept is marked on at least one, and at least one **cannot be met by any single concept**;
- as mastery requirement, the two passes below, and that no level changes.

`rubric.md` says `Level: capstone`, and the row of a joining requirement names all its concepts. Help and voiding as in any assignment.

## Grade it

`ai-tutor:review` grades it by the rubric and rules of `grading.md`, with two results in place of one per concept:

- **Integration:** `pass` when every joining requirement meets and no other fails; otherwise `partial` if any criterion met, else `fail`.
- **Defence:** ask at least two questions about how the parts affect each other: what in one part changes when another does, and what breaks first. They count as the questions of `review` step 4 for the concepts they join; a concept in neither still gets one. `pass` when they answer these correctly without help; otherwise `partial` if one was, else `fail`.

## Record it

Never `evidence add` or `promote` for it. Save the whole review, then:

```text
T capstone record --integration pass --defence partial --source assignments/<nnn>-<name>/review.md --session 2026-12-26-1 --folder "<subject>"
```

Put the two real results in, this attempt's review file, and `--assisted` for an attempt that `review` counts as assisted. A failed or assisted attempt is recorded too. Then add `Recorded: <session id>` to that file and, in a course with pages, run `T home --folder "<subject>"`. If `state.json` already has that file under `capstone.attempts`, as after an interrupted review, record nothing and only add the missing line.

If the script refuses:

- A mistake in the command: correct it and run it again.
- Not ready any more (a review failed or a target rose since the brief): keep the final ratings, write `Recorded: waiting`, add `- Waiting <YYYY-MM-DD>: <review file>` under `## Capstone` in `roadmap.md` and tell them what is missing.
- Already passed: say so and write `Recorded: none`, as for a voided attempt.

After either `Recorded:` line, too, run `T home` in a course with pages.

A `## Correction` that makes both results `pass`: run `capstone record` once more with the same file and the same `--assisted` status, never `evidence add`, even though the file is already under `attempts`. Then treat it as any pass.

After a fail, say which joint broke. Before they start on a revision, say that it is practice and cannot pass, and offer a new problem.

Without Python or in chat-only mode, give it at any time, as it is only practice: record nothing (`Recorded: none`) and call the result practice.
