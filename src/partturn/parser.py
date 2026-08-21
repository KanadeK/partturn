"""Parse the MusicXML timing subset required by PartTurn."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from pathlib import Path
from xml.etree import ElementTree as ET

from partturn.models import Measure, Part, Score

MAX_INPUT_BYTES = 20 * 1024 * 1024
DEFAULT_TEMPO_BPM = Decimal("120")
DEFAULT_BEATS = 4
DEFAULT_BEAT_TYPE = 4


class MusicXMLInputError(ValueError):
    """The input cannot be interpreted using PartTurn's documented contract."""


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _children(element: ET.Element, name: str) -> list[ET.Element]:
    return [child for child in element if _local_name(child.tag) == name]


def _child(element: ET.Element, name: str) -> ET.Element | None:
    return next((child for child in element if _local_name(child.tag) == name), None)


def _text(element: ET.Element, name: str) -> str | None:
    child = _child(element, name)
    if child is None or child.text is None:
        return None
    return child.text.strip()


def _decimal(text: str, context: str, *, allow_zero: bool = False) -> Decimal:
    try:
        value = Decimal(text)
    except InvalidOperation as error:
        raise MusicXMLInputError(f"{context} must be numeric, got {text!r}") from error
    if not value.is_finite():
        raise MusicXMLInputError(f"{context} must be finite, got {text!r}")
    if value < 0 or (value == 0 and not allow_zero):
        qualifier = "non-negative" if allow_zero else "positive"
        raise MusicXMLInputError(f"{context} must be {qualifier}, got {text!r}")
    return value


def _integer(text: str, context: str) -> int:
    try:
        value = int(text)
    except ValueError as error:
        raise MusicXMLInputError(f"{context} must be an integer, got {text!r}") from error
    if value <= 0:
        raise MusicXMLInputError(f"{context} must be positive, got {text!r}")
    return value


def _duration(element: ET.Element, context: str) -> Decimal:
    value = _text(element, "duration")
    if value is None:
        raise MusicXMLInputError(f"{context} is missing duration")
    return _decimal(value, f"{context} duration", allow_zero=True)


def _measure_tempo(measure: ET.Element, current: Decimal) -> Decimal:
    for element in measure.iter():
        if _local_name(element.tag) == "sound" and "tempo" in element.attrib:
            return _decimal(element.attrib["tempo"], "tempo")
        if _local_name(element.tag) == "per-minute" and element.text:
            return _decimal(element.text.strip(), "metronome tempo")
    return current


def _measure_duration_and_activity(
    measure: ET.Element, divisions: Decimal, number: str
) -> tuple[Decimal, int]:
    cursor = Decimal(0)
    maximum = Decimal(0)
    previous_note_start = Decimal(0)
    sounding_events = 0

    for element in measure:
        name = _local_name(element.tag)
        if name == "note":
            if _child(element, "grace") is not None:
                continue
            duration_text = _text(element, "duration")
            if duration_text is None:
                continue
            duration = _decimal(
                duration_text,
                f"measure {number} note duration",
                allow_zero=True,
            )
            if _child(element, "chord") is not None:
                maximum = max(maximum, previous_note_start + duration)
            else:
                previous_note_start = cursor
                cursor += duration
                maximum = max(maximum, cursor)
            if duration > 0 and _child(element, "rest") is None:
                sounding_events += 1
        elif name == "backup":
            cursor -= _duration(element, f"measure {number} backup")
            if cursor < 0:
                raise MusicXMLInputError(f"measure {number} backup moves before the measure start")
        elif name == "forward":
            cursor += _duration(element, f"measure {number} forward")
            maximum = max(maximum, cursor)

    return maximum / divisions, sounding_events


