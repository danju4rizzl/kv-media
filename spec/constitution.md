# kvm Constitution
**Version:** 1.0.0 · **Ratified:** 2026-12-13 · **Last amended:** 2026-12-13

kvm removes the unimportant parts of a recording (pauses, filler words, repeats, stumbles) and leaves
the voice untouched. This file holds only the lasting principles of the project. Every human and AI
agent working on kvm reads it first.

## Sources of Truth
When documents disagree, the higher one wins:

1. `spec/constitution.md` (this file): principles every decision must respect.
2. `spec/NNN-feature-name.md`: what one feature does and how success is measured.
3. `AGENTS.md`: day-to-day working rules.
4. `ROADMAP.md`: what is built, what is next, and why.
5. Code.

`README.md`, `llms.txt` and `plugin/` describe kvm to users and agents, and must match what it does.

## Core Principles

### I. Do No Harm to the Voice (non-negotiable)
This is why kvm exists.
- The default job is cut only. Denoise, speed and loudness changes are opt-in, never on by default.
- Keep the source sample rate and channel layout. Audio stays in float, with one lossy encode, at the end.
- Cuts are padded and joins are crossfaded, so the start and end of a word are never clipped.
- Sound and picture stay in sync, however many cuts there are.
- A change to the audio path is checked by measurement on a real recording before it ships.

### II. The User Decides What Is Cut
- The wizard shows every cut before it writes anything, and any cut can be kept. Direct mode has `--dry-run`.
- AI only suggests. The user approves each suggestion, or sets the confidence level that approves it.
- Cut decisions are made by local code from word times. AI never edits the media.
- Every export with cuts comes with a report of what was removed.

### III. Never Lose the User's Work (non-negotiable)
- The source file is never changed or overwritten.
- A transcript the user has edited is never replaced.
- Problems that would stop the export are found before the questions and paid calls, not after.

### IV. Works From Any Folder
- Run from any folder, kvm creates `kvm_output/` there and puts its results in it, unless `--output`
  says otherwise.
- Dry runs and cancelled runs leave no output files or empty folders behind.
- Windows, macOS and Linux are supported; pasted and dragged paths work in each one's usual terminals.

### V. Simple to Use, Clear When It Fails
- `kvm` with no arguments asks plain questions with sensible defaults.
- What the wizard can remove or export can also be done with flags, so scripts and agents can use kvm.
- An error says what happened and what to do next, in plain words. Where possible the user can fix it
  and try again without starting over.

### VI. Frugal, Private Use of AI
- Work that needs no AI (pauses, cutting by editing the transcript) runs locally and free.
- A recording is transcribed once; transcripts and AI reviews are cached and reused.
- Media and transcripts go only to the configured AI provider, and only for a feature that needs it.
- API keys live in the environment or an ignored `.env` file. They are never printed, logged or committed.
- Each AI job has one default model, named in one place in the code. A retired model is removed, not
  kept as a first attempt.

### VII. Spec Before Code
- A new feature or a change in behaviour starts as a short spec in `spec/` with acceptance criteria.
  Bug fixes, wording and small tweaks do not need one.
- Features shipped before 2026-12-13 are described by `README.md` and `ROADMAP.md`; they get a spec when
  their behaviour next changes.
- The spec, code, tests and user documents change together.
- One feature at a time: build the roadmap item marked `Next`, or what the owner asks for.
- Prefer the simplest design that meets the spec.

### VIII. Proven Before Done
- Behaviour is covered by automated tests, and a bug fix comes with a test that fails without it.
- Tests never call the real AI provider and never need a key.
- Work is reported as done only after the full test suite passes. Anything not checked is said plainly.

## Technical Constraints
- Python 3.10 or newer; FFmpeg and ffprobe run as subprocesses.
- Few dependencies: a new runtime dependency needs the owner's approval.
- Processing order is fixed: transcribe and detect cuts, apply cuts, denoise, speed, loudness, subtitles,
  assemble. Cut times always refer to the original recording.
- The job and plan logic stays separate from the wizard and command line, so other interfaces can use it.
- Text files are written as UTF-8.

## Development Workflow
1. Spec → 2. Clarify open questions → 3. Build with tests → 4. Run the full suite → 5. Try it on a real
recording when media output changes → 6. Update the documents and `docs/agent-log.md`.

Every spec includes a short "constitution check" confirming that no principle is broken.

**Ask the owner first** before committing, pushing or publishing, deleting user files, or adding a
dependency. Media, exports and secrets are never committed.

## Governance
- This constitution overrides any other guidance in the project.
- Amendments need the owner's approval, are written down with the reason, and bump the version:
  MAJOR for a removed or redefined principle, MINOR for a new principle or section, PATCH for wording.
- A change that conflicts with a principle requires amending the constitution first.

## Amendment Log
- **1.0.0 (2026-12-13):** First version, drawn from the rules already in `AGENTS.md` and `ROADMAP.md`.
