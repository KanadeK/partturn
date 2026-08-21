# ADR-001: Build a standalone MusicXML planner with a standard-library core

## Status

Accepted

## Date

2026-08-21

## Context

Page-turn helpers exist inside notation applications, but the target user may
move between MuseScore, Dorico, Finale, Sibelius, or LilyPond. The project needs
a portable input, deterministic behavior suitable for CI, inspectable output,
and a small installation surface.

MusicXML already carries note durations, parts, tempo indications, and explicit
page breaks. It does not provide a renderer-independent measure width, so the
planner must expose page-capacity assumptions instead of fabricating precision.

## Decision

Build PartTurn as a Python CLI with no third-party runtime dependency. Parse
MusicXML using `xml.etree.ElementTree`, model timing as immutable records, and
use dynamic programming to select page boundaries. Generate JSON and standalone
HTML evidence, and permit MusicXML rewriting only for single-part input.

## Alternatives Considered

### LilyPond-only integration

LilyPond has a page-turn breaking algorithm, but a LilyPond plug-in would not
serve users exchanging scores through MusicXML or other notation applications.

### GUI-first desktop application

A GUI would improve discovery but add packaging and visual-state complexity
before the timing and planning assumptions are proven. The standalone HTML
report supplies a useful visual artifact without making the UI the product.

### `music21` or another notation library

A large notation dependency would parse more constructs, but version 0.1.0 needs
a narrow subset with explicit semantics. A standard-library core keeps the
wheel small and makes release verification work without native dependencies.

### Greedy break selection

Choosing the nearest locally safe break can force a later unsafe turn. Dynamic
programming evaluates the whole part and makes the priority ordering explicit.

## Consequences

- Installation and offline use are simple.
- Reports are deterministic and suitable for version control or CI.
- Users must supply a target measure capacity because PartTurn does not engrave.
- Mid-measure tempo changes, repeat expansion, and instrument-specific one-hand
  turns remain documented limitations rather than guessed behavior.
- Supporting compressed MXL or renderer-specific width data later is additive;
  it does not require changing the report schema or planning contract.
