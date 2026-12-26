# Modes and subject folders

## One thing per message

A message asks for one thing answerable in one go: a question, request or offer, such as a choice between options or a yes to one proposal. Never join a second ask with "and", a second question mark or a list; ask it after they answer. Requirements of an assignment, test or mock round are not questions.

- Bad: "Which column would you index, and what would that cost?"
- Good: "Which column would you index?" Ask about the cost after the answer.

This holds for teaching, hints, tests and interviews. Sent together: onboard's setup questions, and its level check (three to five questions, in at most two messages).

With a tool that shows clickable questions (in Claude Code, `AskUserQuestion`), use it if you like for onboard's setup questions and roadmap approval, never for level-check questions, which need the learner's own words.

## Few steps

Every step rereads the conversation. Read a turn's files in one step, send independent tool calls together, and never repeat a read or check whose result you have.

## Which mode

- **Folder mode**: you have a tool that writes files in the learner's folders.
- **Chat-only mode**: you do not. Never ask for a folder or path, write files, run a script or say anything was saved. Always call their level an estimate, and after the diagnostic raise it only after a level test (`ai-tutor:exam`, practice as in `state.md`). Asked where they stand, give your estimate and its basis, even if little. Show roadmap, rubrics and reviews in the chat, but a level test's or mock round's rubric only after it ends. Promise no dated reviews: on their return, ask a short recall question. Put lessons in an artifact made as `pages.md` says where the client can, else in messages, and put replies to points in the updated artifact. In a long chat, offer a short progress summary to paste into a new one.

## Python

Folder mode only. Check once per session with the `find` you need anyway (below): `python3 "<tutor skill folder>/scripts/tutor.py" find`, as one plain command with the full path (no variables, `&&` or `cd`). On Windows, `python3` may be missing: if it is not found or prints no `version`, try `python`, then `py -3`, and use the one that works for every script command.

If you cannot, teach anyway: save Markdown notes, build pages as usual (`pages.md`), and tell the learner plainly, once, at the start: levels and review dates are paused until Python is available. Never create or edit `state.json`, `points.json` or a `state.json` backup by hand.

Without Python:

- New subject: the yes creates nothing yet. At onboard's profile step, write `<root>/<subject>/profile.md` with your file tool, which creates the folders.
- Next concept (there is no `available`): the first one in `roadmap.md` that is below level 2 and whose prerequisites (the specialist's Concepts table) are each at level 2, or at their target if lower. Levels come from `state.json`; with none, take the first one the session notes do not show as done.
- Session id: `<YYYY-MM-DD>-<n>`, one above today's highest in `sessions/`.
- Due reviews: read `state.json` (never write it). Due means `level` above 0 and `due` today or earlier; offer at most three, and note the answers in the session note.

## Layout

```text
<root>/<subject>/ profile.md roadmap.md resources.md state.json
  index.html glossary.html course/   (the pages, `page-build.md`)
  specialists/<area>.md  sessions/  lessons/<nnn>-<name>/  assignments/  tests/<nnn>-<name>/  interviews/
```

## Find a subject

Run `find` once, from the current folder (or, without Python, look for `state.json` or `profile.md`). It returns `version`, `remembered_root` and the subjects here, else under that root. Several match: ask which. `unsafe` lists subject folders whose path must not go into a command (`state.md`): do not use one until the learner has renamed it.

`find` lists only folders with `state.json`. A folder with `profile.md` and none was started without Python: run `init <subject> --root "<root>" --adopt` (`state.md`), then record its `roadmap.md`: `session new`, then one `roadmap apply` (`state.md`), with `--place` and `--source` if a diagnostic file holds judgments (a judged concept that the list leaves out is added too).

## Unfinished assignment

An assignment is unfinished while it has no `review*.md`, or its latest lacks `## Final ratings` or a `Recorded:` line. One whose `help.md` says `Voided` is not.

## Create a subject folder

1. State the default root: the remembered one, else the current folder.
2. Name the subject with lower-case words and hyphens. Show the full path `<root>/<subject>` and wait for a yes; this may be one item of onboard's setup message. Accepting that path, or "just start" after you showed it, is a yes. A reply that says nothing about it is not. If they name another root, show the new full path and ask again. Create nothing before a yes, not even the root.
3. If the root does not exist, say so and ask. Then run `init <subject> --root "<root>"`. It remembers the root (`root_remembered: false` means you will ask again next time).
4. Subject folder exists: change nothing. Offer to continue it, or use another name.
5. Under the same root, another subject may have the area: copy its `specialists/<area>.md` unchanged instead of generating one (the bar stays the same), and run `specialist check` on the copy before using it. Offer to reuse background facts from its `profile.md`; copy them only after a yes.

**Blocked path** (permission refused, or cannot write): say plainly that nothing was saved, and why. Claude Code and similar clients write only inside the working folder until allowed more: the learner can open the wanted folder as that, allow it (in Claude Code, `/add-dir <path>`), or check its permissions. Ask for another path. Never say something was saved when it was not, and never use a shell trick to get around the refusal.
