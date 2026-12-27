# Changing the plan

Check once after each lesson, before the next new concept: when they paste its points, say they are done or ask what is next. Not after other messages or during an open level test. Then add `- Checked: <lesson>` under `## Plan changes` in `roadmap.md`; check that lesson again only if new points for it arrive.

Use what you have already read and seen: pasted points, hints used, evidence and reviews, misconceptions, level test results, and the deadline and weekly time in `profile.md`. If they pasted nothing and nothing else shows how the lesson went, ask one short question, what felt easy or hard, and do not guess. Page answers are practice: they can support a proposal, never a level.

A **miss** is a wrong first choice, a doubt that shows they have it wrong, a hint after the first or "just tell me", or a partial or fail record or review. Several on one question are one miss: a `sure` wrong choice and the misconception recorded from it are one. When a further miss comes on a `seen once` misconception, `misconception resolve` that text and `misconception add` it without the ending (`state.md`). A right first choice marked `guessing` does not count toward marking a lesson `skim`. A `WARM-UP` answer counts for its own concept only, not among the first choices or misses of the lesson's concept. Propose a change only for one of these:

| You see | Propose |
|---|---|
| Work left is over a quarter more than the time left | Lower targets, skim known items, or move optional items to `## Set aside` |
| Two misses on one idea, an unresolved misconception (one whose text ends `seen once` needs a further miss first), or a failed level test | A short extra lesson on it; or, if the cause is a concept still to come, move that one earlier |
| They used two or more ideas of a coming concept correctly without help and missed none. For the next part: at least four right first choices, no doubt or hint | Mark that lesson **skim** (never skip it) and offer the level test |
| Two doubts that go past the target, or a changed goal | Another target, or other concepts |

- **Time:** time left is the weeks to the deadline times the weekly hours. Count roughly 2 hours for each numbered concept below target not taught yet, and 1 for each already taught or marked `skim` (or their own pace from session notes); later areas come on top. Call both rough ("about 30 hours of work, about 8 left") and give no finish date. No deadline: no time check. No weekly hours, or a date that has passed: ask once.
- **One proposal** at a time, in one or two plain sentences, with the reason: "You missed status codes twice, so I'd add a short lesson on them. Shall I?" For a skim proposal, state plainly that it will be skimmed quickly (definition, terms, simple explanation, example) and they can ask for deep anytime. Take the highest matching row not declined. If none applies, say nothing about the plan.
- **Never skip an in-goal concept.** Prerequisites stay before what needs them and are never skipped or postponed: mark them `skim` at most, leaving no term out.
- **The test:** their yes to a proposal that offers it is asking for it (`ai-tutor:exam`). Skimming a lesson raises no level. If they ask to go deep on a skimmed concept, remove its `Skim lesson` line, inline `- skim -` tag, and `skimmed` (or legacy `skipped: true`) mark, and teach the full lesson. After a failed test on a skimmed concept, ask once whether to switch it to the full lesson; after a yes, remove those same markers and teach the full lesson.

Change nothing without a clear yes (except switching a skimmed concept to full when the learner asks to go deep). Then save it in `roadmap.md`, with any new `##` heading below the numbered list:

- Order: move the numbered lines.
- A concept not in the course yet: add it to its specialist first (`ai-tutor:specialist`), then add its numbered line and run `roadmap apply` (`state.md`).
- Target: change the line, and run `concept set-target` (`state.md`).
- Postpone or drop an off-goal concept: move the line, or later area, to `## Set aside` with which and why. Keep at least one numbered line. For a concept under `## Capstone`, read `capstone.md`.
- **Skim a lesson:** keep the numbered line with `- skim -` and add ``- Skim lesson: `concept` - <what they showed>`` under `## Plan changes`. Still build a compact skim lesson (`teaching.md`, `pages.md`) — never zero coverage. Its next step after the skim is practice or its level test, offered even at level 0, up to its target. Treat any older `Skip lesson` line the same way.
- Extra lesson: under `## Plan changes`, ``- Extra: `concept` - <idea>``. Remove the line once made. It comes before the next new concept; when they later use the idea without help, run `misconception resolve` (`state.md`). Treat any older `Shorten:` line as `Skim lesson`.
- A no: ``- Declined <YYYY-MM-DD>: <change> - <reason>`` under `## Plan changes`. Do not propose it again without something new since that date.

Also update the session note and `course/data.js` (`page-build.md`, Files): next step, order, `Set aside`, and `skimmed: true` on a skimmed concept (keep `skipped: true` readable as `skimmed` in older courses). Without Python, edit `roadmap.md` the same way and run no command. In chat-only mode, keep this in the chat and progress summary.
