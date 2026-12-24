#!/usr/bin/env python3

import json
import re
from pathlib import Path


DIFFICULTIES = {
    "მარტივი": "easy",
    "საშუალო": "medium",
    "რთული": "hard",
    "ძალიან რთული": "very_hard",
}

MAIN_TYPES = {
    "თავსატეხი": "puzzle",
    "ბრძოლა": "combat",
    "ხსნა": "rest",
    "კორიდორი": "corridor",
    "გასასვლელი": "exit",
}

PUZZLE = {
    "მექანიზმი": "mechanism",
    "ლოგიკა": "logic",
    "კოდის ამოცნობა": "code_recognition",
    "ურთულესი": "complex_puzzle",
    "ურთულესი თავსატეხი": "complex_puzzle",
}

COMBAT = {
    "დუელი": "duel",
    "ჩასაფრება": "ambush",
    "ტალღები": "waves",
    "მონეტა": "coin",
    "ბოსი": "boss",
}

REST = {
    "ჭამა-სმა": "food_and_drink",
    "დასვენება": "rest",
    "განკურნება": "healing",
    "სამლოცველო": "healing",
    "მომზადება": "preparation",
    "საგანძური": "treasure",
    "ბიბლიოთეკა": "library",
}

EXIT = {
    "გარეთ ქალაქში": "outside_city",
    "ქალაქის მიწისქვეშეთში": "city_underneath",
    "ზემოთ ციხეში": "above_in_prison",
    "ციხის არენაზე": "prison_arena",
}

GENERAL = {"NPC": "npc", "ილუზია": "illusion", "გარიგება": "deal"}

ENVIRONMENT = {
    "უსაფრთხო გარემო": "safe_environment",
    "მცირედი საფრთხე": "minor_hazard",
    "სახიფათო გარემო": "dangerous_environment",
    "ზედა შესასვლელი": "overhead_entry",
    "სითხე": "liquid",
    "იარუსები": "tiers",
    "შეზღუდული სივრცე": "restricted_space",
    "ანომალია": "anomaly",
}

TRAPS = {
    "წიკ-წიკ": "tick_tock",
    "ფარული ტრიგერი": "hidden_trigger",
    "სატყუარა": "bait",
    "ჯგუფის განცალკევება": "party_split",
}

SIZES = {
    "პატარა": "small",
    "საშუალო": "medium",
    "დიდი": "large",
}

COLORS = {"ლურჯი": "blue", "მწვანე": "green", "წითელი": "red"}

BRIGHTNESS = {
    "ჩამქრალი": "dim",
    "ანთებული": "full",
    "მოციმციმე": "flickering",
}


def parse_difficulty(text):
    for georgian, english in DIFFICULTIES.items():
        prefix = georgian + ":"
        if text.startswith(prefix):
            return english, text[len(prefix):].strip()
    return None, text


def normalize_feet(text):
    def replace(match):
        feet = float(match.group(1))
        metres = feet * 0.4
        metres_text = f"{metres:g}"
        return f"{metres_text} m"

    return re.sub(r"(?<![\d.])(\d+(?:\.\d+)?)\s*ft\b", replace, text)


def detect_subcategory(text, mappings):
    for georgian, english in mappings.items():
        if text == georgian or text.startswith(georgian + " "):
            return english
    return None


def build_catalog(document):
    records = []
    category = None
    subcategory = None
    difficulty_optional_seen = set()

    for paragraph in document["paragraphs"]:
        text = paragraph["text"].strip()
        index = paragraph["index"]

        if text == "თავსატეხი და მისი ქვეკატეგორიები":
            category = "puzzle"
            subcategory = None

        detected = detect_subcategory(text, PUZZLE)
        if detected:
            category = "puzzle"
            subcategory = detected

        detected = detect_subcategory(text, COMBAT)
        if detected:
            category = "combat"
            subcategory = detected

        detected = detect_subcategory(text, REST)
        if detected:
            category = "rest"
            subcategory = detected

        detected = detect_subcategory(text, GENERAL)
        if detected:
            category = "general_modifier"
            subcategory = detected

        detected = detect_subcategory(text, ENVIRONMENT)
        if detected:
            category = "environment"
            subcategory = detected

        detected = detect_subcategory(text, TRAPS)
        if detected:
            category = "trap"
            subcategory = detected

        detected = detect_subcategory(text, SIZES)
        if detected:
            category = "size"
            subcategory = detected

        difficulty, content = parse_difficulty(text)
        if difficulty:
            records.append({
                "id": f"room-option-p{index:04d}",
                "source": {
                    "file": "Room_options.docx",
                    "paragraph_index": index,
                    "checksum_sha256": document["sha256"],
                },
                "category": category,
                "subcategory": subcategory,
                "difficulty": difficulty,
                "source_text": content,
                "normalized_text": normalize_feet(content),
            })
            continue

        numbered_match = re.match(r"^(\d+)\.\s+(.+)$", text)
        if numbered_match and category == "puzzle" and subcategory:
            number = int(numbered_match.group(1))
            option_text = numbered_match.group(2)
            records.append({
                "id": f"room-option-p{index:04d}",
                "source": {
                    "file": "Room_options.docx",
                    "paragraph_index": index,
                    "checksum_sha256": document["sha256"],
                },
                "category": "puzzle",
                "subcategory": subcategory,
                "difficulty": None,
                "source_text": option_text,
                "normalized_text": normalize_feet(option_text),
                "source_order": number,
            })

    return records


def taxonomy_map(mapping):
    return {
        georgian: {"id": english, "source_name": georgian}
        for georgian, english in mapping.items()
    }


def main():
    repository = Path(__file__).resolve().parent.parent
    normalized = repository / "data" / "normalized"
    output = repository / "data" / "english"
    output.mkdir(parents=True, exist_ok=True)

    room_options = json.loads(
        (normalized / "room_options.json").read_text(encoding="utf-8")
    )

    taxonomy = {
        "main_types": taxonomy_map(MAIN_TYPES),
        "puzzle_subtypes": taxonomy_map(PUZZLE),
        "combat_subtypes": taxonomy_map(COMBAT),
        "rest_subtypes": taxonomy_map(REST),
        "exit_subtypes": taxonomy_map(EXIT),
        "general_modifiers": taxonomy_map(GENERAL),
        "environment_modifiers": taxonomy_map(ENVIRONMENT),
        "trap_modifiers": taxonomy_map(TRAPS),
        "size_modifiers": taxonomy_map(SIZES),
        "door_colors": taxonomy_map(COLORS),
        "magic_states": taxonomy_map(BRIGHTNESS),
        "difficulties": taxonomy_map(DIFFICULTIES),
    }

    records = build_catalog(room_options)

    (output / "taxonomy.json").write_text(
        json.dumps(taxonomy, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (output / "room_options.json").write_text(
        json.dumps({
            "schema": "labyrinth.room_options.v1",
            "source": {
                "file": "Room_options.docx",
                "checksum_sha256": room_options["sha256"],
            },
            "records": records,
        }, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    canonical_catalog = {
        "schema": "labyrinth.room_options.v1",
        "source": {
            "file": "Room_options.docx",
            "checksum_sha256": room_options["sha256"],
        },
        "records": records,
    }
    (repository / "data" / "room_options_catalog.json").write_text(
        json.dumps(canonical_catalog, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(json.dumps({
        "status": "ok",
        "record_count": len(records),
        "taxonomy": str(output / "taxonomy.json"),
        "catalog": str(output / "room_options.json"),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()