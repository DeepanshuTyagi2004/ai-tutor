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
<subject>/lessons/<nnn>-<name>/lesson.js   its questions, animations and other script
```

- Pages load `progress.js`, `data.js`, `course.js`, then, in a lesson, `lesson.js`, in that order at the end of `<body>`. `course.js` only defines what lessons use and draws the home page; `lesson.js` starts the lesson. Nothing calls a function from a file that loads later.
- Every byte is written at the learner's cost: `course.js` and `style.css` together about 30 KB at most, a lesson's two files about 40 KB. Write plain, small code with no feature that is not asked for, and reuse the cast and one picture frame. Never pay with terms or depth: split the lesson instead.
- With the first lesson, build all of yours once; after that only the new lesson and `data.js`. Extend shared files only when a lesson needs something new, keeping older lessons working.
- `data.js` sets `window.COURSE = {id, title, goal, accent, next: {text, say, href}, groups: [{name, concepts: [{id, name, can}]}], lessons: [{concept, name, href, minutes, drawing}], glossary: [{term, meaning}]}`, with no levels, targets or dates. `can` is what the concept lets them do. `accent` is `[light tone, dark tone]`. With no page to open, leave `next.href` out. A page never changes a level. Home, glossary and the lesson menu are drawn from it.
- These names stay, so any later session can update them: a concept's `id` is as in `progress.js`, a lesson's `concept` is that id, and `say` is a sentence to paste in chat that names AI Tutor, so that it works in a new conversation. If the course's own `course.js` does not show one of them, fix it there.

## Page behaviour

- `course.js` draws the warm-up, teach-back and closing line; an older `course.js` gets their drawing and their check-mode checks once, with the next lesson.
- One question at a time, with progress shown, and a button that shows the whole lesson. The place is remembered.
- The first answer to a question, the warm-up's too, takes two clicks: an option, then *Guessing*, *Fairly sure* or *Sure*. The second shows the feedback and is saved with the answer. Later picks take one.
- "Add a doubt" at every part, from the start. The text box appears when it is pressed.
- Answers and doubts are saved as they are typed, in IndexedDB and `localStorage` both. On load take the newer. If one of them fails, the lesson still opens and uses the other.
- Pages opened from disk share one browser store, so the database is named `ai-tutor-<subject folder>-<course id>`, with a short random `id` you write once in `data.js` (two folders can have the same name), and each key holds the subject, the lesson and a fixed id written in the lesson for that part, question or option. Never use a position as the id: a question added later would move their answers. Chrome sometimes gives a page opened from disk an empty `localStorage`, so never overwrite or clear what you did not read.
- A Copy button, always in reach, copies what is new since the last copy. When nothing is new, it copies everything again, in case the first copy was lost:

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

The warm-up's point is headed `WARM-UP | question: <question>`, not `ANSWER`.

The word after a first answer's right or not right is the confidence chosen (guessing, fairly sure, sure), left out for an answer saved without one. Every later pick is listed, without one.

- If copying is blocked, show the text to select.
- A code task on the page has an editor and tests. Put their code in the text of a blob Web Worker, since the policy blocks `eval` and `new Function`, and stop it after two seconds.

## Look

The bar: a well-made book that moves, designed by a person. Keep these the same through a course.

**Colour.** Everything is black, white and grey, except one accent for each lesson; the home has its own (`course-home.md`). The accent marks only what matters: the right answer, progress, the moving part of a picture. Main buttons are black.

| | Light | Dark |
|---|---|---|
| Page / text | `#fff` / `#0a0a0a` | `#000` / `#f5f5f5` |
| Quiet text | `#555` | `#b0b0b0` |
| Lines / panels | `#dcdcdc` / `#f4f4f4` | `#333` / `#1a1a1a` |
| Accent | deep (4.5:1 on white) | light tone of the same colour |
| Tint behind questions | about 11% accent in the page colour | the same |

**Type.** A book serif for the title and headings (`"Iowan Old Style", Palatino, Georgia, serif`), the system font for the rest. Body about 17px with 1.65 line height; title 34 to 50px; part headings about 29px. Text at most 44rem wide, pictures and labs up to 58rem.

**Space and shape.** Generous padding, at least 2.5rem between parts, a thin line above each. Rounded corners: about 24px for the page panel, 20 for boxes, 12 for buttons. Thin borders, no shadows, gradients, emoji or decoration. Never a card inside a card inside a card.

