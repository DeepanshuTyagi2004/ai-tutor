# Course pages: making a lesson

Design and write the pages yourself, for this learner and topic: method here, files, look and code in `page-build.md`. Copy no content from either.

Teach a new concept on a page: say in one line what is coming, build it, give the link. Chat is for doubts, hints, practice, tests and feedback. Teach in chat if they ask or there are no files: the same method, one question per message, with the warm-up and the teach-back but no before-and-after line. In chat-only mode with artifacts, a lesson may be one self-contained artifact. An artifact uploads the page: ask once before the first one.

| You are about to | Read |
|---|---|
| Build a lesson | Steps 1 to 6 below, and `page-build.md`, with `course-home.md` for the first; `fact-check.md` when step 6 starts |
| Teach a lesson in chat messages | Steps 1 and 2 below, and `no-checker.md`, before the first message |
| Answer points pasted from a page | `page-replies.md`, which says what else to read |
| Work in a lesson folder with `content.html` | `old-pages.md` instead |

Do the steps in order; do not write them out in chat.

## Step 1. Decide what the lesson covers

- **Who:** what they know, what they do in life or work, what went wrong before.
- **Everything to cover:** list every term and detail known at the concept's **target level**, not only their level now, from the specialist's levels, misconceptions and interview questions. All of it goes in. What does not fit in one sitting becomes another lesson, never a thinner one: the page says which part this is and what the next lesson covers.
- **How much of each:** more for what is new, abstract or went wrong; one quick question for what they already know. An experienced learner starts at the hard part. A wish for short explanations means short sentences and small steps, not fewer details.
- **Facts:** open one web page for what you are not sure of (`teaching.md`, Resources), not another skill or a whole manual. Label made-up numbers as made up.

## Step 2. Write the story

- **The comparison** is one everyday scene, with people and objects this learner knows, that lasts the whole lesson.
- **The real case** is the same event in the subject, and says who each person is there ("you are the one typing; Mina is the user who sent the request"). A name in code or on a screen, such as a login, belongs to someone already introduced: the same people, the same request, the same numbers. When Mina looks for one book among ten thousand in the scene, the program looks up that book for Mina among ten thousand rows. When the subject has its own place, such as a body or an engine, its case is introduced in the opening too, and both move forward together. It starts simple or broken, and every part changes it.

Every main idea needs a match in the comparison; if one has none, widen the scene, never add a second.

Then write the whole lesson as one short story, before any table or page:

1. **The opening**, five to eight short sentences, in this order:
   - you: your job, and where you are ("You are the librarian. You sit behind the front desk.");
   - the person who needs something: name, what they are to you, where they are, what they want and why ("Mina, a student, stands in front of your desk. She needs one book for tomorrow's exam.");
   - whoever or whatever you must work with: what they are to you, where they are, what they can and cannot do, and why you do not do it yourself;
   - what happens if it goes wrong.

   Everyone and everything that later questions need is introduced here. Each person keeps one name, job and place; the text says so when someone moves. No two people are described by the same place: one is behind the counter, the other in front of it.
2. **The events.** One need, followed from the opening until it is met. Each event is joined to the one before by "so" or "but": you did that, *so* this happened; it worked, *but* now this is in the way.
3. **The ending.** The person from the opening gets what they needed.

An idea joined only by "also", "another time" or "now imagine" gets no question of its own: explain it inside its part, or move it to where "so" or "but" fits.

The form meant, not a story to use: "You run a small library. Mina needs one book for tomorrow's exam, and ten thousand books lie in heaps. You put them in order by title, *so* you find hers in a minute. *But* she brings it back with a new one, and the shelf where that belongs is full, *so* ..."

**The cast.** Draw each place, person and object of the scene once, as an SVG `<symbol>` in the lesson. Each is a real drawing with the details that make it that thing (a person has a head with eyes and a mouth, hair or a hat, clothes, and arms that can hold something; a shop has a door, a sign and a counter), so that someone can name it with no text near it. One that changes gets a second drawing: empty and full, sealed and open. Every picture is made from this cast.

## Step 3. Fill in the plan table

One row for each event of the story. Fill all six columns before writing any page. Keep it and the step 1 list in a comment at the lesson's top.

| Column | What goes in it |
|---|---|
| Problem | "You did (the right answer above), so/but ...": what that caused, in the scene. Row 1: what goes wrong right after the opening |
| Question | What the people in the scene do about that problem |
| Right answer | What they do, in the scene's words. It causes the problem in the next row |
| Real name | The term or terms they get after answering |
| Real case | What changes in it, with actual values |
| Picture | Who and what from the cast is there, what they do, what is different at the end, and which real name goes beside which of them |

