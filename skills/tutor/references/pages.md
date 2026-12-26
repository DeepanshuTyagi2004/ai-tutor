# Course pages: making a lesson

Design and write the pages yourself, for this learner and topic: method here, files, look and code in `page-build.md`. Copy no content from either.

Teach a new or unskimmed concept on a page: say in one line what is coming, build it, give the link. Chat is for doubts, hints, practice, tests and feedback. Teach in chat if they ask or there are no files: the same method, one question per message, with the warm-up and teach-back but no before-and-after line. In chat-only mode with artifacts, a lesson may be one self-contained artifact; ask once before the first upload.

| You are about to | Read |
|---|---|
| Build a lesson | Steps 1 to 6 below, `page-build.md`, `course-home.md` for the first, `fact-check.md` at step 6 |
| Teach a lesson in chat | Steps 1 and 2 below, `no-checker.md` |
| Answer points pasted from a page | `page-replies.md` |
| Audit or simplify confusing visuals | `ai-tutor:animation-audit` |
| Work in a folder with `content.html` | `old-pages.md` instead |

Do the steps in order; do not write them out in chat.

## Step 1. Choose mode and scope

- **Who:** what they know, what they do, what went wrong before.
- **Mode (`full` or `skim`, never skipped):**
  - **`full`:** any new concept, any concept with a miss/gap, or one the learner asked to go deep on. Cover every term and detail at the concept's **target level** (from the specialist's levels, misconceptions, and interview questions). Split across lessons if long; never make a lesson thinner.
  - **`skim`:** a concept marked `skim` / `Skim lesson` (or legacy `Skip lesson`) in `roadmap.md`, or one they already showed or tested well on. **Never skip it.** Put a clear notice at the top: *"Skim lesson — based on what you already showed. Tell me anytime if you want the full deep dive."* Keep every key term, definition, simple explanation, and concrete example compact, with one quick check per core idea and a lightweight visual (usually one static diagram or 2-3 step recap).
- **Facts:** open one web page for anything unsure (`teaching.md`). Label made-up numbers as made up.

## Step 2. Plan the sequence

Keep the lesson focused on **one concrete real-world problem or task** from start to finish, joined by cause and effect (*so* / *but*). Use real names, values, and terminology throughout.

An **everyday comparison** is optional: use one short, plain prose bridge only when it truly clarifies an abstract idea. **Do not** build miniature cartoon stories with fictional characters, rooms, or props. Wherever a comparison stops being true, say so immediately and stay with the real thing.

## Step 3. Outline the plan table

One row per part. Keep it and the step 1 list in an HTML comment at the top of the lesson.

| Column | Content |
|---|---|
| Term / idea | Exact term(s) defined in this part |
| Problem | What motivates it, in real or plain terms |
| Question | One focused check question (options use no unintroduced later term) |
| Right answer | What solves the problem and why |
| Example | Concrete real case with actual values (inputs -> outputs) |
| Visual | Static diagram, stepped animation (2-4 steps), graph, or control — and its single idea |

Check before writing: each part builds on the one before, every core term from step 1 appears in a row, and every row has a concrete example and a proper definition planned.

## Step 4. Write each part in this order

**Warm-up.** From the second lesson on, one question before part 1 (~30 seconds) distinguishing an earlier concept (not an earlier part of this one) from what this new situation needs. With no earlier concept, no warm-up. No visual, not in the plan table or progress count, not a due review.

For each part:

1. **Definition (required first).** Clear, accurate 1-2 sentence definition stating *what it is*, using real terms (`teaching.md`). Never open with an example alone.
2. **Terminology.** Key exact terms, aliases, abbreviations, or notation (expand acronyms on first use). Add every new term to `glossary` in `data.js` with all fields (`page-build.md`).
3. **Simple explanation.** Short sentences, common words, explaining how and why it works inside until nothing happens "somehow". An optional brief analogy sits here, never in place of the definition.
4. **Concrete example (required).** Real code, request, calculation, sentence, or scenario with actual inputs and outputs at each step. Add a short **Non-example / contrast** when two terms are easily confused.
5. **Question.** Three or four options. Wrong ones are real mistakes people make. The right one is not the longest and rotates position. Every option has feedback explaining the thinking behind it.
6. **Visual or interactive control.** Step 5. Place right after the explanation or example where it clarifies best.
7. **What this causes.** One short line leading to the next part (or closing in `skim` mode).

**Depth (`full` mode).** For each main idea, include (unless inapplicable):
- step-by-step internals;
- worked example with real values;
- what goes wrong, how to notice, and how to fix it;
- trade-offs: alternatives, costs, when not to use it;
- how practitioners phrase it and likely interview/exam follow-ups.

Extra sub-details may live inside an expandable section, still on the page.

**Skim mode structure.** Compact parts: **Definition -> Terminology -> Simple explanation -> Concrete example -> (1 quick check) -> Next**, keeping the deep-dive invite visible.

