# Mastery, engagement and the course home: design for 0.4.0

Status: phases approved by the owner on 2026-12-26, with the "rules only" approach below. It changes parts of `2026-12-25-ai-tutor-design.md` and `2026-12-26-agent-pages-design.md`; what it does not mention stays. `2026-12-26-connected-lessons-design.md` stays parked.

## Why

Learners can pass concepts one at a time without showing that they can combine them, a lesson can leave something out without anyone noticing, and the course home does not show momentum. The owner wants these closed without learners spending a large part of their plan on setup or a lesson.

## Goals

- A lesson that omits something needed at the target level is caught before the learner gets it.
- A learner can prove that they combine concepts.
- Lessons make the learner recall, judge their own certainty and see what changed.
- The course home shows progress, what is due, what is locked and why, and the proof behind each level.

## Not goals

- Streaks, points, badges or a finish date.
- Page code in the plugin.
- Anything on a page that changes a level.

## Approaches

1. **Ship one tested copy of the shared page code.** Saves about 10,000 output tokens on a first lesson (an estimate), at the price of an exception to "no page code ships". Recommended, not chosen.
2. **Ship only the course home.** Not chosen.
3. **Rules only.** Chosen by the owner. The learner's agent keeps writing all page code. Setup costs more than with 1, and each course can fail differently, so check mode has to find faults.

## Usage limits

- No new agent, and no new web page that is opened without being asked for.
- `tests/unit/test_usage_budget.py` caps the words read for a setup and first lesson at 14,236, the count in 0.3.5. New rules are paid for by shorter old ones.
- Setup and first lesson, and a second lesson, are measured live against 0.3.5 before release. The second lesson must not use more. The first should not; the owner accepted that it may, and the difference is reported in the README.
- Levels are no longer copied into page data by the agent (below).
- The home draws no pictures, as drawing costs the learner's plan.
- The fact checker's limits fall from 6 pages and 6 searches to 3 pages and 2 searches.

## Phase 1: the progress file

The script writes `course/progress.js` after each command that changes `state.json`, and on `home`, once there are concepts; a file it wrote earlier is brought up to date even with none left. Its first line is a comment that names the script; then `window.PROGRESS = {...};` with ASCII JSON:

- `concepts`: for each id, `name`, `level`, `target`, `due`, `test_ready`, `test_wait`, `needs` and `proof`. `test_wait` is true when a ready test must wait for a later session; the home then says "in a new chat", where its copied request works.
- `needs`: for a concept that is locked, the unmet prerequisites as `{"id", "level"}`, where `level` is 2 or the prerequisite's target if lower. Otherwise empty. Locked means below target, not started, with an unmet prerequisite, the rule `available` uses.
- `assignments`: the open ones, `{"title", "level", "capstone", "concepts", "source"}`, the title from the `# ` heading, read from the folders in `assignments/` with a `brief.md`, no `Voided:` line in `help.md`, and no latest `review*.md` that has both `## Final ratings` and a `Recorded:` line. The `home` command writes the file once a brief is saved, and again once a review is marked recorded or the assignment is voided. They are never in `state.json`.
- `proof`: passed records, oldest first, as `{"kind", "level", "assisted", "date", "source"}`. `level` is `null` for kinds without one. A passed due review has the kind `review`. A placement at level 0 is left out.

Rules:

- `state.json` stays the only record. The file is a copy and is never read back.
- It is written under the state lock, atomically, only when its content changes.
- A failure to write it never fails the command, which has already saved. The output then has `progress_warning`.
- A `progress.js` that does not start with the script's comment is not replaced. A `course` folder that leads outside the subject folder is not written to.
- Without Python there is no such file, and the home shows "not assessed".

`data.js` keeps what the agent writes: goal, next step, groups, lessons, glossary, what each concept lets them do, and which lessons were skipped. A skipped lesson leaves its concept in the plan, with its practice and tests. Levels, targets and dates leave it.

**Existing courses** keep their pages. When the agent next changes such a course, it adds `progress.js` and the home's check to the home page only, not old lessons, and lets `course.js` take levels from it. The new look is offered once, when `progress.js` is added, and waits for a yes; a no is kept in `profile.md`. Until then it updates `data.js` as before, and the home's check looks only for script errors and sideways scrolling. A home that has the tabs but does not use `test_wait` was drawn by earlier rules: `session new` then returns `course_home`, which asks the agent to correct it once. Only those courses pay for that text.

**Confidence.** A lesson question takes two clicks: an option, then *Guessing*, *Fairly sure* or *Sure*. The second click shows the feedback. Only the first answer asks for it. The copied block says it: `First: <option> (not right, sure).`

## Phase 2: the course home

Black, white, grey and one course accent. No shadows, no gradients.

