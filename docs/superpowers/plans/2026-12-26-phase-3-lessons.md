# Phase 3: Lessons Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Lessons start with a warm-up, end with a teach-back and an honest before-and-after line, and the checker says what a lesson leaves out.

**Architecture:** Rules only. The checker that already runs also compares the lesson with the specialist file, and its page limits fall to pay for it. The new parts of a lesson are drawn by the shared `course.js`, so each lesson adds only their words.

**Tech Stack:** Markdown rules, pytest.

**Spec:** `docs/superpowers/specs/2026-12-26-mastery-and-dashboard-design.md`, Usage limits and Phase 3.

## Global Constraints

- No page code ships. No new agent, and no web page opened without being asked for.
- Setup and first lesson at most 14,236 words (`tests/unit/test_usage_budget.py`); leave at least 150 for Phase 4. A later lesson stays under 10,736.
- Page answers, confidence and the teach-back are practice: no evidence, no level.
- One question at a time; the warm-up comes before the opening and is not counted in the lesson's progress.
- Copied blocks stay readable by a tutor that knows only the old format.
- Do not touch `mockups/` or `2026-12-26-connected-lessons-design.md`. No paid run of `tests/scenarios/`.

## Review Focus

- The learner skips the teach-back: the lesson still counts as finished and nothing is copied for it.
- Every first answer was right: the closing line names the hardest question and claims no struggle.
- The lesson is part 1 of 2: what part 2 covers is not reported as a gap.
- The specialist file is wrong: the writer judges a gap and may reject it, with a reason.
- An answer or lesson was saved before confidence existed: nothing is assumed about how sure they were.

---

### Task 1: The checker says what is missing

**Files:**
- Modify: `skills/tutor/references/fact-check.md`, `skills/tutor/references/pages.md` (step 6, only if it is now untrue)
- Create: `tests/unit/test_lesson_rules.py`

**Interfaces:**
- Produces: the message to the checker with a `Covers:` line, and a `Gaps:` section in its report.

- [ ] **Step 1: Write the failing test** `test_the_checker_reports_gaps_within_its_limits`: `fact-check.md` contains `Covers:`, `Gaps:`, `at most three` and `3 pages, 2 searches`, and no longer `6 pages, 6 searches`.
- [ ] **Step 2: The message** gets one line, `Covers: <concept id>, target level <n>, part <i> of <k>: <what this part covers; what the other parts cover>`. It is the only learner setting the checker gets; say so where the file now says to add nothing about the learner.
- [ ] **Step 3: For the checker,** after the facts: compare the lesson with what the specialist file lists for that concept up to that level: ideas and terms, what goes wrong, and the depth its interview questions ask for. Report at most three gaps, those that would hurt the learner most, by reasoning, with no page opened for them. What another part covers is no gap. The specialist file is still no source: a gap says only that the lesson leaves out something the file lists.
- [ ] **Step 4: The report** gets `Gaps:` with, for each, what is missing, where the specialist file lists it, and the part of the lesson where it belongs; or `Gaps: none`.
- [ ] **Step 5: The writer** adds a gap to the lesson, or gives it to a named next part, or rejects it with a reason in the lesson's top comment. New text that states a fact goes back with the changed lines, in the round that already exists.
- [ ] **Step 6: Limits:** 3 pages, 2 searches, 25 claims.
- [ ] **Step 7:** `.venv/bin/python -m pytest tests/unit -q`, all pass. **Commit** `feat: the lesson checker also says what a lesson leaves out`.

### Task 2: Warm-up, teach-back, before and after

**Files:**
- Modify: `skills/tutor/references/pages.md`, `page-build.md`, `page-replies.md`, `plan-changes.md`, `skills/exam/SKILL.md`
- Test: `tests/unit/test_lesson_rules.py`

**Interfaces:**
- Produces: the block type `TEACH-BACK` in the copied points:

```text
3. TEACH-BACK | without: <word>
   <their words>
```

- [ ] **Step 1: Write the failing tests.** `test_lessons_have_the_new_parts`: `pages.md` contains `**Warm-up.**`, `**Teach it back.**` and `**Before and after.**`. `test_the_teach_back_is_copied_and_answered`: `TEACH-BACK` is in both `page-build.md` and `page-replies.md`.
- [ ] **Step 2: Warm-up** (`pages.md`, step 4), from the second lesson on: one question before the opening, about 30 seconds. It sets a concept they learned earlier against the new situation, in everyday words, as the new term is not taught yet, so that they must tell the two apart. Options and feedback as in other questions. No picture; outside the plan table and the progress count; not a due review.
- [ ] **Step 3: Teach it back** (`pages.md`), after the last question and task: "Explain this to a teammate in two sentences without using <word>", with the lesson's main real name as the word. The page says so when the word is used, and lets them go on. It can be skipped.
- [ ] **Step 4: Before and after** (`pages.md`, The end). Each question carries one short line, what someone who answers it can now do. The page builds one line from the first answers: for the first question they missed, what they chose first and that line; with none missed, the hardest question's line, without a contrast. It says "practised", never "proved". Not all questions answered yet: no line.
- [ ] **Step 5: `page-build.md`:** the copied block; check mode also covers the warm-up, the teach-back with and without the word, skipping it, and the closing line with a miss and with none. `course.js` draws these parts, and an older `course.js` is extended once, with the next lesson.
- [ ] **Step 6: `page-replies.md`:** answer a `TEACH-BACK` in the same turn and the same way as a doubt: what is right, then the one thing that is missing or wrong. A first answer that is wrong with "sure" is a strong sign of a misconception: record it at once (`state.md`) and add the drill; other wrong first answers as today.
- [ ] **Step 7: `plan-changes.md`:** sure and wrong is one miss, not two; the misconception row asks for a further miss before an extra lesson. A right answer that was a guess does not count as correct use when skipping a lesson.
- [ ] **Step 8: `exam/SKILL.md`,** where a pass is announced: one line that sets a saved record from the start (a diagnostic, a failed attempt, a recorded misconception) against what this test proved. With no such record, name only what is proved. Invent no struggle.
- [ ] **Step 9:** `.venv/bin/python -m pytest tests/unit -q`, all pass. Report the word counts. **Commit** `feat: warm-up, teach-back and a before-and-after line in lessons`.
