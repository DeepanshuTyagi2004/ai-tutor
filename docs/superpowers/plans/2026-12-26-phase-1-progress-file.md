# Phase 1: Progress File and Confidence Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The script writes levels and proof for the course home, and lesson questions ask how sure the learner is, without more instructions to read.

**Architecture:** `rules.course_progress` turns the state into plain data. A new module, `course.py`, writes it to `course/progress.js`. `tutor.py` calls it after each command that changed the state. The page rules then stop asking the agent to copy levels.

**Tech Stack:** Python 3.9+ standard library, pytest.

**Spec:** `docs/superpowers/specs/2026-12-26-mastery-and-dashboard-design.md`, Usage limits and Phase 1.

## Global Constraints

- Python 3.9+, standard library only. No network. Commands print JSON; errors go to standard error.
- The script writes only inside the subject folder and `~/.ai-tutor/config.json`.
- No page code ships with the plugin.
- Every `SKILL.md` stays under 500 lines. A shared rule is stated once, in `skills/tutor/references/`.
- Words read for a setup and first lesson: at most 14,236.
- Do not touch `mockups/` or `2026-12-26-connected-lessons-design.md`. Make no paid run of `tests/scenarios/`.

## Review Focus

- `course/progress.js` cannot be written (read-only folder): the evidence is still saved, exit code 0, `progress_warning` given.
- The learner has their own `course/progress.js`: it is left alone.
- `course` is a link out of the subject folder: nothing is written there.
- `state.json` has a damaged concept: the others are still written.
- A name with `</script>` or non-ASCII text: the file is still valid script.

---

### Task 1: The script writes `course/progress.js`

**Files:**
- Create: `skills/tutor/scripts/ai_tutor/course.py`, `tests/unit/test_course.py`
- Modify: `skills/tutor/scripts/ai_tutor/rules.py` (`status`), `skills/tutor/scripts/tutor.py`
- Modify: `docs/superpowers/specs/2026-12-25-ai-tutor-design.md` (section 8: say that commands that change the state also write it)

**Interfaces:**
- Produces: `rules.course_progress(state: dict) -> dict` returning `{"concepts": {id: {"name", "level", "target", "due", "test_ready", "needs", "proof"}}}`; `course.MARK: str`, the first line of the file; `course.update(folder: Path) -> "str | None"`, returning a warning or `None`, never raising `TutorError` or `OSError`.

- [ ] **Step 1: Write the failing tests** in `tests/unit/test_course.py`, using `ok`, `fails` and `subject` from `test_promotion`. A helper `progress(folder)` checks the first line is `course.MARK`, strips `window.PROGRESS = ` and `;`, and parses the JSON. Tests and assertions:
  - `test_nothing_is_written_without_concepts`: after `session new` on a new subject, `course/` does not exist.
  - `test_levels_targets_and_dates_match_the_state`: after concepts, `place` and `session new`, each value equals `state.json`; `test_ready` equals `status`.
  - `test_a_locked_concept_names_what_it_needs`: `b` requires `a` (target 3, level 0): `b["needs"] == [{"id": "a", "level": 2}]`; with `a` at target 1: `level` is 1; once `a` is met, or `b` has evidence, or `b` is at target: `[]`.
  - `test_proof_holds_passes_only`: a failed exercise and a level 0 placement are absent; a passed level 1 test is `{"kind": "test", "level": 1, "assisted": False, "date": ..., "source": ...}`; an exercise has `level` `None`; a placement at 2 has `kind` `diagnostic`, `level` 2; a passed due review has `kind` `review`.
  - `test_an_unchanged_file_is_not_written_again`: same `st_mtime_ns` after `misconception add`.
  - `test_reading_commands_write_nothing`: `status` and `validate` do not create a deleted `progress.js`.
  - `test_a_failed_write_keeps_the_evidence`: `course` is a regular file: `evidence add` exits 0, evidence saved, `progress_warning` in the output.
  - `test_someone_elses_file_is_kept`: bytes unchanged, warning given.
  - `test_a_linked_course_folder_is_not_followed`: outside folder stays empty, warning given; skip where symlinks are not allowed.
  - `test_a_damaged_concept_does_not_stop_the_rest`: call `course.update` on a hand-damaged state; the sound concept is there, the damaged one is not.
  - `test_the_file_is_plain_ascii`: name `Caché </script>` set in the state: bytes are ASCII, `</script` is absent (write `<` as `\u003c`), parsed name is equal.
