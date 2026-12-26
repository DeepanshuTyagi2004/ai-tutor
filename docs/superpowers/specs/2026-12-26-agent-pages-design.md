# Course pages made by the agent: design

Status: chosen by the owner on 2026-12-26. It replaces an unreleased design in which the script built the pages from parts.

## Why

A learner expected to be taught on a page, not in the terminal. The owner wants a course for any topic: easy language, simple comparisons, interactive, complete, and growing with the learner.

## Approaches

1. **The script builds pages from ready parts, labs in a sealed frame.** Even look and stronger safety, but a lot of code to keep, and it limits what a page can be. Built in part, then dropped.
2. **Instructions only, script removed.** The agent would also keep levels and review dates. It makes mistakes with those over many sessions.
3. **Instructions for pages, script for progress.** Chosen. The learner's agent can design and write pages. The script keeps what must always be right.

## Decisions

- The plugin is a light set of instructions, guidelines and process. The learner's agent does the building. The instructions carry the look and quality bar of the sample the owner approved: exact colours, type, spacing and page parts, with no page code.
- `skills/tutor/references/pages.md` holds the rules: files, planning, teaching by questions, animations, behaviour, look, safety and checking. What to do when points come back is in `page-replies.md`.
- Lessons ask one everyday, common-sense question at a time. Lesson questions are multiple choice. Tests, assignments and interviews use the learner's own work.
- No important term or detail is skipped, however long the course gets.
- The agent makes every animation for the lesson and the learner. No sample lesson, question or animation ships, not even in the instructions.
- The design and shared behaviour are written once in a course. After that only the lesson is new, to save the learner's plan.
- Levels shown on pages are copied from the script. Pages never change them.
- Before the learner gets a lesson, a second agent that did not write it checks its facts against sources (`skills/tutor/references/fact-check.md`).
- Lessons with `content.html` (version 0.1) still work through the script.

## Accepted limits

- Pages vary in look and quality, and some will have mistakes.
- Page code is not checked by the script and runs without a sealed frame. The rules require a policy that blocks loading from the network, and forbid running code from shared lessons.

## Done when

Unrelated topics, technical and not, are taught live to different learners. The pages follow the rules, work on a wide and a narrow screen, and answer a pasted doubt on the page.
