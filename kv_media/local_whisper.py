"""Local transcription with Whisper (faster-whisper, CPU). Fallback when Gemini is unavailable.

Spec: spec/009-local-whisper.md. Only the recognition runs here; cut decisions stay in local code and
the export still uses the original audio. Results are the same transcribe.Word records Gemini gives.

The package is optional: pip install "kv-media[whisper]".
"""

from __future__ import annotations

import os
import tempfile
import wave
from pathlib import Path
from typing import Callable

from kv_media import ffmpeg, transcribe


def read_wav_samples(path: Path):
    """16-bit mono WAV -> float32 samples in -1..1. Read here, not by PyAV, so no audio-library
    version can break the transcription."""
    import numpy as np

    with wave.open(str(path), "rb") as wav:
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
            raise transcribe.TranscribeError("Whisper needs 16-bit mono audio; the extracted audio is not.")
        raw = wav.readframes(wav.getnframes())
    return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0

ENGINE = "whisper"                 # the value of --engine whisper
DEFAULT_MODEL = "small"            # one default, named here; KVM_WHISPER_MODEL overrides
MODEL_ENV = "KVM_WHISPER_MODEL"
LANGUAGE = "en"
# A prompt full of filler sounds nudges Whisper to write them down instead of dropping them.
FILLER_PROMPT = "Um, so, uh, I mean, ah, erm, hmm, like, you know, ah, um, so, uh."
INSTALL_HINT = 'pip install "kv-media[whisper]"'


def model_name() -> str:
    return (os.environ.get(MODEL_ENV) or DEFAULT_MODEL).strip()


def engine_id() -> str:
    """Cache key part: a Whisper transcript is only reused with the same model."""
    return f"{ENGINE}:{model_name()}"


def _load_model_class():
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise transcribe.TranscribeError(
            f"Local Whisper is not installed. Install it with:  {INSTALL_HINT}  "
            "(nothing was changed; Gemini is still available without it)"
        ) from exc
    return WhisperModel


def _words_from(segments, duration: float, progress: Callable[[float], None] | None) -> list[transcribe.Word]:
    words: list[transcribe.Word] = []
    for segment in segments:
        for item in segment.words or []:
            text = (item.word or "").strip()
            if not text or item.start is None or item.end is None or item.end < item.start:
                continue
            words.append(transcribe.Word(text, round(float(item.start), 3), round(float(item.end), 3)))
        if progress and duration > 0:
            progress(min(1.0, float(segment.end) / duration))
    return words


def transcribe_file(info: ffmpeg.MediaInfo, progress: Callable[[float], None] | None = None) -> list[transcribe.Word]:
    """Word-timed transcript of the file's first audio track, computed on this PC."""
    model_class = _load_model_class()
    with tempfile.TemporaryDirectory(prefix="kvm-whisper-") as tmp:
        wav = Path(tmp) / "speech.wav"
        ffmpeg.run(["-y", "-i", str(info.path), "-map", f"0:{info.audio_index}", "-vn",
                    "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav)],
                   what="preparing audio for Whisper")
        try:
            model = model_class(model_name(), device="cpu", compute_type="int8")
            segments, _ = model.transcribe(
                read_wav_samples(wav),
                language=LANGUAGE,
                word_timestamps=True,
                initial_prompt=FILLER_PROMPT,
                vad_filter=False,      # VAD can drop quiet fillers; keep every sound
            )
            words = _words_from(segments, info.duration, progress)
        except transcribe.TranscribeError:
            raise
        except Exception as exc:
            raise transcribe.TranscribeError(f"Local Whisper failed: {exc}") from exc
    if not words:
        raise transcribe.TranscribeError("Local Whisper found no words. Is there speech in this file?")
    return words
