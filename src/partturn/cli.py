"""PartTurn command-line interface."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from partturn.models import PlanConfig
from partturn.parser import MusicXMLInputError, parse_musicxml
from partturn.planner import PlanError, plan_pages
from partturn.reporter import ReportError, write_reports
from partturn.rewrite import RewriteError, write_planned_musicxml


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="partturn",
        description="Audit and plan evidence-backed MusicXML page turns.",
    )
    subcommands = parser.add_subparsers(dest="command", required=True)
    plan = subcommands.add_parser("plan", help="analyze and plan one instrumental part")
    plan.add_argument("input", type=Path, help="MusicXML score-partwise file")
    plan.add_argument("--part", help="part ID; required when the score has multiple parts")
    plan.add_argument("--mode", choices=("booklet", "tablet"), default="booklet")
    plan.add_argument("--target-measures", type=int, default=4)
    plan.add_argument("--slack", type=int, default=1)
    plan.add_argument("--turn-seconds", type=float, default=2.0)
    plan.add_argument("--output-dir", type=Path, default=Path("partturn-output"))
    plan.add_argument(
        "--write-musicxml",
        action="store_true",
        help="write a planned copy; single-part scores only",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return its documented process exit code."""
    args = _parser().parse_args(argv)
    try:
        score = parse_musicxml(args.input, part_id=args.part)
        config = PlanConfig(
            mode=args.mode,
            target_measures=args.target_measures,
            slack=args.slack,
            turn_seconds=args.turn_seconds,
        )
        plan = plan_pages(score.selected_part, config)
        json_path, html_path = write_reports(score, plan, args.output_dir)
        if args.write_musicxml:
            write_planned_musicxml(
                score,
                plan,
                args.output_dir / "partturn-planned.musicxml",
            )
    except (MusicXMLInputError, PlanError, ReportError, RewriteError, OSError) as error:
        print(f"partturn: {error}", file=sys.stderr)
        return 2

    state = "SAFE" if plan.unsafe_required_turns == 0 else "REVIEW REQUIRED"
    print(f"{state}: {len(plan.pages)} pages, {plan.unsafe_required_turns} unsafe required turns")
    print(f"JSON: {json_path}")
    print(f"HTML: {html_path}")
    return 0 if plan.unsafe_required_turns == 0 else 1
