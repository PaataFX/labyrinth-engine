#!/usr/bin/env python3

import argparse
import json
import random
import sys
from pathlib import Path


REPOSITORY = Path(__file__).resolve().parent.parent


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def weighted_choice(rng, weights):
    return rng.choices(list(weights), weights=[weights[key] for key in weights], k=1)[0]


class OptionDeck:
    def __init__(self, rng, records):
        self.rng = rng
        self.records = list(records)
        self.decks = {}

    def take(self, category=None, subcategory=None, difficulty=None):
        key = (category, subcategory, difficulty)
        candidates = [
            record for record in self.records
            if (category is None or record["category"] == category)
            and (subcategory is None or record["subcategory"] == subcategory)
        ]
        difficulty_candidates = [
            record for record in candidates
            if difficulty is None or record["difficulty"] == difficulty
        ]
        if difficulty_candidates:
            candidates = difficulty_candidates
        else:
            candidates = [
                record for record in candidates
                if record["difficulty"] is None
            ] or candidates
        if not candidates:
            return None

        available = self.decks.setdefault(key, [])
        if not available:
            available.extend(candidate["id"] for candidate in candidates)
            self.rng.shuffle(available)
        selected_id = available.pop(0)
        return next(record for record in candidates if record["id"] == selected_id)


def validate_room_import():
    sys.path.insert(0, str(REPOSITORY / "scripts"))
    from validate_labyrinth import validate_room
    return validate_room


def validate_sector_import():
    sys.path.insert(0, str(REPOSITORY / "scripts"))
    from validate_labyrinth import validate_sector
    return validate_sector


def choose_difficulty(rng, config, target_difficulty=None):
    if target_difficulty:
        return target_difficulty
    return weighted_choice(rng, config["difficulties"])


def choose_visual(rng, room, form_ids):
    subtype = room["subtypes"][0] if room["subtypes"] else None
    modifier_ids = list(room["modifiers"])
    return {
        "form": rng.choice(form_ids),
        "main_symbol": room["main_type"],
        "subtype": subtype,
        "modifiers": modifier_ids,
        "size": room.get("size"),
        "brightness": room["door"]["symbol_brightness"],
    }


