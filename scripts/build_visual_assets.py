#!/usr/bin/env python3

import json
from pathlib import Path
from xml.sax.saxutils import escape


REPOSITORY = Path(__file__).resolve().parent.parent
ASSETS = REPOSITORY / "assets"
SVGS = ASSETS / "svg"


FORMS = {
    "form-01": ("Circle", '<circle cx="256" cy="256" r="206"/>'),
    "form-02": ("Square", '<rect x="62" y="62" width="388" height="388" rx="24"/>'),
    "form-03": ("Hexagon", '<polygon points="256,48 435,153 435,359 256,464 77,359 77,153"/>'),
    "form-04": ("Diamond", '<polygon points="256,44 468,256 256,468 44,256"/>'),
    "form-05": ("Arch", '<path d="M78 464V256C78 158 158 78 256 78s178 80 178 178v208H78z"/>'),
    "form-06": ("Shield", '<path d="M256 48 440 116v136c0 118-72 204-184 252C144 456 72 370 72 252V116z"/>'),
}


MAIN_SYMBOLS = {
    "puzzle": ("Puzzle", '<path d="M256 92c44 0 80 36 80 80v26h-54v-26a26 26 0 0 0-52 0v84h84a26 26 0 1 1 0 52h-84v84a26 26 0 1 1-52 0v-84h-84a26 26 0 1 1 0-52h84v-84c0-44 36-80 78-80z"/>'),
    "combat": ("Combat", '<path d="M196 82h120l-18 98 74 74-36 36-74-74-74 74-36-36 74-74z"/><path d="M256 266v148M210 414h92"/>'),
    "rest": ("Rest", '<path d="M144 316v-96c0-62 50-112 112-112s112 50 112 112v96"/><path d="M144 316h224v96H144z"/><path d="M256 108v304"/>'),
    "corridor": ("Corridor", '<path d="M96 156h320v200H96z"/><path d="M136 196h240v120H136z"/><path d="M256 196v120"/>'),
    "exit": ("Exit", '<rect x="154" y="92" width="204" height="328" rx="12"/><circle cx="318" cy="256" r="12"/><path d="M154 420H92"/>'),
}


SUBTYPE_SYMBOLS = {
    "mechanism": ("Mechanism", '<circle cx="256" cy="256" r="92"/><circle cx="256" cy="256" r="28"/><path d="M256 164v184M164 256h184M191 191l130 130M321 191l-130 130"/>'),
    "logic": ("Logic", '<rect x="116" y="116" width="280" height="280" rx="18"/><path d="M116 210h280M116 302h280M210 116v280M302 116v280"/>'),
    "code_recognition": ("Code Recognition", '<path d="M196 136 92 256l104 120M316 136l104 120-104 120"/><path d="M280 92l-48 328"/>'),
    "complex_puzzle": ("Complex Puzzle", '<circle cx="256" cy="256" r="158"/><path d="M256 98v316M98 256h316M145 145l222 222M367 145 145 367"/>'),
    "duel": ("Duel", '<path d="M116 132l280 280M396 132 116 412"/><path d="M116 132l48 48M396 132l-48 48M116 412l48-48M396 412l-48-48"/>'),
    "ambush": ("Ambush", '<path d="M256 72 96 416h320z"/><circle cx="256" cy="278" r="54"/><path d="M256 324v92"/>'),
    "waves": ("Waves", '<path d="M82 256c58-88 116-88 174 0s116 88 174 0"/><path d="M82 316c58-88 116-88 174 0s116 88 174 0"/><path d="M82 196c58-88 116-88 174 0s116 88 174 0"/>'),
    "coin": ("Coin", '<circle cx="256" cy="256" r="150"/><circle cx="256" cy="256" r="118"/><path d="M256 170v172M210 210h92M210 302h92"/>'),
    "boss": ("Boss", '<path d="M256 86c54 0 98 44 98 98 0 16-4 32-12 46l56 94-142 126-142-126 56-94c-8-14-12-30-12-46 0-54 44-98 98-98z"/>'),
    "food_and_drink": ("Food and Drink", '<circle cx="256" cy="256" r="150"/><path d="M176 192h160v128H176zM256 192v128M200 192v-72M312 192v-72"/>'),
    "rest": ("Rest", '<path d="M128 140h256v232H128z"/><path d="M128 320h256M168 140v180M344 140v180"/>'),
    "healing": ("Healing", '<path d="M256 104v304M104 256h304"/><circle cx="256" cy="256" r="188"/>'),
    "preparation": ("Preparation", '<path d="M96 384h320L352 128H160z"/><path d="M160 128l96-48 96 48M256 80v304"/>'),
    "treasure": ("Treasure", '<rect x="112" y="164" width="288" height="250" rx="28"/><path d="M112 244h288M256 164v250"/><circle cx="256" cy="244" r="30"/>'),
    "library": ("Library", '<rect x="108" y="112" width="296" height="288" rx="18"/><path d="M256 112v288M146 152h72M146 204h72M294 152h72M294 204h72M146 256h72M294 256h72"/>'),
}


