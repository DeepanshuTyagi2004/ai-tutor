# Phase 4: Capstone and Scope Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A learner can prove that they combine concepts, and sees which scope a roadmap assumed.

**Architecture:** One optional `capstone` record in `state.json`, worked out by the script. Its rules live in `references/capstone.md`, read only when a capstone is set or worked on; the script's own output names that file, so no lesson pays for it. Scope is two lines in the roadmap message and an optional check in its own file.

**Tech Stack:** Python 3.9 standard library, Markdown rules, pytest.

**Spec:** `docs/superpowers/specs/2026-12-26-mastery-and-dashboard-design.md`, Usage limits and Phase 4.

## Global Constraints

- Python 3.9+, standard library only. Only `tutor.py` writes `state.json`.
- The schema number stays 1. A state without `capstone` behaves exactly as before.
- A capstone changes no level, no due date and no evidence, and blocks nothing.
- Setup and first lesson at most 14,236 words; a later lesson at most 10,736 (`tests/unit/test_usage_budget.py`). `capstone.md` and `scope-check.md` are in neither set.
- Do not touch `mockups/` or `2026-12-26-connected-lessons-design.md`. No paid run of `tests/scenarios/`.

## Review Focus

- A target is raised after the capstone passed: it stays passed; when it had not passed, it is no longer ready.
- `capstone` in a hand-edited state is damaged: `validate` and `status` report it, and every other command works.
- The same review file is recorded twice: the second pass is refused.
- A named concept is later put under Set aside: the capstone says what is missing and never blocks a lesson.
- The learner says no to the offer: it is not offered again unasked.

---

### Task 1: The capstone record

**Files:**
- Modify: `skills/tutor/scripts/ai_tutor/rules.py`, `skills/tutor/scripts/tutor.py`
- Create: `tests/unit/test_capstone.py`

**Interfaces:**
- Consumes: `store.edit`, `_source`, `_check_latest_session`, `_bad_fields`, `is_id`, `_sound`.
- Produces:
  - `rules.set_capstone(state, name, concepts, session) -> None`
  - `rules.record_capstone(state, integration, defence, source, session, today, assisted=False) -> dict`
  - `rules.capstone_status(state) -> "dict | None"`: `{"name", "concepts", "ready", "passed", "missing": [ids below target], "attempts": n}`; `None` when there is none or it is damaged.
  - `status()` and `course_progress()` gain `"capstone"` only when `capstone_status` is not `None`. In `status` and in the result of `promote` it also has `"read": "references/capstone.md"` when it is ready and not passed. `promote` includes it only then.
  - State: `"capstone": {"name", "concepts", "set", "attempts": [{"integration", "defence", "assisted", "passed", "source", "date", "session"}]}`

- [ ] **Step 1: Write the failing tests**, through the command line as in `test_course.py`:
  - `test_a_capstone_needs_two_known_concepts`: one concept, an unknown one, or one named twice exits 1 and changes nothing.
  - `test_it_is_ready_only_when_every_concept_is_at_target`: `missing` lists those below; recording then exits 1.
  - `test_a_pass_needs_both_results_and_no_help`: pass+pass gives `passed: true`; partial defence, or `--assisted`, gives `passed: false`; a later unassisted pass+pass passes.
  - `test_a_source_passes_once`; `test_a_passed_capstone_takes_no_new_attempt`.
  - `test_it_can_be_replaced_until_an_attempt`.
  - `test_a_capstone_changes_no_level`: `concepts` and `evidence` in `state.json` are the same before and after.
  - `test_a_passed_capstone_stays_passed_when_a_target_rises`.
  - `test_a_damaged_capstone_is_reported_and_blocks_nothing`: for `[]`, a missing field and a string for `attempts`: `validate` names it; `status`, `evidence add` and `progress.js` still work.
  - `test_no_capstone_no_key`: `status` and `progress.js` have no `capstone`.
  - `test_promote_says_when_the_capstone_becomes_ready`.
