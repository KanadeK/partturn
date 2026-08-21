"""Typed contracts shared by parsing, planning, and reporting."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

TurnMode = Literal["booklet", "tablet"]


@dataclass(frozen=True)
class Measure:
    """One measure reduced to the timing facts needed for page planning."""

    index: int
    number: str
    seconds: float
    is_silent: bool
    event_count: int
    has_page_break: bool
    tempo_bpm: float


@dataclass(frozen=True)
class Part:
    """A selected MusicXML part and its measured timeline."""

    id: str
    name: str
    measures: tuple[Measure, ...]


@dataclass(frozen=True)
class Score:
    """Validated MusicXML input plus the selected part."""

    path: Path
    part_count: int
    selected_part: Part


@dataclass(frozen=True)
class PlanConfig:
    """User-visible pagination assumptions."""

    mode: TurnMode
    target_measures: int
    slack: int
    turn_seconds: float


@dataclass(frozen=True)
class TurnEvidence:
    """Evidence at a boundary after one page."""

    after_measure_index: int
    after_measure_number: str
    required: bool
    window_seconds: float
    threshold_seconds: float
    deficit_seconds: float
    is_safe: bool


@dataclass(frozen=True)
class PlannedPage:
    """A contiguous page in the proposed plan."""

    number: int
    start_measure_index: int
    end_measure_index: int
    start_measure_number: str
    end_measure_number: str
    measure_count: int
    turn: TurnEvidence | None


@dataclass(frozen=True)
class Plan:
    """Complete deterministic pagination result."""

    config: PlanConfig
    pages: tuple[PlannedPage, ...]
    existing_breaks: tuple[TurnEvidence, ...]

    @property
    def unsafe_required_turns(self) -> int:
        return sum(
            page.turn is not None and page.turn.required and not page.turn.is_safe
            for page in self.pages
        )