- [ ] **Step 2:** `.venv/bin/python -m pytest tests/unit/test_course.py -q`. Expected: FAIL, no module `course`.
- [ ] **Step 3: Implement.** Move the "sound" filter and the unmet-prerequisite test out of `status` into helpers that both functions use, so that `needs` and `available` cannot disagree. `course.update` loads the state and writes inside `store.locked` on `state.json`, with `store.write_text`. In `build_parser`, mark commands that change the state (`session new`, `concept add`, `concept set-target`, `roadmap apply`, `place`, `evidence add`, `promote`, `review`, `misconception`) with `changes=True` in `set_defaults`; `main` calls `course.update` for them after `run` succeeds and adds `progress_warning` to the result only when there is one.
- [ ] **Step 4:** `.venv/bin/python -m pytest tests/unit -q`. Expected: all pass, none changed to fit.
- [ ] **Step 5: Commit** `feat: write levels and proof for the course home from the script`.

### Task 2: The rules use it, ask for confidence, and stay short

**Files:**
- Create: `tests/unit/test_usage_budget.py`
- Modify: `skills/tutor/references/page-build.md`, `state.md`, `pages.md`; `skills/tutor/SKILL.md`; `skills/exam/SKILL.md`; `README.md`; `CONTRIBUTING.md`

**Interfaces:**
- Consumes: the file and field names of Task 1.
- Produces: the block wording `First: <option> (not right, sure).`, which Phase 3 reads.

- [ ] **Step 1: Write the tests.**

```python
READ_FOR_SETUP_AND_LESSON = (
    "tutor/SKILL.md", "onboard/SKILL.md", "specialist/SKILL.md",
    "tutor/references/modes.md", "tutor/references/state.md",
    "tutor/references/specialist-format.md", "tutor/references/safety.md",
    "tutor/references/grading.md", "tutor/references/teaching.md",
    "tutor/references/pages.md", "tutor/references/page-build.md",
    "tutor/references/fact-check.md",
)
MOST_WORDS = 14236  # version 0.3.5; every word is paid for at every later step
```

  `test_setup_and_a_lesson_read_no_more_than_before`: the sum of `len(text.split())` is at most `MOST_WORDS`, and the message names each file's count. `test_every_skill_is_under_500_lines`.
- [ ] **Step 2: Change `page-build.md`.** Files: add `course/progress.js`, "written by the script, never by you", holding the fields of Task 1; pages load `progress.js`, `data.js`, `course.js`, then `lesson.js`; `data.js` no longer holds level, target or date; home takes them from `PROGRESS`, shows "not assessed" without it, and works out due from the local date; a course made before this gets the one-time change in the spec, Existing courses. Page behaviour: the confidence click, as the spec's Confidence paragraph says, for the first answer only, and saved with it. Copied block: `First: <option> (not right, sure). Then: <option> (right).` Check mode: the check gives a confidence too; a question that shows feedback before it is a fault.
- [ ] **Step 3: Change the other rules.** `state.md`, `tutor/SKILL.md` and `exam/SKILL.md`: after a change of level, target or date nothing is copied; `data.js` is updated only for the next step, lessons, order or groups. State the rule in `state.md` and shorten the others. `state.md` also explains `progress_warning`: tell the learner that the home page may show old levels. Remove what this makes untrue; search for `data.js`, `due` and `copied from`.
- [ ] **Step 4: README and CONTRIBUTING.** One line each: the script also writes `course/progress.js`. Do not change usage figures.
- [ ] **Step 5:** `.venv/bin/python -m pytest tests/unit -q`. Expected: all pass. Shorten wording, never a rule, if over the cap. Report the word count before and after.
- [ ] **Step 6: Commit** `feat: ask how sure the learner is, and stop copying levels by hand`.
