"""Write proposed page markers to a new single-part MusicXML file."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET

from partturn.models import Plan, Score


class RewriteError(ValueError):
    """Raised when a planned MusicXML copy cannot be produced safely."""


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def write_planned_musicxml(score: Score, plan: Plan, output_path: Path) -> Path:
    """Write proposed page breaks without changing the input score."""
    destination = Path(output_path)
    if destination.resolve() == score.path.resolve():
        raise RewriteError("MusicXML output path must differ from the input path")
    if score.part_count != 1:
        raise RewriteError("MusicXML rewrite requires a single-part input")

    tree = ET.parse(score.path)
    root = tree.getroot()
    namespace = root.tag[1:].split("}", 1)[0] if root.tag.startswith("{") else ""
    if namespace:
        ET.register_namespace("", namespace)

    part = next(child for child in root if _local_name(child.tag) == "part")
    measures = [child for child in part if _local_name(child.tag) == "measure"]
    for measure in measures:
        for element in measure:
            if _local_name(element.tag) == "print":
                element.attrib.pop("new-page", None)

    for planned_page in plan.pages[:-1]:
        next_measure = measures[planned_page.end_measure_index]
        print_element = next(
            (element for element in next_measure if _local_name(element.tag) == "print"),
            None,
        )
        if print_element is None:
            tag = f"{{{namespace}}}print" if namespace else "print"
            print_element = ET.Element(tag)
            next_measure.insert(0, print_element)
        print_element.set("new-page", "yes")

    destination.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(tree, space="  ")
    serialized = BytesIO()
    tree.write(serialized, encoding="utf-8", xml_declaration=True)
    destination.write_bytes(serialized.getvalue())
    return destination
