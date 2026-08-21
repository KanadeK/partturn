# Changelog

All notable changes to PartTurn are documented here. Versions follow Semantic
Versioning.

## [0.1.0] - 2026-08-21

### Added

- Namespace-aware MusicXML `score-partwise` parsing and explicit part selection.
- Timing for inherited divisions, time signatures, measure-start tempo,
  pickups, chords, voices, backups, forwards, grace notes, and rests.
- Existing page-break audit with booklet and tablet turn semantics.
- Deterministic, whole-part dynamic programming with a safety-first objective.
- Stable JSON, standalone HTML, and optional single-part MusicXML output.
- Exit codes for safe, unsafe-but-reported, and invalid workflows.
- Reproducible example evidence, 90% coverage gate, strict typing, isolated
  wheel verification, cross-platform CI, and annotated-tag releases.

[0.1.0]: https://github.com/KanadeK/partturn/releases/tag/v0.1.0
