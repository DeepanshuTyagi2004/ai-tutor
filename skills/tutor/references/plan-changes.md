# Changing the plan

Check once after each lesson, before the next new concept: when they paste its points, say they are done or ask what is next. Not after other messages or during an open level test. Then add `- Checked: <lesson>` under `## Plan changes` in `roadmap.md`; check that lesson again only if new points for it arrive.

Use what you have already read and seen: pasted points, hints used, evidence and reviews, misconceptions, level test results, and the deadline and weekly time in `profile.md`. If they pasted nothing and nothing else shows how the lesson went, ask one short question, what felt easy or hard, and do not guess. Page answers are practice: they can support a proposal, never a level.

A **miss** is a wrong first choice, a doubt that shows they have it wrong, a hint after the first or "just tell me", or a partial or fail record or review. Several on one question are one miss: a `sure` wrong choice and the misconception recorded from it are one. When a further miss comes on a `seen once` misconception, `misconception resolve` that text and `misconception add` it without the ending (`state.md`). A right first choice marked `guessing` does not count toward skipping. A `WARM-UP` answer counts for its own concept only, not among the first choices or misses of the lesson's concept. Propose a change only for one of these:

| You see | Propose |
|---|---|
| Work left is over a quarter more than the time left | Lower targets, or postpone or drop what the goal needs least |
| Two misses on one idea, an unresolved misconception (one whose text ends `seen once` needs a further miss first), or a failed level test | A short extra lesson on it; or, if the cause is a concept still to come, move that one earlier |
| They have used two or more ideas of a coming concept correctly without help, and missed none. For the next part of this concept: at least four first choices, all right, with no doubt or hint | Skip or shorten that lesson, and offer the level test |
| Two doubts that go past the target, or a changed goal | Another target, or other concepts |

- **Time:** time left is the weeks to the deadline times the weekly hours. For work left, count about 2 hours for each numbered concept below target that you have not taught and 1 for each you have or whose lesson is skipped, or their own pace if the session notes show it; later areas come on top. Call both rough ("about 30 hours of work, about 8 left") and give no finish date. No deadline: no time check. No weekly hours, or a date that has passed: ask once.
- **One proposal** at a time, in one or two plain sentences, the change and why: "You missed status codes twice, so I'd add a short lesson on them. Shall I?" One reason may move several concepts. If more than one row applies, take the highest one not declined. If none does, say nothing about the plan.
- **Prerequisites** stay before what needs them. A concept that a kept one requires is never skipped or postponed: shorten it. Shortening gives each term they have shown one quick question and leaves none out.
- **The test:** their yes to a proposal that offers it is asking for it (`ai-tutor:exam`). Skipping a lesson raises no level. Once they have failed a test of a skipped one, remove its `Skip lesson` line and `skipped` mark, and offer the lesson.

Change nothing without a clear yes. Then save it in `roadmap.md`, with any new `## ` heading below the numbered list:

- Order: move the numbered lines.
- A concept that is not in the course yet: if no specialist lists it, add it there first (`ai-tutor:specialist`). Then add its numbered line and run `roadmap apply` (`state.md`), or it is never offered.
- Target: change the line, and run `concept set-target` (`state.md`).
- Postpone or drop a concept: move the line, or the later area's name, to `## Set aside`, with which of the two, and why. Keep at least one numbered line. A concept named under `## Capstone`: read `capstone.md`.
- Skip a lesson: the numbered line stays, and under `## Plan changes` goes ``- Skip lesson: `concept` - <what they showed>``. Make no lesson for that concept. Its next step is practice or its level test, offered even at level 0, up to its target.
- Extra or shorter lesson: under `## Plan changes`, ``- Extra: `concept` - <idea>`` or ``- Shorten: `concept` - <what they showed>``. Remove the line once that lesson is made. An extra one comes before the next new concept. After it, its misconception counts again only with a new miss. When they later use the idea correctly without help, run `misconception resolve` (`state.md`).
- A no: ``- Declined <YYYY-MM-DD>: <change> - <reason>`` under `## Plan changes`. Do not propose it again without something new since that date: another miss or correct use, or for time a new date or hours, or a gap that grew by another quarter.

Also put the new next step in the session note. If the course has pages, update `course/data.js` (`page-build.md`, Files): the next step, order, a group named Set aside, and `skipped: true` on a concept whose lesson is skipped. If `course.js` has the tabs but does not handle `skipped`, bring its home part up to `course-home.md` first. Without Python, edit `roadmap.md` the same way and run no command. In chat-only mode, keep all of this in the chat and in any progress summary.
