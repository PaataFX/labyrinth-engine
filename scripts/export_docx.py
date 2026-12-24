#!/usr/bin/env python3

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile


WORD_NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def read_docx(path: Path) -> dict:
    with ZipFile(path) as archive:
        document = ET.fromstring(archive.read("word/document.xml"))

    paragraphs = []
    style_counts = {}

    for index, paragraph in enumerate(document.findall(".//w:p", WORD_NS), start=1):
        style_element = paragraph.find("./w:pPr/w:pStyle", WORD_NS)
        style = (
            style_element.get(f"{W}val")
            if style_element is not None
            else "Normal"
        )

        text_parts = [
            node.text or ""
            for node in paragraph.findall(".//w:t", WORD_NS)
        ]
        text = "".join(text_parts).strip()
        if not text:
            continue

        paragraphs.append(
            {
                "index": index,
                "style": style,
                "text": text,
            }
        )
        style_counts[style] = style_counts.get(style, 0) + 1

    source_bytes = path.read_bytes()
    return {
        "source": str(path.as_posix()),
        "sha256": hashlib.sha256(source_bytes).hexdigest(),
        "size_bytes": len(source_bytes),
        "paragraph_count": len(paragraphs),
        "style_counts": style_counts,
        "paragraphs": paragraphs,
    }


def to_markdown(document: dict) -> str:
    lines = [
        f"# {document['paragraphs'][0]['text']}",
        "",
    ]

    for paragraph in document["paragraphs"][1:]:
        style = paragraph["style"]
        text = paragraph["text"]

        if style == "Heading1":
            lines.extend([f"## {text}", ""])
        elif style == "Heading2":
            lines.extend([f"### {text}", ""])
        elif style == "Heading3":
            lines.extend([f"#### {text}", ""])
        elif style == "ListParagraph":
            lines.extend([f"- {text}", ""])
        else:
            lines.extend([text, ""])

    return "\n".join(lines).rstrip() + "\n"


def export_source(source: Path, data_dir: Path) -> dict:
    document = read_docx(source)
    stem = "mega_dungeon" if source.name == "MEGA DUNGEON.docx" else "room_options"

    markdown_path = data_dir / f"{stem}.md"
    json_path = data_dir / f"{stem}.json"

    markdown_path.write_text(to_markdown(document), encoding="utf-8")
    json_path.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    markdown_text = markdown_path.read_text(encoding="utf-8")
    missing_from_markdown = [
        paragraph["index"]
        for paragraph in document["paragraphs"]
        if paragraph["text"] not in markdown_text
    ]
    missing_from_json = [
        paragraph["index"]
        for paragraph in document["paragraphs"]
        if paragraph["text"]
        not in json_path.read_text(encoding="utf-8")
    ]

    return {
        "source": document["source"],
        "markdown": markdown_path.as_posix(),
        "json": json_path.as_posix(),
        "sha256": document["sha256"],
        "paragraph_count": document["paragraph_count"],
        "style_counts": document["style_counts"],
        "validation": {
            "missing_from_markdown": missing_from_markdown,
            "missing_from_json": missing_from_json,
            "status": (
                "ok"
                if not missing_from_markdown and not missing_from_json
                else "error"
            ),
        },
    }


def main() -> int:
    repository = Path(__file__).resolve().parent.parent
    source_dir = repository / "sources" / "raw"
    data_dir = repository / "data" / "normalized"
    data_dir.mkdir(parents=True, exist_ok=True)

    sources = [
        source_dir / "MEGA DUNGEON.docx",
        source_dir / "Room_options.docx",
    ]
    missing = [str(source) for source in sources if not source.exists()]
    exports = []

    if missing:
        report = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "status": "error",
            "errors": [{"type": "missing_source", "path": path} for path in missing],
        }
        (data_dir / "conversion_report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1

    try:
        for source in sources:
            exports.append(export_source(source, data_dir))
    except Exception as error:
        report = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "status": "error",
            "errors": [
                {
                    "type": "conversion_error",
                    "message": str(error),
                }
            ],
        }
        (data_dir / "conversion_report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "ok",
        "exports": exports,
        "errors": [],
    }
    (data_dir / "conversion_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
