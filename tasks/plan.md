# Implementation Plan: PartTurn 0.1.0

## Overview

Deliver one complete vertical workflow: read a MusicXML instrumental part,
measure page-turn opportunities, optimize page boundaries, emit evidence, and
optionally write a planned MusicXML copy. Each phase ends in a runnable state.

## Architecture Decisions

- Standard-library runtime and MusicXML boundary: see ADR-001.
- Typed domain records separate untrusted XML parsing from trusted planning.
- Dynamic programming uses lexicographic objectives so safety is never traded
  for a prettier page count by an arbitrary weight.
- The source score is immutable; all generated files go to an explicit output
  directory.

## Task List

### Phase 1: Contract and parser

- [x] Task 1: Add package metadata, domain contracts, and parser-first tests.
- [x] Task 2: Parse parts, inherited timing, tempo, activity, and current breaks.

### Checkpoint: Parsed evidence

- [x] Focused parser tests pass.
- [x] Example part yields deterministic measure durations and silent states.

### Phase 2: Planning engine

- [x] Task 3: Add rest-window and booklet/tablet semantics tests.
- [x] Task 4: Implement deterministic dynamic-programming pagination.

### Checkpoint: Core feature

- [x] Focused planner tests pass.
- [x] Safe opportunities beat closer unsafe page sizes in a counterexample.

### Phase 3: User workflow

- [x] Task 5: Add report, rewrite, and CLI integration tests.
- [x] Task 6: Implement JSON/HTML output, safe copy rewrite, and exit codes.

### Checkpoint: End to end

- [x] The committed example produces reports and a re-readable planned score.
- [x] The unsafe example produces evidence and exit code 1.
- [x] Invalid input produces exit code 2 without a false success report.

### Phase 4: Ship

- [x] Task 7: Finish README, architecture, repair guide, contribution/security
      docs, changelog, and generated demo evidence.
- [x] Task 8: Add CI, tag-release automation, and isolated-wheel verification.
- [x] Task 9: Run final review, release gate, contributor audit, GitHub
      publication, online CI/asset checks, and Gmail notification.

## Risks and Mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| MusicXML timing variants | High | Tests cover inheritance, polyphony, pickup measures, and namespace handling; unsupported semantics fail visibly. |
| Page capacity is not engraving width | Medium | Expose the assumption in CLI/config/report and never claim exact reflow. |
| A local optimum causes a later bad turn | High | Use whole-part dynamic programming with safety-first objectives. |
| Multi-part rewrite violates MusicXML layout rules | High | Analyze selected parts but refuse rewrite unless the input has one part. |
| Project looks like a report-only shell | High | Ship real parsing, optimization, exit codes, MusicXML mutation, fixtures, and isolated-package execution. |

## Open Questions

None block implementation. Instrument-specific exceptions are explicitly out of
scope for 0.1.0.
