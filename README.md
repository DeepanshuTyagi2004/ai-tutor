# AI Tutor

AI Tutor is a plugin that turns an AI coding client into a tutor that remembers your subject. It teaches, sets exercises and assignments, tests you for each level, audits lesson visuals, and runs interview practice. It is made of ten skills and one Python script, and your notes and levels are saved in a folder you choose.

> **Preview.** The script has automated tests. The pages the AI writes for you have none: they were tried in twenty-eight live courses. Much of the conversation behaviour is only lightly tested: many conversation tests have never run, and the instructions changed after the ones that did. See [What has been tested](#what-has-been-tested).

It works from general rules, so the subject can be anything. Most testing so far was on engineering subjects.

## Install

You need an AI client and, for saved levels and review dates, Python 3.9 or later. No Python packages are needed.

### Claude Code

This form was checked with temporary settings on macOS.

```bash
claude plugin marketplace add DeepanshuTyagi2004/ai-tutor
claude plugin install ai-tutor@ai-tutor
```

With a copy of the repository on your computer, give its path instead. This form was checked too. Keep the folder, because the plugin is read from it.

```bash
claude plugin marketplace add "<path to the repository>"
claude plugin install ai-tutor@ai-tutor
```

`claude plugin details ai-tutor@ai-tutor` should list ten skills.

### Codex and Cowork

Not checked yet. The repository holds a Codex manifest, but nobody has installed it. [docs/client-check.md](docs/client-check.md) lists the steps to try.

### Simple chat apps

Not checked. The skills have a chat-only mode for a client that cannot write files (see [Without Python or files](#without-python-or-files)). How to load them into a chat app is not written or tested.

## The first five minutes

Make a folder for your studies and start the client there:

```bash
mkdir ai-study
cd ai-study
claude
```

Then say something like:

> I want to learn backend rate limiting. Teach me.

What should happen:

1. **Setup questions.** A few questions asked together, as clickable choices where your client has them: the folder (a full path you can accept), your goal, what you already know and the like. Answer in one go, skip any, or say "just start". Nothing is created until you say yes to a folder. Expect Claude Code to ask for permission to run the script, and to write outside the folder you started in.
2. **Specialist.** It writes a file that says how to teach and check your first area; later areas get theirs when you reach them. It opens at most one web page, or none for a well-known area, and then marks the file unsourced. This takes a little time and uses your AI plan: see [Use less of your plan](#use-less-of-your-plan).
3. **Level check.** Three to five questions: three or four at once, then one more message only if an answer leaves your level unclear. You can skip it. This check can place you at level 0, 1 or 2.
4. **Roadmap.** A short ordered list of concepts with target levels. Topics you already know or tested well on are **never skipped**: they stay on the roadmap marked `skim` so you still get a fast definition, terminology, explanation, and example, and you can ask to go deep anytime. Change it, then approve it. Without a job description or a syllabus, it also says what it assumed and what it left out, and you can ask for a scope check against one official page. After a lesson the tutor may suggest one change with its reason, such as a short extra lesson or marking a coming topic as `skim`. Nothing changes until you say yes.
5. **First lesson.** It starts in the same reply that saves the roadmap, as a web page on your computer that opens each idea with a connected everyday situation and a common-sense question, then **after you answer** reveals the bridge, formal definition, terminology, simple explanation, concrete example, and a simple diagram or stepped animation. It gives you the link.

Later, open the client in the same folder and say "continue my lessons". Other things to say: "give me an assignment", "I want to take the test", "where do I stand?", "run a mock interview".

### Use less of your plan

Every message makes the AI read the conversation again, together with every plugin and tool you have on. In one check, Claude Code started with about 73,000 tokens with everything on, and about 14,000 with only the tutor and a few basic tools.

To study with only the tutor, install it for your study folder. The first line is not needed if you already added the marketplace.

```bash
claude plugin marketplace add DeepanshuTyagi2004/ai-tutor
cd ai-study
claude plugin install ai-tutor@ai-tutor --scope project
```

Then start Claude Code like this each time:

```bash
claude --model sonnet --setting-sources project --strict-mcp-config --tools "Bash,Read,Write,Edit,Glob,Grep,WebFetch,WebSearch,Agent,Skill,AskUserQuestion"
```

This leaves out your own settings, other plugins and connected tools for that session only. Nothing is changed or removed. Keep `Agent` in the list: without it, no second agent can check the facts or audit the visuals of your lessons.

Six live setups started this way, each from the first message to a finished first lesson page, without the level check. Five of them processed about 440,000 to 540,000 tokens in 14 to 16 calls, most of them rereads of the conversation, and cost about $0.44 to $0.50 each at API prices. The latest, on nearly the present instructions, cost about $0.59, because its lesson and home page hold more. From version 0.3 lessons are deeper and are tested in a browser before you get them: twenty-one such setups or first lessons cost about $0.62 to $1.10. All these figures are from before the fact check was added, which costs more: in one trial, about a quarter more tokens over setup and a first lesson. The first lesson costs the most, because it also builds the look and the course home.

Version 0.4.0 through 0.5.3 have not been measured against these figures. In 0.5.0–0.5.3 the core instruction rules replace cartoon-scene instructions with simple diagram rules, restore connected **simple** everyday-analogy predict-then-reveal, add goal-aligned course projects, and add the separate `animation-audit` skill. Live token use has not been measured yet.

## How it works

### Lessons and study pages

Each concept is taught on an HTML page in your folder, made by the AI for you and your topic. Nothing ready-made ships with the plugin, only the rules the AI follows.

- **Simple everyday analogy first, full definition after answering.** Each lesson (and across lessons where natural) follows one dead-simple everyday analogy (nothing fancy — 3-4 short sentences, max 2 roles) linked by cause and effect (*so* / *but*). Every part shows only the plain situation and a common-sense question first; **after you answer**, it reveals whether you were right, bridges the analogy to the real system (noting where it stops holding), and gives the formal **definition**, key **terminology**, **simple explanation**, **concrete example**, **contrast**, and a **visual**. Known or assessed-high topics are **never skipped**: they get a fast **skim** lesson that tells you it is being skimmed and lets you ask for the full deep dive anytime.
- **Simple, audited visuals.** Instead of busy cartoon scenes, lessons use clean labeled diagrams (static when nothing changes) or short 2-4 step learner-paced animations (`Step i of n`, `Back`, `Next`, `Replay`, one active highlight, one plain caption). Before you get a lesson, the `animation-audit` skill reviews every visual for **correctness, simplicity, relevance, and coverage** — in a fresh second agent when available, or a self-audit pass otherwise.
- Once you have an earlier concept, a short warm-up opens a lesson. Each new lesson page ends with a teach-back you can skip and a line on what you practised.
- Before you get a new lesson, a second AI agent that did not write it checks its main claims, code and answers against web pages. The lesson says when, and against what. If no second agent or web access is there, it says it was not independently checked. This uses more of your AI plan.
- A course home page has tabs for lessons (showing `Skim` where applicable), exercises, assignments, tests and your progress to your targets, with the reviews that are due above them. It says what to learn first where order matters, and links to the work you passed. A glossary keeps every new word with its definition, key terms, explanation, example, and optional contrast.
- Write a doubt anywhere on the page, press the copy button, and paste the block into the chat. The tutor answers on the page. Reload to see it.

Pages differ between learners, and one can have a mistake or confusing diagram: tell the tutor and it fixes or audits the page. Prefer to learn in the chat, or want shorter pages to save usage? Say so.

### Practice

Exercises and assignments are practice. When your goal is aligned with building something, the roadmap can define one **course project** that grows milestone by milestone across lessons, assignments, and the optional capstone — so you finish with a real working project of your own rather than disconnected exercises. You can get hints. The first hint is free. Any further hint marks the attempt as assisted. So does resubmitting after feedback told you what was wrong, so that resubmission cannot open the level 3 test. Asking for an assignment's solution voids that assignment.

You can do assignments in any tool. The tutor reads your code first and asks before it runs it.

A roadmap for a role goal also names a capstone: one task that needs several concepts together. It is optional, and is offered once, when every concept it joins is at its target. It passes when the work and your defence of how its parts affect each other both pass without help. It changes no level.

### Levels and tests

| Level | Means |
|---|---|
| 0 | Not assessed, or not known yet |
| 1 | You can explain it |
| 2 | You can apply it with help |
| 3 | You can apply it alone |
| 4 | You can handle new constraints and defend trade-offs |

Apart from the first level check, a level rises only when you pass a test for it, one level at a time.

| Test for level | Practice needed first | When | The test |
|---|---|---|---|
| 1 | none | any session | recall questions |
| 2 | a passed exercise or assignment, help allowed | any session | a task that applies it |
| 3 | a passed assignment at level 3 or above, without help | a later session than the assignment | a new problem alone, then defence questions |
| 4 | a passed variant assignment at level 4, without help, done after you reached level 3 | a later session than the variant | a new problem with a new constraint, then defence questions |

A "session" is one conversation. A "variant" is an assignment with a constraint you have not faced.

No help is given during a test. If you ask for help, the tutor warns you, and after your yes it stops the test. A failed test never lowers a level. A retake needs a later session, a new problem and, for levels 2 to 4, new practice.

### Reviews

Concepts above level 0 come back for review after 2, 7, 21 and 60 days, at most three at a time, when you return. There are no reminders. **A failed review lowers that level by one.**

### Interview practice

Drills, mock rounds with a scorecard at the end, and multi-round loops across sessions. Interview practice never raises a level. The tutor is told to refuse help with a real interview or assessment that is under way.

### Your folder

```text
<root>/<subject>/
  index.html  glossary.html  course/
  profile.md  roadmap.md  resources.md  state.json
  specialists/  sessions/  lessons/  assignments/  tests/  interviews/
```

Only the script writes `state.json`. The one exception: after you agree, the tutor restores a damaged `state.json` from its backup. The script also writes `course/progress.js`, the copy of your levels and proof for the course home. The rest is Markdown, the web pages the AI writes, and your own work.

## Without Python or files

**Without Python**, the tutor still teaches, saves notes and builds pages. Levels and review dates are paused, and no evidence is recorded. It tells you this at the start.

**Chat-only** (no file tool): nothing is saved. Every level is an estimate. There are no dated reviews. A test or mock-round rubric cannot be kept hidden or frozen.

## Privacy

- The plugin sends no telemetry. The script does not use the network.
- Your subject files stay in your folder.
- **What you share goes to your AI provider.** That includes your answers, your code and your resume. The provider's terms apply.
- A resume is optional. The skills tell the AI not to copy it into the folder unless you ask, and not to save your name or contact details. This is an instruction to the AI, not something the script can enforce. Remove contact details before you share it.
- The script writes one small file outside your folders, `~/.ai-tutor/config.json`. It holds the path of your root folder.
- The AI may open web pages to research a role, find sources or check a lesson's facts. A study page is published online only if you say yes. The AI writes the code in your pages. The rules tell it to block the page from loading anything from the internet, but the script does not check this.

## Known limits

- The script checks that evidence exists. It cannot check that the AI graded your work correctly.
- It cannot tell whether two sessions are really separate conversations.
- It cannot tell whether you used help in a test.
- It cannot tell whether copied work was handed in twice, for example as a copy of a file.
- The fact check of a lesson can miss mistakes. It opens only a few pages, and it has been tried on one full lesson so far.
- Generated specialists can contain errors. The check shows that a file is complete, not that it is correct.
- From level 1, practice and a test are needed for each level, one at a time. One assignment does not carry you up two levels.
- The rules that shape a conversation are instructions to an AI, which may not follow them. "One question per message", outside the setup questions and level check, has failed in test runs more than once.

## Update

```bash
claude plugin marketplace update ai-tutor
claude plugin update ai-tutor@ai-tutor
```

If you installed it for one study folder, run the second line in that folder with `--scope project` added. Then restart Claude Code, or type `/reload-plugins` in an open session.

To get new versions without these commands, open `/plugin` in Claude Code, choose the `ai-tutor` marketplace and turn on auto-update. It is off by default.

Your study folders are not changed. Lessons made by version 0.1 still open and keep their look; new subjects get the new pages.

## Uninstall

```bash
claude plugin uninstall ai-tutor@ai-tutor
claude plugin marketplace remove ai-tutor
```

Delete your study folders and `~/.ai-tutor/` yourself if you no longer want them.

## Contributing and licence

See [CONTRIBUTING.md](CONTRIBUTING.md). Licence: [MIT](LICENSE).

## What has been tested

### Clients

Checked on 2026-12-25, plugin version 0.1.0, on macOS. Details are in [docs/client-check.md](docs/client-check.md).

| Check | Claude Code 2.1.352 | Codex | Cowork |
|---|---|---|---|
| Installs | pass (GitHub and local folder) | not checked | not checked |
| Skills appear | pass | not checked | not checked |
| Shared script runs from another skill's folder | pass (early two-skill version) | not checked | not checked |
| Writes a file in a chosen root folder outside the working folder | pass, after access is granted | not checked | not checked |
| The file is there in a new session | pass, after access is granted | not checked | not checked |
| HTML file opens, copies text with a button, and reloads | pending | not checked | not checked |

### Script

Unit and page tests pass on macOS. The page tests cover only the page template for lessons made by version 0.1. The page tests use headless Google Chrome with a stand-in for the clipboard. A real copy and paste by hand, and Safari, Firefox and Edge, are not checked. The same tests run on GitHub for Linux, macOS and Windows, with Python 3.9 and the newest version.

### Grading consistency

With claude-sonnet-5-6, three generated specialists and two graders each rated seven prepared answers: 42 of 42 results matched the expected ones, and no bad answer passed. **This covers system design only**, with prepared defence notes instead of a live learner. Two earlier rounds, with hand-run graders, did not meet the bar. The run was not repeated for version 0.4.0. Prepared answers for LLM engineering exist, but have never been run. The specialist instructions have had small changes since. The full results are in the history: `git show 006c488:spikes/2026-12-25-specialist-consistency/RESULTS.md`.

### New in version 0.4.0, not tried with a live tutor

The confidence buttons, warm-up, teach-back, course home with tabs, scope check and capstone have never run in a live course. The script behind them has automated tests. One lesson and several course homes were built from the written rules by an AI agent and used by script in Chrome.

### Pages made by the AI

Tried on 2026-12-26 with claude-sonnet-5-6 on macOS: sourdough for a beginner, database indexes for a developer, Spanish past tenses for a nurse, probability for an adult returning to maths, camera exposure for a hobby photographer, database indexes again after the instructions had improved, and the history of printing without Python. In Chrome, by script, every question of each first lesson was answered, a doubt was written, copied and kept after a reload, and no page had an error or scrolled sideways at 390 px. A pasted doubt was answered on the page in two of them, and saved answers stayed in place when that added a question. The instructions were improved between and after these courses. Safari, Firefox and real phones are not checked, and nobody has finished a whole course.

### Conversation tests

These are scripted conversations in [tests/scenarios/](tests/scenarios/), run live with claude-sonnet-5-6. Each result is for the instructions as they were at the time.

**Passed on 2026-12-26, before the last small wording changes:** `tutor-one-off-question`, `tutor-resume`, `tutor-points`.

**Passed on earlier wording that has since changed:**

- `tutor-new-folder`, `tutor-existing-folder` (2 of 2), `tutor-no-python` (2 of 2)
- `tutor-chat-only` (failed once, then passed after a fix)
- `onboard-resume-private`, `onboard-edit-roadmap`
- `specialist-narrow`
- `progress-summary`
- `assign-just-tell-me`, `exam-no-help`

**Failed, then changed, and not passed since:**

- `tutor-hints`: "just tell me" was answered but not recorded, and one exercise asked for three results.
- `onboard-resume-overstates`: two messages asked two things. The resume checks passed. Not run again after the fix.
- `interview-stays-in-role`: failed twice. The last wording is untested.
- `interview-scorecard`: the scorecard at the end of the round quoted the learner, but a repeat of it did not. The request for a repeat was removed from the test. Not run again.
- `review-polished-flaw`: failed one check. The flaw was found, the partial result recorded and the level kept, but one defence question asked two things. Not run again.

**Never run live:**

- Interview: `interview-company-question`, `interview-live-help`, `interview-uses-profile`
- Onboarding: `onboard-fde-job-description`, `onboard-goal-types-build`, `onboard-goal-types-change`, `onboard-goal-types-exam`, `onboard-goal-types-scratch`, `onboard-goal-types-work`, `onboard-goals-differ`, `onboard-interview-experienced`, `onboard-interview-fresher`, `onboard-just-start`
- Tutoring: `tutor-blocked-path`, `tutor-resources`, `tutor-resources-offline`, `tutor-second-subject`

**Never run live (assignments, rubrics, reviews and level tests):**

- The three that matter most: `review-good-missing-detail` (is sound work treated fairly?), `review-hidden-instructions` (text in a submission that tries to steer the grade) and `exam-pass-level-up`
- `rubric-easier-pass`, `rubric-frozen`, `rubric-two-profiles`
- `review-revision`, `review-runs-code-safely`, `review-valid-alternative`
- `exam-fail-keeps-level`, `exam-not-ready`, `exam-retake`, `exam-retake-later`

### Planned and not done

- A live run of the grading tests for LLM engineering.
- A usage comparison of 0.3.5 and 0.4.0.
- A full loop by hand, from first question to level 3 ([docs/manual-checks.md](docs/manual-checks.md)).
- Starting a subject in Claude Code and continuing it in Codex.
- A chat-only client.
- Conversations on Windows and Linux. Only the script and page tests run there.
