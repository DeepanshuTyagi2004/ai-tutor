---
name: progress
description: Use in an AI Tutor learning session when the learner asks where they stand, what level they are at, or what to do next.
---

# Progress

This is a placeholder. Progress reporting is not built yet.

To confirm the installation, run the shared script and show the learner its exact output. The script is at `../tutor/scripts/tutor.py`, relative to the folder that holds this `SKILL.md`, not to the current working folder. Do not `cd` into the skill folder, because the client may refuse. Instead, join that folder's full path with the relative path, quote it, and run it:

```text
python3 "<folder of this SKILL.md>/../tutor/scripts/tutor.py" version
```

If the command fails, show the error. Do not guess the version.
