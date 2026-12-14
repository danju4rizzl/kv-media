# Spec 009: Local Whisper engine (fallback to Gemini)

**Roadmap item:** 9 (`--engine whisper`). **Status:** Draft, branch `feat/local-whisper`.

## Why
Gemini's free tier allows 25 transcription requests a day, so one long recording can stop halfway
(a 21-minute lesson needs 8 requests; the last part failed on 2026-12-14 with a daily-quota error).
A transcript that is partly missing cannot be cleaned safely. A local engine transcribes on this PC,
with no quota and no key, so work can carry on while the Gemini quota resets.

## What
- `kvm FILE --engine whisper` transcribes the audio locally with `faster-whisper` (Whisper, run on the
  CPU) and produces the same word-timed records that Gemini produces. Cut logic, transcript format,
  the transcript `.md`, strikes (`--edits`) and exports are unchanged.
- `--engine gemini` stays the default. Without `--engine`, behaviour is exactly as before.
- The engine is chosen per run. kvm never mixes engines in one transcript and never switches engines
  silently.
- Install is optional: `pip install "kv-media[whisper]"`. The Gemini-only install stays small.
- Model: `small` by default (CPU-friendly); `KVM_WHISPER_MODEL` picks another Whisper size. The model
  is downloaded once on first use and needs the network for that download only.
- Language is English (`en`), fixed for now.
- Whisper often drops filler sounds ("um", "ah"), so the transcription is given a short prompt full of
  fillers, which encourages it to keep them. How well it does is measured, not assumed (see below).
- Transcripts are cached per engine and model, so a Gemini transcript is never reused for Whisper, or
  the reverse.
- When Gemini fails for every part, the message suggests `--engine whisper`.

## Acceptance criteria
1. `kvm FILE --engine whisper --fillers` transcribes with no Gemini key and no network call after the
   model is downloaded, and writes the same kinds of output as the Gemini path.
2. Whisper word records have the same fields and meaning as Gemini's (`text`, `start`, `end` in seconds
   from the start of the original recording). Empty words and words with end before start are dropped.
3. The transcript cache is keyed by the engine and its model. A Gemini cache entry is not returned for
   `--engine whisper`, and the reverse.
4. Without the optional package, `--engine whisper` stops with one plain message that gives the install
   command and says nothing was changed. The default Gemini path is unaffected.
5. `--engine gemini` (or no flag) behaves exactly as before this change.
6. A Gemini failure for every part mentions `--engine whisper` in its message.
7. Tests never load a real Whisper model and never call Gemini.
8. Measured on a real recording (the first 18 minutes of "Deploy your code fast", which has a complete
   Gemini transcript for that range): the number of filler words Whisper keeps is compared with Gemini's,
   and the result is written in this spec. This is a report, not a pass/fail threshold; if Whisper keeps
   far fewer fillers, that is stated in the roadmap changelog so the user knows the fallback's limit.

## Constitution check
- I. Voice: no audio path change. Extraction to 16 kHz mono is used only for recognition, the same as the
  Gemini upload; the export still uses the original audio.
- II. User decides: Whisper only transcribes; cut decisions stay in local code.
- III. Work kept: the source is not changed; existing transcripts are not replaced (separate cache keys).
- IV. Any folder: the temporary audio file lives in a temporary folder and is removed afterwards.
- V. Simple: one flag, one default, one install command.
- VI. Frugal, private: a local engine saves Gemini quota and keeps the audio on this PC. Its dependency is
  optional and needs the owner's approval, which the owner gave on 2026-12-14.
- VII. Spec first: this file, written before the code.
- VIII. Proven: unit tests with a fake model; full test suite run before reporting done.

## Measurements
Recording: "Deploy your code fast" (21m 18s), model `small`, CPU, int8.
- Full run: completed on the whole recording in about 5 minutes; 2,587 words; no failures.
- Fillers: **2 filler words in 2,601 words**. The speaker says "um" and "uh" many times, so Whisper
  keeps very few even with the filler prompt. The fallback therefore cannot be trusted for filler
  removal on its own; use it for transcripts and pause/word cuts, and check fillers by ear.
- Gemini comparison for 0-18 min: not completed. The partial Gemini transcript for that range was lost
  from its output folder before the comparison, so the filler recall figure above has no baseline yet.
- Content quality: sentences and commands are right; product names are often misspelled
  ("Tan stack", "super base", "Git cracking"), so check names in the SEO text by hand.