def generate_room(rng, config, rules, catalog, sector_number, room_number, option_deck, target_difficulty=None):
    previous_main_type = getattr(rng, "_previous_main_type", None)
    main_type = weighted_choice(rng, config["main_types"])
    if config["random"]["avoid_immediate_repeat"] and previous_main_type == main_type:
        alternatives = dict(config["main_types"])
        alternatives[main_type] = max(1, alternatives[main_type] // 2)
        main_type = weighted_choice(rng, alternatives)
    rng._previous_main_type = main_type

    subtypes = []
    modifiers = []

    if main_type in ("puzzle", "combat", "rest"):
        subtype = weighted_choice(rng, config["subtypes"][main_type])
        subtypes.append(subtype)

    if main_type == "exit":
        subtypes = []
        modifiers = []
        size = None
        exit_count = 1
        back_color = "blue"
    else:
        size = weighted_choice(rng, config["sizes"])

        if main_type != "corridor":
            modifier_roll = weighted_choice(rng, {
                "none": config["modifiers"]["none"],
                "npc": config["modifiers"]["npc"],
                "illusion": config["modifiers"]["illusion"],
                "deal": config["modifiers"]["deal"],
                "environment": config["modifiers"]["environment"],
                "trap": config["modifiers"]["trap"],
            })
        else:
            modifier_roll = weighted_choice(rng, {
                "none": config["modifiers"]["none"],
                "npc": config["modifiers"]["npc"],
                "illusion": config["modifiers"]["illusion"],
                "deal": config["modifiers"]["deal"],
                "environment": config["modifiers"]["environment"],
                "trap": config["modifiers"]["trap"],
            })

        if modifier_roll == "npc":
            modifiers.append("npc")
        elif modifier_roll == "illusion":
            modifiers.append("illusion")
        elif modifier_roll == "deal":
            modifiers.append("deal")
        elif modifier_roll == "environment":
            modifiers.append(weighted_choice(rng, config["environments"]))
        elif modifier_roll == "trap":
            modifiers.append(weighted_choice(rng, config["traps"]))

        if main_type == "corridor":
            exit_count = rng.choice(config["exits"]["corridor"])
            if subtypes:
                subtypes = []
        elif main_type == "rest":
            exit_count = rng.choices(
                [0, 1, 2],
                weights=[
                    config["exits"]["normal_weights"]["0"],
                    config["exits"]["normal_weights"]["1"],
                    config["exits"]["normal_weights"]["2"],
                ],
                k=1,
            )[0]
        else:
            exit_count = rng.choices(
                [0, 1, 2],
                weights=[
                    config["exits"]["normal_weights"]["0"],
                    config["exits"]["normal_weights"]["1"],
                    config["exits"]["normal_weights"]["2"],
                ],
                k=1,
            )[0]

        back_color = weighted_choice(rng, config["door_colors"])
        if main_type == "rest":
            back_color = "green"
        elif main_type == "corridor":
            back_color = "blue"

    if main_type == "rest":
        modifiers = [
            modifier for modifier in modifiers
            if modifier not in rules["rest_blacklist"]
        ]

    if main_type == "puzzle":
        modifiers = [
            modifier for modifier in modifiers
            if modifier not in rules["puzzle_blacklist"]
        ]

    if main_type == "corridor":
        modifiers = [
            modifier for modifier in modifiers
            if modifier not in rules["corridor_blacklist"]
        ]

    if main_type == "combat" and "boss" in subtypes:
        subtypes = ["boss"]

    back_color = back_color if "back_color" in locals() else weighted_choice(rng, config["door_colors"])
    magic_state = weighted_choice(rng, config["brightness"])
    difficulty = choose_difficulty(rng, config, target_difficulty)

    category = {
        "puzzle": "puzzle",
        "combat": "combat",
        "rest": "rest",
    }.get(main_type)
    subcategory = subtypes[0] if subtypes else None
    option = None
    if main_type != "corridor":
        option = option_deck.take(
            category=category,
            subcategory=subcategory,
            difficulty=difficulty,
        )

    room = {
        "id": f"room-{sector_number:04d}-{room_number:04d}",
        "main_type": main_type,
        "subtypes": subtypes,
        "modifiers": modifiers,
        "door": {
            "shape": "stone",
            "symbol": main_type,
            "back_color": back_color,
            "symbol_brightness": magic_state,
            "other_symbols": subtypes + modifiers,
        },
        "exit_count": exit_count,
        "difficulty": difficulty,
    }
    if size is not None:
        room["size"] = size
    room["visual"] = choose_visual(
        rng,
        room,
        [
            "form-01",
            "form-02",
            "form-03",
            "form-04",
            "form-05",
            "form-06",
        ],
    )
    if option:
        room["option"] = {
            "id": option["id"],
            "category": option["category"],
            "subcategory": option["subcategory"],
            "source_text": option["source_text"],
            "normalized_text": option.get("normalized_text", option["source_text"]),
            "source": option["source"],
        }

    validate_room = validate_room_import()
    errors = validate_room(room, rules)
    if errors:
        raise RuntimeError(f"Generated invalid room {room['id']}: {'; '.join(errors)}")
    return room


def generate_sector(rng, config, rules, catalog, sector_number, room_count):
    option_deck = OptionDeck(rng, catalog["records"])
    rooms = [
        generate_room(rng, config, rules, catalog, sector_number, room_number, option_deck, None)
        for room_number in range(1, room_count + 1)
    ]
    exit_total = sum(room["exit_count"] for room in rooms)
    if exit_total % 2 == 1:
        for room in reversed(rooms):
            if room["exit_count"] == 0:
                room["exit_count"] = 1
                room["door"]["other_symbols"] = (
                    room["subtypes"] + room["modifiers"]
                )
                break
            if room["exit_count"] == 1:
                room["exit_count"] = 0
                break
    edges = []
    targets = {room["id"]: room["exit_count"] for room in rooms}
    remaining = set(targets)

    for _ in range(len(rooms)):
        active = [room_id for room_id in remaining if targets[room_id] > 0]
        if not active:
            break
        highest = max(targets[room_id] for room_id in active)
        tied = [room_id for room_id in active if targets[room_id] == highest]
        source_id = rng.choice(tied)
        source_degree = targets[source_id]
        candidates = [room_id for room_id in active if room_id != source_id]
        if source_degree > len(candidates):
            raise RuntimeError(
                f"Could not build sector {sector_number}: exit count {source_degree} "
                f"exceeds available room connections"
            )
        rng.shuffle(candidates)
        candidates.sort(key=lambda room_id: targets[room_id], reverse=True)
        connected = candidates[:source_degree]
        for target_id in connected:
            edge_pair = frozenset((source_id, target_id))
            if not any(frozenset((edge["from"], edge["to"])) == edge_pair for edge in edges):
                edges.append({
                    "from": source_id,
                    "to": target_id,
                    "bidirectional": True,
                })
            targets[target_id] -= 1
        targets[source_id] = 0
        remaining.remove(source_id)
    sector = {
        "id": f"sector-{sector_number:04d}",
        "rooms": rooms,
        "edges": edges,
    }
    validate_sector = validate_sector_import()
    errors = validate_sector(sector, rules)
    if errors:
        raise RuntimeError(f"Generated invalid sector {sector['id']}: {'; '.join(errors)}")
    return sector


def render_dm_card(room):
    subtypes = ", ".join(room["subtypes"]) or "-"
    modifiers = ", ".join(room["modifiers"]) or "-"
    size = room.get("size", "-")
    option = room.get("option", {})
    text = option.get("normalized_text") or option.get("source_text") or "-"
    return "\n".join([
        f"# Room {room['id']}",
        "",
        f"- Main type: `{room['main_type']}`",
        f"- Subtypes: `{subtypes}`",
        f"- Modifiers: `{modifiers}`",
        f"- Size: `{size}`",
        f"- Exits: `{room['exit_count']}`",
        f"- Difficulty: `{room['difficulty']}`",
        f"- Door: `{room['door']['back_color']} / {room['door']['symbol_brightness']}`",
        "",
        "## Option",
        "",
        text,
        "",
    ])


def main():
    parser = argparse.ArgumentParser(description="Generate weighted labyrinth sectors")
    parser.add_argument("--sector-count", type=int, default=1)
    parser.add_argument("--room-count", type=int, default=None)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--output", type=Path, default=Path("data/generated"))
    args = parser.parse_args()

    config = read_json(REPOSITORY / "data" / "generation_config.json")
    rules = read_json(REPOSITORY / "data" / "rules.json")
    catalog = read_json(REPOSITORY / "data" / "room_options_catalog.json")
    rng = random.Random(args.seed if args.seed is not None else config["random"].get("seed"))
    room_count = args.room_count or config["sector"]["default_room_count"]
    output = REPOSITORY / args.output if not args.output.is_absolute() else args.output
    output.mkdir(parents=True, exist_ok=True)

    sectors = []
    card_index = []
    for sector_number in range(1, args.sector_count + 1):
        sector = generate_sector(rng, config, rules, catalog, sector_number, room_count)
        sectors.append(sector)
        sector_path = output / f"{sector['id']}.json"
        sector_path.write_text(json.dumps(sector, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        for room in sector["rooms"]:
            card_path = output / f"{room['id']}.md"
            card_path.write_text(render_dm_card(room), encoding="utf-8")
            card_index.append(f"- [{room['id']}](./{room['id']}.md)")

    (output / "sectors.json").write_text(
        json.dumps({"schema": "labyrinth.sectors.v1", "sectors": sectors}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (output / "dm_cards_index.md").write_text(
        "# DM Cards\n\n" + "\n".join(card_index) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": "ok",
        "sector_count": len(sectors),
        "room_count": len(sectors) * room_count,
        "output": str(output),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
