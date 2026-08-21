# Verification and Repair Guide

Run the complete gate from the repository root:

```console
python -m pip install -e ".[dev]"
python scripts/verify.py
```

Do not treat an unsafe musical result (exit code 1) as a program crash. It means
PartTurn produced valid evidence but could not meet the requested turn window.
Inspect `summary.unsafe_required_turns` and each page's `turn` object, then
adjust pagination or review the part.

## Repair by failed stage

| Failure | Focused diagnosis | Repair and recheck |
| --- | --- | --- |
| Ruff lint | `python -m ruff check .` | Fix the named rule; use `python -m ruff check . --fix` only for listed safe edits, then rerun the command. |
| Ruff format | `python -m ruff format --check .` | Run `python -m ruff format .`, inspect the diff, then rerun the check. |
| Strict types | `python -m mypy src scripts` | Fix the reported contract rather than adding an untyped escape; rerun mypy. |
| Parser tests | `python -m pytest tests/test_parser.py -q` | Reduce the failing MusicXML behavior to a fixture, repair the parser boundary, then run the focused file. |
| Planner tests | `python -m pytest tests/test_planner.py -q` | Check the booklet/tablet rule, silent window, and objective ordering; rerun the counterexample. |
| CLI/output tests | `python -m pytest tests/test_cli.py -q` | Check exit code and generated files together; confirm the source fixture is unchanged. |
| Coverage below 90% | `python -m pytest --cov=partturn --cov-report=term-missing --cov-fail-under=90` | Add a behavior test at a real boundary; do not exclude reachable production code. |
| Demo is stale | Run the demo command below | Review all three changed files and commit them with the behavior change. |
| Build fails | `python -m build --no-isolation` | Ensure the dev extra is installed and repair package metadata or included files. |
| Isolated wheel run fails | `python scripts/verify.py` | Reproduce with the wheel in `dist/`; do not rely on the editable checkout masking missing package files. |

## Regenerate the committed demo

```console
python -m partturn plan examples/wind-part.musicxml --part P1 --mode booklet --target-measures 4 --slack 1 --turn-seconds 2 --output-dir examples/demo --write-musicxml
```

Then run `python scripts/verify.py`. It independently installs the new wheel,
generates the same outputs in a temporary directory, and byte-compares them.

## CLI failure meanings

- Exit `1`, `REVIEW REQUIRED`: increase `--slack`, lower only a musically
  justified `--turn-seconds`, change the target capacity, or repair the score's
  rests. The report is valid and intentionally retained.
- Exit `2`, unknown part: rerun with one of the part IDs listed in the error.
- Exit `2`, multi-part rewrite: export the selected instrumental part as its own
  MusicXML file, then use `--write-musicxml` on that file.
- Exit `2`, invalid timing: repair the named MusicXML duration, divisions, time,
  or tempo value in the notation source and export again.
- Exit `2`, output error: choose a writable `--output-dir`; the source remains
  untouched.

## CI and release failures

CI runs the same script on Windows and Linux for Python 3.11, 3.12, and 3.13.
Reproduce the failing stage locally with the matrix version when possible. A
release tag is accepted only when it is annotated and the complete gate passes;
repair on `main`, create a new version tag, and never move a published tag.
