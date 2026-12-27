# Course home

`course/course.js` draws `<subject>/index.html`. Files, look and safety: `page-build.md`.

## Levels and dates

- `progress.js` sets `window.PROGRESS = {concepts: {<id>: {name, level, target, due, test_ready, test_wait, needs: [{id, level}], proof: [{kind, level, assisted, date, source}]}}, assignments: [{title, level, capstone, concepts, source}], capstone: {name, concepts, ready, passed, missing}}`. `assignments` are the open ones. The file, or any part, may be missing, and home must not fail. Without the file, Progress says "Not assessed" for every concept, and Exercises, Assignments and Tests show their empty sentence.

## Look

Levels are in words: no percentage, points or streak. The home has one accent: the first lesson's, kept as `accent` in `data.js`. It is up to 60rem wide, laid out by the width of its container, so that the 390px check is real. Name a concept from `PROGRESS`, else `COURSE`, else its id. The plan is every concept in the groups except those in the group named exactly `Set aside`.

**Header,** black: course name, goal, a bar of Y segments, X filled from the left, with "X of Y topics at target" (Y counts the plan), then `next.text` with its button to `next.href`, and beside it a quiet "Copy for chat" button that copies `next.say`. The main button says "Start" while no concept has proof, otherwise "Continue". With no `next.href`, the copy button is the main one and there is no link button. The header uses the dark-mode tone of the accent, a white main button and an outlined copy button, and in dark mode a line border. No bar or count when Y is 0 or `PROGRESS` is missing.

**Due strip,** right under the header, filled with the accent: the count, as in "4 due for review:", the names of the three due longest, with more than three due "and M more", and a "Copy for chat" button that copies `Continue my AI Tutor lessons: give me my due reviews`. It and its count cover all of `PROGRESS`. Due means a `level` above 0 and `due` today or earlier by the learner's own date, never UTC. Nothing due: no strip.

**Tabs,** under the header and strip: Lessons (shown first), Exercises, Assignments, Tests and Progress, one panel at a time, the chosen one underlined in the accent. Real tabs: `tablist`, `tab`, `tabpanel`, arrow keys. Beside a name, its number of lessons or items when above 0; none for Progress. On a phone the tabs wrap, or scroll sideways with one partly in view; the page never does. Link the glossary below the panels.

**Rows.** Each panel is a plain list, lines between rows: a name, one quiet line under it, and at most one thing at the right (on Progress the pips, with "Due" before them). No boxes, no pictures.

**Lessons** shows the plan under its group names, no heading without rows. Each lesson: linked name, `can` as the quiet line, and its minutes; the one `next.href` opens has an accent line at its left. A concept without a lesson and not at `target`: quiet name, and "Skipped" if `skipped`, "After <names>" from `needs`, else "Not written yet".

**Exercises and Assignments** list under "Passed" each proof entry of that kind, newest first: the concept's name linked to `source` (a path from the subject folder), then "Level <n>" unless `level` is null, the date, and "with help" if `assisted`; a tick at the right. Assignments first lists under "Open" each of `assignments`: its `title` linked to `source`, with "Capstone" if `capstone`, else "Level <n>" unless `level` is null. A tab with nothing to list says in one sentence when its work comes.

**Tests.** Under "Next", each concept in the plan, with a lesson or `skipped`, that is `test_ready` and has no `needs`: its name, "Level <level + 1> test" (at level 0, unless `skipped`, "Level 1 test, after the lesson"; with `test_wait`, add "in a new chat"), and a "Copy for chat" button that copies `Continue my AI Tutor lessons: I'm ready for the level <n> test on <name>`. Then "Passed", as above, for tests. With neither, one sentence.

**Progress.** Every concept under its group, `Set aside` too. At the right, when due an accent pill, "Due", then four pips filled to `level`, a ring on the `target` pip. The quiet line says "Level 2, target 3", or at or above target "At target, level 2", and links the latest proof of a kind that has no tab, unless a `test` follows it in `proof` (oldest first): "Placed at level 2, 10 Dec" for diagnostic, else such as "Recall passed, 10 Dec". Quiet and without pips, "Due" still shown: a `Set aside` concept, "Not in your plan", and one that `PROGRESS` lacks, "Not assessed".

When `PROGRESS.capstone` exists, Progress has it after all groups, under the heading "Capstone": its name, and "Passed", "Ready" or "Needs: <names>" (those in `missing`). It is not in Y.

**Glossary.** `glossary.html` is a plain list of terms and meanings, drawn by `course.js`.

If copying is blocked, show the text, selected.

## Check mode

With `#check`, the home draws itself as it is, then puts its first concept in the plan, in memory, in each state (at target, below it, test ready, due, locked without a lesson, not written, not in `PROGRESS`), adding or removing its lesson as a state needs, with an open and a passed assignment, then with nothing due. It holds the expected words itself, not taken from the code that draws them. It replaces the clipboard, then redraws the real page. It writes `ok` or these faults to `document.documentElement.dataset.check`:

- a script error, also one in `data.js` or `progress.js`, which load before `course.js`: a small collector script in `<head>` catches it (a missing `progress.js` is no fault);
- a state without its words;
- a strip when nothing is due, or none when something is;
- a tab that does not show its own panel alone, by click and by arrow key;
- a copy button that yields other text;
- a main button whose `href` is not `next.href`;
- sideways scrolling with `<body>` 390px wide.

Only when `course.js`, `style.css` or `index.html` changed, run it on `file://<subject>/index.html#check` in the lesson check's command, with a third screenshot, without `#check`.

## Older courses and files

- An older course keeps levels in `data.js`. Once `progress.js` exists, the next time you change the course, or a level changes, make `index.html` in the subject folder load it (not old lessons) and `course.js` take levels, targets and dates from it, then remove them from `data.js`, and add Check mode (above) at the same time. At the same moment, an `accent` that is one colour becomes the pair `[light tone, dark tone]`. Until then, keep them current there, from the script's output or `state.json`, never guessed. The new look above comes only after their yes, and until then Check mode looks only for script errors and sideways scrolling. When you add `progress.js`, offer the new look once, in one line, never beside another ask. Yes: redraw `index.html`, `course.js` and `style.css` by this file, bring `data.js` to the form in `page-build.md` and run the full check. No: keep the look and write that under `## Preferences` in `profile.md`, so that it is not asked again.
- Ask before replacing an `index.html` in the subject folder that you did not make.