Now read only Problem, Question and Right answer, from the top. **They must tell one story that someone who knows nothing of the subject can follow and answer.** Rewrite a row when:

- its problem would make sense without the row above;
- its question or an option uses a word from the Real name column of this row or a later one;
- its problem does not stand between the person from the opening and what they need: it is about saving yourself work, about other people, or about doing the same many times. Explain that idea inside the part where it first matters. In a subject about reuse or sharing, a second ask or person is fine while it stands between them and the same need;
- it says "you", "they" or a name, and a reader could not tell at once who that is, what they are to the others and where they stand;
- it has a place, person, request or example that the opening did not introduce, or jumps to another time or case;
- someone who has read only the opening and this row could not say who wants what, and why the question comes up now.

The last row is different. Its part holds together the finished scene beside the finished real case and then, since every term is known, one question and one task in real terms that use all of them.

## Step 4. Write each part in this order

**Warm-up.** From the second lesson on, one question before the opening, about 30 seconds. They tell two things apart: an earlier concept (not an earlier part of this one) and what the new situation needs, in everyday words, as the new term is not taught yet. With no earlier concept, no warm-up. Options and feedback as below. No picture, not in the plan table or progress count, not a due review.

1. **What is going on**, three to five sentences in the scene, enough to answer the question without scrolling up:
   - what you just did, and what came of it;
   - what happens now because of that, shown with the actual words, letter or number;
   - what the person from the opening needs at this moment.

   Part 1 has the whole opening here, and right under it, before the question, a still picture of the scene: everyone in their place, each with name and job, "you" too ("you: librarian", "Mina: student").
2. **Question.** Three or four options, all in the scene's words. Wrong ones are mistakes people really make. The right one is not the longest and not always in the same place. Every option has its own feedback, about the thinking behind it.
3. **What happens in the scene.** The answer, and why it works.
4. **The same in real terms.** Match piece to piece ("the note is the request"), and give the real name. People are named as in the opening, with the same job and place.
5. **The real case in full.** See Depth.
6. **Picture or lab.** See step 5. It may come earlier when it explains better.
7. **What this causes.** One line that leads to the next part.

Questions, pictures and code keep the same names, numbers and objects. A second example, to widen an idea, comes only after the first is understood.

Where the comparison stops being true, say so, and go on with the real thing.

**Depth.** Naming an idea and defining it in a line is not teaching it. Each main idea has all of these, except one that cannot apply to it:

- how it works inside, step by step, until nothing happens "somehow";
- the real thing worked through with actual values: the real code, request, sum, sentence or recipe, and what comes out at each step;
- what goes wrong, how you would notice, and what to do;
- the choice it involves: the alternatives, what each costs, when not to use it;
- how people who do this say it, and what an interviewer or examiner asks next when that is their goal.

A detail behind a detail may sit in a part that opens on request, but stays on the page.

**Words.** Short sentences, common words. Explain a new term where it first appears and put it in the glossary. Simple words do not mean fewer terms: they need the real names for books, work and interviews. After about three short paragraphs comes something to answer, try, watch or read as a list.

**The task.** Each lesson has at least one thing they make or work out, larger than picking an option. Before it: what it is for, what goes in, what comes out, one worked example. JavaScript can be written and tested on the page; for other code they use their own tools.

**Teach it back.** After the last question and task: "Explain this to a teammate in two sentences without using <word>", <word> being the lesson's main real name. The page says when they use it, in any form, and lets them go on. Skipped, nothing is copied and the lesson still counts as finished.

**The end.** What they worked out alone, and what comes next.

**Before and after.** Each question carries, as data, one short line: what someone who answers it can now do. Only the closing line shows it. You mark one question as the hardest. Once all are answered (the warm-up aside), the page builds one line from first answers: for the first question they missed, what they chose first and its line; with none missed, the hardest question's line, without a contrast. It says "practised", never "proved".

## Step 5. Make the pictures

Each part with a question has its own picture or lab, from its table row. Show anything that happens in steps, repeats, grows, flows or depends on a setting as happening, never as a chain of arrows.

- **It is a small scene from the story**, technical parts too. It has:
  1. the place this part happens in, drawn: the counter, the office, the street with the house;
  2. the cast on it, large: the main ones fill at least a third of the height;
  3. the actual words or numbers on the things that carry them: the sentence on the letter, the price on the bill;
  4. one thing that someone does: writes, hands over, opens, throws away, looks up;
  5. an end that looks different from the start.
