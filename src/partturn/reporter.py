"""Deterministic JSON and standalone HTML reports."""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

from partturn import __version__
from partturn.models import Plan, Score, TurnEvidence


class ReportError(ValueError):
    """Raised when reports cannot be written without touching the source."""


def _turn_data(turn: TurnEvidence) -> dict[str, object]:
    return {
        "after_measure_index": turn.after_measure_index,
        "after_measure_number": turn.after_measure_number,
        "required": turn.required,
        "window_seconds": turn.window_seconds,
        "threshold_seconds": turn.threshold_seconds,
        "deficit_seconds": turn.deficit_seconds,
        "is_safe": turn.is_safe,
    }


def report_data(score: Score, plan: Plan) -> dict[str, object]:
    """Return the stable schema shared by both report formats."""
    required_turns = sum(page.turn is not None and page.turn.required for page in plan.pages)
    return {
        "schema_version": 1,
        "tool": {"name": "PartTurn", "version": __version__},
        "input": {
            "file": score.path.name,
            "part_count": score.part_count,
            "source_preserved": True,
        },
        "part": {"id": score.selected_part.id, "name": score.selected_part.name},
        "config": {
            "mode": plan.config.mode,
            "target_measures": plan.config.target_measures,
            "slack": plan.config.slack,
            "turn_seconds": plan.config.turn_seconds,
        },
        "measures": [
            {
                "index": measure.index,
                "number": measure.number,
                "seconds": measure.seconds,
                "is_silent": measure.is_silent,
                "event_count": measure.event_count,
                "tempo_bpm": measure.tempo_bpm,
                "has_page_break": measure.has_page_break,
            }
            for measure in score.selected_part.measures
        ],
        "existing_breaks": [_turn_data(turn) for turn in plan.existing_breaks],
        "pages": [
            {
                "number": page.number,
                "start_measure_index": page.start_measure_index,
                "end_measure_index": page.end_measure_index,
                "start_measure_number": page.start_measure_number,
                "end_measure_number": page.end_measure_number,
                "measure_count": page.measure_count,
                "turn": _turn_data(page.turn) if page.turn is not None else None,
            }
            for page in plan.pages
        ],
        "summary": {
            "page_count": len(plan.pages),
            "required_turns": required_turns,
            "unsafe_required_turns": plan.unsafe_required_turns,
            "is_safe": plan.unsafe_required_turns == 0,
            "limitations": [
                "Page capacity uses measure counts, not engraving width.",
                "Mid-measure tempo offsets and repeat expansion are not modeled.",
                "Results are evidence for review, not a playability guarantee.",
            ],
        },
    }


def _html_report(data: dict[str, object]) -> str:
    part = data["part"]
    config = data["config"]
    summary = data["summary"]
    pages = data["pages"]
    assert isinstance(part, dict)
    assert isinstance(config, dict)
    assert isinstance(summary, dict)
    assert isinstance(pages, list)

    rows: list[str] = []
    for raw_page in pages:
        assert isinstance(raw_page, dict)
        raw_turn = raw_page["turn"]
        if raw_turn is None:
            turn_text = "Final page"
            status = "No turn"
        else:
            assert isinstance(raw_turn, dict)
            turn_text = (
                f"{float(raw_turn['window_seconds']):.2f}s / "
                f"{float(raw_turn['threshold_seconds']):.2f}s"
            )
            if not raw_turn["required"]:
                status = "Not required"
            elif raw_turn["is_safe"]:
                status = "Safe"
            else:
                status = f"Unsafe (-{float(raw_turn['deficit_seconds']):.2f}s)"
        rows.append(
            "<tr>"
            f"<td>{raw_page['number']}</td>"
            f"<td>{escape(str(raw_page['start_measure_number']))}&ndash;"
            f"{escape(str(raw_page['end_measure_number']))}</td>"
            f"<td>{raw_page['measure_count']}</td>"
            f"<td>{escape(turn_text)}</td>"
            f"<td>{escape(status)}</td>"
            "</tr>"
        )

    limitations = summary["limitations"]
    assert isinstance(limitations, list)
    limitation_items = "".join(f"<li>{escape(str(item))}</li>" for item in limitations)
    state = "SAFE" if summary["is_safe"] else "REVIEW REQUIRED"
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>PartTurn report — {escape(str(part["name"]))}</title>
  <style>
    :root {{ color-scheme: light dark; font-family: ui-sans-serif, system-ui, sans-serif; }}
    body {{ max-width: 72rem; margin: 0 auto; padding: 2rem; line-height: 1.5; }}
    h1 {{ margin-bottom: .25rem; }} .status {{ font-weight: 750; letter-spacing: .04em; }}
    .facts {{ display: flex; flex-wrap: wrap; gap: .75rem 2rem; margin: 1.5rem 0; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th, td {{ padding: .65rem; border-bottom: 1px solid #8886; text-align: left; }}
    th {{ font-size: .8rem; text-transform: uppercase; letter-spacing: .04em; }}
    code {{ padding: .1rem .3rem; background: #8882; }}
  </style>
</head>
<body>
  <main>
    <p class="status">{state}</p>
    <h1>{escape(str(part["name"]))}</h1>
    <p>Part <code>{escape(str(part["id"]))}</code>, planned by PartTurn {__version__}.</p>
    <div class="facts">
      <span><strong>{summary["page_count"]}</strong> pages</span>
      <span><strong>{summary["required_turns"]}</strong> required turns</span>
      <span><strong>{summary["unsafe_required_turns"]}</strong> Unsafe required turns</span>
      <span>{escape(str(config["mode"]))} · target {config["target_measures"]}
        ± {config["slack"]}</span>
    </div>
    <table>
      <thead><tr>
        <th>Page</th><th>Measures</th><th>Count</th>
        <th>Window / need</th><th>Status</th>
      </tr></thead>
      <tbody>{"".join(rows)}</tbody>
    </table>
    <h2>Model limits</h2>
    <ul>{limitation_items}</ul>
  </main>
</body>
</html>
"""


def write_reports(score: Score, plan: Plan, output_dir: Path) -> tuple[Path, Path]:
    """Write deterministic report files and return their paths."""
    destination = Path(output_dir)
    json_path = destination / "partturn-report.json"
    html_path = destination / "partturn-report.html"
    source_path = score.path.resolve()
    if source_path in (json_path.resolve(), html_path.resolve()):
        raise ReportError("report output paths must differ from the input path")

    destination.mkdir(parents=True, exist_ok=True)
    data = report_data(score, plan)
    json_path.write_bytes(
        (json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    )
    html_path.write_bytes(_html_report(data).encode("utf-8"))
    return json_path, html_path
