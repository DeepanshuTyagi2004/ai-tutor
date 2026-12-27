# Client check

Checked on 2026-12-25 with plugin version 0.1.0 on macOS. Results are `pass`, `fail`, `pending` or `not checked`. A client that was not checked is never counted as passed.

| Check | Claude Code 2.1.352 | Codex | Cowork |
|---|---|---|---|
| Installs | pass (GitHub and local folder, see note 1) | not checked | not checked |
| Skills appear (see note 3) | pass | not checked | not checked |
| Shared script runs from `progress` (see note 3) | pass | not checked | not checked |
| Writes a file in a chosen root folder outside the working folder | pass, after access is granted | not checked | not checked |
| The file is there in a new session | pass, after access is granted | not checked | not checked |
| HTML file opens, copies text with a button, and reloads | pending (see note 2) | not checked | not checked |

Shared files (`../tutor/`): work in Claude Code. **Unverified in Codex.** The plugin ships as nine separate skills; if Codex fails this check, the fallback is one `tutor` skill with the other eight as files in its `references/` folder.

## Claude Code details

Install was tested with a temporary `CLAUDE_CONFIG_DIR`, so no real settings changed and no sign-in was needed:

```bash
export CLAUDE_CONFIG_DIR="$(mktemp -d)"
claude plugin marketplace add "<path to the repository>"
claude plugin install ai-tutor@ai-tutor
claude plugin details ai-tutor@ai-tutor   # Skills (9)  assign, exam, interview, onboard, progress, review, rubric, specialist, tutor
claude plugin uninstall ai-tutor@ai-tutor
claude plugin marketplace remove ai-tutor
unset CLAUDE_CONFIG_DIR
```

These commands were run again with all nine skills. All succeeded, and `claude plugin validate <repository> --strict` passed.

Note 3: the first check used an early version with two skills, `progress` and `tutor`. The installed copy of the script, run from the installed `progress` folder, printed `{"version": "0.1.0"}`. That run and the live sessions below were not repeated with the finished skills.

Live sessions used `claude -p --plugin-dir <repository> --setting-sources project`, with temporary folders for the working folder and the root folder.

What the client asks for, with default permissions:

| Action | What happens without a grant | Grant used in the check |
|---|---|---|
| Run the script | `This command requires approval` | `--allowedTools "Bash(python3:*)"` |
| Write in the root folder | `Claude requested permissions to write to <path>, but you haven't granted it yet.` | `--add-dir <root>` with `--permission-mode acceptEdits` |
| Read it in a new session | `Claude requested permissions to read from <path>, but you haven't granted it yet.` | `--add-dir <root>` |

In an interactive session these appear as permission prompts. The prompts themselves were not observed, because `-p` sessions refuse instead of asking. A grant did not carry over to a new session.

Finding for later skills: `cd` into a skill folder is refused when that folder is outside the allowed working folders. Skills must run the script by its full path and not change directory.

Note 1: installed from `DeepanshuTyagi2004/ai-tutor#build/v1` on GitHub with a temporary `CLAUDE_CONFIG_DIR`. Nine skills were listed and the installed script printed its version. No conversation was run from that install.

Note 2: `tests/page` opens a built study page from disk in the installed Google Chrome (headless). The page loads with no script errors and no network requests, the button produces a block that the script reads, the box for blocked clipboards appears, and unsent text is still there after a reload. These tests replace the browser clipboard with a stand-in. Still to check by hand: open a page from the client, press **Copy points** in a normal browser window, paste into the chat, and reload. Safari, Firefox and Edge are not checked.

## Codex: steps to check

Codex is not installed on the development machine.

1. Install Codex CLI and sign in.
2. Run `codex plugin marketplace add "<path to the repository>"`.
3. Start `codex` in an empty folder, enter `/plugins`, and install **AI Tutor**. Pass "Installs" if it is listed and installs.
4. Start a new session. Check that all ten skills are listed: `animation-audit`, `assign`, `exam`, `interview`, `onboard`, `progress`, `review`, `rubric`, `specialist` and `tutor`.
5. Ask it to run the installed `skills/tutor/scripts/tutor.py` with the argument `version`, using the path as seen from the `progress` skill (`../tutor/scripts/tutor.py`). Pass if it prints `{"version": "0.5.2"}`.
6. Make an empty root folder outside the working folder. Ask Codex to create `<root>/demo-subject/note.txt` with a word you choose. Write down every approval it asks for.
7. Start a new session and ask it to read that file.
8. Check a study page with **Copy points**:
   1. Ask the tutor for a lesson page and open the `index.html` it names in a normal browser window.
   2. Write one doubt and one answer to a practice question. The button should read **Copy points (2)**.
   3. Press **Copy points**, then paste into the chat and send.
   4. While the tutor answers, type a third doubt on the page and leave it unsent.
   5. Reload. Pass if each pasted point has a reply and the third doubt is still there.

If step 3 does not list the plugin, the likely cause is the source entry in `.agents/plugins/marketplace.json`. It is `{"source": "url", "url": "./"}`, while the Codex documentation shows `url` for Git repositories and `{"source": "local", "path": "./"}` for local folders. Record the failure, then retry with the local form.

## Cowork: steps to check

1. Publish the repository, or make a zip of it.
2. In Claude desktop, open Cowork, then **Customize** and **Plugins**.
3. Select **Add** then **Add marketplace** and enter the repository URL. For a zip, upload it as a custom plugin instead.
4. Install **ai-tutor** and check that all ten skills are listed.
5. Start a task and run step 5 from the Codex list.
6. Choose a root folder outside the task folder and ask it to create `<root>/demo-subject/note.txt`. Write down what it asks for.
7. Start a new task and ask it to read that file.
8. Run step 8 from the Codex list.
