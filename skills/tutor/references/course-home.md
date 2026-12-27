# Course home

`course/course.js` draws `<subject>/index.html` and `<subject>/glossary.html`. See `page-build.md` for files, look and safety.

## Levels and dates

- `progress.js` sets `window.PROGRESS = {concepts: {<id>: {name, level, target, due, test_ready, test_wait, needs: [{id, level}], proof: [{kind, level, assisted, date, source}]}}, assignments: [{title, level, capstone, concepts, source}], capstone: {name, concepts, ready, passed, missing}}`. `assignments` are open ones. Any part may be missing; home must not fail. Without the file, Progress says "Not assessed" for every concept, and Exercises, Assignments and Tests show their empty sentence.

## Look

Levels are in words: no percentage, points or streak. One accent from `accent` in `data.js`. Up to 60rem wide, container-width layout so 390px check is real. Name a concept from `PROGRESS`, else `COURSE`, else its id. The plan is every concept in the groups except the group named exactly `Set aside`. Treat legacy `skipped: true` the same as `skimmed: true`.

**Header,** black: course name, goal, bar of Y segments (X filled from left) with "X of Y topics at target" (Y counts the plan), `next.text` with its button to `next.href`, and a quiet "Copy for chat" button copying `next.say`. Main button says "Start" while no concept has proof, else "Continue". With no `next.href`, copy button is main with no link button. Dark-mode accent tone, white main button, outlined copy button, thin border in dark mode. No bar/count when Y is 0 or `PROGRESS` is missing.

**Due strip,** under the header, filled with the accent: count ("4 due for review:"), names of three due longest (with more, "and M more"), and "Copy for chat" copying `Continue my AI Tutor lessons: give me my due reviews`. Covers all of `PROGRESS`. Due means `level > 0` and `due` today or earlier by the learner's own date, never UTC. Nothing due: no strip.

**Tabs,** under header and strip: Lessons (first), Exercises, Assignments, Tests and Progress, one panel at a time, chosen underlined in accent. Real tabs: `tablist`, `tab`, `tabpanel`, arrow keys. Show item count beside each tab name when > 0 (none for Progress). On phone tabs wrap or scroll inside the tablist; the page never scrolls sideways. Link the glossary below the panels.

**Rows.** Plain list, thin lines between rows: name, one quiet line under it, at most one item at right (on Progress, pips with "Due" before them). No boxes, no pictures.

**Lessons** lists the plan under its group names (no heading without rows). Each lesson: linked name, `can` as quiet line, minutes, and a quiet `Skim` label when `mode === "skim"` or `skimmed`; the `next.href` row gets a left accent line. A concept without a lesson that is `skimmed` or not at `target`: quiet name, and "Skim (not written yet)" if `skimmed`, "After <names>" from `needs`, else "Not written yet".

**Exercises and Assignments** list under "Passed" each proof entry of that kind, newest first: concept name linked to `source` (relative to subject folder), "Level <n>" unless `level` is null, date, and "with help" if `assisted`; tick at right. Assignments first lists under "Open" each of `assignments`: `title` linked to `source`, "Capstone" if `capstone`, else "Level <n>" unless `level` is null. Empty tab: one sentence saying when its work comes.

**Tests.** Under "Next", each concept in the plan (with a lesson or `skimmed`) that is `test_ready`, has no `needs`, and is below `target`: name, "Level <level + 1> test" (at level 0, unless `skimmed`, "Level 1 test, after the lesson"; with `test_wait`, add "in a new chat"), and "Copy for chat" copying `Continue my AI Tutor lessons: I'm ready for the level <n> test on <name>`. Then "Passed", as above, for tests. With neither, one sentence.

**Progress.** Every concept under its group, `Set aside` too. Right side: accent pill "Due" when due, then four pips filled to `level`, ring on `target`. Quiet line: "Level 2, target 3", or "At target, level 2", adding "· Skim planned" when `skimmed` has no lesson/recap yet, or "· Skimmed" once the recap is completed (ask to go deep anytime). Link latest proof of a kind without a tab unless a `test` follows it in `proof`: "Placed at level 2, 10 Dec" for diagnostic, else e.g. "Recall passed, 10 Dec". Quiet without pips ("Due" still shown): `Set aside` says "Not in your plan"; missing from `PROGRESS` says "Not assessed".

When `PROGRESS.capstone` exists, show heading "Capstone" after all groups: name and "Passed", "Ready", or "Needs: <names>" (`missing`). Not counted in Y.

**Glossary.** `glossary.html` is a clean, searchable (optional) list drawn by `course.js`. Never show bare meanings alone. For each entry render: **Term**, **Definition** (required; falls back to legacy `meaning`), **Key terms** (`terms`, if present), **Explanation** (plain how/why), **Example** (concrete values), and optional **Not / vs.** (`contrast`).

If copying is blocked, show selectable text.

## Check mode

With `#check`, the home draws itself, then puts its first plan concept in memory through each state (at target, below it, test ready, due, locked without a lesson, skimmed without a lesson, not written, not in `PROGRESS`), with an open and passed assignment, then nothing due, plus checks glossary entries if present. It checks expected words itself, replaces clipboard, and redraws the real page. Write `ok` or faults to `document.documentElement.dataset.check`:

- script error (including `data.js` or `progress.js`, via collector in `<head>`; missing `progress.js` is fine);
- any state without its expected words;
- due strip shown when nothing is due, or absent when something is;
- tab failing to show its own panel alone by click or arrow key;
- copy button producing wrong text;
- main button `href` mismatching `next.href`;
- sideways scrolling with `<body>` 390px wide.

Run on `file://<subject>/index.html#check` only when `course.js`, `style.css` or `index.html` changed, with a third screenshot without `#check`.

## Older courses and files

- Older courses keep levels in `data.js`. Once `progress.js` exists, next time you change the course or a level, make subject `index.html` load it, have `course.js` read levels/targets/dates from it, remove them from `data.js`, turn `accent` into `[light, dark]`, treat `skipped: true` as `skimmed: true`, keep `{term, meaning}` readable, and add Check mode. Offer the new look once in one line; yes redraws per this file, no saves that under `## Preferences` in `profile.md`.
- Ask before replacing an `index.html` you did not make.
