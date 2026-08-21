"""Safety-first page-turn auditing and pagination."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache
from math import isfinite

from partturn.models import (
    Measure,
    Part,
    Plan,
    PlanConfig,
    PlannedPage,
    TurnEvidence,
    TurnMode,
)


class PlanError(ValueError):
    """Raised when page-planning inputs are invalid."""


def rest_window(measures: tuple[Measure, ...], after_measure_index: int) -> float:
    """Return adjacent silent time around a 1-based measure boundary."""
    boundary = after_measure_index
    window = 0.0

    position = boundary - 1
    while position >= 0 and measures[position].is_silent:
        window += measures[position].seconds
        position -= 1

    position = boundary
    while position < len(measures) and measures[position].is_silent:
        window += measures[position].seconds
        position += 1

    return window


def turn_required(page_number: int, mode: TurnMode) -> bool:
    """Return whether leaving a page requires a physical or tablet turn."""
    if mode == "tablet":
        return True
    return page_number % 2 == 1


def _turn_evidence(
    part: Part,
    after_measure_index: int,
    page_number: int,
    config: PlanConfig,
) -> TurnEvidence:
    required = turn_required(page_number, config.mode)
    window = rest_window(part.measures, after_measure_index)
    deficit = max(0.0, config.turn_seconds - window) if required else 0.0
    return TurnEvidence(
        after_measure_index=after_measure_index,
        after_measure_number=part.measures[after_measure_index - 1].number,
        required=required,
        window_seconds=window,
        threshold_seconds=config.turn_seconds,
        deficit_seconds=deficit,
        is_safe=deficit == 0.0,
    )


def audit_existing_breaks(part: Part, config: PlanConfig) -> tuple[TurnEvidence, ...]:
    """Audit MusicXML page breaks, which are declared on the next measure."""
    page_number = 1
    evidence: list[TurnEvidence] = []
    for measure in part.measures[1:]:
        if measure.has_page_break:
            evidence.append(_turn_evidence(part, measure.index - 1, page_number, config))
            page_number += 1
    return tuple(evidence)


@dataclass(frozen=True)
class _Solution:
    pages: tuple[PlannedPage, ...]
    objective: tuple[int, float, float, int, tuple[int, ...]]


def _validate(part: Part, config: PlanConfig) -> None:
    if not part.measures:
        raise PlanError("selected part contains no measures")
    if config.target_measures <= 0:
        raise PlanError("target-measures must be positive")
    if config.slack < 0:
        raise PlanError("slack must not be negative")
    if config.slack >= config.target_measures:
        raise PlanError("slack must be smaller than target-measures")
    if not isfinite(config.turn_seconds):
        raise PlanError("turn-seconds must be finite")
    if config.turn_seconds <= 0:
        raise PlanError("turn-seconds must be positive")
    if config.mode not in ("booklet", "tablet"):
        raise PlanError("mode must be booklet or tablet")


def plan_pages(part: Part, config: PlanConfig) -> Plan:
    """Choose deterministic page boundaries with safety as the first priority."""
    _validate(part, config)
    measure_count = len(part.measures)
    minimum = config.target_measures - config.slack
    maximum = config.target_measures + config.slack

    def page(
        page_number: int,
        start: int,
        end: int,
        turn: TurnEvidence | None,
    ) -> PlannedPage:
        return PlannedPage(
            number=page_number,
            start_measure_index=start + 1,
            end_measure_index=end,
            start_measure_number=part.measures[start].number,
            end_measure_number=part.measures[end - 1].number,
            measure_count=end - start,
            turn=turn,
        )

    @cache
    def solve(start: int, page_number: int) -> _Solution:
        remaining = measure_count - start
        candidates: list[_Solution] = []

        if remaining <= maximum:
            deviation = ((remaining - config.target_measures) / config.target_measures) ** 2
            final_page = page(page_number, start, measure_count, None)
            candidates.append(
                _Solution(
                    pages=(final_page,),
                    objective=(0, 0.0, deviation, 1, ()),
                )
            )

        for length in range(minimum, maximum + 1):
            end = start + length
            if end >= measure_count:
                break
            suffix = solve(end, page_number + 1)

            evidence = _turn_evidence(part, end, page_number, config)
            unsafe = int(evidence.required and not evidence.is_safe)
            deviation = ((length - config.target_measures) / config.target_measures) ** 2
            objective = (
                unsafe + suffix.objective[0],
                evidence.deficit_seconds + suffix.objective[1],
                deviation + suffix.objective[2],
                1 + suffix.objective[3],
                (end, *suffix.objective[4]),
            )
            candidates.append(
                _Solution(
                    pages=(page(page_number, start, end, evidence), *suffix.pages),
                    objective=objective,
                )
            )

        return min(candidates, key=lambda candidate: candidate.objective)

    solution = solve(0, 1)
    return Plan(
        config=config,
        pages=solution.pages,
        existing_breaks=audit_existing_breaks(part, config),
    )
