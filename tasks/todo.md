# PartTurn 0.1.0 Tasks

## Task 1: Define package and parser contract

**Acceptance criteria:**

- [x] `pyproject.toml` exposes the `partturn` command and development gates.
- [x] Typed records define parts, measures, plan configuration, pages, and plan.
- [x] Parser tests fail before implementation for valid and invalid MusicXML.

**Verification:** `python -m pytest tests/test_parser.py -q`

**Dependencies:** None

## Task 2: Parse real MusicXML timing and breaks

**Acceptance criteria:**

- [x] Namespace-aware `score-partwise` parsing selects the requested part.
- [x] Divisions, time signatures, tempo, polyphonic activity, pickups, and
      existing breaks produce deterministic records.
- [x] Ambiguous part selection and invalid timing fail with actionable errors.

**Verification:** `python -m pytest tests/test_parser.py -q`

**Dependencies:** Task 1

## Task 3: Specify page-turn semantics

**Acceptance criteria:**

- [x] Tests prove rest windows across adjacent silent measures.
- [x] Tests distinguish odd booklet pages from every tablet page.
- [x] Tests prove deterministic tie-breaking and safety-first selection.

**Verification:** `python -m pytest tests/test_planner.py -q`

**Dependencies:** Task 2

## Task 4: Implement pagination planner

**Acceptance criteria:**

- [x] Page lengths respect configured bounds, with a short final page allowed.
- [x] Required turns report window, threshold, deficit, and safe state.
- [x] Whole-part optimization minimizes the documented lexicographic objective.

**Verification:** `python -m pytest tests/test_planner.py -q`

**Dependencies:** Task 3

## Task 5: Specify output and CLI behavior

**Acceptance criteria:**

- [ ] Tests assert stable JSON keys and escaped standalone HTML.
- [ ] Tests assert source preservation and valid single-part rewrite.
- [ ] CLI tests assert exit codes 0, 1, and 2 on committed fixtures.

**Verification:** `python -m pytest tests/test_cli.py -q`

**Dependencies:** Task 4

## Task 6: Implement the complete workflow

**Acceptance criteria:**

- [ ] `partturn plan` writes JSON and HTML for safe and unsafe plans.
- [ ] `--write-musicxml` writes only a new single-part file.
- [ ] User-facing errors are concise, preserve the cause, and use exit code 2.

**Verification:** `python -m pytest tests/test_cli.py -q`

**Dependencies:** Task 5

## Task 7: Document and demonstrate

**Acceptance criteria:**

- [ ] README has a 60-second proof, command table, limitations, and screenshots
      represented by committed standalone report assets.
- [ ] Example input and generated evidence are reproducible.
- [ ] Repair, architecture, contribution, security, and changelog docs exist.

**Verification:** `python scripts/verify.py`

**Dependencies:** Task 6

## Task 8: Automate build and release gates

**Acceptance criteria:**

- [ ] CI runs lint, format, types, tests, coverage, and build on supported OSes.
- [ ] The release workflow attaches wheel, sdist, and demo evidence to tags.
- [ ] Local verification installs the built wheel in an isolated environment.

**Verification:** `python scripts/verify.py`

**Dependencies:** Task 7

## Task 9: Publish and notify

**Acceptance criteria:**

- [ ] Worktree is clean; intended author/committer is the only contributor; no
      `Co-authored-by` trailer exists.
- [ ] Public GitHub repository, annotated `v0.1.0` tag, CI, and Release assets
      all point to the verified commit.
- [ ] Gmail notification is sent to the authenticated user's own mailbox only
      after online release verification succeeds.

**Verification:** GitHub URL, Actions run, Release asset list, and sent-email
confirmation.

**Dependencies:** Task 8
