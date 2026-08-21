# Architecture

PartTurn keeps the untrusted MusicXML boundary separate from a small, typed
planning core. The runtime has no third-party dependencies and performs no
network requests.

## Data flow

```text
MusicXML file
    │
    ▼
parser.py ──► Score / Part / Measure records
                    │
                    ▼
              planner.py
                    │
                    ▼
                  Plan
              ┌─────┴─────┐
              ▼           ▼
         reporter.py   rewrite.py
          JSON + HTML   new MusicXML copy
```

| Module | Responsibility | Boundary |
| --- | --- | --- |
| `parser.py` | Select a part; interpret timing, tempo, voices, rests, and current breaks. | File size, XML syntax, supported document shape, part ID, and numeric MusicXML values are validated here. |
| `models.py` | Immutable records shared across the package. | No I/O or validation. |
| `planner.py` | Audit existing breaks and optimize proposed page boundaries. | Public numeric configuration is validated once; typed measure records are trusted. |
| `reporter.py` | Serialize the plan into deterministic JSON and standalone HTML. | Writes only inside the requested output directory. |
| `rewrite.py` | Replace page markers in a new single-part MusicXML copy. | Refuses multi-part rewrite; never targets the source path implicitly. |
| `cli.py` | Map arguments, errors, output paths, and result status to the public process contract. | Converts boundary failures to exit code 2 without suppressing their cause. |

## Timing model

MusicXML durations are expressed in divisions per quarter note. The parser
tracks inherited divisions, time signatures, and measure-start tempo. A voice
cursor handles notes, chords, backups, and forwards; the measure duration is the
furthest cursor position. Any positive-duration, non-rest, non-grace note makes
the measure sounding, even when another voice rests.

The planner's turn window is the sum of a contiguous block of silent measures
touching a boundary on either side. This deliberately conservative
measure-level model is reproducible across notation applications.

## Optimization contract

For a part with `n` measures, a dynamic-programming state is the next measure
position and next page number. Intermediate pages range from
`target - slack` through `target + slack`; the final page may be shorter.
Candidate solutions use this lexicographic objective:

```text
(
  unsafe required turn count,
  total turn-time deficit,
  normalized page-size deviation,
  page count,
  ordered break positions,
)
```

Lexicographic comparison is the key safety property: no arbitrary weight can
trade one unsafe required turn for prettier page lengths. Ordered break
positions make equal plans deterministic.

## Mutation and determinism

The input file is parsed read-only. `--write-musicxml` parses it again, removes
existing `new-page` attributes from the copy, and marks the first measure of
each proposed next page. Rewriting is restricted to single-part input because
MusicXML requires compatible layout positions across every part.

Reports intentionally omit timestamps and absolute source paths. Sorted JSON
keys, fixed filenames, stable tie-breaking, and a byte-comparison gate make the
committed demo reproducible on Windows and Linux.

## Extension points

Compressed MXL input, repeat-aware performance order, renderer-provided widths,
and instrument-specific turn rules are future changes. Each requires a new
specification because it changes a system boundary or the meaning of safety;
none is silently guessed in the current planner.
