# Course home

The home page, `<subject>/index.html`, drawn by `course/course.js`. `page-build.md` holds its files, look, safety and lesson check.

## Levels and dates

- `progress.js` sets `window.PROGRESS = {concepts: {<id>: {name, level, target, due, test_ready, needs: [{id, level}], proof: [{kind, level, assisted, date, source}]}}}`. Home takes levels, targets and due dates from it, and shows "not assessed" where it, or the concept, is missing. `progress.js` may not exist: home must not fail without it.

## Look

Say levels in words: no percentage, points or streak. The home has one accent for the course.

**Header,** black: the course name, the goal, a bar with one segment for each of Y concepts, filled for the X at target, with "X of Y concepts at target · N due", then `next.text` with its button to `next.href`, and beside it a quiet button that copies `next.say`. Y is every concept in the groups except Set aside. No bar when Y is 0.

**Due strip,** right under the header, inverted or in the accent so that it stands out: the names of the three due longest, then "and N more", and a button that copies "Give me my due reviews". It covers everything in `PROGRESS`, also what no group lists, and so does N in the header. Due means a `level` above 0 and `due` today or earlier by the learner's own date, never UTC. Nothing due: no strip.

**Cards.** Every concept of the roadmap, in named groups, also one without a lesson yet, marked "Later". A card has its title, one line on what they will be able to do, and its state, the first that applies:

- **Set aside** (in the group of that name): quiet text, no pips.
- **Not assessed** (`PROGRESS` lacks it): says so.
- **Mastered** (`level` at or above `target`): solid accent border, tick, "At target".
- **Locked** (`needs` not empty): dashed border, "Needs: <name> level <n>" for each, with the names from `PROGRESS`.
- **In progress or ready** (the rest): solid border, four pips filled to `level` with `target` marked, and in words, "Level 2, target 3".

Any card that is due also has an accent pill, "Due".

**Proof.** A button on the card, or a click anywhere else on it, opens a short list: the lesson, then each entry of `proof` in words with its date, "with help" if `assisted`, linked to `source` (a path from the subject folder). No entries: "Nothing recorded yet." The title links straight to the lesson, if there is one.

**Drawings.** Only a card whose lesson exists has one, as drawing costs the learner's plan: a line drawing made for that concept, large, in its lesson's accent and tint, in a panel across the top of the card.

**Layout.** Cards have equal width and fill the row. Choose the columns so that rows are as full as the count allows (four cards: two and two); a shorter last row keeps the same card width. At least 3rem above every group heading. A link to the glossary at the end.

If copying is blocked, show the text, selected.

## Check mode

With `#check`, the home draws itself as it is, then with the first concept that is not set aside put in memory in each state (at target, in progress, locked, due, not in `PROGRESS`), then with nothing due. It writes `ok` or the faults to `document.documentElement.dataset.check`. Faults are:

- a script error;
- a state without its words;
- a strip when nothing is due, or none when something is;
- a card that does not open by click and by keyboard;
- a copy button that yields other text;
- sideways scrolling with `<body>` 390px wide.

Run it in the lesson check's command, on `file://<subject>/index.html#check`, only when `course.js`, `style.css` or `index.html` changed.

## Older courses and files

- An older course keeps levels in `data.js`. Once `progress.js` exists, the next time you change the course, or a level changes, make its pages load it and `course.js` take levels, targets and dates from it, then remove them from `data.js`. Until then, keep them current there, from the script's output or `state.json`, never guessed.
- Ask before replacing an `index.html` in the subject folder that you did not make.
