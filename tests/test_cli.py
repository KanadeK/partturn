from __future__ import annotations

import json
from pathlib import Path

import pytest

from partturn.cli import main
from partturn.models import Plan, PlanConfig, Score
from partturn.parser import parse_musicxml
from partturn.planner import plan_pages
from partturn.reporter import ReportError, report_data, write_reports
from partturn.rewrite import RewriteError, write_planned_musicxml

EXAMPLE = Path("examples/wind-part.musicxml")


def example_plan() -> tuple[Score, Plan]:
    score = parse_musicxml(EXAMPLE, part_id="P1")
    plan = plan_pages(score.selected_part, PlanConfig("booklet", 4, 1, 2.0))
    return score, plan


def test_report_has_stable_schema_and_escaped_html(tmp_path: Path) -> None:
    score, plan = example_plan()

    data = report_data(score, plan)
    json_path, html_path = write_reports(score, plan, tmp_path)

    assert set(data) == {
        "schema_version",
        "tool",
        "input",
        "part",
        "config",
        "measures",
        "existing_breaks",
        "pages",
        "summary",
    }
    assert json.loads(json_path.read_text(encoding="utf-8")) == data
    assert b"\r\n" not in json_path.read_bytes()
    assert b"\r\n" not in html_path.read_bytes()
    html = html_path.read_text(encoding="utf-8")
    assert "Flute &amp; Piccolo" in html
    assert "Flute & Piccolo" not in html
    assert "Unsafe required turns" in html


def test_rewrite_preserves_source_and_places_proposed_breaks(tmp_path: Path) -> None:
    before = EXAMPLE.read_bytes()
    score, plan = example_plan()
    output = tmp_path / "planned.musicxml"

    write_planned_musicxml(score, plan, output)

    assert EXAMPLE.read_bytes() == before
    assert b"\r\n" not in output.read_bytes()
    rewritten = parse_musicxml(output, part_id="P1")
    flagged = [
        measure.index for measure in rewritten.selected_part.measures if measure.has_page_break
    ]
    assert flagged == [5, 9, 13]


def test_rewrite_refuses_multi_part_input(tmp_path: Path) -> None:
    source = tmp_path / "multi.musicxml"
    source.write_text(
        """<?xml version="1.0"?>
<score-partwise version="4.0">
  <part-list>
    <score-part id="P1"><part-name>One</part-name></score-part>
    <score-part id="P2"><part-name>Two</part-name></score-part>
  </part-list>
  <part id="P1"><measure number="1"/></part>
  <part id="P2"><measure number="1"/></part>
</score-partwise>
""",
        encoding="utf-8",
    )
    score = parse_musicxml(source, part_id="P1")
    plan = plan_pages(score.selected_part, PlanConfig("booklet", 4, 1, 2.0))

    with pytest.raises(RewriteError, match="single-part"):
        write_planned_musicxml(score, plan, tmp_path / "planned.musicxml")


def test_rewrite_refuses_to_target_the_source_file(tmp_path: Path) -> None:
    source = tmp_path / "partturn-planned.musicxml"
    source.write_bytes(EXAMPLE.read_bytes())
    score = parse_musicxml(source, part_id="P1")
    plan = plan_pages(score.selected_part, PlanConfig("booklet", 4, 1, 2.0))

    with pytest.raises(RewriteError, match="must differ from the input"):
        write_planned_musicxml(score, plan, source)


def test_reports_refuse_to_target_the_source_file(tmp_path: Path) -> None:
    source = tmp_path / "partturn-report.json"
    source.write_bytes(EXAMPLE.read_bytes())
    score = parse_musicxml(source, part_id="P1")
    plan = plan_pages(score.selected_part, PlanConfig("booklet", 4, 1, 2.0))

    with pytest.raises(ReportError, match="must differ from the input"):
        write_reports(score, plan, tmp_path)


def test_cli_safe_run_writes_all_outputs(tmp_path: Path) -> None:
    exit_code = main(
        [
            "plan",
            str(EXAMPLE),
            "--part",
            "P1",
            "--output-dir",
            str(tmp_path),
            "--write-musicxml",
        ]
    )

    assert exit_code == 0
    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "partturn-planned.musicxml",
        "partturn-report.html",
        "partturn-report.json",
    ]


def test_cli_unsafe_run_returns_one_and_keeps_evidence(tmp_path: Path) -> None:
    exit_code = main(
        [
            "plan",
            str(EXAMPLE),
            "--part",
            "P1",
            "--target-measures",
            "4",
            "--slack",
            "0",
            "--turn-seconds",
            "9",
            "--output-dir",
            str(tmp_path),
        ]
    )

    report = json.loads((tmp_path / "partturn-report.json").read_text(encoding="utf-8"))
    assert exit_code == 1
    assert report["summary"]["unsafe_required_turns"] == 2
    assert report["summary"]["is_safe"] is False


def test_cli_invalid_input_returns_two_without_report(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    exit_code = main(
        [
            "plan",
            str(tmp_path / "missing.musicxml"),
            "--output-dir",
            str(tmp_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "input file not found" in captured.err
    assert not (tmp_path / "partturn-report.json").exists()
