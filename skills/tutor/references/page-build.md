# Course pages: files, look and code

Build your way, keeping what is said here.

## Files

```text
<subject>/index.html                      course home (course-home.md)
<subject>/glossary.html                   every word explained so far
<subject>/course/style.css, course.js     look and shared behaviour
<subject>/course/data.js                  window.COURSE = {...}
<subject>/course/progress.js              written by the script, never by you
<subject>/lessons/<nnn>-<name>/index.html one lesson, with its own styles inside it
<subject>/lessons/<nnn>-<name>/lesson.js   its questions, visuals and other script
```

- Pages load `progress.js`, `data.js`, `course.js`, then, in a lesson, `lesson.js`, at the end of `<body>`. `course.js` defines shared helpers and draws the home and glossary; `lesson.js` starts the lesson.
- Keep it lean: `course.js` + `style.css` ≤ ~30 KB; a lesson's two files ≤ ~40 KB. Plain, small code with no unrequested features. Never save bytes by dropping definitions, terms, or examples; split the lesson instead.
- Build shared files once with the first lesson; later add only the new lesson and update `data.js`. Extend shared files only when needed, keeping older lessons working.
- `data.js` sets `window.COURSE = {id, title, goal, accent, next: {text, say, href}, groups: [{name, concepts: [{id, name, can, skimmed}]}], lessons: [{concept, name, href, minutes, mode}], glossary: [{term, definition, terms, explanation, example, contrast}]}` with no levels, targets or dates.
  - `skimmed`: `true` for concepts marked `skim` (treat legacy `skipped: true` as `skimmed: true`).
  - `mode`: `"full"` or `"skim"` (omitted = `"full"`).
  - `glossary`: every entry requires `term`, `definition` (formal 1-2 sentences), `terms` (related terms/aliases/abbreviations, array or string; omit only if none), `explanation` (plain how/why), and `example` (concrete values); `contrast` (non-example or confused term) is optional. Legacy `{term, meaning}` stays readable as fallback (`definition` <- `meaning`).
  - `can`: what the concept lets them do. `accent`: `[light tone, dark tone]`. With no page to open, omit `next.href`.
- Keep `id` matching `progress.js`, `concept` matching `id`, and `say` naming AI Tutor so pasting works in a new conversation.

## Page behaviour

- `course.js` draws the warm-up, teach-back, closing line, and glossary; older `course.js` files gain them with the next lesson.
- One question at a time, with progress shown, and a button showing the whole lesson. Position is remembered.
- First answer (warm-up included) takes two clicks: an option, then *Guessing*, *Fairly sure* or *Sure*. The second shows feedback and saves both. Later picks take one.
- "Add a doubt" at every part, from the start; textbox opens on click.
- Save answers and doubts in both IndexedDB and `localStorage`; load the newer. If one fails, use the other.
- Database name: `ai-tutor-<subject folder>-<course id>` (short random `id` written once in `data.js`). Key by subject, lesson, and fixed id written in the lesson — never by position. Never overwrite unread storage.
- Floating Copy button copies new points since last copy (or all if none are new):

```text
[AI Tutor points] subject: <subject folder> | lesson: <lesson folder>

1. DOUBT | part: <heading>
   <their words>
2. ANSWER | question: <question>
   First: <option> (not right, sure). Then: <option> (right).
3. TEACH-BACK | without: <word>
   <their words>
[end of points: 3]
```

Warm-up points use `WARM-UP | question: <question>`. Put the confidence word (`guessing`, `fairly sure`, `sure`) after first right/not right when saved; omit on later picks. If copying is blocked, show selectable text.

- Code tasks have an editor and tests; run learner code in a blob Web Worker (since CSP blocks `eval`/`new Function`) with a 2-second timeout.

## Look

The bar: a clean, calm, well-made book that moves when helpful.

**Colour.** Black, white, grey, and one accent per lesson (home uses `accent` in `data.js`). Accent marks only what matters: right answer, progress, and the single active changing element in a visual. Main buttons are black.

| | Light | Dark |
|---|---|---|
| Page / text | `#fff` / `#0a0a0a` | `#000` / `#f5f5f5` |
| Quiet text | `#555` | `#b0b0b0` |
| Lines / panels | `#dcdcdc` / `#f4f4f4` | `#333` / `#1a1a1a` |
| Accent | deep (4.5:1 on white) | light tone of same colour |
| Tint behind questions | ~11% accent in page colour | same |

**Type.** Book serif for titles and headings (`"Iowan Old Style", Palatino, Georgia, serif`), system sans for body. Body ~17px / 1.65 line height; title 34-50px; part headings ~29px. Text ≤ 44rem wide; visuals/labs ≤ 58rem.

**Space and shape.** Generous padding, ≥ 2.5rem between parts, thin divider above each. Corners: ~24px page panel, 20px boxes, 12px buttons. Thin borders; no shadows, gradients, emoji, decoration, or nested card stacks.

