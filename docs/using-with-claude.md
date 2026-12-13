# Using kvm with Claude

Claude can run kvm for you. You say what you want in plain words; Claude checks the setup, runs
kvm, and reports what it cut.

## Install

You need [Claude Code](https://claude.com/claude-code), Python 3.10+ and FFmpeg.

```bash
uv tool install git+https://github.com/danju4rizzl/kv-media   # or: pipx install git+...
claude plugin marketplace add danju4rizzl/kv-media
claude plugin install kvm@kv-media
```

Restart Claude Code afterwards. If FFmpeg or kvm is missing, install the plugin first and ask Claude
to set kvm up: it tells you what it will install before doing it.

**Gemini API key.** Removing pauses is free and local. Words, transcripts and concise edits need a
key from https://aistudio.google.com/apikey, saved by you in `~/.config/kvm/.env` as
`GEMINI_API_KEY=...`. Do not paste it into the chat. The free tier has a daily limit on
transcription requests (kvm sends one per 3 minutes of audio).

## The skills

| Skill | Use it to | What gets cut |
|---|---|---|
| `clean-recording` | tidy any recording | pauses, ums, repeats and restarted sentences |
| `kvm-lesson-edit` | make a lesson or talk concise | the above, plus tangents, history, detours and second ways of doing the same thing |

Claude picks the skill from what you ask. You can also call one by name.

### Clean a recording

> remove the pauses and ums from talk.mp4

```
/kvm:clean-recording talk.mp4 pauses and fillers
```

Claude previews the cuts first and exports when you agree.

### Make a lesson concise

> make "Cloning a repository.mkv" concise; students should be able to clone and run the project

```
/kvm:kvm-lesson-edit lesson.mkv clone and run the project
```

Claude transcribes the recording, decides what teaches, renders the shorter video, then checks it by
re-transcribing it and looking at frames. It does not listen to the audio.

Helpful things to say:

- what the viewer should be able to do afterwards
- a target length ("about 5 minutes")
- anything that must stay ("keep the part about credits")
- afterwards: "put the Docker part back" (every cut is marked `~~like this~~` in the new
  `_transcript.md`)

Give Claude the **original** recording, not an earlier export.

## Before you publish

- Watch and listen to the whole result.
- Look for anything private on screen: keys, logins, client work, browser tabs, recent-project lists.
- Editing cannot add what was never recorded, such as a final result that is not on screen.

Your recording's audio is sent to Google Gemini for transcription, and Claude reads the transcript
and looks at sample frames. Do not use this on material you may not share with those services.

## Update or remove

```bash
claude plugin marketplace update kv-media && claude plugin update kvm@kv-media
claude plugin uninstall kvm@kv-media
uv tool upgrade kv-media        # the kvm command itself
```

## Other agents

Ask your agent to read and follow
[llms.txt](https://raw.githubusercontent.com/danju4rizzl/kv-media/main/llms.txt). It covers copying
the skill folders from [`plugin/skills/`](../plugin/skills/) for agents that read `SKILL.md`.