The home is sorted by kind of work, in tabs. An earlier draft drew a card for each concept, with its state in the border and its proof inside; the owner found the cards confusing and chose tabs.

- **Header (black):** course name, goal, a segmented bar with "X of Y topics at target", the next step with its button, "Start" while no concept has proof and "Continue" after (with no page to open, the copy button is the main one), and a quiet "Copy for chat" button that copies `next.say`. Y counts the concepts in the roadmap groups except Set aside. The header gives no due count, which the strip has.
- **Due strip:** directly under the header, high contrast, with the count, the names and a button that copies "Continue my AI Tutor lessons: give me my due reviews". Absent when nothing is due. Due is worked out from `due` and the learner's local date, not UTC.
- **Tabs:** Lessons (first), Exercises, Assignments, Tests and Progress, one panel at a time, real tabs for keyboard and screen reader. Each panel is a plain list of rows: a name, one quiet line, at most one thing at the right. No boxes, no pictures: a learner looks for one kind of work, and a list is read at a glance.

| Tab | Rows |
|---|---|
| Lessons | The lessons in roadmap groups, without Set aside, the next one marked. A concept with no lesson and below target says "Skipped", "After <names>" or "Not written yet" |
| Exercises | Passed ones, linked to their records |
| Assignments | Open ones, linked to the brief, then passed ones |
| Tests | Level tests that can be taken now, each with a copy button (at level 0 marked "after the lesson", unless it was skipped), then passed ones |
| Progress | Every concept: four pips with the target marked, also said in words, "Due" (also on a set-aside one), and the proof of kinds with no tab until a later passed test. The capstone follows the groups under its own heading |

A concept at level 0 is never due. The strip and its count cover every due concept, also one set aside or in no group, as the chat offers those too.

- Copy buttons show the text to select when copying is blocked.
- Check mode covers the home page too.

## Phase 3: lessons

- **Warm-up.** From the second lesson on, one question before the opening, about 30 seconds. It sets an earlier concept against the new situation in everyday words, because the new term is not taught yet. It needs no picture, does not count towards progress and is not a due review.
- **Teach it back.** After the last part: explain it to a teammate in two sentences without a named word. The page points out a named word that was used. It can be skipped, is copied as `TEACH-BACK`, and is answered in the same turn as the other points. Practice, not evidence.
- **Sure and wrong** is a strong sign of a misconception: record it at once and add a short drill. It is one miss, not two, and the misconception row leads to an extra lesson only after a further miss. **Guessing and right** is not a correct use when deciding to skip a lesson.
- **Before and after.** The page builds the line from the learner's first answers, since the lesson is written before they answer: each question carries a short "now" line, and the page shows the one for the first question they missed. With none missed, it names the hardest question. It says "practised". After a passed level test the tutor says it in chat from saved records, with "proved". With no record of a start, it makes no contrast.
- **Coverage.** The same checker compares the lesson with the specialist file for one concept, at one target level: concepts, failure modes, interview depth. At most three gaps, by reasoning, with no page opened for them. The message to it names the concept, the target level, and which part of the concept this lesson is. This is the one learner setting it receives. The specialist can be wrong, so a gap is a claim to judge.

## Phase 4: capstone and scope

**Capstone.** `state.json` may have `capstone`: `name`, `concepts` (two or more, all known), `set` (session) and `attempts`. The schema number stays 1; older versions keep the key untouched. Commands: `capstone set <name> --concepts ... --session`, and `capstone record --integration <result> --defence <result> --source --session [--assisted]`.

- An attempt passes when integration and defence both pass and it is unassisted. The script works that out.
- It can be recorded only when every named concept is at its target.
- One pass per source, and a source keeps its assisted status. It may be set again until there is an attempt.
- It changes no level, blocks nothing and is offered once, when it becomes ready.
- The brief needs a requirement that no single concept can satisfy; the defence asks how the parts affect each other.
- `status` and `progress.js` say whether it is ready, passed, and what is missing.

**Scope.** With no job description or syllabus, the roadmap message has two lines: what was assumed, and what was left out. The learner may ask for a scope check. It compares the plan with at most one official page, and proposes what is missing. The approved scope is saved under `## Scope` in `roadmap.md`.

## Phase 5: evals

- Run `review-hidden-instructions`, `review-good-missing-detail`, `review-valid-alternative` and `exam-pass-level-up` once each, then repeat only the unstable. The scripted replies are widened first, so that a different fair defence question does not fail good work.
- `stability.py` gets `llm-engineering`: one strong, one flawed and one unusual but valid answer.
- `system-design` is run again once, after all rule changes; its saved result is from older rules.
- Every paid run is asked for first.

## Done when

- Unit and page tests pass on the CI systems.
- A course home built from the rules shows every state correctly, at 390px and wide.
- The usage comparison with 0.3.5 is reported.
