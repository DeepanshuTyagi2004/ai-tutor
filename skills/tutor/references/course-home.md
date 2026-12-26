# Course home

`course/course.js` draws `<subject>/index.html`. See `page-build.md` for files, look and safety.

## Levels and dates

- `progress.js` sets `window.PROGRESS = {concepts: {<id>: {name, level, target, due, test_ready, needs: [{id, level}], proof: [{kind, level, assisted, date, source}]}}, capstone: {name, concepts, ready, passed, missing}}`. Home takes levels, targets and due dates from it. The file, or a concept in it, may be missing: home shows "Not assessed" and must not fail.

## Look

Say levels in words: no percentage, points or streak. The home, drawings included, has one accent: the first lesson's, kept as `accent` in `data.js`.

**Header,** black: course name, goal, a bar of Y segments, X filled from the left, with "X of Y concepts at target · N due", then `next.text` with its button to `next.href`, and beside that button a quiet one that copies `next.say`. With no `next.href`, there is no link button and the copy button is the main one. Y is every concept in the groups except Set aside. The black header uses the dark-mode tone of the accent; its main button is white and the copy button outlined. In dark mode, where the page is black too, the header has a line border. When Y is 0, or `PROGRESS` is missing: no bar and no counts.

**Due strip,** right under the header, in the accent: the names of the three due longest, with more than three due "and M more", and a button that copies `Continue my AI Tutor lessons: give me my due reviews`. It, and N in the header, cover all of `PROGRESS`, also what no group lists. Due means a `level` above 0 and `due` today or earlier by the learner's own date, never UTC. Nothing due: no strip.

**Cards.** Every roadmap concept, in named groups. Without a lesson, unless mastered or set aside, it says "No lesson yet" in quiet text. A card has its title, one line on what they will be able to do, and its state, the first that applies:

- **Set aside** (in the group named exactly `Set aside`): quiet text, no pips.
- **Not assessed** (`PROGRESS` lacks it): says so.
- **Mastered** (`level` at or above `target`): solid accent border, tick, "At target", no pips.
- **Locked** (`needs` not empty): dashed border, "Needs: <name> level <n>" for each, naming each from `PROGRESS`, else `COURSE`, else its id.
- **In progress or ready** (the rest): solid border, four pips filled to `level`, a ring on the `target` pip, and in words, "Level 2, target 3".

Any card that is due also has an accent pill, "Due".

**Capstone.** When `PROGRESS.capstone` exists, one wide card after the groups: its name, the concepts it joins, and "Passed", "Ready" or "Needs: <names>" (those in `missing`). It is not in Y.

**Proof.** A card with a lesson or `proof` entries has a button. The button always opens a list; so does a click elsewhere on the card body, but not on the title or a link in the list, or while text is selected. The list has all its lessons, then each entry of `proof`, every one a pass, with its date, "with help" if `assisted`, linked to `source` (a path from the subject folder). In words: "Level <n> <kind>" ("Level 2 test"), without the level when `level` is null, for recall, exercise, assignment, defence and test; diagnostic is "Placed at level 2", review "Review passed". A lesson and no entries: "Nothing recorded yet." The title links straight to the first lesson, if there is one.

**Drawings.** Only a card whose lesson exists has one, as drawing costs the learner's plan: the first lesson's `drawing`, large, in a panel across the top of the card, at most 380px wide and centred, so that its labels stay a normal size. The home's CSS sets the `--accent` and `--page` it uses.

**Layout.** The home is up to 76rem wide and is laid out by the width of its container, so that the 390px check is a real one. Columns in each group: 1 to 3 cards, that many; 4, two; more, three. Cards in a group have equal width, also in a shorter last row; a lone card keeps the text width (44rem). An open card does not stretch its neighbours. At least 3rem above every group heading. Link the glossary at the end.

**Glossary.** `glossary.html` is a plain list of terms and meanings, drawn by `course.js`.

If copying is blocked, show the text, selected.

## Check mode

With `#check`, the home draws itself as it is, then puts its first concept not set aside, in memory, in each state (at target, in progress, locked, due, not in `PROGRESS`), then with nothing due. It holds the expected state words itself, not taken from the code that draws them: At target, Not assessed, Set aside, No lesson yet, Needs:, "Level <n>, target <m>" and "Due". It closes the card between the click test and the button test, or a dead button passes. It replaces the clipboard meanwhile and redraws the real page afterwards. It writes `ok` or the faults to `document.documentElement.dataset.check`. Faults are:

- a script error, also one in `data.js` or `progress.js`, which load before `course.js`: a small collector script in `<head>` catches it (a missing `progress.js` is no fault);
- a state without its words;
- a strip when nothing is due, or none when something is;
- a card with a button that does not open by click, or by focusing the button and activating it;
- a copy button that yields other text;
- a main button that leads nowhere;
- sideways scrolling with `<body>` 390px wide.

Only when `course.js`, `style.css` or `index.html` changed, run it on `file://<subject>/index.html#check` in the lesson check's command, with a third screenshot, of the home without `#check`.

## Older courses and files

- An older course keeps levels in `data.js`. Once `progress.js` exists, the next time you change the course, or a level changes, make `index.html` in the subject folder load it (not old lessons) and `course.js` take levels, targets and dates from it, then remove them from `data.js`, and add Check mode (above) at the same time. The new look above comes only after their yes. At the same moment, an `accent` that is one colour becomes the pair `[light tone, dark tone]`. Until then, keep them current there, from the script's output or `state.json`, never guessed.
- Ask before replacing an `index.html` in the subject folder that you did not make.
