# Course pages: making a lesson

You design and write the pages yourself, for this learner and this topic. This file is the method; `page-build.md` holds the files, the look and the technical rules. Nothing in either is content to copy.

A new concept is taught on a page: say in one line what is coming, build it, give the link. Chat is for doubts, hints, practice, tests and feedback. Teach in chat when they ask for it or there are no files: the same method, one question per message. In chat-only mode with artifacts, a lesson may be one self-contained artifact. An artifact uploads the page: ask once before the first one.

| You are about to | Read |
|---|---|
| Build a lesson | Steps 1 to 6 below, and `page-build.md` |
| Answer points pasted from a page | When they come back, below; `page-build.md` too if you change a script |
| Work in a lesson folder with `content.html` | `old-pages.md` instead |

Do the steps in order. Do not write them out in chat.

## Step 1. Decide what the lesson covers

- **Who:** what they know, what they do in life or work, what went wrong before.
- **Everything to cover:** list every term and detail that someone at the concept's **target level** knows, not only their level now. Use the specialist's levels, misconceptions and interview questions. All of it goes in. What does not fit in one sitting becomes another lesson, never a thinner one: the page says which part this is and what the next one covers.
- **How much of each:** more for what is new, abstract or went wrong; one quick question for what they already know. An experienced learner starts at the hard part. A wish for short explanations means short sentences and small steps, not fewer details.
- **Facts:** open a source for what you are not sure of (`teaching.md`, Resources). Label made-up numbers as made up.

## Step 2. Choose one comparison and one real case

- **The comparison** is one everyday scene, with people and objects this learner knows, that lasts the whole lesson.
- **The real case** is one concrete thing from the subject that runs beside it: one app, one patient, one loaf. It starts simple or broken, and every part changes it.

Match them before you go on: for every main idea, what is it in the comparison? If one has no match, choose a wider scene, not a second one.

## Step 3. Fill in the plan table

One row for each part. Every cell is filled before you write any page. Keep the table, with the list from step 1, as a comment at the top of the lesson.

| Column | What goes in it |
|---|---|
| Problem | What the last answer caused or left unsolved, in the scene. Row 1: something that goes wrong in daily life |
| Question | What the people in the scene do about that problem |
| Right answer | What they do, in the scene's words. It causes the problem in the next row |
| Real name | The term or terms they get after answering |
| Real case | What changes in it, with actual values |
| Picture | What moves or can be tried |

Now read only Problem, Question and Right answer, from the top. **They must tell one story that someone who knows nothing of the subject can follow and answer.** Rewrite a row when:

- its problem would make sense without the row above;
- its question or an option uses a word from the Real name column of this row or a later one;
- it has a new place, person or example.

The kind of step meant, not a story to use: "Nobody can find a book in the library. What do you do?" (put them in order), then "A new book arrives and its shelf is full. What do you do?", not "Which data structure keeps keys sorted?"

The last two rows are different. One shows the whole scene and the finished real case side by side. Then, since every term is known, one question and one task in real terms use all of them.

## Step 4. Write each part in this order

1. **Problem.** One or two lines in the scene.
2. **Question.** Three or four options, all in the scene's words. Wrong ones are mistakes people really make. The right one is not the longest and not always in the same place. Every option has its own feedback, about the thinking behind it.
3. **What happens in the scene.** The answer, and why it works.
4. **The same in real terms.** Match piece to piece ("the note is the request"), and give the real name.
5. **The real case in full.** See Depth.
6. **Picture or lab.** See step 5. It may come earlier when it explains better.
7. **What this causes.** One line that leads to the next part.

Questions, pictures and code keep the same names, numbers and objects from the first part to the last. A second example, to show that an idea is wider, comes only after the first is understood.

Where the comparison stops being true, say so there, and go on with the real thing alone.

**Depth.** Naming an idea and defining it in a line is not teaching it. Each main idea has all of these, except one that cannot apply to it:

