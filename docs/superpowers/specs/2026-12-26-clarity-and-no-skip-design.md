# Simple Animations, Animation Audit, Mandatory Definitions, and No-Skip Skimming: Design for 0.5.0

Status: approved for autonomous implementation on 2026-12-26. It updates parts of `2026-12-25-ai-tutor-design.md`, `2026-12-26-agent-pages-design.md`, and `2026-12-26-mastery-and-dashboard-design.md`; everything it does not change stays.

## Why

Live feedback exposed four friction points:

1. **Confusing animations.** Current lesson rules force miniature cartoon scenes with rooms, floor lines, hand-coordinate attachment (`data-on`), speech bubbles with tails, cast `<symbol>`/`<use>` puppets, and dual fictional/real tags mid-motion. Learners spend working memory decoding the cartoon instead of the concept.
2. **No visual audit gate.** The fact checker checks facts and topic gaps, and DOM check mode checks layout faults, but nothing independently reviews visuals for correctness, simplicity, relevance, and coverage.
3. **Example-only explanations.** Lessons and glossary entries (`{term, meaning}`) can jump straight to a story or one-line meaning without a proper definition, exact terminology, plain explanation, and concrete example.
4. **Silent skipping of known topics.** Onboarding (`"Skip what they already show at target"`), resume rules (`below level 2`), and plan changes (`Skip lesson`, `"Make no lesson for that concept"`) skip topics the learner claims to know or tested well on, leaving rusty or partial knowledge and terminology gaps unrefreshed.

## Research Basis

- **Mayer's Cognitive Theory of Multimedia Learning (CTML) & Sweller's Cognitive Load Theory:** Coherence/weeding (remove decorative props and seductive details), signaling (highlight only the single changing element), segmenting (short discrete steps), and spatial/temporal contiguity (labels directly on parts, caption right beneath).
- **Tversky, Morrison & Bétrancourt (2002), Congruence & Apprehension Principles:** Visuals must be perceivable at a glance using simple, conventional shapes, and motion must mirror conceptual cause-and-effect step by step. Learner-paced discrete stepping (`Back` / `Next` / `Replay` / optional `Play`) outperforms fast continuous autoplay. When nothing changes over time, a clean static diagram is clearer than an animation (Bétrancourt, 2005).
- **Explicit Instruction & Frayer Model:** Teaching concepts clearly requires explicit **Definition**, **Terminology** (aliases, abbreviations, notation), **Simple explanation**, **Concrete example**, and where helpful a **Non-example / contrast** — never an example or analogy alone.
- **Prior Knowledge Activation & Pre-training:** Diagnostic placement and prior experience are unreliable indicators of complete, current, explicit mastery; fast structured recaps (*skimming*) align terminology and close hidden gaps without wasting experienced learners' time.

## Goals

1. **Simple, clear visuals:** Replace mandatory cartoon cast/puppet scenes with clean, simple, labeled diagrams and short learner-paced stepped animations (one idea, ≤ 5–6 main parts, 2–4 steps, 1 changing highlight in the accent color, 1 short plain caption per step, static diagram when nothing changes). Keep an everyday comparison optional and in prose as a brief bridge, never as required SVG puppetry.
2. **Dedicated Animation Auditor skill (`skills/animation-audit/SKILL.md`):** Read-only audit covering **Correctness**, **Simplicity**, **Relevance**, and **Coverage**, with structured findings (`blocker` / `major` / `minor`), verdict (`PASS` / `FIX` / `SIMPLIFY` / `REPLACE`), and at most one re-audit round (falling back to a clean static diagram if two rounds fail). Runs as a separate second agent when available (with a documented self-audit fallback when unavailable) and works standalone when a learner finds a visual confusing.
3. **Definitions always present (lessons & glossary):** Every taught concept, term, doubt answer, and glossary entry follows **Definition → Terminology → Simple explanation → Concrete example** (plus optional **Contrast / non-example**). Upgrade glossary `data.js` entries from `{term, meaning}` to `{term, definition, terms, explanation, example, contrast}` while keeping legacy `{term, meaning}` readable.
4. **Never skip — Skim and disclose:** Every concept in the goal stays in the roadmap and gets covered. Known or assessed-high concepts (including level 1, level 2, or at-target diagnostic placements) are marked **`skim`** in `roadmap.md` (`1. \`id\` - target N - skim - reason`, and `- Skim lesson: \`id\` - <what they showed>` under `## Plan changes`) and **`skimmed: true`** in `course/data.js`. The tutor explicitly tells the learner it is skimming that topic and offers to go deep anytime; saying yes (or missing a check / failing a test) switches to full teaching. Legacy `Skip lesson` lines and `skipped: true` flags are treated as `Skim` / `skimmed`, never left uncovered.