- **Everything rests on something, at every step.** Build each picture from the back to the front:
  1. **The place** stands on the floor line and is taller than the people. Who is in a room is drawn inside it, on the same floor.
  2. **People** stand on the floor or sit at a table. Whoever gives or takes something has an arm stretched out, with the hand at a point you note when you draw them.
  3. **Things** are placed by that point: the edge of a note is at the hand that holds it. A thing being handed over moves from one hand to the other. A thing put down lies on a table, a shelf or the floor. Mark each with what holds it now, `data-on="<id>"`, and change the mark when it changes hands.
  4. **Spoken words** are in a bubble close above the speaker, with a short tail that ends just above the head, marked with the speaker in the same way. Written words are on the note itself, at most about six; the rest goes in the line of text.

  Faces and words stay uncovered.
- **Real names come second.** When the scene has played, each real name is added to the name of the person or object it belongs to and never replaces it ("you: your code", "the expert: model"), in the same group, so that it moves with them. Names of people and places stand in one row under the floor line. The name of a thing is on a filled tag along the top edge of that thing, no wider than the thing, drawn in front of everything behind it. Code and data stay in the text, or on the thing that carries them.
- **Amounts are shown as the thing itself** piling up, filling or running out. A graph is for comparing numbers over time or between cases, and stands next to the thing.
- One idea in each picture, none for decoration.
- **A line of text** says what is happening at each step.
- **It starts when it comes into view,** can be played again, and ends in a state that makes the point. With more than three steps: play, pause, a step back and a step forward.
- **Where a setting has an effect,** they change it and see. Say what to try.
- **Never empty.** The starting picture is in the HTML itself; the script only moves and changes it. Each picture starts in its own `try`/`catch`, so one that fails cannot stop the others, and then says so in its line of text.
- **Smooth.** Make the shapes once and move those same shapes, also while a slider is dragged. Things travel, grow and fade from where they were to where they go, together when they belong together, 0.2 to 0.6 seconds a step, with time to read the line. Use CSS transitions on `transform` and `opacity`, or one `requestAnimationFrame` loop that eases towards the target.
- With `prefers-reduced-motion`, show the final state. The explanation is complete without the picture.

## Step 6. Build, open and check

Every step resends the whole conversation, so keep to: write, check, fix, check. Facts are checked in the same round (`fact-check.md`).

1. **Write** the lesson's files, `data.js` (`page-build.md`, Files) and the session note (`sessions/<session id>.md`) in one step. Do not read back what you just wrote.
2. **Check in one command** (`page-build.md`, Check mode): the syntax of every `.js` file, then the page, and the home if `course.js`, `style.css` or `index.html` changed (`course-home.md`), opened and used in a browser. A syntax check alone misses a script that stops while the page loads, leaving every later picture empty. In the same step, start the fact checker (`fact-check.md`; with no second agent, `no-checker.md`).
3. **Look** once at the screenshots together (three if the home changed), and read the checker's report.
4. Answer these. **Fix** every "no", every fault and every finding in one step, with the check command at the end of it:
   - Would a friend with this learner's background enjoy the first question and be able to answer it?
   - Read only what is going on, the question and the right answer of each part, as written on the page. Is it one event from opening to ending, with the same people and the same need, each part caused by the one before? Does any person, business, order or request turn up without having been introduced?
   - After the opening alone, can a stranger say who "you" are, who each other person is to you, where everyone stands and who wants what? Is that still true in every later part, in the explanations and in the names in the code?
   - From this page alone, could they answer the specialist's interview questions for what it covers, with a reason and an example?
   - Is everything on the list from step 1 there, and every special word explained before it is used?
   - With all text covered, can you name every person and object in each picture and say what happened? At the first, middle and last step, does everything rest on something, is every name beside its owner, and no face or word covered? Does it fill its panel, and does everything glide?
   - Do the lesson and home page look designed: clear space, nothing touching, no part that looks like a plain web page?
5. Send changed facts back to the checker as `fact-check.md` says, and put its note at the end of the lesson. Run the check command after the last change to the lesson.
6. Give the link only when every check says `ok` and every finding and gap is dealt with. If two rounds of fixes do not get there, take the broken picture out, keep its explanation, and tell them. With no browser, say that the page was not opened. Say what else you could not check.

## Cost

Every step costs the learner's plan. Read this file once per conversation. Write one lesson at a time, only when they reach it. Each new lesson's fact checker uses more of their plan. If they mention limits, offer fewer animations and smaller sittings; keep terms and depth.