MODIFIER_SYMBOLS = {
    "npc": ("NPC", '<circle cx="256" cy="176" r="64"/><path d="M136 420c0-92 54-156 120-156s120 64 120 156"/>'),
    "illusion": ("Illusion", '<circle cx="256" cy="256" r="146"/><circle cx="256" cy="256" r="92"/><circle cx="256" cy="256" r="38"/>'),
    "deal": ("Deal", '<path d="M96 256h320M256 96v320"/><circle cx="256" cy="256" r="48"/><path d="M176 176l160 160M336 176 176 336"/>'),
    "safe_environment": ("Safe Environment", '<circle cx="256" cy="256" r="160"/><path d="M256 132v248M132 256h248"/>'),
    "minor_hazard": ("Minor Hazard", '<path d="M256 78 416 404H96z"/><path d="M256 186v112M256 342v18"/>'),
    "dangerous_environment": ("Dangerous Environment", '<path d="M256 64 424 424H88z"/><path d="M256 176v128M256 348v24"/>'),
    "overhead_entry": ("Overhead Entry", '<path d="M96 128h320v112H96z"/><path d="M256 240v168M180 332l76 76 76-76"/>'),
    "liquid": ("Liquid", '<path d="M256 82c44 92 128 132 128 230 0 76-56 132-128 132s-128-56-128-132c0-98 84-138 128-230z"/>'),
    "tiers": ("Tiers", '<path d="M96 356h320v68H96zM136 288h240v68H136zM176 220h160v68H176zM216 152h80v68h-80z"/>'),
    "restricted_space": ("Restricted Space", '<rect x="92" y="92" width="328" height="328"/><rect x="154" y="154" width="204" height="204"/>'),
    "anomaly": ("Anomaly", '<path d="M256 74c92 0 166 74 166 166S348 406 256 406 90 332 90 240c0-44 18-84 46-114"/><path d="M256 74l78 166-78 166-78-166z"/>'),
    "tick_tock": ("Tick Tock", '<circle cx="256" cy="256" r="166"/><path d="M256 256l0-112M256 256l82 82"/><circle cx="256" cy="256" r="18"/>'),
    "hidden_trigger": ("Hidden Trigger", '<path d="M96 256s64-112 160-112 160 112 160 112-64 112-160 112S96 256 96 256z"/><circle cx="256" cy="256" r="48"/>'),
    "bait": ("Bait", '<circle cx="256" cy="256" r="94"/><path d="M256 162v188M162 256h188M190 190l132 132M322 190 190 322"/>'),
    "party_split": ("Party Split", '<circle cx="256" cy="256" r="44"/><circle cx="128" cy="256" r="44"/><circle cx="384" cy="256" r="44"/><path d="M172 256h40M300 256h40"/>'),
    "small": ("Small", '<circle cx="256" cy="256" r="74"/><path d="M256 182v148M182 256h148"/>'),
    "medium": ("Medium", '<circle cx="256" cy="256" r="116"/><path d="M256 140v232M140 256h232"/>'),
    "large": ("Large", '<circle cx="256" cy="256" r="158"/><path d="M256 98v316M98 256h316"/>'),
}


