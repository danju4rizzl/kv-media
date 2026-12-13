# Spec: concise lesson edit skill

## Why
Pauses, fillers and repeats are not the only waste. A speaker drifts into history, tool tours and
detours, and only something that understands the transcript can tell those from the lesson.

## What
A plugin skill, `kvm-lesson-edit`: the agent reads the transcript, lists what to keep, `keep.py`
strikes out the rest, and kvm cuts the strikes (`--edits`). kvm itself makes no new AI call.

## Acceptance criteria
- `keep.py` strikes every word not listed, in a new file; the source transcript is not changed.
- The strikes it writes are read back by `edits.py` as exactly the unlisted words.
- A phrase that is not in its line, a line that does not exist or is out of order, and a transcript
  that already has strikes stop with a message and write nothing.
- Deliberate transcript strikes may remove more than 80% of a recording; the 80% safeguard still
  applies to the automatic cuts on what is left.
- The plugin installs both skills, and no skill contains anything specific to one user or machine.

## Constitution check
No principle is broken: the source is never changed (III), no new dependency or AI call (VI, Technical
Constraints), and cuts are made by local code from word times (II). The agent only proposes what to
keep; the user can read and change the marked-up transcript.
