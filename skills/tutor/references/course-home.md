# Course home

The home page, `<subject>/index.html`, drawn by `course/course.js`. `page-build.md` holds its files, look, safety and check.

## Levels and dates

- `progress.js` sets `window.PROGRESS = {concepts: {<id>: {name, level, target, due, test_ready, needs: [{id, level}], proof: [{kind, level, assisted, date, source}]}}}`. Home takes levels, targets and due dates from it, and shows "not assessed" where it, or the concept, is missing. `progress.js` may not exist: home must not fail without it. A date is due from that day on, by the learner's local date, not UTC.

## Look

A black panel with the course name, the goal, and one next step with its button. Then every concept of the roadmap in named groups, also those whose lesson does not exist yet, as cards that fill the row: a line drawing made for that concept, large, in the accent and tint its lesson has or will have, in a panel across the top of the card, then title, one line on what they will be able to do, and the level. A card without a lesson yet is the same card, marked "Later". Cards have equal width. Choose the columns so that rows are as full as the count allows (four cards: two and two); a shorter last row keeps the same card width. At least 3rem above every group heading. Then what is due, and links to the glossary.

## Older courses and files

- An older course keeps levels in `data.js`. Once `progress.js` exists, the next time you change the course, or a level changes, make its pages load it and `course.js` take levels, targets and dates from it, then remove them from `data.js`. Until then, keep them current there, from the script's output or `state.json`, never guessed.
- Ask before replacing an `index.html` in the subject folder that you did not make.
