# CaptionLint

A small dependency-free command-line subtitle quality checker for editors and caption automation pipelines. It accepts UTF-8 SRT, including Persian and English, and reports malformed timing, overlapping cues, invalid durations, reading speed, long lines, empty cues, and duplicate indices. It never modifies input files.

## Quick start

Requires Python 3.10+.

```sh
python captionlint.py demo.srt
python captionlint.py demo.srt --json
python captionlint.py demo.srt --max-cps 18 --max-line 35
python -m unittest discover -v
```

Exit codes: 0 = no findings, 1 = findings, 2 = input or command error.

Defaults are configurable editorial heuristics, not universal accessibility standards. Character counting excludes common formatting tags, combining marks, and format controls (including Persian ZWNJ); it does not implement full grapheme segmentation. Reading speed is a text-density heuristic, not a measure of linguistic comprehension. The initial release supports SRT only, and overlap checking reports overlapping cues in chronological input order.

## Project status

Initial prototype. No external usage, adoption, or performance claims are made. Built with AI-assisted development; maintainers should review changes, validate them against genuine editing workflows, and take responsibility for releases.

Useful next steps: WebVTT parsing, optional locale profiles, more comprehensive Unicode handling, and real-world test cases shared with appropriate permission.

## Contributing

See CONTRIBUTING.md. Source is available under the MIT license.
