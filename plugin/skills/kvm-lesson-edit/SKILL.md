---
name: kvm-lesson-edit
description: Make a course or tutorial recording concise with kvm (kv-media) by reading its transcript for meaning and cutting tangents, backstory, banter, repeats and detours, not just pauses and fillers. Use when the user says a video is too long, wants irrelevant talk removed, or asks to make a lesson, tutorial or talk concise. For only pauses, fillers and repeats, use clean-recording.
argument-hint: "[file] [what the viewer should learn]"
---

# Concise lesson edit with kvm

kvm alone removes pauses, fillers and stumbles. It cannot tell a tangent from the lesson. You read the transcript, decide what teaches, and kvm makes the cuts. Always work from the ORIGINAL recording, not a file kvm already exported: the `_cuts.txt` next to an export names its source.

If the user gave arguments, they are: `$ARGUMENTS`

This needs `kvm`, FFmpeg and a Gemini API key. If any is missing, follow the setup steps of the
`clean-recording` skill first. Never print or ask for the key in the chat.

## 1. Get the transcript

Look for an existing `*_transcript.md` without strikes for that source first. Otherwise `kvm "FILE" --transcript`. A saved transcript is reused for free; a new one costs one Gemini request per 3 minutes of audio (free tier: 25 a day).

Also check `kvm_output/` for an earlier edit of the same recording, and tell the user if there is one.

## 2. Decide what stays

Read the whole transcript. Write down in one sentence what the student can do after the lesson, then keep only what serves it.

Keep: a short hook or reason, each action in order, the exact command or click, what the result should look like, one-line definitions of terms the student needs, warnings that prevent a real mistake.

Cut:
- History, background and feature tours of a tool ("Bun also has a test runner..."). One sentence on what it is and why we use it is enough.
- Second and third ways to do the same thing, unless students on another OS need it.
- Personal setup, recording problems, apologies, "let me zoom in", sign-offs.
- The same point made again; keep the clearest take, which is often the last.
- Promises the video never delivers ("I'll show you this in a minute").
- Waiting for installs and loading.

Never cut a step, command or click the student must do, or a line that a kept line depends on. Never change what the speaker meant. If a claim is wrong or a promised result is missing on screen, tell the user; editing cannot fix it.

A short lesson usually lands between 3 and 8 minutes, but clarity decides, not a number. Use the
user's target length if they gave one.

## 3. Write the keep list and read it aloud

In a temporary folder, write `keep.txt` (format at the top of `scripts/keep.py`): line numbers, or `12: phrase | phrase` to keep parts of a line. Group it with `#` section comments. Then:

    python "${CLAUDE_SKILL_DIR}/scripts/keep.py" TRANSCRIPT.md keep.txt OUTDIR/NAME_transcript.md

(`scripts/keep.py` sits next to this file.) It prints the script as viewers will hear it. Read it top to bottom and fix it until every sentence is complete and follows from the one before. Start and end phrases at natural breaks; speech cut mid-sentence sounds wrong even when the words read well. Order cannot change.

## 4. Render

    kvm "FILE" --edits OUTDIR/NAME_transcript.md --pauses --fillers --no-ai-review --no-pack-dir --min-pause 0.5 --keep 0.15 -o OUTDIR/NAME.mp4

Use a new name; never overwrite an earlier export. Pipe output through `tr '\r' '\n' | tail` as the progress bar is long. Allow up to 10 minutes.

If Windows blocks the write (Controlled Folder Access), kvm names the programs to allow. Either tell
the user, or render into a folder that is not protected and say where it is.

## 5. Check the result before reporting

1. Re-transcribe it (`kvm NAME.mp4 --transcript --no-pack-dir -o SCRATCH/check.md`) and look for clipped words and sentences that run together. Fix keep.txt, delete the struck transcript you generated, and render again if needed.
2. Make contact sheets (`ffmpeg -ss N -t 120 -i NAME.mp4 -vf "fps=1/5,scale=640:-1,tile=4x6" -frames:v 1 sheet.png`) and look at them for passwords, keys, client work, open-tab and recent-project lists, and for jumps where the student would miss a step. Frames 5 s apart can miss a flash; say so.

## 6. Report

Give the old and new length, the file, the main topics removed (so the user can ask for one back), and anything editing could not fix. Say that you checked by transcript and frames, not by listening.
