"""The lesson-edit skill's keep.py: what it strikes is exactly what kvm cuts."""

import subprocess
import sys
from pathlib import Path

import pytest

from kv_media import edits, transcript_md
from kv_media.transcribe import Word

SCRIPT = Path(__file__).parents[1] / "plugin/skills/kvm-lesson-edit/scripts/keep.py"
TEXT = "Today we clone the repo. It has a long history. Run bun install now."
WORDS = [Word(w, i * 0.4, i * 0.4 + 0.3) for i, w in enumerate(TEXT.split())]


def run(tmp_path, keep, transcript=None):
    source, target = tmp_path / "a_transcript.md", tmp_path / "b_transcript.md"
    source.write_text(transcript or transcript_md.build(WORDS, Path("a.mp4"), 10.0), encoding="utf-8")
    (tmp_path / "keep.txt").write_text(keep, encoding="utf-8")
    before = source.read_bytes()
    done = subprocess.run([sys.executable, str(SCRIPT), str(source), str(tmp_path / "keep.txt"), str(target)],
                          capture_output=True, text=True, encoding="utf-8")
    assert source.read_bytes() == before
    return done, target


def test_unlisted_words_are_the_ones_cut(tmp_path):
    done, target = run(tmp_path, "# clone\n1\n3: run BUN install\n")
    assert done.returncode == 0, done.stderr
    result = edits.edit_cuts(target.read_text(encoding="utf-8"), WORDS)
    assert not result.not_found
    assert " ".join(c.text for c in result.cuts) == "It has a long history. now."


@pytest.mark.parametrize("keep, message", [
    ("1: the history\n", "phrase not found"),
    ("9\n", "No such transcript line"),
    ("3\n1\n", "out of order"),
])
def test_bad_keep_list_writes_nothing(tmp_path, keep, message):
    done, target = run(tmp_path, keep)
    assert done.returncode != 0 and message in done.stderr
    assert not target.exists()


def test_transcript_with_strikes_is_refused(tmp_path):
    struck = transcript_md.build(WORDS, Path("a.mp4"), 10.0).replace("long", "~~long~~")
    done, target = run(tmp_path, "1\n", struck)
    assert done.returncode != 0 and "already has strikes" in done.stderr
    assert not target.exists()
