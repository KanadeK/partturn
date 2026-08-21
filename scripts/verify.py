"""Run the complete local acceptance gate, including the built wheel."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
DEMO_NAMES = (
    "partturn-report.json",
    "partturn-report.html",
    "partturn-planned.musicxml",
)


def run(*arguments: str) -> None:
    subprocess.run(arguments, cwd=ROOT, check=True)


def main() -> None:
    run(sys.executable, "-m", "ruff", "check", ".")
    run(sys.executable, "-m", "ruff", "format", "--check", ".")
    run(sys.executable, "-m", "mypy", "src", "scripts")
    run(
        sys.executable,
        "-m",
        "pytest",
        "--cov=partturn",
        "--cov-report=term-missing",
        "--cov-fail-under=90",
    )

    if DIST.exists():
        shutil.rmtree(DIST)
    run(sys.executable, "-m", "build", "--no-isolation")
    wheels = list(DIST.glob("*.whl"))
    if len(wheels) != 1:
        raise RuntimeError(f"expected one wheel in {DIST}, found {len(wheels)}")

    with tempfile.TemporaryDirectory(prefix="partturn-verify-") as temporary:
        temp = Path(temporary)
        environment = temp / "venv"
        venv.EnvBuilder(with_pip=True).create(environment)
        isolated_python = (
            environment / "Scripts" / "python.exe"
            if os.name == "nt"
            else environment / "bin" / "python"
        )
        run(
            str(isolated_python),
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "--no-deps",
            str(wheels[0]),
        )

        generated = temp / "demo"
        run(
            str(isolated_python),
            "-m",
            "partturn",
            "plan",
            str(ROOT / "examples" / "wind-part.musicxml"),
            "--part",
            "P1",
            "--mode",
            "booklet",
            "--target-measures",
            "4",
            "--slack",
            "1",
            "--turn-seconds",
            "2",
            "--output-dir",
            str(generated),
            "--write-musicxml",
        )
        for name in DEMO_NAMES:
            if (generated / name).read_bytes() != (ROOT / "examples" / "demo" / name).read_bytes():
                raise RuntimeError(
                    f"examples/demo/{name} is stale; regenerate it with the README demo command"
                )

    print("PARTTURN_VERIFY=PASS")


if __name__ == "__main__":
    main()
