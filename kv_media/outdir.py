"""Create the output folder, and explain it clearly when the system refuses.

Windows "Controlled folder access" (ransomware protection) stops unknown programs from writing to
Videos, Documents, Pictures, Desktop and Music. Python then reports a misleading "[WinError 2]
cannot find the file", and FFmpeg is judged separately from Python, so both are tested up front
instead of failing at the export, after all the questions.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


class OutputFolderError(OSError):
    """The output folder cannot be created or written to. The message says what to do."""


def python_program() -> Path:
    """The python.exe Windows sees (a venv's python.exe only starts the base one)."""
    return Path(getattr(sys, "_base_executable", None) or sys.executable)


def ffmpeg_program() -> Path | None:
    """The real ffmpeg executable (Chocolatey puts a small launcher on PATH)."""
    found = shutil.which("ffmpeg")
    if not found:
        return None
    path = Path(found).resolve()
    if path.parent.name.lower() == "bin" and path.parent.parent.name.lower() == "chocolatey":
        real = sorted((path.parent.parent / "lib").glob("ffmpeg*/tools/**/ffmpeg.exe"))
        if real:
            return real[0]
    return path


def _blocked(folder: Path, reason: str) -> OutputFolderError:
    lines = [f"Cannot write to the output folder: {folder}", f"  ({reason})"]
    if os.name == "nt":
        programs = [str(p) for p in (python_program(), ffmpeg_program()) if p]
        lines += [
            "  Most likely Windows 'Controlled folder access' is blocking kvm. To allow it, once:",
            "    1. Windows Security > Virus & threat protection > Ransomware protection",
            "    2. Allow an app through Controlled folder access > Add an allowed app > Browse all apps",
            "    3. Add each of these:",
            *[f"         {p}" for p in programs],
            "  Or save somewhere else with -o, e.g. -o " + f'"{Path.home() / "kvm_output"}"',
        ]
    else:
        lines.append("  Check the folder's permissions, or save somewhere else with -o FOLDER.")
    return OutputFolderError("\n".join(lines))


def create(folder: Path) -> None:
    """Create ``folder`` (and its parents)."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise _blocked(folder, str(exc)) from exc


def _ffmpeg_can_write(folder: Path) -> str | None:
    """None when FFmpeg can write in ``folder``, otherwise the reason."""
    if os.name != "nt" or not shutil.which("ffmpeg"):
        return None
    target = folder / f".kvm-check-{os.getpid()}.wav"
    try:
        proc = subprocess.run(
            ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", "-y",
             "-f", "s16le", "-ar", "8000", "-ac", "1", "-i", "pipe:0", str(target)],
            input=bytes(1600), capture_output=True)
        if proc.returncode == 0:
            return None
        tail = proc.stderr.decode("utf-8", "replace").strip().splitlines()
        return f"FFmpeg: {tail[-1] if tail else 'could not write a test file'}"
    finally:
        target.unlink(missing_ok=True)


def check(folder: Path) -> None:
    """Raise OutputFolderError unless kvm and FFmpeg can write in ``folder``.

    Leaves nothing behind: folders made for the test are removed again, so quitting before the
    export does not leave an empty kvm_output.
    """
    made = [p for p in (folder, *folder.parents) if not p.exists()]   # deepest first
    create(folder)
    try:
        try:
            with tempfile.TemporaryFile(dir=folder, prefix=".kvm-check-"):
                pass
        except OSError as exc:
            raise _blocked(folder, str(exc)) from exc
        reason = _ffmpeg_can_write(folder)
        if reason:
            raise _blocked(folder, reason)
    finally:
        for p in made:
            try:
                p.rmdir()
            except OSError:
                break
