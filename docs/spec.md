# Spec: PartTurn 0.1.0

## Assumptions

1. The primary input is an exported MusicXML `score-partwise` document.
2. Page capacity is expressed as target measures plus or minus bounded slack;
   PartTurn does not pretend to be an engraving engine.
3. A booklet requires a physical turn after odd-numbered pages; a tablet
   requires a turn after every non-final page.
4. Rewriting is limited to single-part MusicXML because MusicXML requires
   multi-part page breaks to appear at matching positions.
5. The user's instruction to complete and publish the project authorizes
   implementation against these explicit boundaries without another gate.

## Objective

PartTurn is a command-line planner for instrumental-part page turns. It reads
real MusicXML timing data, audits current page breaks, chooses a deterministic
pagination with the fewest unsafe required turns, and emits reviewable evidence.

Primary users are composers, arrangers, orchestrators, and music copyists.
Success means they can prove where a page turn is safe or unsafe and import a
planned single-part MusicXML copy without modifying the source file.

## Tech Stack

- Python 3.11 or newer
- Standard-library runtime only (`argparse`, `dataclasses`, `json`,
  `xml.etree.ElementTree`)
- Hatchling build backend
- pytest, pytest-cov, Ruff, mypy, and build as development dependencies

## Public CLI Contract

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

Exit codes are part of the public contract:

- `0`: reports were written and every required proposed turn meets the threshold
- `1`: reports were written, but at least one required proposed turn is unsafe
- `2`: invalid arguments, invalid/unsupported input, or output failure

Output names are deterministic:

- `partturn-report.json`
- `partturn-report.html`
- `partturn-planned.musicxml` when `--write-musicxml` is requested

The JSON report has `schema_version: 1` and stable top-level keys: `tool`,
`input`, `part`, `config`, `measures`, `existing_breaks`, `pages`, and
`summary`.

## Commands

```powershell
# Install for development
python -m pip install -e ".[dev]"

# Focused tests while implementing
python -m pytest tests/test_parser.py -q
python -m pytest tests/test_planner.py -q
python -m pytest tests/test_cli.py -q

# Complete local acceptance gate
python scripts/verify.py

# Real demonstration
partturn plan examples/wind-part.musicxml --part P1 --mode booklet `
  --target-measures 4 --slack 1 --turn-seconds 2 `
  --output-dir build/demo --write-musicxml
```

## Project Structure

```text
src/partturn/        Runtime package and CLI
tests/               Unit and CLI integration tests
examples/            Hand-readable MusicXML fixtures and generated evidence
docs/                Research, specification, architecture, and repair guide
docs/decisions/      Architecture decision records
scripts/             Repeatable acceptance and release checks
tasks/               Implementation plan and completion checklist
.github/workflows/   Continuous integration and tag release automation
```

## Code Style

Use small typed functions and immutable domain records. Validate the MusicXML
file and CLI parameters once at the boundary; internal planner functions trust
their typed inputs.

```python
@dataclass(frozen=True)
class PlanConfig:
    mode: Literal["booklet", "tablet"]
    target_measures: int
    slack: int
    turn_seconds: float
```

## Timing and Planning Rules

- MusicXML `<divisions>` defines duration units per quarter note.
- Time signatures, divisions, and tempo carry forward until changed.
- The planner uses measure-start tempo. Mid-measure tempo offsets are outside
  version 0.1.0 and are named as a limitation in reports.
- A measure is sounding when any non-grace, non-rest note has positive duration.
  Multiple voices are combined: a rest in one voice is not silence if another
  voice sounds.
- A boundary's turn window is the total duration of consecutive silent measures
  immediately before and after it.
- Intermediate pages contain between `target - slack` and `target + slack`
  measures. The final page may be shorter but cannot exceed the maximum.
- Dynamic programming minimizes, in order: unsafe required turns, total missing
  turn seconds, page-size deviation, page count, then break positions.

## Testing Strategy

- Unit tests prove inherited MusicXML timing, tempo changes, polyphonic silence,
  rest-window calculation, page-turn semantics, and deterministic optimization.
- Integration tests execute the installed CLI against committed fixtures and
  assert exit codes plus JSON/HTML/MusicXML outputs.
- Failure tests cover invalid XML, ambiguous part selection, invalid capacity,
  multi-part rewrite refusal, and an unavoidable unsafe plan.
- Coverage must be at least 90% for `src/partturn`.
- The release gate lints, formats, type-checks, tests, builds wheel/sdist, installs
  the wheel into an isolated virtual environment, and executes the packaged CLI.

## Boundaries

- **Always:** preserve the input file; make assumptions visible in outputs; run
  the focused test before each implementation commit; run the full gate before
  release.
- **Ask first:** future network services, telemetry, package-registry publishing,
  or changes that claim instrument-specific safety.
- **Never:** upload source scores, silently rewrite the input, hide unsafe turns,
  or describe the result as a professional engraving/playability guarantee.

## Success Criteria

- [ ] A real MusicXML part produces measured durations and sounding/rest states.
- [ ] Existing page breaks are audited with required/not-required and safe/unsafe
      evidence.
- [ ] The optimizer deterministically selects a feasible page sequence and
      prioritizes safe required turns over page-size aesthetics.
- [ ] JSON and standalone HTML reports contain the same plan and summary.
- [ ] Single-part input can be written to a new MusicXML file with proposed
      `new-page="yes"` markers; source bytes remain unchanged.
- [ ] Unsafe and invalid fixtures return documented non-zero exit codes.
- [ ] `python scripts/verify.py` passes from a clean checkout.
- [ ] CI passes on Linux, Windows, and supported Python versions.
- [ ] A wheel, source distribution, demo evidence bundle, annotated tag, and
      public GitHub Release are published from the same commit.
- [ ] Contributor history contains only the intended author and no hidden
      co-author trailers.

## Sources

- MusicXML `print`: https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/print/
- MusicXML `duration`: https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/duration/
- MusicXML `divisions`: https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/divisions/
- LilyPond page turning: https://lilypond.org/doc/v2.27/Documentation/notation/page-breaking

## Open Questions

None block version 0.1.0. Later instrument-specific or engraving-width models
must be specified as separate changes.