## Non-Goals

- Shipping ready-made lesson HTML, sample questions, or sample animations inside the plugin.
- Changing Python `state.json` schema, grading rules, pass rules, or level-test integrity rules.
- Raising the `tests/unit/test_usage_budget.py` word caps (`MOST_WORDS = 14236`, `LATER_LESSON_WORDS = 10736`). Simplifying `pages.md` pays for the new rules.
- Breaking older `content.html` lessons, older `data.js` courses (`skipped: true`, `meaning`), or existing `roadmap.py` line parsing.

## Key Design Decisions

1. **Roadmap format stays `roadmap.py`-compatible:** `1. \`concept-id\` - target N - skim - reason` matches `_LINE` and `_TARGET` regexes unchanged. `## Plan changes` uses `- Skim lesson: \`concept\` - <what they showed>` (and treats older `Skip lesson` lines as `Skim lesson`).
2. **Skim ≠ zero lesson:** A skim lesson is compact (fast page or fast chat pass: Definition → Terminology → Simple explanation → Concrete example → 1 quick check → Next, plus a brief static diagram or 2–3 step visual where helpful), discloses that it is skimmed, and offers a deep dive anytime.
3. **Ten skills total:** Adding `skills/animation-audit/SKILL.md` keeps audit logic out of `READ_FOR_SETUP_AND_LESSON` (just like `fact-checker.md`), protecting learner token usage while making the auditor independently invocable (`ai-tutor:animation-audit`).
4. **Static-first visual rule:** An animation earns its motion only when something changes, moves, fills, or branches over time. Static comparisons, hierarchies, and layouts use clean static diagrams. Controls start on a clear Step 1 with `Back` / `Next` / `Replay` (plus optional `Play/Pause`), `Step i of n`, and `prefers-reduced-motion` showing the final state.
5. **Backward compatibility:** `course-home.md` keeps all existing tab/state labels and falls back from `definition` to `meaning` and treats `skipped: true` as `skimmed: true`.
6. **Check mode modernized:** `page-build.md` Check mode drops cartoon puppet checks (`data-on`, drawn place, `<use>` cast count, person job labels, bubble tails) and checks what actually helps learners: non-empty visual, state change across steps, step indicator + caption updates, no label overlap or clipping, working controls, contrast, and 390px layout.

## Done When

- `skills/animation-audit/SKILL.md` exists, passes packaging validation, and audits Correctness, Simplicity, Relevance, and Coverage.
- All skills and references agree on: simple visuals, mandatory Definition + Terminology + Explanation + Example (lessons & glossary), and never-skip / always-skim with explicit disclosure and roadmap/home reflection.
- `tests/unit` (including `test_usage_budget.py`, `test_packaging.py`, `test_lesson_rules.py`, `test_home_rules.py`, `test_clarity_rules.py`) and `tests/page` pass.
- Version is bumped consistently to `0.5.0` across manifests, `tutor.py`, `docs/client-check.md`, `README.md`, and version unit tests.
- Scratch-only before/after comparison sample lesson, glossary, and course home are rendered in headless Chrome at desktop and 390px widths, audited against `animation-audit`, and visually inspected with screenshots.
