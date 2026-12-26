# Phase 2: Course Home Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The course home shows progress, what is due, what is locked and why, and the proof behind each level.

**Architecture:** Rules only. First, rules that a setup or lesson does not need move to files read only when needed, which makes room. The new `course-home.md` says what the home shows and how it is checked; the learner's agent writes the code. Everything about levels comes from `window.PROGRESS` (Phase 1), the rest from `window.COURSE`. Task 3 proves the rules by having a fresh agent build a home from them alone.

**Tech Stack:** Markdown rules, pytest, installed Chrome for the trial.

**Spec:** `docs/superpowers/specs/2026-12-26-mastery-and-dashboard-design.md`, Usage limits and Phase 2.

## Global Constraints

- No page code ships with the plugin.
- Pages work offline under the policy in `page-build.md`, Safety. No library or font from the internet.
- Black, white, grey and one accent. No shadows, no gradients.
- Words read for a setup and first lesson: at most 14,236 (`tests/unit/test_usage_budget.py`).
- A page never changes a level.
- Text contrast at least 4.5:1, works at 390px and wide, by keyboard, with visible focus. State is said in words, not only by colour.
- Do not touch `mockups/` except the folder Task 3 names, nor `2026-12-26-connected-lessons-design.md`. Make no paid run of `tests/scenarios/`.

## Review Focus

- A concept in a group that `PROGRESS` lacks: the card says "Not assessed", and the page does not stop.
- A tracked prerequisite that no group lists is due: it is still in the due strip.
- More than three are due: the three oldest are named, then "and N more".
- The learner is ahead of UTC and it is just after midnight: due follows their own date.
- Copying is blocked: the prompt is shown as selected text.

---

### Task 1: Read less for each lesson

**Files:**
- Create: `skills/tutor/references/plan-changes.md` (all of Changing the plan from `tutor/SKILL.md`), `skills/tutor/references/page-replies.md` (all of When they come back from `pages.md`), `skills/tutor/references/course-home.md` (the Course home paragraph of `page-build.md`, and what only the first build of the shared files needs, such as Existing courses)
- Modify: `skills/tutor/SKILL.md`, `pages.md`, `page-build.md`, and every file that points at a moved section
- Test: `tests/unit/test_usage_budget.py`

**Interfaces:**
- Produces: the three file names above, each with one row in the table of `tutor/SKILL.md` or `pages.md` that says when to read it.

- [ ] **Step 1: Extend the tests.** `course-home.md` joins the setup-and-lesson set, because a first lesson needs it. Add `test_a_later_lesson_reads_less`: the set without `onboard`, `specialist`, `specialist-format.md`, `safety.md`, `grading.md` and `course-home.md` has fewer words than the same files in 0.3.5, 10,736. Add `test_every_reference_is_pointed_at`: each file in `references/` is named in some `SKILL.md` or other reference. Add `test_named_references_exist`: each `` `name.md` `` that a skill names as a reference exists.
- [ ] **Step 2: Move the text unchanged,** apart from headings and relative paths. When to read: `plan-changes.md` after a lesson, before the next new concept, or when the learner asks to change the plan; `page-replies.md` when points are pasted; `course-home.md` with the first lesson, or to change the home or shared files. What a reader needs without opening the file stays: concepts under Set aside are never a next step, and points can change the plan.
- [ ] **Step 3:** `grep -rn "Changing the plan\|When they come back\|Course home" skills README.md docs/superpowers/specs`, and correct each pointer.
- [ ] **Step 4:** `.venv/bin/python -m pytest tests/unit -q`. Expected: all pass, about 900 words below the cap.
- [ ] **Step 5: Commit** `refactor: read plan changes, replies and home rules only when needed`.

### Task 2: The rules for the course home

**Files:**
- Modify: `skills/tutor/references/course-home.md`, `skills/tutor/references/page-build.md` (only a pointer, if one is missing), `skills/tutor/references/pages.md` (step 6, only what the home check changes), `README.md` (the line on the course home page)
- Create: `tests/unit/test_home_rules.py`

**Interfaces:**
- Consumes: `PROGRESS.concepts[id]` with `name, level, target, due, test_ready, needs, proof`; `COURSE` with `title, goal, next {text, say, href}, groups, concepts, lessons, glossary`.
- Produces: the check-mode contract Task 3 uses: `document.documentElement.dataset.check` is `ok` or the faults, on the home page too.