**Words.** Short sentences, common words, full real terminology. Break up text after ~3 short paragraphs with a question, example, visual, or list.

**The task.** `full` lessons have at least one task larger than picking an option (optional in `skim` lessons). State what it is for, inputs, outputs, and one worked example. JavaScript can run and be tested on the page; other code uses their own tools.

**Teach it back.** After the last question and task: "Explain this to a teammate in two sentences without using `<word>`", `<word>` being the lesson's main real name. The page flags any form of that word and still lets them continue. Skipped, nothing is copied and the lesson counts as finished.

**The end.** What they practised, and what comes next (in `skim`, remind them they can ask for the full lesson anytime).

**Before and after.** Each question carries, as data, one short "now" line. Mark one question as hardest. Once all are answered (warm-up aside), the page builds one line from first answers: for the first question missed, what they chose and its line; with none missed, the hardest question's line. Say "practised", never "proved".

## Step 5. Make simple visuals

Each part with a question has one clear visual from its table row (warm-up needs none). Goal: understood at a glance, zero decoding overhead.

- **Static-first:**
  - If nothing changes over time (comparison, structure, definition contrast), use a **clean static diagram**.
  - Use a **stepped animation** only when something moves, changes state, fills, queues, or branches over time.
  - Use a **simple interactive control** (one slider or toggle) when a parameter changes the outcome. Tell them what to try.
- **Simplicity budget (hard rules):**
  - **One idea per visual.** Split if a visual tries to show two mechanisms.
  - **At most 5-6 main parts** visible at once. Use **semantic HTML tables** for tabular comparisons, proportional HTML/CSS bars for latency/size comparisons, and simple SVGs (boxes, slots, nodes, **directional arrowheads**) for flows.
  - **2-5 steps** for an animation. **One clear change per step**, highlighted in the lesson accent color; keep everything else quiet neutral grey/black/white. Match every arrow and label to its step caption; update node state labels (e.g., `empty -> cached`).
  - **No clutter:** no cartoon scenes, rooms, floor lines, decorative people/faces, hand-attached props, speech bubbles, dual fictional/real tag pairs, bouncing/looping motion, or simultaneous unrelated movements.
- **Labels and captions:**
  - Short real labels (**1-4 words**, matching the lesson text and glossary) directly on or next to each part — never crossed by lines or moving dots. Keep labels legible on a 390px phone (prefer responsive HTML or narrower `viewBox` widths).
  - One plain caption sentence (**~15-20 words or fewer**) directly below the frame stating *what changed and why*.
  - At least one step, toggle, or side-by-side box shows the failure case, edge case, or contrast where relevant. Make sure the lesson hook promises only what the parts actually cover.
- **Controls and state:**
  - Never empty: render **Step 1** directly in HTML; each visual runs in its own `try`/`catch` and shows a message in its caption if it fails.
  - Show **`Step i of n`**, plus **Back**, **Next**, and **Replay** buttons (optional **Play/Pause**). Learner-paced stepping first; avoid forced fast autoplay.
  - Smooth single-element transitions (0.2-0.5s) on CSS `transform` and `opacity` (or one `requestAnimationFrame` loop). With `prefers-reduced-motion`, show the final state immediately.
  - Complete without the visual: prose always stands on its own.

## Step 6. Build, check, fact-check and audit

Every step resends the whole conversation, so keep to: **write -> check + fact-check + audit -> fix -> recheck.**

1. **Write** the lesson files, updated `data.js` (including structured `glossary` entries), and session note in one step. Do not reread what you just wrote.
2. **In parallel:**
   - Run the single check command (`page-build.md`, Check mode) for syntax, browser DOM checks, and screenshots (include home check if `course.js`, `style.css`, or `index.html` changed).
   - Start the fact checker (`fact-check.md`; else `no-checker.md`).
   - Start the animation auditor (`ai-tutor:animation-audit` in a fresh second agent with `index.html`, `lesson.js`, screenshots, `Covers`, and `Mode: full|skim`; if no second agent is available, run its checklist as a separate self-audit pass).
3. **Inspect** the screenshots once, plus both reports.
4. **Fix** every fault, fact finding, gap, and `blocker`/`major` audit finding in one step. Re-run the check command. Send changed facts back to the fact checker (at most one round) and changed visuals back to the animation auditor (at most one round).
5. **Fallback:** If a visual still has a `blocker`/`major` fault after two rounds, replace it with a clean static labeled diagram, keep the full explanation, and tell the learner.
6. Put both short quiet notes in the lesson footer (fact-check note from `fact-check.md` + visual-audit note from `animation-audit`). Give the link only when Check mode says `ok` and all findings are handled. Say what you could not check (e.g., no browser or no second agent).

## Cost

Read this file once per conversation. Write one lesson at a time, only when reached. If the learner mentions plan limits, offer shorter `skim` passes where appropriate or fewer animations; never drop definitions, terms, or required coverage.