def svg_document(content, viewbox="0 0 512 512"):
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{viewbox}" '
        'fill="none" stroke="#000" stroke-width="18" stroke-linecap="round" '
        'stroke-linejoin="round">\n'
        f'  {content}\n'
        '</svg>\n'
    )


def write_svg(relative_path, content):
    path = SVGS / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg_document(content), encoding="utf-8")


def build_assets():
    manifest = {
        "schema": "labyrinth.visual_assets.v1",
        "background": {"transparent": True},
        "brightness": {
            "dim": {"brightness": 0.35, "opacity": 0.7},
            "full": {"brightness": 1.0, "opacity": 1.0},
            "flickering": {"brightness": 0.75, "opacity": 0.85},
        },
        "forms": [],
        "main_symbols": [],
        "subtypes": [],
        "modifiers": [],
    }

    for asset_id, (name, content) in FORMS.items():
        write_svg(f"forms/{asset_id}.svg", content)
        manifest["forms"].append({"id": asset_id, "name": name, "file": f"svg/forms/{asset_id}.svg"})

    for asset_id, (name, content) in MAIN_SYMBOLS.items():
        write_svg(f"main-symbols/{asset_id}.svg", content)
        manifest["main_symbols"].append({"id": asset_id, "name": name, "file": f"svg/main-symbols/{asset_id}.svg"})

    for asset_id, (name, content) in SUBTYPE_SYMBOLS.items():
        write_svg(f"subtypes/{asset_id}.svg", content)
        manifest["subtypes"].append({"id": asset_id, "name": name, "file": f"svg/subtypes/{asset_id}.svg"})

    for asset_id, (name, content) in MODIFIER_SYMBOLS.items():
        write_svg(f"modifiers/{asset_id}.svg", content)
        manifest["modifiers"].append({"id": asset_id, "name": name, "file": f"svg/modifiers/{asset_id}.svg"})

    (ASSETS / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def build_preview():
    preview = ASSETS / "preview.html"
    preview.write_text(
        """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Labyrinth Visual Assets</title>
  <style>
    body { margin: 24px; font-family: system-ui, sans-serif; }
    section { margin-bottom: 32px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, 150px); gap: 16px; }
    .asset { border: 1px solid #aaa; padding: 8px; text-align: center; min-height: 150px; }
    .asset img { width: 128px; height: 128px; }
  </style>
</head>
<body>
  <h1>Labyrinth Visual Assets</h1>
  <div id="app">Loading...</div>
  <script type="module">
    const manifest = await fetch("./manifest.json").then(r => r.json());
    const app = document.querySelector("#app");
      app.replaceChildren();
    for (const group of ["forms", "main_symbols", "subtypes", "modifiers"]) {
      const section = document.createElement("section");
      section.innerHTML = `<h2>${group.replace("_", " ")}</h2><div class="grid"></div>`;
      const grid = section.querySelector(".grid");
      for (const asset of manifest[group]) {
        const card = document.createElement("div");
        card.className = "asset";
        card.innerHTML = `<img src="${asset.file}" alt="${asset.name}"><div>${asset.name}</div>`;
        grid.append(card);
      }
      app.append(section);
    }
  </script>
</body>
</html>
""",
        encoding="utf-8",
    )


def main():
    build_assets()
    build_preview()
    print(json.dumps({
        "status": "ok",
        "manifest": str(ASSETS / "manifest.json"),
        "preview": str(ASSETS / "preview.html"),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
