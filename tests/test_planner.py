from __future__ import annotations

from pathlib import Path

import pytest

from partturn.models import Measure, Part, PlanConfig
from partturn.parser import parse_musicxml
from partturn.planner import (
    PlanError,
    audit_existing_breaks,
    plan_pages,
    rest_window,
    turn_required,
)


def make_part(silence: set[int], count: int = 8) -> Part:
    measures = tuple(
        Measure(
            index=index,
            number=str(index),
            seconds=2.0,
            is_silent=index in silence,
            event_count=0 if index in silence else 1,
            has_page_break=False,
            tempo_bpm=120.0,
        )
        for index in range(1, count + 1)
    )
    return Part(id="P1", name="Test Part", measures=measures)


def test_rest_window_spans_adjacent_silent_measures_on_both_sides() -> None:
    part = make_part({4, 5})

    assert rest_window(part.measures, after_measure_index=4) == pytest.approx(4.0)
    assert rest_window(part.measures, after_measure_index=5) == pytest.approx(4.0)
    assert rest_window(part.measures, after_measure_index=3) == pytest.approx(4.0)
    assert rest_window(part.measures, after_measure_index=6) == pytest.approx(0.0)


def test_turn_requirement_differs_between_booklet_and_tablet() -> None:
    assert [turn_required(page, "booklet") for page in range(1, 5)] == [
        True,
        False,
        True,
        False,
    ]
    assert [turn_required(page, "tablet") for page in range(1, 5)] == [
        True,
        True,
        True,
        True,
    ]


def test_plans_example_with_safe_required_booklet_turns() -> None:
    part = parse_musicxml(Path("examples/wind-part.musicxml"), part_id="P1").selected_part
    config = PlanConfig(
        mode="booklet",
        target_measures=4,
        slack=1,
        turn_seconds=2.0,
    )

    plan = plan_pages(part, config)

    assert [(page.start_measure_index, page.end_measure_index) for page in plan.pages] == [
        (1, 4),
        (5, 8),
        (9, 12),
        (13, 16),
    ]
    assert plan.unsafe_required_turns == 0
    assert plan.pages[0].turn is not None
    assert plan.pages[0].turn.window_seconds == pytest.approx(4.0)
    assert plan.pages[1].turn is not None
    assert plan.pages[1].turn.required is False


def test_safety_beats_closer_page_size() -> None:
    part = make_part({5})
    config = PlanConfig(
        mode="booklet",
        target_measures=3,
        slack=1,
        turn_seconds=2.0,
    )

    plan = plan_pages(part, config)

    assert plan.pages[0].end_measure_index == 4
    assert plan.pages[0].turn is not None
    assert plan.pages[0].turn.is_safe is True
    assert plan.unsafe_required_turns == 0


def test_audits_existing_break_before_flagged_measure() -> None:
    part = parse_musicxml(Path("examples/wind-part.musicxml"), part_id="P1").selected_part
    config = PlanConfig(
        mode="booklet",
        target_measures=4,
        slack=1,
        turn_seconds=3.0,
    )

    evidence = audit_existing_breaks(part, config)

    assert len(evidence) == 1
    assert evidence[0].after_measure_index == 5
    assert evidence[0].after_measure_number == "5"
    assert evidence[0].required is True
    assert evidence[0].window_seconds == pytest.approx(4.0)
    assert evidence[0].is_safe is True


def test_returns_unsafe_plan_when_no_safe_boundary_exists() -> None:
    config = PlanConfig(
        mode="booklet",
        target_measures=4,
        slack=0,
        turn_seconds=2.0,
    )

    plan = plan_pages(make_part(set()), config)

    assert len(plan.pages) == 2
    assert plan.unsafe_required_turns == 1
    assert plan.pages[0].turn is not None
    assert plan.pages[0].turn.deficit_seconds == pytest.approx(2.0)


def test_plan_is_deterministic() -> None:
    part = make_part({3, 4, 5, 6}, count=10)
    config = PlanConfig(
        mode="tablet",
        target_measures=4,
        slack=2,
        turn_seconds=2.0,
    )

    assert plan_pages(part, config) == plan_pages(part, config)


@pytest.mark.parametrize(
    ("part", "config", "message"),
    [
        (
            make_part(set(), count=0),
            PlanConfig("booklet", 4, 1, 2.0),
            "contains no measures",
        ),
        (
            make_part(set()),
            PlanConfig("booklet", 0, 0, 2.0),
            "target-measures must be positive",
        ),
        (
            make_part(set()),
            PlanConfig("booklet", 4, 4, 2.0),
            "slack must be smaller",
        ),
        (
            make_part(set()),
            PlanConfig("booklet", 4, -1, 2.0),
            "slack must not be negative",
        ),
        (
            make_part(set()),
            PlanConfig("booklet", 4, 1, 0.0),
            "turn-seconds must be positive",
        ),
        (
            make_part(set()),
            PlanConfig("booklet", 4, 1, float("nan")),
            "turn-seconds must be finite",
        ),
    ],
)
def test_rejects_invalid_plan_inputs(part: Part, config: PlanConfig, message: str) -> None:
    with pytest.raises(PlanError, match=message):
        plan_pages(part, config)
