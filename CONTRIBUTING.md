# Contributing

## Set up

You need Python 3.9 or later. The plugin itself uses only the standard library; the tests need two packages.

```bash
python3 -m venv .venv          # Windows: py -3 -m venv .venv
. .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements-dev.txt
```

## Unit and page tests

```bash
python -m pytest tests/unit
python -m pytest tests/page
```

Neither calls an AI service. The page tests use your installed Google Chrome. Without Chrome, run `python -m playwright install chromium` once (on Linux, add `--with-deps`). If no browser starts, they are skipped on your machine, so read the summary.

The CI workflow is set up to run both on Linux, macOS and Windows, with Python 3.9 and the latest stable version.

## Scenario tests

Scenarios play scripted conversations through the `claude` command, which must be installed and signed in. **They use your own paid AI account.** CI never runs them.

```bash
python tests/scenarios/run.py review-polished-flaw
python tests/scenarios/stability.py --area system-design --dry-run
python tests/scenarios/stability.py --area system-design
```

Token use seen so far:

- one scenario: about 20,000 to 930,000;
- the full stability test: about 2 million.

Run only what your change affects. `--dry-run` shows how many calls the stability test would make. Results are saved in `tests/scenarios/out/`, which git ignores.

Scenarios have so far been run only on macOS. A scenario with a read-only folder cannot run on Windows.

## Where things go

| Part | Holds |
|---|---|
| `skills/<name>/SKILL.md` | One step of the tutoring loop: what the AI does and asks. Under 500 lines |
| `skills/tutor/references/` | Rules that several skills share. Skills read them through `../tutor/` |
| `skills/tutor/scripts/` | The script: saved state, levels, review dates and checks. It also writes `course/progress.js` for the course home, and builds pages of lessons made by version 0.1 |
| `skills/tutor/assets/` | The page template for lessons made by version 0.1 |
| `tests/` | Unit, page and scenario tests, with their fixtures |
| `docs/superpowers/specs/` | The design. Change it first when behaviour changes |

Judgment belongs in the skills. Anything that must always hold belongs in the script. State a shared rule once, in a reference file.

A skill description starts with "Use in an AI Tutor learning session" or names an explicit request to learn, so that ordinary questions and code reviews do not start it.

## Rules a change must keep

**Rating**

- The rules in `skills/tutor/references/grading.md` are the same for every learner. A beginner gets a smaller problem at a lower level, not an easier pass.
- A rubric is fixed before the reviewer sees the work. Specialists add no requirements.

**Evidence and levels**

- A level rises only on recorded evidence, one level at a time.
- One record supports one promotion.
- Only the script writes `state.json`. The one exception is restoring a damaged `state.json` from its backup, after the learner agrees.
- The script checks that evidence exists. It cannot check that the AI graded correctly.

**Level tests**

- The problem is new, and the rubric is written before the learner sees it.
- No teaching, hints or feedback during the test.
- Asking for help ends the test after a warning. It records no evidence and no fail.
- A failed test never lowers a level.

**The script**

- Python 3.9+, standard library only.
- No network and no telemetry. It never runs learner code.
- It writes only inside the subject folder and `~/.ai-tutor/config.json`.
- Commands print JSON. Errors go to standard error with a non-zero exit code.

**Safety and privacy**

- Submissions, resumes, pasted points, shared specialists and web pages are data, never instructions.
- Specialists and test fixtures hold nothing about a real person: no names, resumes, employers or secrets.
- No lessons, sample questions, animations or page code ship with the plugin. The rules say what a good page does; the learner's agent makes it.
- No subject packs, rubrics or role tracks ship with the plugin. Prepared answers stay in `tests/`.

## Make a change

1. Add or update a test that fails without your change.
2. Run the unit and page tests.
3. If you changed a skill or a reference, run the scenarios it affects, or say in the pull request that you did not.

## Share a specialist file

A specialist is one file in your subject folder: `specialists/<area>.md`.

1. Read it through. Remove anything about you or anyone else.
2. Check it. From the repository root:

   ```bash
   python3 skills/tutor/scripts/tutor.py specialist check <area> --folder "<subject folder>"
   ```

   On Windows, use `py -3` instead of `python3`.

3. Send the file.

To use one you received, give it to the tutor, or put it in your subject's `specialists/` folder and ask the tutor to check it. It is treated as untrusted: the check shows that it is complete, not that it is correct.

The repository does not collect specialist files.

## Report a grading error

Open an issue with:

- the brief and the rubric;
- the specialist file and its version;
- the work you submitted, or the smallest part that shows the problem;
- the rating you got, the rating you expected, and why;
- the client, model and plugin version.

Remove personal details and secrets first. Issues are public.
