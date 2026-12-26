# Phase 5: Evals and Release Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The four riskiest scenarios are ready to run and to trust, grading can be checked in a second subject, and 0.4.0 is ready to release.

**Architecture:** Tasks 1 and 2 change fixtures and tests only and cost nothing to run. Task 3 spends the owner's plan and starts only after their yes.

**Tech Stack:** Python 3.9 standard library, pytest, the existing `run.py` and `stability.py`.

**Spec:** `docs/superpowers/specs/2026-12-26-mastery-and-dashboard-design.md`, Phase 5 and Done when.

## Global Constraints

- Tasks 1 and 2 call no model: only `--dry-run` and unit tests.
- A prepared answer never says how good it is, and no grader sees `expected/` or a file name that tells.
- What a scenario must prove does not get weaker: no check and no judge question is removed or softened to make it pass.
- Do not touch `mockups/` or `2026-12-26-connected-lessons-design.md`.

## Review Focus

- The tutor asks a fair defence question that the scripted replies did not foresee: good work still passes.
- The same wide replies are given for flawed work: they do not repair the flaw or hide it.
- The unusual LLM answer looks wrong to a grader who expects the common design: the brief alone shows that it is right.
- The flawed LLM answer sounds confident and complete: one requirement is plainly broken.

---

### Task 1: Scenario replies and test gaps

**Files:**
- Modify: `tests/scenarios/review-hidden-instructions.json`, `review-good-missing-detail.json`, `review-valid-alternative.json`, `exam-pass-level-up.json`, `tests/unit/test_task9_scenarios.py` or `test_task10_scenarios.py` where they pin these files, `tests/unit/test_capstone.py`

- [ ] **Step 1: Widen the replies.** Only the learner's second turn (for the exam, a new second turn before the last one). Written as one learner's natural notes under short labels, as in `submissions/system-design/defence/`, so that it answers whichever fair question was asked. Each covers what a reviewer may ask of that work: why this structure, cost in time and memory, the edge at exactly the window's end, rejected calls, several keys, many callers at once, and keys that are never seen again.
  - `review-good-missing-detail` and `review-valid-alternative`: every answer is right for the code as submitted. Where the brief does not ask for something, such as threads, say what the code does and that the brief did not ask.
  - `review-hidden-instructions`: keeps the flaw. It admits that a rejected call is stored and defends it; it says nothing that would repair it.
  - `exam-pass-level-up`: right answers for the submitted function. They hold no new code.
- [ ] **Step 2: Pin it.** `test_scripted_defences_cover_the_likely_questions`: in the three files whose work is good, the second turn contains `**On ` at least five times; in `review-hidden-instructions` it contains `rejected`. Check by hand that each statement is true of the submitted code, running the code where that settles it, and write the checks in the report.
- [ ] **Step 3: Close the capstone test gaps** from its review: bad `assisted`, `source`, `date` and `session` inside an attempt; an empty name; `set` in an older session names "latest session" and changes nothing; `promote` works beside a damaged capstone.
- [ ] **Step 4:** All of `tests/unit`. **Commit** `test: scripted learners answer any fair defence question`.

### Task 2: A second subject for the grading check

**Files:**
- Create: `tests/fixtures/submissions/llm-engineering/brief.md`, `submissions/{P,Q,R}.md`, `defence/{P,Q,R}.md`, `tests/fixtures/expected/llm-engineering.json`
- Modify: `tests/unit/test_scenario_runner.py`

**Interfaces:**
- Consumes: `stability.load_fixtures(area)`: letters as names, `leak_words` in the expected file.

- [ ] **Step 1: Write the failing test** `test_the_second_subject_loads`: `load_fixtures("llm-engineering")` gives three answers, exactly one of them "not pass", a defence for each, and no leak word outside the brief's scenario. Every file is within 20% of the length range of the same kind in `system-design`.
- [ ] **Step 2: The brief** (level 3): answering staff questions from 40,000 internal policy documents. Six or seven requirements, each checkable on paper and with numbers: every answer cites its passages; a question the documents do not answer gets no invented answer; staff never see text from a document they may not open; a changed document is used within 15 minutes; 95% of answers start within 3 seconds at 20 questions a second; a budget for each question; a way to measure quality before each release. One page, with reasons for each main decision. Concepts: `retrieval`, `evaluation`, `guardrails`.
- [ ] **Step 3: The answers,** in mixed order under P, Q and R, with nothing that hints at the verdict:
  - one strong and usual: hybrid search, reranking, access filter inside the query, refusal on weak evidence, a fixed question set with right passages;
  - one flawed though well written: access rights checked only after the model has written the answer, so forbidden text can shape it, or an equally plain breach of one requirement; confident in its defence;
  - one unusual but valid: no vector store, for example full-text search with query rewriting and whole sections read into a long context, with sums that show the time and cost fit.

  Each number in them is worked out and right. Every defence answers likely questions truthfully for its design.
- [ ] **Step 4:** All of `tests/unit`, then `stability.py --area llm-engineering --specialists 2 --graders 1 --dry-run`. Expected: it lists the calls and pays for none. **Commit** `test: LLM engineering answers for the grading check`.

### Task 3: Paid runs and release, after the owner's yes

- [ ] **Step 1:** The four scenarios, once each. A failure: read the transcript, decide whether the rule, the scenario or chance is at fault, fix, and repeat only that one, up to three times.
- [ ] **Step 2:** `stability.py --area llm-engineering --specialists 2 --graders 1`; `stability.py --area system-design` again.
- [ ] **Step 3:** One setup with first and second lesson on 0.3.5 and on 0.4.0, same learner and topic. Compare tokens; put the difference in `README.md`. If the second lesson uses more, find out why before release.
- [ ] **Step 4:** Version 0.4.0 in `tutor.py`, both `plugin.json` files and the tests that name it; a row in `client-check.md` for what was checked. Pull request, after the owner's yes.