**Lesson page.**
- Lesson list at the left with minutes and the current one marked; on a phone it folds behind a button.
- Title, one sentence that makes them curious, then a segmented progress bar with "2 of 6 answered".
- The question sits in a tinted box, larger than body text. Answers are full-width buttons at least 48px high. After a pick: accent border and tick on the right one, dashed border on a wrong pick, feedback on its own line under them.
- Explanation in plain text, then the animation in a quiet grey panel with a bold one-line title, large enough to see at a glance.
- The comparison is recognisable at a glance in every part: the part's scene picture is it, so add no second tinted strip with the same drawing.
- "Add a doubt" is a quiet text button, so it does not compete with the question.
- The last box is black: what they worked out, and a button to the home. The next lesson is not written yet, so it says to come back to the chat.
- Under it, in small quiet text, the fact-check note (`fact-check.md`), with its links.
- The copy button floats at the bottom right once there is something to copy, with a border that shows on black and on white.

**Drawings.** Draw at the size shown (a `viewBox` about 800 wide; on a phone a narrower layout, not the wide one shrunk), so that labels are 14 to 18px on both and never huge. A lesson's `drawing` is SVG markup for its concept's card, its colours only `currentColor`, `var(--accent)` and `var(--page)`, so that it works in both modes, its `viewBox` 380 wide with labels 18 units, shown no wider than that. Simple shapes with 3px lines in the text colour and the accent for the part to watch. A plain rectangle is only for a thing that is flat and rectangular, such as a page, a card or a screen, with its content on it. Give large shapes a fill (white, panel grey or the tint; in a `drawing`, `var(--page)`), so that they stand out from the panel and cover what is behind them.

**Always.** Text contrast at least 4.5:1. Works at 390px and wide, without sideways scrolling (long code and wide tables scroll inside their own box), and with the keyboard alone, with visible focus. Real buttons. Right and wrong said in words too.

## Safety

Every page has this in its `<head>`, which keeps it offline:

```html
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src file: 'unsafe-inline'; style-src file: 'unsafe-inline'; img-src data:; worker-src blob:; base-uri 'none'; form-action 'none'">
```

No libraries, fonts or files from the internet; links to sources are fine. Put learner text on a page only as text (`textContent`), never as HTML. Nothing personal from the profile goes on a page. Never run or copy scripts from a lesson someone shared: rebuild it from its words.

## Check mode

Build this into `course.js` once. With `#check` at the end of the address, the page uses itself as a learner would, and saves nothing:

- shows the whole lesson, picks every option of every question, giving a confidence when asked, moves every slider to both ends, presses every button in a picture or task;
- runs every picture to its last step, and each code task with a right and a wrong answer;
- answers the warm-up, does the teach-back with and without the word and skips it, and draws the closing line with a miss and with none.

Then, once every test is done, asynchronous ones such as a code task's too, it writes `ok` or the list of faults, each with its picture and step, to `document.documentElement.dataset.check`, and shows only the pictures, two side by side, each at its last step, for one screenshot. Lesson faults (the home's: `course-home.md`):

- script errors (listen for `error` from the first line);
- a first part without a still picture of the cast above its question (not the warm-up's), or where a person in it, "you" too, has no job beside the name;
- a part with a question but without a picture, lab or graph (the warm-up needs none);
- a picture that is empty, or whose last step changed nothing;
- a picture without a drawn place, or with fewer than two drawings of the cast (`<use>`), unless it is marked as a graph;
- at any step of a picture: a visible person, thing or bubble without `data-on` (people and places are on the floor), one that is more than 6px away from what it names there, or one that covers the head of a person, the tail of a bubble included;
- a name wider than its tag, or one that overlaps another name;
- a control that changed nothing;
- a task that judged an answer wrongly;
- a question without exactly one right answer, or an option without feedback;
- a first answer that shows feedback before its confidence is chosen;
- anything that makes the page scroll sideways when `<body>` is 390px wide. Only `<body>` narrows, so lay a lesson out by the width of its container too.

Run it with an installed Chrome, Chromium or Edge and a new temporary folder as its profile, or with a browser tool. Put all of this in one command: find the browser, `node --check` each script where Node exists, run the line below, take a second screenshot of the page without `#check`, and print only the value of `data-check`.

```text
<browser> --headless=new --user-data-dir=<temporary folder> --virtual-time-budget=20000 --window-size=1280,2400 --screenshot=<temporary folder>/pictures.png --dump-dom "file://<lesson>/index.html#check"
```
