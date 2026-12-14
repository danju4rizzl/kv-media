"""Local Whisper engine (spec 009). The model is always faked: no download, no real recognition."""

import sys
import types
from pathlib import Path

import pytest

from kv_media import cli, ffmpeg, local_whisper, pipeline, transcribe


def _info(path: Path = Path("lesson.mp4"), duration: float = 60.0) -> ffmpeg.MediaInfo:
    return ffmpeg.MediaInfo(path=path, duration=duration, audio_index=1, sample_rate=48000, channels=2,
                            audio_codec="aac", video_index=0, fps=None, video_offset=0.0)


class _Item:
    def __init__(self, word, start, end):
        self.word, self.start, self.end = word, start, end


class _Segment:
    def __init__(self, end, words):
        self.end, self.words = end, words


def _install_fake(monkeypatch, segments, calls):
    """Put a fake faster_whisper module in place. ``calls`` records how the model was used."""

    class FakeWhisperModel:
        def __init__(self, name, device, compute_type):
            calls["init"] = (name, device, compute_type)

        def transcribe(self, audio, **options):
            calls["audio"] = audio
            calls["options"] = options
            return iter(segments), None

    module = types.ModuleType("faster_whisper")
    module.WhisperModel = FakeWhisperModel
    monkeypatch.setitem(sys.modules, "faster_whisper", module)