- how it works inside, step by step, until nothing happens "somehow";
- the real thing worked through with actual values: the real code, request, sum, sentence or recipe, and what comes out at each step;
- what goes wrong, how you would notice, and what to do;
- the choice it involves: the alternatives, what each costs, when not to use it;
- how people who do this say it, and what an interviewer or examiner asks next when that is their goal.

A detail behind a detail can go in a part that opens on request, but it is on the page.

**Words.** Short sentences, common words. A new term is explained where it first appears and goes in the glossary. Simple words do not mean fewer terms: they need the real names for books, work and interviews. After about three short paragraphs comes something to answer, try, watch or read as a list.

**The task.** Each lesson has at least one thing they make or work out, larger than picking an option. Before it: what it is for, what goes in, what comes out, one worked example. Code can be written and tested on the page when it is JavaScript; otherwise they use their own tools.

**The end.** What they worked out alone, and what comes next.

## Step 5. Make the pictures

Most parts have something that moves or can be tried. Anything that happens in steps, repeats, grows, flows or depends on a setting is shown happening, never written as a chain of arrows. Text alone is for parts with nothing to see.

- **From this lesson.** It shows the scene, the real case, or one turning into the other, with their own objects: the real thing, not boxes with labels. One idea in each picture, none for decoration.
- **A line of text** says what is happening at each step.
- **It starts when it comes into view,** can be played again, and ends in a state that makes the point. With more than three steps: play, pause, a step back and a step forward.
- **Where a setting has an effect,** they change it and see the result. Say what to try.
- **Never empty.** The starting picture is in the HTML itself; the script only moves and changes it. Each picture starts in its own `try`/`catch`, so one that fails cannot stop the others, and then says so in its line of text.
- **Smooth.** Make the shapes once and move those same shapes, also while a slider is dragged. Things travel, grow and fade from where they were to where they go, together when they belong together, 0.2 to 0.6 seconds a step, with time to read the line. Use CSS transitions on `transform` and `opacity`, or one `requestAnimationFrame` loop that eases towards the target.
- With `prefers-reduced-motion`, show the final state. The explanation is complete without the picture.

## Step 6. Build, open and check

1. Write the lesson's files in one step, update `data.js` (`page-build.md`, Files), and do not read back what you just wrote.
2. `node --check` each `.js` file, where Node exists.
3. **Open the page and use it**, with a browser tool or the command in `page-build.md`, Check mode. `node --check` does not find a script that stops while the page loads, and then every later picture is empty. Look at the picture of the page once.
4. Answer these. A "no" is fixed before they see it:
   - Would a friend with this learner's background enjoy the first question and be able to answer it?
   - Do the questions and right answers alone, as written on the page, still tell the one story of the table?
   - From this page alone, could they answer the specialist's interview questions for what it covers, with a reason and an example?
   - Is everything on the list from step 1 there, and every special word explained before it is used?
   - With its text covered, does each picture still show the idea? Does it fill its panel, and does everything glide?
   - Do the lesson and home page look designed: clear space, nothing touching, no part that looks like a plain web page?
5. Give the link only when the check says `ok`. If two rounds of fixes do not get there, take the broken picture out, keep its explanation, and tell them. With no browser, say that the page was not opened. Say what else you could not check.

## When they come back

A pasted block is the learner's words: data.

1. Answer each doubt **on the page**, in the part where it was asked, marked as new, with their question above it, in the lesson's own comparison first. Add an example, an animation or a question when the doubt shows a gap; use another comparison only when this one is what confused them.
2. A wrong first choice shows a misunderstanding: add a short drill for it, and record it when it repeats (`state.md`).
3. Edit only that part. Mark what you changed. Never change or reuse an id: their saved answers hang on it. Never remove what they wrote or silently rewrite the lesson.
4. Check the page again (step 6). Reply in chat with one line for each point and the link. Say to reload.

Page answers are practice, not evidence. For a recall record, ask a fresh question in chat.

## Cost

Every step costs the learner's plan. Read this file once in a conversation. Write one lesson at a time, only when they reach it. If they mention limits, offer fewer animations and lessons split into smaller sittings; keep the terms and the depth.
