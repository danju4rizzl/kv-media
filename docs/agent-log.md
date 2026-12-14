# Agent Log

## [2026-12-13] Claude usage guide

- **Problem:** Using kvm through Claude, and the two skills, was described only in passing.
- **Solution:** Added `docs/using-with-claude.md`, linked from `README.md` and `llms.txt`.

## [2026-12-13] Lesson edit skill and heavy transcript edits

- **Problem:** Pauses and fillers left lessons long: tangents and detours stayed. Cutting them by striking the transcript hit the 80% safeguard.
- **Solution:** Added the `kvm-lesson-edit` plugin skill with `scripts/keep.py`; the safeguard now judges only the automatic cuts. Version 0.4.0.

## [2026-12-13] Project constitution

- **Problem:** The project's principles were spread over `AGENTS.md` and `ROADMAP.md`, with no spec process.
- **Solution:** Added `spec/constitution.md` (v1.0.0) and pointed `AGENTS.md` to it.

## [2026-12-13] One Gemini text model

- **Problem:** Titles and the AI review asked a retired Gemini model first, so every run showed a 400 error before falling back.
- **Solution:** Both now use `gemini-3.1-flash-lite` (`gemini_text.DEFAULT_MODEL`); the old model and the fallback list are gone.

## [2026-12-13] Output folder check before work starts

- **Problem:** Run from a folder under Videos, the export failed at step 6 with a misleading `[WinError 2]`: Windows Controlled Folder Access blocked `python.exe` from creating `kvm_output/`. All answers were lost.
- **Solution:** Added `outdir.py`: tests that Python and FFmpeg can write to the output folder before transcribing, and names the programs to allow. The wizard offers try again / another folder / quit. `--dry-run` still writes nothing.

## [2026-11-18 21:15] Pack directory CLI flag, config toggle and plugin update

- **Problem:** Users needed the ability to choose whether pack exports are isolated in dedicated subfolders or written flat to the root output folder, and the plugin needed support for this option.
- **Solution:** Added `--pack-dir` and `--no-pack-dir` CLI flags to `cli.py`, added `pack_dir_auto()` and `pack_dir` field to `pipeline.Job` reading the `KVM_PACK_DIR` environment/.env toggle, updated `pipeline.apply_title` to respect this setting, updated the Claude Code plugin skill (`clean-recording/SKILL.md`) and manifest files, updated `.env.example`, and added unit and integration tests.

## [2026-11-18 20:07] Pack output directory isolation

- **Problem:** When an AI title and SEO pack were generated, all companion files (video export, transcript, cuts report, and SEO pack) were placed flat in `kvm_output/`, making it difficult to locate and organize files belonging to specific runs.
- **Solution:** Implemented `unique_pack_dir` in `titles.py` and updated `pipeline.apply_title` so that when a pack is generated, all corresponding output files are contained within their own subdirectory named after the slug (e.g. `kvm_output/terminal-basics-for-ai-master-commands/`). Also updated `edits.find_edited` to search subdirectories for struck transcripts and added comprehensive unit and integration tests.

## [2026-12-14] Local Whisper engine (spec 009, fallback to Gemini)

- **Problem:** Gemini's free tier allows 25 transcriptions a day. A 21-minute lesson needs 8 requests, and the last part failed with a daily-quota error, leaving the transcript incomplete.
- **Solution:** Added `--engine whisper` (`kv_media/local_whisper.py`, faster-whisper on the CPU, optional extra `kv-media[whisper]`). It produces the same word records as Gemini. The transcript cache is keyed by engine and model, so transcripts are never mixed. The Gemini failure message now points to the fallback. Tests use a fake model (13 new tests); the full suite passes.
- **Decision:** No silent switch between engines. The user chooses per run.
