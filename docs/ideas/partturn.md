# PartTurn

## Problem Statement

How might we help composers, arrangers, and music copyists find playable page
turns in an exported instrumental part without locking them into one notation
application or asking them to inspect every rest by hand?

## Target User and Job

When a copyist prepares a printed or tablet part, they want every required page
turn to land inside a long enough note-free window so the player can continue
without dropping notes. Today that usually means manual inspection inside a
notation program, followed by another inspection after pagination changes.

## Directions Considered

1. **Existing-layout auditor** — score current MusicXML page breaks only. Very
   feasible, but it leaves the copyist to repair every problem manually.
2. **Evidence-backed page planner** — measure rest windows, search nearby page
   capacities, explain each proposed break, and write a new MusicXML copy.
   This is the chosen direction because it completes the job while preserving
   human review.
3. **Notation-application plug-in** — deeper layout access, but one host and one
   plug-in API would exclude users of other notation tools.
4. **Camera or gaze-driven live page turner** — visually impressive, but it is a
   different problem involving hardware, tracking, and performance-time risk.
5. **Full engraving engine** — would duplicate mature notation systems and make
   page-turn logic a small feature inside a much larger product.
6. **Whole-orchestra global optimizer** — valuable later, but individual parts
   have independent pagination and are the smallest useful unit.

## Prior-Art Check

Research was performed on 2026-08-21 against the local project inventory,
public repositories, and notation references.

- Exact GitHub searches for `"page turn" MusicXML`, `"musicxml" "page break"`,
  `"score page turn" optimizer`, and `"orchestra parts" "page turns"`
  returned no standalone repository matches. The proposed repository name
  `partturn` also returned no match.
- [MusicXML's `print` element](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/print/)
  standardizes `new-page="yes"`, so a tool can exchange page-break decisions
  without owning the engraving format.
- [LilyPond page-turn breaking](https://lilypond.org/doc/v2.27/Documentation/notation/page-breaking)
  and Finale's proprietary Smart Page Turns show that the problem is real, but
  each solution is embedded in its own notation application rather than being
  an independent MusicXML audit and repair tool.
- Orchestra preparation guidance from the
  [New Jersey Symphony](https://www.njsymphony.org/assets/doc/Music-Preparation-Guidelines-for-Orchestral-Music-1-b9203af5a3.pdf)
  and [SOUNZ/NZSO](https://assets.sounz.org.nz/sites/default/files/2024-02/Score-and-Parts-Preparation-Guidelines.pdf)
  explicitly requires comfortable, real-time page turns and recommends placing
  them in multimeasure rests.
- Two rejected ideas had direct open-source overlap: knitting-pattern tooling
  already has repositories above 1,500 stars and validators such as KnitScript;
  vinyl delivery preflight already has an exact `Vinyl-Preflight` repository.

This does not prove that no private or unindexed implementation exists. It does
establish that PartTurn is not a clone of a discoverable standalone GitHub
project and that its exchange-format boundary is materially different from the
notation-application features found during research.

## Recommended Direction

Build a dependency-free Python CLI that reads MusicXML, computes measure timing
and note-free windows, audits existing page breaks, and uses deterministic
dynamic programming to choose page lengths near a user-provided target. It
produces JSON and standalone HTML evidence, then optionally writes the proposed
breaks to a new single-part MusicXML file.

The differentiator is not another renderer. It is a portable review boundary:
a copyist can export from one notation program, run the same acceptance command
locally or in CI, inspect why a break passed or failed, and import the planned
MusicXML into any compatible tool.

## Key Assumptions to Validate

- [ ] Measure-level note-free duration is a useful first approximation of
  physical page-turn time. Validate with the included fixtures and musician
  feedback; keep the threshold configurable.
- [ ] Copyists can export individual parts as MusicXML. Validate through the
  quick-start path; multi-part scores remain analyzable but are not rewritten.
- [ ] A target measures-per-page plus bounded slack is an acceptable portable
  proxy when exact engraving widths are unavailable in MusicXML. Make the
  chosen page sizes explicit in the report rather than implying exact layout.

## MVP Scope

- MusicXML `score-partwise` parsing and part selection
- inherited divisions, time signatures, and measure-start tempo handling
- polyphony-aware sounding/silent measure classification
- existing-break audit and booklet/tablet turn semantics
- deterministic page-plan optimization within target capacity and slack
- JSON, standalone HTML, and optional single-part MusicXML output
- stable exit codes, examples, tests, CI, packaging, and repair instructions

## Not Doing (and Why)

- **PDF rendering or optical recognition** — that would turn the project into an
  engraving or computer-vision system instead of a MusicXML planning tool.
- **Live automatic page turning** — requires hardware/runtime tracking and has a
  different failure model.
- **Reflowing systems or estimating glyph widths** — notation applications
  already own engraving; PartTurn exposes its capacity assumption instead.
- **Expanding repeats into performance order** — the MVP plans printed page
  order, not a playback timeline.
- **Guaranteeing playability** — instrument, binding, paper, and performer
  technique still require professional review.

## Open Questions

- Which instrument-specific one-hand exceptions are worth modeling after the
  generic rest-window planner has real users?
- Should a later version ingest layout widths produced by MuseScore, Dorico, or
  Verovio while retaining the same report contract?