**Lesson page.**
- Lesson list at left with minutes, current marked, and `Skim` tag on skim lessons (folds behind a button on phone).
- Title, one-sentence hook, segmented progress bar ("2 of 6 answered"). In `skim` mode, add a quiet top notice: *"Skim lesson — tell AI Tutor if you want the full deep dive."*
- Concept reveal flow (predict, then reveal): initially show only the **situation / analogy background** (plain words, no unintroduced terms) and the **Question** (with confidence pick). Keep the **Bridge**, **Definition**, **Terminology / Key terms**, **Explanation**, **Example** (plus optional **Not / vs.**), **Visual**, and **What this causes** hidden inside a `.reveal` block until the learner submits their first answer and confidence choice (auto-reveal on reload if already saved).
- Question in a tinted box, full-width option buttons ≥ 48px high. After pick: accent border + tick on right, dashed border on wrong, feedback line below, then the `.reveal` block opens smoothly right beneath it.
- Visual sits inside the revealed block in a quiet grey panel with a bold one-line title, clean diagram/animation, one-line caption directly under it, and (`> 1` step) `Step i of n` + `Back`, `Next`, `Replay` (optional `Play/Pause`).
- Quiet "Add a doubt" text button.
- Closing black box: ties the running scenario together into what they practised, link to home, note to return to chat (and deep-dive reminder if `skim`).
- Quiet footer notes below: fact-check note (`fact-check.md`) and visual-audit note (`ai-tutor:animation-audit`).
- Floating Copy button at bottom right once there is something to copy, bordered to show on light and dark.

**Drawings.** Simple, conventional labeled shapes (boxes, slots, rows, bars, nodes, directional arrows with arrowheads, simple graphs) with 2-3px strokes and white/panel/accent fills. Prefer responsive HTML/CSS step flows, `<table>`s (3 narrow columns when possible, wrapped for scroll if wider), and HTML/CSS bars over wide SVGs, because SVG text shrinks on 390px phones and can clip behind boxes. When using SVG, keep `viewBox` ≤ 520 wide with generous gaps and draw labels after boxes. No cartoon scenes, rooms, faces, or hand-puppetry.

**Always.** Contrast ≥ 4.5:1. Works at 390px and wide without sideways scrolling (code/tables scroll inside their own box). Use container-width layout (`@container`) so Check mode's 390px `<body>` check works. Keyboard accessible with visible focus. Real buttons. Right and wrong stated in words.

## Safety

Include in `<head>` of every page to keep it offline:

```html
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src file: 'unsafe-inline'; style-src file: 'unsafe-inline'; img-src data:; worker-src blob:; base-uri 'none'; form-action 'none'">
```

No internet libraries, fonts, or files (source links are fine). Render learner text only via `textContent`. No personal profile data on pages. Never run or copy scripts from shared lessons.

## Check mode

Build into `course.js` once. With `#check`, the page exercises itself without saving:

- verifies every `.reveal` block starts hidden before answering, then picks every option (giving confidence on first picks) and verifies `.reveal` becomes visible with its Definition/Visual;
- moves sliders to both ends, clicks every visual/task button, steps every animation from Step 1 to its final step (and Back/Replay), runs each code task with right and wrong answers;
- tests warm-up, teach-back (with/without forbidden word, and skip), and closing line (miss and no miss).

Then it writes `ok` or faults to `document.documentElement.dataset.check`, and displays all visuals two side by side at their final step for one screenshot. Lesson faults (home faults: `course-home.md`):

- script errors (listen for `error` from line 1);
- a `.reveal` block visible before the part's first answer + confidence pick, or still hidden after;
- a part with a question but no visual, lab, table, or graph (warm-up needs none);
- an empty visual, or a multi-step animation whose last step looks identical to Step 1;
- a multi-step animation missing its step indicator (`Step i of n`), caption text, or `Back`/`Next`/`Replay` controls, or where stepping does not update the caption;
- a label clipping outside its box/`viewBox` or overlapping another label, dot, or line;
- a control that changes nothing;
- a task that misjudges right or wrong answers;
- a question without exactly one right answer, or an option missing feedback;
- a confidence row visible before picking an option, or a first answer showing feedback before confidence is chosen;
- anything causing sideways scrolling when `<body>` is 390px wide (use container-width layout).

Run with Chrome, Chromium, or Edge (fresh temporary profile) in one command: check `node --check` on each `.js` where Node exists, run the command below, take a second screenshot without `#check`, and print only `data-check`.

```text
<browser> --headless=new --user-data-dir=<temporary folder> --virtual-time-budget=20000 --window-size=1280,2400 --screenshot=<temporary folder>/visuals.png --dump-dom "file://<lesson>/index.html#check"
```