- [ ] **Step 1: Write the failing test** `test_the_home_rules_name_every_state`: `course-home.md` contains each of `At target`, `Needs:`, `Set aside`, `Not assessed`, `needs`, `proof`, `next.say`, `Give me my due reviews`, `own date`. It guards against a later shortening that drops one.
- [ ] **Step 2: Rewrite the look of the home in `course-home.md`.** Keep its rules on groups, equal card width, full rows, the space above headings and the glossary link. It must say:
  - **Header**, black: course name, goal, a segmented bar with "X of Y concepts at target · N due", the next step with its button, and beside it a quiet button that copies `next.say`. Y is every concept in the groups except Set aside. No bar when Y is 0.
  - **Due strip**, right under the header, inverted or in the accent so that it stands out: the names of the three due longest, then "and N more", and a button that copies "Give me my due reviews". It covers everything in `PROGRESS`, also what no group lists. Due means `due` is today or earlier by the learner's own date, never UTC. Nothing due: no strip.
  - **Card states**, by the first that applies: Set aside (in that group): quiet text, no pips. Mastered (`level` at or above `target`): solid accent border, tick, "At target". Locked (`needs` not empty): dashed border, "Needs: <name> level <n>". Otherwise in progress or ready: solid border, four pips filled to `level` with `target` marked, and the same in words ("Level 2, target 3"). A concept `PROGRESS` lacks: "Not assessed". Any card that is due also has an accent pill, "Due".
  - **Proof.** A button on the card, and a click anywhere on it, opens a short list: the lesson, then each entry of `proof` in words with its date and help if `assisted`, linked to `source`. Empty: "Nothing recorded yet." The title is a direct link to the lesson, if there is one.
  - **Drawing** only on a card whose lesson exists. Others have none; that saves the learner's plan.
  - Levels are words from `PROGRESS`; no percentage, no points, no streak.
- [ ] **Step 3: Check mode.** The home has it too. With `#check` it draws itself as it is, then with its first concept put in each state in turn in memory (at target, in progress, locked, due, not in `PROGRESS`), then with nothing due. Faults: a script error, a state without its words, a strip when nothing is due or none when something is, a card that does not open by click and by keyboard, a copy button that yields other text, sideways scrolling at 390px. It runs in the same command as the lesson check, and only when `course.js`, `style.css` or `index.html` changed.
- [ ] **Step 4:** `.venv/bin/python -m pytest tests/unit -q`. Expected: all pass, the word cap included. Shorten wording, never a rule. Report the word count.
- [ ] **Step 5: Commit** `feat: a course home that shows progress, due reviews and proof`.

### Task 3: Build a home from the rules alone

**Files:**
- Create, untracked: `mockups/home-0.4.0-2026-12-26/` (`index.html`, `glossary.html`, `course/*`, and stub lesson pages and proof files so that links open)
- Modify only if the trial shows a rule is unclear: `course-home.md`, `page-build.md`

**Interfaces:**
- Consumes: `course-home.md` and `page-build.md` after Task 2.

- [ ] **Step 1:** Make a subject in a temporary folder with `tutor.py` commands (`AI_TUTOR_CONFIG` and `AI_TUTOR_TODAY` set, never the real settings), with 8 concepts in 2 groups and Set aside, that together show: at target, at target and due, in progress with a passed assignment and test, ready, locked, set aside, and one tracked prerequisite in no group that is due. Copy its `course/progress.js`, unedited.
- [ ] **Step 2:** A fresh agent that is given only `course-home.md`, `page-build.md` and the data builds the home.
- [ ] **Step 3:** Run `#check` in headless Chrome. Expected: `ok`. Take screenshots at 1280px and 390px, light and dark, and one with a card open.
- [ ] **Step 4:** Test separately from the page's own check: each state's words, due with the clock at 00:30 in a zone ahead of UTC, both copy buttons, blocked copying, no network request.
- [ ] **Step 5:** Where the agent misread a rule, fix the rule, run the unit tests and commit `docs: clearer rules for the course home`. Report the size of `course.js` against 17,372 bytes in the 0.3.5 trial.
