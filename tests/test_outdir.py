from pathlib import Path

import pytest

from kv_media import cli, outdir, pipeline, wizard


@pytest.fixture
def blocked(monkeypatch):
    """Creating a folder under a blocked one fails the way Controlled Folder Access does."""
    roots: list[Path] = []
    real = Path.mkdir

    def mkdir(self, *args, **kwargs):
        if any(r == self or r in self.parents for r in roots):
            raise FileNotFoundError(2, "The system cannot find the file specified", str(self))
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "mkdir", mkdir)
    return roots


def _clip(folder: Path) -> Path:
    clip = folder / "clip.mp4"
    clip.write_bytes(b"x")
    return clip


def test_check_leaves_nothing_behind(tmp_path):
    outdir.check(tmp_path / "a" / "kvm_output")
    assert list(tmp_path.iterdir()) == []


def test_check_keeps_an_existing_folder(tmp_path):
    folder = tmp_path / "kvm_output"
    folder.mkdir()
    outdir.check(folder)
    assert folder.is_dir() and list(folder.iterdir()) == []


def test_blocked_folder_message(tmp_path, blocked, monkeypatch):
    blocked.append(tmp_path)
    with pytest.raises(outdir.OutputFolderError) as exc:
        outdir.check(tmp_path / "kvm_output")
    assert str(tmp_path / "kvm_output") in str(exc.value)
    assert "-o" in str(exc.value)
    if outdir.os.name == "nt":
        assert str(outdir.python_program()) in str(exc.value)


def test_ffmpeg_blocked_is_reported(tmp_path, monkeypatch):
    monkeypatch.setattr(outdir, "_ffmpeg_can_write", lambda _f: "FFmpeg: denied")
    with pytest.raises(outdir.OutputFolderError, match="FFmpeg: denied"):
        outdir.check(tmp_path / "kvm_output")
    assert not (tmp_path / "kvm_output").exists()


def test_direct_mode_fails_before_planning(tmp_path, blocked, monkeypatch, capsys):
    clip = _clip(tmp_path)
    blocked.append(tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(pipeline, "make_plan", lambda *_a, **_k: pytest.fail("planned too early"))
    assert cli.main([str(clip), "--all"]) == 1
    assert "Cannot write to the output folder" in capsys.readouterr().err


def test_wizard_can_retry_or_use_another_folder(tmp_path, blocked, monkeypatch):
    work, other = tmp_path / "work", tmp_path / "other dir"
    work.mkdir()
    job = pipeline.Job(_clip(work))
    blocked.append(work)
    monkeypatch.chdir(work)
    answers = iter(["r", "o", str(other)])
    monkeypatch.setattr("builtins.input", lambda _p="": next(answers))
    assert wizard.ask_output(job)
    assert pipeline.paths.output_path(job.source, False, None, job.output) == other / "clip_kvm.mp4"


def test_wizard_quit_when_blocked(tmp_path, blocked, monkeypatch):
    job = pipeline.Job(_clip(tmp_path))
    blocked.append(tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("builtins.input", lambda _p="": "q")
    assert not wizard.ask_output(job)
