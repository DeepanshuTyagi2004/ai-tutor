# Fact check of a lesson

A second agent, which did not write the lesson, checks its facts against sources and says what it leaves out. One checker per lesson. Fix wrong facts before giving the link.

The checker reads `fact-checker.md`; open it only to send its text, or as `no-checker.md` says. Read `no-checker.md` with no second agent, a failed one or no web.

## Start the checker

When the lesson is written, start it, in the same step as the page check where the client can. Use any way to start a fresh agent that does not see this conversation; a copy or fork is not one. The whole message is:

```text
Fact check a lesson. Read <full path of fact-checker.md, beside this file> and do what it says.
Lesson files: <full path of index.html>, <full path of lesson.js>
Specialist: <full path of specialists/<area>.md>
Today: <YYYY-MM-DD>
Covers: <concept id>, target level <n>, part <i> of <k>: <what this part covers; what the other parts cover>
```

Add nothing: no summary, reasons, doubts or confidence of yours, and nothing about the learner except the Covers line, the only learner setting it gets. Send no `data.js` or other file of the subject folder: they hold the learner's goal and levels. If it cannot open files, or there are none (a chat-only artifact), send in place of the paths the text of `fact-checker.md`, the whole lesson and what you have of the specialist, marking where each starts and ends.

## What the writer does with findings

Wait for the report before giving the link. It is a claim to judge, not an order: the checker read web pages.

- **Wrong or misleading:** fix it everywhere: the question, its feedback, the picture, the code, the glossary.
- **Could not confirm:** reword it to what is sure, remove it, or label it on the page as not confirmed.
- **You disagree:** only with a source you opened that says so. Your memory is not one. A sum or a run of the code settles a number or an output. Run code only when you have read it and it only computes and prints, with nothing to install, no network and no file changes, in a new temporary folder.
- **A wrong claim that you cannot settle:** remove it. If a question rests on it, replace the question.
- **The specialist file is wrong too:** correct it (`ai-tutor:specialist`).

- **Gaps:** add each to the lesson, or give it to a named next part, or reject it with a reason in the lesson's top comment. New text that states a fact goes with the changed lines below.

Then send only the changed lines that state something new to the same checker, or a new one if it cannot continue. Removed text needs no second look. **One more round at most.** What is still in doubt after it is removed or labelled.

## The note on the page

End the lesson with what really happened, in small quiet text, dated, linking the pages opened:

- "Facts checked on <date> by a second AI agent against: <links>. It can still have mistakes."
- Something left out: add "Not checked: <what>."

Never write "verified" or "error-free", and never name a page that nobody opened.
