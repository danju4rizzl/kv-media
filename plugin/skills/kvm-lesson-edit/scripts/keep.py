"""Turn a list of what to KEEP into a kvm transcript with everything else struck out.

    python keep.py TRANSCRIPT.md KEEP.txt OUT_transcript.md

KEEP.txt, one transcript line per row, in order:

    # comment or section name
    6                                   keep the whole of line 6
    12: Once it's connected, | GitHub repository.     keep only these phrases ('|' = gap)

Phrases must be exact runs of words from that line (case, punctuation and [pause] marks are ignored).
Prints the resulting script, so it can be read as a viewer would hear it, and an estimated length.
"""
import re
import sys
from pathlib import Path

LINE = re.compile(r"^\[(\d+)\] (\([\d:.]+\)) (.*)$")
PAUSE = re.compile(r"\[pause [^\]]*\]")
WORDS_PER_SECOND = 2.35     # measured on finished videos, pauses already trimmed


def norm(word):
    return re.sub(r"[^\w']+", "", word.lower())


def read_keep(path):
    keep, last = {}, 0
    for n, raw in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        row = raw.strip()
        if not row or row.startswith("#"):
            continue
        m = re.match(r"^(\d+)(?:\s*:\s*(.+))?$", row)
        if not m:
            sys.exit(f"{path.name} row {n}: expected 'NUMBER' or 'NUMBER: phrase | phrase'")
        number = int(m[1])
        if number <= last:
            sys.exit(f"{path.name} row {n}: line {number} is out of order (kvm cannot reorder speech)")
        last = number
        keep[number] = [p.strip() for p in m[2].split("|") if p.strip()] if m[2] else None
    return keep


def mark(number, tokens, phrases):
    """True for each token to keep."""
    if phrases is None:
        return [True] * len(tokens)
    flags, at = [False] * len(tokens), 0
    spoken = [norm(t) for t in tokens]
    for phrase in phrases:
        want = [norm(w) for w in phrase.split() if norm(w)]
        for s in range(at, len(tokens) - len(want) + 1):
            if spoken[s:s + len(want)] == want:
                break
        else:
            sys.exit(f"line {number}: phrase not found (in this order): {phrase!r}\n  line is: {' '.join(tokens)}")
        at = s + len(want)
        flags[s:at] = [True] * len(want)
    return flags


def strike(tokens, flags):
    out, open_ = [], False
    for token, kept in zip(tokens, flags):
        if not kept and not open_:
            token, open_ = "~~" + token, True
        elif kept and open_:
            out[-1] += "~~"
            open_ = False
        out.append(token)
    if open_:
        out[-1] += "~~"
    return " ".join(out)


def main():
    for stream in (sys.stdout, sys.stderr):     # Windows consoles are not always UTF-8
        stream.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    source, keep_file, target = map(Path, sys.argv[1:])
    if target.resolve() == source.resolve():
        sys.exit("Write to a new file, not over the source transcript.")
    text = source.read_text(encoding="utf-8-sig")
    if any("~~" in l for l in text.splitlines() if l.lstrip("~").startswith("[")):
        sys.exit(f"{source.name} already has strikes; start from a clean transcript (kvm FILE --transcript).")
    keep, seen, out, total, kept_words = read_keep(keep_file), set(), [], 0, 0
    for raw in text.splitlines():
        m = LINE.match(raw)
        if not m:
            out.append(raw)
            continue
        number, tokens = int(m[1]), PAUSE.sub(" ", m[3]).split()
        flags = mark(number, tokens, keep[number]) if number in keep else [False] * len(tokens)
        seen.add(number)
        total += len(tokens)
        kept_words += sum(flags)
        if any(flags):
            print(f"[{number}] {m[2]} " + " ".join(t for t, k in zip(tokens, flags) if k))
        out.append(f"[{number}] {m[2]} {strike(tokens, flags)}")
    if set(keep) - seen:
        sys.exit(f"No such transcript line(s): {sorted(set(keep) - seen)}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(out) + "\n", encoding="utf-8")
    secs = round(kept_words / WORDS_PER_SECOND)
    print(f"\nKept {kept_words} of {total} words, about {secs // 60}m {secs % 60:02d}s. Wrote {target}")


if __name__ == "__main__":
    main()
