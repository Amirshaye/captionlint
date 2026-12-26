"""Subtitle quality checks for multilingual SRT files, with no dependencies."""
from __future__ import annotations
import argparse
import json
import re
import sys
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path

TIMING = re.compile(r"^(\d{2,}):([0-5]\d):([0-5]\d),(\d{3})\s*-->\s*(\d{2,}):([0-5]\d):([0-5]\d),(\d{3})$")
TAG = re.compile(r"</?(?:i|b|u|font)(?:\s[^>]*)?>", re.IGNORECASE)

@dataclass(frozen=True)
class Cue:
    number: int
    start: int
    end: int
    lines: tuple[str, ...]

@dataclass(frozen=True)
class Finding:
    code: str
    cue: int
    message: str

def milliseconds(parts: tuple[str, ...]) -> int:
    h, m, s, ms = map(int, parts)
    return ((h * 60 + m) * 60 + s) * 1000 + ms

def parse_srt(source: str) -> tuple[list[Cue], list[Finding]]:
    source = source.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n").strip("\n")
    cues, findings = [], []
    if not source.strip():
        return [], [Finding("EMPTY_FILE", 0, "Subtitle file contains no cues.")]
    for index, block in enumerate(re.split(r"\n[ \t]*\n+", source), 1):
        lines = block.splitlines()
        if len(lines) < 2 or not lines[0].strip().isdigit():
            findings.append(Finding("INVALID_BLOCK", index, "Expected a numeric cue index followed by a timestamp."))
            continue
        num = int(lines[0].strip())
        match = TIMING.fullmatch(lines[1].strip())
        if match is None:
            findings.append(Finding("INVALID_TIMESTAMP", num, "Expected HH:MM:SS,mmm --> HH:MM:SS,mmm."))
            continue
        values = match.groups()
        cues.append(Cue(num, milliseconds(values[:4]), milliseconds(values[4:]), tuple(lines[2:])))
    return cues, findings

def visible_length(line: str) -> int:
    # Count normalized visible code points; not full Unicode grapheme clusters.
    return sum(not unicodedata.category(c).startswith("M") and unicodedata.category(c) != "Cf"
               for c in unicodedata.normalize("NFC", TAG.sub("", line)))

def audit(cues: list[Cue], *, max_cps: float = 20, max_line: int = 42,
          min_ms: int = 600, max_lines: int = 2) -> list[Finding]:
    findings: list[Finding] = []
    previous: Cue | None = None
    active: Cue | None = None
    seen: set[int] = set()
    for cue in cues:
        def flag(code: str, message: str) -> None:
            findings.append(Finding(code, cue.number, message))
        if cue.number in seen:
            flag("DUPLICATE_INDEX", "Cue index is repeated.")
        seen.add(cue.number)
        duration = cue.end - cue.start
        if duration <= 0:
            flag("INVALID_DURATION", "End must be later than start.")
        elif duration < min_ms:
            flag("SHORT_DURATION", f"Duration {duration}ms is below {min_ms}ms.")
        if previous and cue.start < previous.start:
            flag("OUT_OF_ORDER", "Cue begins before the previous cue.")
        if active and cue.start < active.end and cue.end > active.start and duration > 0:
            flag("OVERLAP", f"Overlaps cue {active.number}.")
        if duration > 0 and (active is None or cue.end > active.end):
            active = cue
        if not any(TAG.sub("", line).strip() for line in cue.lines):
            flag("EMPTY_CUE", "Cue has no visible text.")
        if len(cue.lines) > max_lines:
            flag("TOO_MANY_LINES", f"Cue has {len(cue.lines)} lines; limit is {max_lines}.")
        lengths = [visible_length(line) for line in cue.lines]
        if any(n > max_line for n in lengths):
            flag("LONG_LINE", f"Longest line has {max(lengths)} characters; limit is {max_line}.")
        if duration > 0:
            cps = sum(lengths) / (duration / 1000)
            if cps > max_cps:
                flag("FAST_READING", f"Reading speed {cps:.1f} chars/s exceeds {max_cps:g}.")
        previous = cue
    return findings

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--json", action="store_true", help="Emit a machine-readable report.")
    parser.add_argument("--max-cps", type=float, default=20)
    parser.add_argument("--max-line", type=int, default=42)
    parser.add_argument("--min-ms", type=int, default=600)
    parser.add_argument("--max-lines", type=int, default=2)
    args = parser.parse_args(argv)
    if not (args.max_cps > 0 and args.max_line > 0 and args.min_ms > 0 and args.max_lines > 0):
        parser.error("Thresholds must be positive.")
    try:
        cues, findings = parse_srt(args.file.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError) as exc:
        print(f"captionlint: {exc}", file=sys.stderr)
        return 2
    findings += audit(cues, max_cps=args.max_cps, max_line=args.max_line, min_ms=args.min_ms, max_lines=args.max_lines)
    if args.json:
        print(json.dumps({"cues": len(cues), "findings": [asdict(f) for f in findings]}, ensure_ascii=False, indent=2))
    else:
        for finding in findings:
            print(f"{finding.cue}: {finding.code}: {finding.message}")
        print(f"{len(cues)} cues; {len(findings)} findings")
    return int(bool(findings))

if __name__ == "__main__":
    raise SystemExit(main())