@pytest.fixture
def no_ffmpeg(monkeypatch):
    """Audio extraction is not under test here: record the call and write a short silent 16 kHz
    mono WAV where FFmpeg would have written it."""
    import wave

    calls = []

    def fake_run(args, what):
        calls.append(args)
        with wave.open(args[-1], "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(16000)
            wav.writeframes(b"\x00\x00" * 1600)

    monkeypatch.setattr(local_whisper.ffmpeg, "run", fake_run)
    return calls


def test_words_are_mapped_to_the_shared_word_records(monkeypatch, no_ffmpeg):
    calls = {}
    segments = [_Segment(3.0, [_Item(" So", 0.0, 0.4), _Item(" um", 0.5, 0.9), _Item("  ", 1.0, 1.1)]),
                _Segment(6.0, [_Item(" run", 3.2, 3.6), _Item(" bad", 4.0, 3.9)])]   # end < start: dropped
    _install_fake(monkeypatch, segments, calls)

    words = local_whisper.transcribe_file(_info())

    assert words == [transcribe.Word("So", 0.0, 0.4), transcribe.Word("um", 0.5, 0.9),
                     transcribe.Word("run", 3.2, 3.6)]


def test_fillers_prompt_word_times_and_cpu_are_used(monkeypatch, no_ffmpeg):
    calls = {}
    _install_fake(monkeypatch, [_Segment(1.0, [_Item(" hi", 0.0, 0.5)])], calls)

    local_whisper.transcribe_file(_info())

    assert calls["init"][1:] == ("cpu", "int8")
    assert calls["options"]["word_timestamps"] is True
    assert calls["options"]["vad_filter"] is False          # VAD could drop quiet fillers
    assert "um" in calls["options"]["initial_prompt"].lower()
    assert calls["options"]["language"] == "en"


def test_audio_is_extracted_as_mono_16k_for_recognition_only(monkeypatch, no_ffmpeg):
    calls = {}
    _install_fake(monkeypatch, [_Segment(1.0, [_Item(" hi", 0.0, 0.5)])], calls)

    local_whisper.transcribe_file(_info())

    args = no_ffmpeg[0]
    assert args[args.index("-ac") + 1] == "1"
    assert args[args.index("-ar") + 1] == "16000"
    assert "-map" in args and "0:1" in args


def test_progress_reports_position_in_the_recording(monkeypatch, no_ffmpeg):
    calls, seen = {}, []
    _install_fake(monkeypatch, [_Segment(15.0, [_Item(" a", 0, 1)]), _Segment(30.0, [_Item(" b", 20, 21)])], calls)

    local_whisper.transcribe_file(_info(duration=30.0), progress=seen.append)

    assert seen == [0.5, 1.0]


def test_missing_package_gives_one_plain_message(monkeypatch, no_ffmpeg):
    monkeypatch.setitem(sys.modules, "faster_whisper", None)     # import raises ImportError

    with pytest.raises(transcribe.TranscribeError) as err:
        local_whisper.transcribe_file(_info())

    assert 'pip install "kv-media[whisper]"' in str(err.value)
    assert "nothing was changed" in str(err.value)


def test_no_words_is_an_error_not_an_empty_success(monkeypatch, no_ffmpeg):
    _install_fake(monkeypatch, [_Segment(1.0, [])], {})

    with pytest.raises(transcribe.TranscribeError):
        local_whisper.transcribe_file(_info())


def test_model_failure_is_reported_in_plain_words(monkeypatch, no_ffmpeg):
    module = types.ModuleType("faster_whisper")

    class Broken:
        def __init__(self, *a, **k):
            raise OSError("no network to fetch the model")

    module.WhisperModel = Broken
    monkeypatch.setitem(sys.modules, "faster_whisper", module)

    with pytest.raises(transcribe.TranscribeError, match="no network"):
        local_whisper.transcribe_file(_info())


def test_model_name_default_and_override(monkeypatch):
    assert local_whisper.model_name() == "small"
    assert local_whisper.engine_id() == "whisper:small"
    monkeypatch.setenv("KVM_WHISPER_MODEL", "medium")
    assert local_whisper.engine_id() == "whisper:medium"


def test_cache_never_mixes_gemini_and_whisper(tmp_path):
    video = tmp_path / "lesson.mp4"
    video.write_bytes(b"x" * 5000)
    info = _info(video)
    gemini_words = [transcribe.Word("hello", 0.0, 0.5)]
    whisper_words = [transcribe.Word("hi", 0.0, 0.4)]

    transcribe.save_cached(info, gemini_words)
    transcribe.save_cached(info, whisper_words, local_whisper.engine_id())

    assert transcribe.load_cached(info) == gemini_words
    assert transcribe.load_cached(info, local_whisper.engine_id()) == whisper_words
    assert transcribe.load_cached(info, "whisper:medium") is None


def test_gemini_failure_message_points_to_the_fallback(monkeypatch, tmp_path):
    """Every part failing (e.g. the daily quota) must name the local fallback. No real call is made."""
    video = tmp_path / "lesson.mp4"
    video.write_bytes(b"x" * 5000)
    info = _info(video, duration=10.0)
    monkeypatch.setattr(transcribe, "load_cached", lambda info: None)
    monkeypatch.setattr(transcribe, "_make_chunk", lambda *a, **k: None)

    def quota_error(*a, **k):
        raise RuntimeError("429 RESOURCE_EXHAUSTED: daily quota")

    monkeypatch.setattr(transcribe, "_transcribe_chunk", quota_error)

    with pytest.raises(transcribe.TranscribeError, match="--engine whisper"):
        transcribe.transcribe(info, "fake-key", workers=1)


def test_cli_engine_flag_defaults_to_gemini_and_accepts_whisper():
    parser = cli.build_parser()
    assert parser.parse_args(["x.mp4", "--fillers"]).engine == "gemini"
    assert parser.parse_args(["x.mp4", "--fillers", "--engine", "whisper"]).engine == "whisper"
    with pytest.raises(SystemExit):
        parser.parse_args(["x.mp4", "--engine", "bogus"])


def test_whisper_job_needs_no_gemini_key(monkeypatch, tmp_path):
    video = tmp_path / "lesson.mp4"
    video.write_bytes(b"x" * 5000)
    info = _info(video)
    words = [transcribe.Word("um", 0.0, 0.3)]
    monkeypatch.setattr(local_whisper, "transcribe_file", lambda info, progress=None: words)
    monkeypatch.setattr(pipeline.keys, "find_key", lambda: None)

    job = pipeline.Job(source=video, engine="whisper")
    got = pipeline.get_words(job, info, ask_key=None)

    assert got == words
    assert transcribe.load_cached(info, local_whisper.engine_id()) == words
    assert pipeline.engine_label(job) == "whisper:small"
    assert pipeline.engine_label(pipeline.Job(source=video)) is None


def test_transcript_header_names_the_engine(tmp_path):
    from kv_media import transcript_md

    text = transcript_md.build([transcribe.Word("hi", 0.0, 0.4)], Path("lesson.mp4"), 5.0, "whisper:small")
    assert "Transcribed by: whisper:small" in text
