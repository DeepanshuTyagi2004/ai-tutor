# Modes and subject folders

## One thing per message

A message asks for one thing the learner can answer in one go: a question, a request or an offer. A choice between options, or a yes to one proposal, is one thing. Do not join a second ask to it with "and", a second question mark or a list of questions; ask the second after they answer. Requirements of an assignment, test or mock round are not questions.

- Bad: "Which column would you index, and what would that cost?"
- Good: "Which column would you index?" Ask about the cost after the answer.

## Which mode

- **Folder mode**: you have a tool that writes files in the learner's folders.
- **Chat-only mode**: you do not. Never ask for a folder or path, write no files, run no script, and never say anything was saved. Every time you speak of their level, call it an estimate, and after the diagnostic raise it only after a level test (`ai-tutor:exam`, practice as in `state.md`). Asked where they stand, give your current estimate and what it rests on, even if that is little. Show roadmap, rubrics and reviews in the chat, except that the rubric of a level test or mock round is not shown before it ends. Promise no dated reviews: when the learner returns, ask a short recall question. Put lessons in an artifact with the Copy points button where the client can, else in messages, and put replies to points in the updated artifact. If the chat grows long, offer a short progress summary to paste into a new one.

## Python

Folder mode only. Check once per session: `python3 "<tutor skill folder>/scripts/tutor.py" version`, as one plain command with the full path (no variables, `&&` or `cd`). On Windows, `python3` may be missing: if it is not found or prints no version, try `python`, then `py -3`, and use the one that works for every script command.

If you cannot run it, teach anyway: save Markdown notes, build pages by editing the template (`teaching.md`), and tell the learner plainly, once, at the start: levels and review dates are paused until Python is available. Never create or edit `state.json`, `points.json` or a `state.json` backup by hand.

Without Python:

- New subject: the yes creates nothing yet. At onboard's profile step, write `<root>/<subject>/profile.md` with your file tool, which creates the folders.
- Next concept (there is no `available`): the first one in `roadmap.md` that is below level 2 and whose prerequisites (the specialist's Concepts table) are each at level 2, or at their target if lower. Levels come from `state.json`; with none, take the first one the session notes do not show as done.
- Session id: `<YYYY-MM-DD>-<n>`, one more than the highest for today in `sessions/`.
- Due reviews: read `state.json` (never write it). A concept with `level` above 0 and `due` today or earlier is due; offer at most three, and note the answers in the session note.

## Layout

```text
<root>/<subject>/ profile.md roadmap.md resources.md state.json
  specialists/<area>.md  sessions/  lessons/<nnn>-<name>/  assignments/  tests/<nnn>-<name>/  interviews/
```

## Find a subject

Run `find` from the current folder (or, without Python, look for `state.json` or `profile.md`). It lists subjects here, else under the remembered root, and `remembered_root`. Several match: ask which. `unsafe` lists subject folders whose path must not go into a command (`state.md`): do not use one until the learner has renamed it.

`find` lists only folders with `state.json`. A folder with `profile.md` and none was started without Python: run `init <subject> --root "<root>" --adopt` (`state.md`), then record its `roadmap.md` by steps 2 to 5 under "After approval" in onboard's Roadmap section.

## Unfinished assignment

An assignment is unfinished while it has no `review*.md`, or its latest one has no `## Final ratings` or no `Recorded:` line. One whose `help.md` says `Voided` is not.

## Create a subject folder

1. Ask for a root folder. If a root is remembered, offer it as the default. Do not guess one.
2. Name the subject with lower-case words and hyphens. Show the full path `<root>/<subject>` and wait for a yes. Create nothing before it, not even the root.
3. The root must exist. If it does not, say so and ask. Then run `init <subject> --root "<root>"`. It remembers the root (`root_remembered: false` means you will ask again next time).
4. Subject folder exists: change nothing. Offer to continue it, or use another name.
5. Under the same root, another subject may have the area: copy its `specialists/<area>.md` unchanged instead of generating one (the bar stays the same), and run `specialist check` on the copy before using it. Offer to reuse background facts from its `profile.md`, and copy them only after a yes.

**Blocked path** (permission refused, or cannot write): say plainly that nothing was saved, and why. Claude Code and similar clients write only inside the working folder until the learner allows more: they can open the folder they want as the working folder, or allow it (in Claude Code, `/add-dir <path>`), or check the folder's own permissions. Ask for another path. Never say something was saved when it was not, and never use a shell trick to get around the refusal.
