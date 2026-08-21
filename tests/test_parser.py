from __future__ import annotations

from pathlib import Path

import pytest

from partturn.parser import MusicXMLInputError, parse_musicxml


def write_score(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "score.musicxml"
    path.write_text(body, encoding="utf-8")
    return path


def test_parses_example_part_metadata_timing_activity_and_breaks() -> None:
    score = parse_musicxml(Path("examples/wind-part.musicxml"), part_id="P1")

    part = score.selected_part
    assert score.part_count == 1
    assert part.id == "P1"
    assert part.name == "Flute & Piccolo"
    assert len(part.measures) == 16
    assert [measure.seconds for measure in part.measures] == pytest.approx([2.0] * 16)
    assert [measure.number for measure in part.measures if measure.is_silent] == ["4", "5", "12"]
    assert [measure.number for measure in part.measures if measure.has_page_break] == ["6"]


def test_uses_actual_pickup_duration_and_inherits_timing(tmp_path: Path) -> None:
    path = write_score(
        tmp_path,
        """<?xml version="1.0" encoding="UTF-8"?>
<score-partwise version="4.0">
  <part-list><score-part id="P1"><part-name>Clarinet</part-name></score-part></part-list>
  <part id="P1">
    <measure number="0" implicit="yes">
      <attributes><divisions>2</divisions><time><beats>4</beats><beat-type>4</beat-type></time></attributes>
      <direction><sound tempo="60"/></direction>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>2</duration><type>quarter</type></note>
    </measure>
    <measure number="1">
      <note><rest measure="yes"/><duration>8</duration><type>whole</type></note>
    </measure>
    <measure number="2">
      <direction><sound tempo="120"/></direction>
      <note><pitch><step>D</step><octave>4</octave></pitch><duration>8</duration><type>whole</type></note>
    </measure>
  </part>
</score-partwise>
""",
    )

    measures = parse_musicxml(path).selected_part.measures

    assert [measure.seconds for measure in measures] == pytest.approx([1.0, 4.0, 2.0])
    assert [measure.tempo_bpm for measure in measures] == [60.0, 60.0, 120.0]
    assert [measure.is_silent for measure in measures] == [False, True, False]


def test_polyphonic_rest_is_not_silence_when_another_voice_sounds(tmp_path: Path) -> None:
    path = write_score(
        tmp_path,
        """<score-partwise version="4.0">
  <part-list><score-part id="P1"><part-name>Piano</part-name></score-part></part-list>
  <part id="P1"><measure number="1">
    <attributes><divisions>1</divisions><time><beats>4</beats><beat-type>4</beat-type></time></attributes>
    <direction><sound tempo="60"/></direction>
    <note><rest/><duration>4</duration><voice>1</voice></note>
    <backup><duration>4</duration></backup>
    <note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration><voice>2</voice></note>
  </measure></part>
</score-partwise>""",
    )

    measure = parse_musicxml(path).selected_part.measures[0]

    assert measure.seconds == pytest.approx(4.0)
    assert measure.event_count == 1
    assert measure.is_silent is False


def test_requires_part_id_when_score_contains_multiple_parts(tmp_path: Path) -> None:
    path = write_score(
        tmp_path,
        """<score-partwise version="4.0">
  <part-list>
    <score-part id="P1"><part-name>Flute</part-name></score-part>
    <score-part id="P2"><part-name>Oboe</part-name></score-part>
  </part-list>
  <part id="P1"><measure number="1"/></part>
  <part id="P2"><measure number="1"/></part>
</score-partwise>""",
    )

    with pytest.raises(MusicXMLInputError, match=r"choose --part from: P1, P2"):
        parse_musicxml(path)

    assert parse_musicxml(path, part_id="P2").selected_part.name == "Oboe"


@pytest.mark.parametrize(
    ("xml", "message"),
    [
        ("<not-musicxml/>", "score-partwise"),
        (
            """<!DOCTYPE score-partwise [<!ENTITY title "PartTurn">]>
            <score-partwise><work><work-title>&title;</work-title></work>
            <part-list/><part id="P1"><measure number="1"/></part>
            </score-partwise>""",
            "DOCTYPE",
        ),
        (
            """<score-partwise><part-list/><part id="P1"><measure number="1">
            <attributes><divisions>0</divisions></attributes>
            </measure></part></score-partwise>""",
            "divisions must be positive",
        ),
        (
            """<score-partwise><part-list/><part id="P1"><measure number="1">
            <direction><sound tempo="NaN"/></direction>
            </measure></part></score-partwise>""",
            "tempo must be finite",
        ),
    ],
)
def test_rejects_invalid_or_unsupported_input(tmp_path: Path, xml: str, message: str) -> None:
    path = write_score(tmp_path, xml)

    with pytest.raises(MusicXMLInputError, match=message):
        parse_musicxml(path, part_id="P1")