def _parse_measures(part_element: ET.Element) -> tuple[Measure, ...]:
    divisions: Decimal | None = None
    beats = DEFAULT_BEATS
    beat_type = DEFAULT_BEAT_TYPE
    tempo = DEFAULT_TEMPO_BPM
    parsed: list[Measure] = []

    for index, measure in enumerate(_children(part_element, "measure"), start=1):
        number = measure.attrib.get("number", str(index))
        attributes = _child(measure, "attributes")
        if attributes is not None:
            divisions_text = _text(attributes, "divisions")
            if divisions_text is not None:
                divisions = _decimal(divisions_text, "divisions")
            time = _child(attributes, "time")
            if time is not None:
                beats_text = _text(time, "beats")
                beat_type_text = _text(time, "beat-type")
                if beats_text is not None:
                    beats = _integer(beats_text, "time beats")
                if beat_type_text is not None:
                    beat_type = _integer(beat_type_text, "time beat-type")

        tempo = _measure_tempo(measure, tempo)
        if divisions is None:
            has_duration = any(_local_name(element.tag) == "duration" for element in measure.iter())
            if has_duration:
                raise MusicXMLInputError(
                    f"measure {number} contains durations before divisions is defined"
                )
            actual_quarters = Decimal(beats * 4) / Decimal(beat_type)
            sounding_events = 0
        else:
            actual_quarters, sounding_events = _measure_duration_and_activity(
                measure, divisions, number
            )
            if actual_quarters == 0:
                actual_quarters = Decimal(beats * 4) / Decimal(beat_type)

        seconds = actual_quarters * Decimal(60) / tempo
        has_page_break = any(
            print_element.attrib.get("new-page") == "yes"
            for print_element in _children(measure, "print")
        )
        parsed.append(
            Measure(
                index=index,
                number=number,
                seconds=float(seconds),
                is_silent=sounding_events == 0,
                event_count=sounding_events,
                has_page_break=has_page_break,
                tempo_bpm=float(tempo),
            )
        )

    return tuple(parsed)


def parse_musicxml(path: Path, part_id: str | None = None) -> Score:
    """Parse one selected part from a MusicXML score-partwise document."""

    input_path = Path(path)
    try:
        with input_path.open("rb") as source:
            xml = source.read(MAX_INPUT_BYTES + 1)
    except FileNotFoundError as error:
        raise MusicXMLInputError(f"input file not found: {input_path}") from error
    except OSError as error:
        raise MusicXMLInputError(f"cannot read input file {input_path}: {error}") from error
    if len(xml) > MAX_INPUT_BYTES:
        raise MusicXMLInputError(f"input exceeds the {MAX_INPUT_BYTES // (1024 * 1024)} MiB limit")
    declaration_probe = xml.replace(b"\x00", b"") if b"\x00" in xml else xml
    if b"<!DOCTYPE" in declaration_probe:
        raise MusicXMLInputError("DOCTYPE declarations are not supported")

    try:
        root = ET.fromstring(xml)
    except ET.ParseError as error:
        raise MusicXMLInputError(f"invalid XML: {error}") from error
    if _local_name(root.tag) != "score-partwise":
        raise MusicXMLInputError("input must be a MusicXML score-partwise document")

    part_names: dict[str, str] = {}
    part_list = _child(root, "part-list")
    if part_list is not None:
        for score_part in _children(part_list, "score-part"):
            candidate_id = score_part.attrib.get("id")
            if candidate_id:
                part_names[candidate_id] = _text(score_part, "part-name") or candidate_id

    part_elements = _children(root, "part")
    if not part_elements:
        raise MusicXMLInputError("score-partwise document contains no parts")
    available_ids = [element.attrib.get("id", "") for element in part_elements]
    choices = ", ".join(available_ids)

    if part_id is None:
        if len(part_elements) != 1:
            raise MusicXMLInputError(
                f"score contains {len(part_elements)} parts; choose --part from: {choices}"
            )
        selected = part_elements[0]
    else:
        matching_parts = [
            element for element in part_elements if element.attrib.get("id") == part_id
        ]
        if not matching_parts:
            raise MusicXMLInputError(f"unknown part {part_id!r}; choose --part from: {choices}")
        selected = matching_parts[0]

    selected_id = selected.attrib.get("id", "")
    return Score(
        path=input_path,
        part_count=len(part_elements),
        selected_part=Part(
            id=selected_id,
            name=part_names.get(selected_id, selected_id),
            measures=_parse_measures(selected),
        ),
    )
