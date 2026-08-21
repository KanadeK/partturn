# Contributing to PartTurn

Thank you for helping make instrumental parts easier to review.

## Before changing behavior

Open an issue describing the MusicXML input, the expected musical rule, and why
the current evidence is insufficient. New instrument-specific exceptions,
renderer width inputs, repeat expansion, or report-schema changes need an
explicit specification before code because they change the meaning of a safe
turn or a public boundary.

Do not attach copyrighted scores that you cannot redistribute. Prefer the
smallest hand-written MusicXML fixture that reproduces the behavior.

## Development workflow

```console
git clone https://github.com/KanadeK/partturn.git
cd partturn
python -m pip install -e ".[dev]"
python scripts/verify.py
```

For a behavior change:

1. Add a focused failing test.
2. Implement the smallest change that makes it pass.
3. Run the focused test, then `python scripts/verify.py`.
4. Update the spec, architecture, limitations, changelog, or demo only when the
   public behavior changed.

Keep the runtime dependency-free unless a proposal proves that a dependency is
necessary at the MusicXML boundary. Do not add telemetry, score uploads, silent
fallbacks, or playability claims.

## Pull requests

A pull request should contain one coherent change, explain its counterexample,
name the verification commands run, and keep generated demo files synchronized.
CI must pass on every matrix job. By contributing, you agree that your work is
licensed under the repository's MIT License.