- [ ] **Step 2:** Run them; expected: they fail.
- [ ] **Step 3: Implement.** `capstone set <name> --concepts <id> <id> ... --session <id>` and `capstone record --integration <result> --defence <result> --source <file> --session <id> [--assisted]`, both with `changes=True`. `passed` is worked out by the script when recording. Results are `RESULTS`. The latest session rule applies to both.
- [ ] **Step 4:** All of `tests/unit`, once. Expected: pass.
- [ ] **Step 5: Commit** `feat: record a capstone that combines concepts`.

### Task 2: The rules for capstone and scope

**Files:**
- Create: `skills/tutor/references/capstone.md`, `skills/tutor/references/scope-check.md`, `tests/unit/test_capstone_rules.py`
- Modify: `skills/onboard/SKILL.md` (5. Roadmap), `skills/assign/SKILL.md`, `skills/review/SKILL.md`, `skills/progress/SKILL.md`, `skills/tutor/references/course-home.md`, `README.md`; `specialist/SKILL.md` by one line at most

**Interfaces:**
- Consumes: the commands and output of Task 1.
- Produces: `Capstone: yes` as a line of `brief.md`.

- [ ] **Step 1: Write the failing tests.** `test_the_capstone_rules_name_the_commands`: `capstone.md` contains `capstone set`, `capstone record`, `Capstone: yes`. `test_the_roadmap_says_its_scope`: `onboard/SKILL.md` contains `Assumed:` and `Left out:`. `test_new_references_cost_no_lesson`: neither new file is in the two word sets.
- [ ] **Step 2: `capstone.md`:**
  - When: the output of `status` or `promote` says it is ready. Offer it once, in one line, as optional. A no is saved under `## Capstone` in `roadmap.md` as `Declined <date>`; then only when they ask.
  - Set it with `capstone set` right after the roadmap is approved, if the roadmap has a `## Capstone`. An older course: at the offer or when they ask.
  - The brief is an assignment (`ai-tutor:assign`) with `Capstone: yes` in place of `Level` and `Variant`: one problem from their goal, all named concepts, five to seven requirements, of which at least one **cannot be met by any single concept**, marked with every concept it joins. Help and voiding as in any assignment.
  - Grading: the rubric and rules of `grading.md`. Integration passes when every joining requirement meets and no other fails. The defence asks at least two questions about how the parts affect each other: what in one part changes when another does, and what breaks first. Defence passes when they answer these correctly without help.
  - Record with `capstone record`, never `evidence add`. A fail: say which joint broke, let them revise; a resubmission after being told is assisted and does not pass, so then offer a new problem.
  - Never call it a level or a promise about a job. Without Python or in chat-only mode: do it, and call the result practice.
- [ ] **Step 3: Pointers,** one line each: `assign` (a capstone: read `capstone.md` first), `review` (`Capstone: yes` in the brief: grade and record as it says, and skip step 6), `progress` (say whether it is ready, passed or what is missing; a ready one is the next step after everything else but a higher target).
- [ ] **Step 4: `onboard`,** in the roadmap message, only when there is no job description and no syllabus: `Assumed: <role, level and scope this plan is for>` and `Left out: <what someone could expect here, and why not>`, then that they may ask for a scope check. The approved text goes under `## Scope` in `roadmap.md`. No extra message and no extra page.
- [ ] **Step 5: `scope-check.md`,** read only when they ask: compare the roadmap with at most one page, official or the field's own (an exam guide, a role description, a standard's contents), opened now; name at most five missing subtopics, each with one reason and whether it fits a present concept, a new one or a later area; propose, and change only after a yes (`plan-changes.md`). No web: say so and compare from the specialist files, as an estimate.
- [ ] **Step 6: The home** (`course-home.md`): when `PROGRESS.capstone` exists, one wide card after the groups: its name, the concepts it joins, and "Passed", "Ready" or "Needs: <names>". It is not in Y.
- [ ] **Step 7:** All of `tests/unit`; report the word counts. **Commit** `feat: capstone and scope rules`.
