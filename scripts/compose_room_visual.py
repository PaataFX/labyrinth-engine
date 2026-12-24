#!/usr/bin/env python3

import argparse
import json
import re
from pathlib import Path


REPOSITORY = Path(__file__).resolve().parent.parent
ASSETS = REPOSITORY / "assets"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def svg_inner(path):
    text = path.read_text(encoding="utf-8")
    match = re.search(r"<svg\b[^>]*>(.*)</svg>", text, flags=re.DOTALL)
    if not match:
        raise RuntimeError(f"Invalid SVG asset: {path}")
    return match.group(1).strip()


def compose_room(room, manifest, output_path):
    visual = room.get("visual")
    if not visual:
        raise RuntimeError(f"Room {room['id']} has no visual assignment")

    brightness = manifest["brightness"].get(
        room["door"]["symbol_brightness"],
        manifest["brightness"]["dim"],
    )

    form_asset = next(
        asset for asset in manifest["forms"]
        if asset["id"] == visual["form"]
    )
    main_asset = next(
        asset for asset in manifest["main_symbols"]
        if asset["id"] == room["main_type"]
    )

    subtype_asset = None
    if visual.get("subtype"):
        subtype_asset = next(
            (
                asset for asset in manifest["subtypes"]
                if asset["id"] == visual["subtype"]
            ),
            None,
        )

    modifier_assets = [
        asset
        for asset in manifest["modifiers"]
        if asset["id"] in visual.get("modifiers", [])
    ]

    size_asset = next(
        (
            asset for asset in manifest["modifiers"]
            if asset["id"] == visual.get("size")
        ),
        None,
    )

    layers = [(
        "form",
        svg_inner(ASSETS / form_asset["file"]),
    ), (
        "main-symbol",
        svg_inner(ASSETS / main_asset["file"]),
    )]

    if subtype_asset:
        layers.append(("subtype", svg_inner(ASSETS / subtype_asset["file"])))
    for modifier_asset in modifier_assets:
        layers.append((
            modifier_asset["id"],
            svg_inner(ASSETS / modifier_asset["file"]),
        ))
    if size_asset:
        layers.append(("size", svg_inner(ASSETS / size_asset["file"])))

    symbol_opacity = brightness["opacity"]
    flicker_css = ""
    if room["door"]["symbol_brightness"] == "flickering":
        flicker_css = """
    @keyframes flicker {
      0%, 18%, 22%, 56%, 100% { opacity: 0.85; }
      20%, 21%, 58%, 62% { opacity: 0.32; }
    }
    .symbol-layer { animation: flicker 2.4s infinite; }
"""

    svg = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">',
        "<defs>",
        '  <style>',
        '    .form-layer { fill: none; stroke: #000; stroke-width: 18; }',
        '    .symbol-layer { fill: none; stroke: #000; stroke-width: 18; ',
        f'      opacity: {symbol_opacity}; }}',
        flicker_css,
        '  </style>',
        "</defs>",
        '<g class="form-layer">',
        svg_inner(ASSETS / form_asset["file"]),
        "</g>",
        '<g class="symbol-layer">',
    ]

    if subtype_asset:
        svg.append(svg_inner(ASSETS / subtype_asset["file"]))
    svg.append(svg_inner(ASSETS / main_asset["file"]))
    for modifier_asset in modifier_assets:
        svg.append(svg_inner(ASSETS / modifier_asset["file"]))
    if size_asset:
        svg.append(svg_inner(ASSETS / size_asset["file"]))
    svg.extend(["</g>", "</svg>", ""])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(svg), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Compose transparent room SVG layers")
    parser.add_argument("--sector", required=True)
    parser.add_argument("--output", type=Path, default=Path("data/generated/visuals"))
    args = parser.parse_args()

    manifest = read_json(ASSETS / "manifest.json")
    sectors = read_json(REPOSITORY / "data" / "generated" / "sectors.json")
    sector = next(
        (
            item for item in sectors["sectors"]
            if item["id"] == args.sector
        ),
        None,
    )
    if sector is None:
        raise RuntimeError(f"Unknown sector '{args.sector}'")

    output = args.output if args.output.is_absolute() else REPOSITORY / args.output
    for room in sector["rooms"]:
        compose_room(room, manifest, output / f"{room['id']}.svg")

    print(json.dumps({
        "status": "ok",
        "sector": args.sector,
        "room_count": len(sector["rooms"]),
        "output": str(output),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
