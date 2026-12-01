from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


EXPECTED_TITLES = [
    "Navigating Professional Trajectories",
    "Career guidance ranks roles — but rarely explains the journey",
    "Four research streams. One unresolved integration gap.",
    "Requirements turn explainability into an engineering constraint",
    "A three-tier architecture keeps ranking deterministic",
    "The implementation converts context into auditable guidance",
    "Held-out results improve when career history is modelled",
    "The system meets its objectives — within clear limits",
    "The contribution is an evidence chain, not another chatbot",
    "Live demo — from career context to an auditable path",
    "Questions",
    "Appendix A — Leakage-safe evaluation protocol",
    "Appendix B — Full ranking metrics and definitions",
    "Appendix C — Transition Effort Score",
    "Appendix D — AUC is not ranking quality",
    "Appendix E — Seed 41 improved ranking, but did not clear the gate",
    "Appendix F — References, ethics, and responsible use",
]


def slide_number(path: str) -> int:
    return int(re.search(r"slide(\d+)\.xml$", path).group(1))


def texts(xml_bytes: bytes) -> str:
    root = ET.fromstring(xml_bytes)
    return " ".join(
        node.text or ""
        for node in root.iter()
        if (node.tag.endswith("}t") or node.tag.endswith("}v"))
        and (node.text or "").strip()
    )


def main() -> int:
    pptx = Path(sys.argv[1] if len(sys.argv) > 1 else "../Writing/Thesis_Defence_Marvis_Rego.pptx")
    if not pptx.exists():
        raise SystemExit(f"Missing presentation: {pptx}")

    with zipfile.ZipFile(pptx) as archive:
        names = archive.namelist()
        slide_paths = sorted(
            [n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)],
            key=slide_number,
        )
        notes = sorted(
            [n for n in names if re.fullmatch(r"ppt/notesSlides/notesSlide\d+\.xml", n)],
            key=lambda path: int(re.search(r"notesSlide(\d+)\.xml$", path).group(1)),
        )
        charts = [n for n in names if re.fullmatch(r"ppt/charts/chart\d+\.xml", n)]
        slide_size = ET.fromstring(archive.read("ppt/presentation.xml")).find(
            "{http://schemas.openxmlformats.org/presentationml/2006/main}sldSz"
        )

        assert len(slide_paths) == 17, f"Expected 17 slides, found {len(slide_paths)}"
        assert len(notes) == 17, f"Expected notes on all 17 slides, found {len(notes)}"
        assert len(charts) >= 3, f"Expected at least 3 editable charts, found {len(charts)}"
        assert slide_size is not None
        cx = int(slide_size.attrib["cx"])
        cy = int(slide_size.attrib["cy"])
        assert abs(cx / cy - 16 / 9) < 0.01, f"Unexpected aspect ratio: {cx}:{cy}"

        core_seconds = 0
        for note_path in notes[:11]:
            note_text = texts(archive.read(note_path))
            match = re.search(r"Timing:\s*(\d+):(\d{2})", note_text)
            assert match, f"Missing timing in {note_path}"
            core_seconds += int(match.group(1)) * 60 + int(match.group(2))
        assert core_seconds <= 19 * 60 + 15, (
            f"Core timing exceeds 19:15: {core_seconds // 60}:{core_seconds % 60:02d}"
        )

        for expected, slide_path in zip(EXPECTED_TITLES, slide_paths):
            slide_xml = archive.read(slide_path)
            content = texts(slide_xml)
            assert expected in content, f"Missing title on {slide_path}: {expected}"
            slide_root = ET.fromstring(slide_xml)
            transition = slide_root.find(
                "{http://schemas.openxmlformats.org/presentationml/2006/main}transition"
            )
            assert transition is not None, f"Missing transition on {slide_path}"
            assert any(child.tag.endswith("}fade") for child in transition), (
                f"Expected fade transition on {slide_path}"
            )
            assert "advTm" not in transition.attrib, f"Unexpected timed advance on {slide_path}"

        all_slide_text = " ".join(texts(archive.read(p)) for p in slide_paths)
        all_chart_text = " ".join(texts(archive.read(p)) for p in charts)
        all_content_text = f"{all_slide_text} {all_chart_text}"
        required_facts = [
            "19,241",
            "240,906",
            "18,907",
            "3,932",
            "0.564807",
            "SEQUENTIAL_RANKING_ENABLED=false",
        ]
        for fact in required_facts:
            assert fact in all_content_text, f"Missing required fact: {fact}"

        chart_values = []
        for chart in charts:
            root = ET.fromstring(archive.read(chart))
            for node in root.iter():
                if node.tag.endswith("}v"):
                    try:
                        chart_values.append(float(node.text))
                    except (TypeError, ValueError):
                        pass
        for expected in (0.9344, 0.8186, 0.0274, 0.0447, 0.0182, 0.564807):
            assert any(abs(value - expected) < 1e-8 for value in chart_values), (
                f"Missing chart value: {expected}"
            )

    print(f"Verified {pptx}")
    print("Slides: 17 (11 core + 6 appendix)")
    print("Speaker notes: 17")
    print(f"Core talk timing: {core_seconds // 60}:{core_seconds % 60:02d}")
    print(f"Editable charts: {len(charts)}")
    print("Transitions: fade on all slides; click advance")
    print("Aspect ratio: 16:9")
    print("Required architecture and evaluation facts: present")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
