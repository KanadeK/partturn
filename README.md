# PartTurn

**Find the page turn before the player misses a note.**

[![CI](https://github.com/KanadeK/partturn/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/partturn/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/KanadeK/partturn)](https://github.com/KanadeK/partturn/releases/latest)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776ab)](https://www.python.org/)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)

PartTurn is an offline, dependency-free CLI that reads an instrumental part
from MusicXML, measures real note-free time around page boundaries, and plans a
safer pagination. It explains every turn in JSON and standalone HTML and can
write the proposed breaks to a new single-part MusicXML file.

It is not a mockup, renderer, or green-check wrapper: the package parses score
timing, combines polyphonic activity, audits existing breaks, runs whole-part
dynamic programming, and exposes unsafe results through process exit codes.

[Inspect the committed demo report](examples/demo/partturn-report.html) ·
[Read the machine evidence](examples/demo/partturn-report.json) ·
[See the planned MusicXML](examples/demo/partturn-planned.musicxml)

![PartTurn standalone report showing four planned pages and two safe required turns](docs/assets/report-preview.png)

## 60-second proof

```console
git clone https://github.com/KanadeK/partturn.git
cd partturn
python -m pip install .
partturn plan examples/wind-part.musicxml --part P1 --mode booklet --target-measures 4 --slack 1 --turn-seconds 2 --output-dir partturn-output --write-musicxml
```

Expected terminal result:

```text
SAFE: 4 pages, 0 unsafe required turns
JSON: partturn-output/partturn-report.json
HTML: partturn-output/partturn-report.html
```

The source score is never edited. The output directory contains:

- `partturn-report.json` — stable schema for scripts and CI;
- `partturn-report.html` — a self-contained human review report;
- `partturn-planned.musicxml` — optional importable copy with proposed
  `new-page="yes"` markers.

To install the verified release wheel directly:

```console
python -m pip install https://github.com/KanadeK/partturn/releases/download/v0.1.0/partturn-0.1.0-py3-none-any.whl
```

## Why a separate tool?

Page-turn logic exists inside notation programs, including
[LilyPond's page-turn breaker](https://lilypond.org/doc/v2.27/Documentation/notation/page-breaking).
PartTurn deliberately owns a smaller, portable job: audit exported MusicXML,
show the timing evidence, and return a planned copy to any compatible notation
workflow. It does not require a particular editor, upload a score, or hide the
assumptions behind a proprietary layout engine.

The project was chosen after checking the author's existing portfolio and
searching GitHub for standalone combinations of MusicXML, score-page-turn
auditing, and page-turn optimization. The dated queries, rejected ideas, and
adjacent tools are recorded in [the research note](docs/ideas/partturn.md).

## How planning works

1. The parser selects one MusicXML part and derives each measure's duration,
   tempo, sounding-event count, silence state, and current page marker.
2. A candidate boundary receives the consecutive silent time immediately
   before and after it.
3. Booklet mode requires turns after odd pages; tablet mode requires one after
   every non-final page.
4. Dynamic programming evaluates the entire part. It minimizes, in order:
   unsafe required turns, missing seconds, page-size deviation, page count, and
   break positions.
5. Reports expose the chosen capacity, every window and deficit, and the model's
   limits. An unsafe but feasible plan is never disguised as success.

## Command reference

```text
partturn plan INPUT
  [--part PART_ID]
  [--mode booklet|tablet]
  [--target-measures INTEGER]
  [--slack INTEGER]
  [--turn-seconds NUMBER]
  [--output-dir DIRECTORY]
  [--write-musicxml]
```

Defaults are booklet mode, 4 target measures, 1 measure of slack, a 2-second
turn threshold, and `partturn-output/`.

Exit codes are designed for automation:

| Code | Meaning |
| ---: | --- |
| `0` | Reports were written and every required proposed turn is safe. |
| `1` | Reports were written, but at least one required turn is unsafe. |
| `2` | Arguments, MusicXML input, planning configuration, rewrite, or output failed. |

For a multi-part score, pass `--part P2` (or another listed ID) to analyze that
part. MusicXML places page layout across all parts at matching positions, so
`--write-musicxml` intentionally refuses multi-part files; export the individual
part first.

## Honest limits

- Page capacity is a target measure count with slack, not an estimate of
  engraved glyph width.
- Version 0.1.0 uses measure-start tempo and printed order; it does not expand
  repeats or model mid-measure tempo offsets.
- A rest window is evidence, not a professional playability guarantee. Binding,
  instrument, paper, and performer technique still matter.
- Uncompressed `score-partwise` MusicXML up to 20 MiB is accepted. DTD
  declarations, compressed MXL, and `score-timewise` are not accepted in this
  release.

## Development and acceptance

```console
python -m pip install -e ".[dev]"
python scripts/verify.py
```

The single verification command lints, checks formatting and strict types,
runs the test suite with at least 90% branch-aware coverage, builds wheel and
sdist, installs the wheel into a new isolated environment, executes the real
CLI, and byte-compares its outputs with the committed demo. Success ends with:

```text
PARTTURN_VERIFY=PASS
```

If a gate fails, follow [the repair guide](docs/repair.md). Architecture and
public boundaries are documented in [docs/architecture.md](docs/architecture.md)
and [ADR-001](docs/decisions/0001-standalone-musicxml-planner.md).

## Contributing and security

Contributions are welcome; start with [CONTRIBUTING.md](CONTRIBUTING.md).
Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).
PartTurn is released under the [MITNC-1.0](LICENSE).
