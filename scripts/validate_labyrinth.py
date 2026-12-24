#!/usr/bin/env python3

import json
import sys
from pathlib import Path


REPOSITORY = Path(__file__).resolve().parent.parent


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def duplicates(values):
    return sorted({value for value in values if values.count(value) > 1})


def validate_room(room, rules):
    errors = []
    room_id = room.get("id", "<missing>")

    for field in ("id", "main_type", "door"):
        if field not in room:
            errors.append(f"{room_id}: missing required field '{field}'")

    main_type = room.get("main_type")
    subtypes = room.get("subtypes", [])
    modifiers = room.get("modifiers", [])
    size = room.get("size")
    exit_count = room.get("exit_count")
    door = room.get("door", {})

    if main_type not in rules["main_types"]:
        errors.append(f"{room_id}: unknown main_type '{main_type}'")

    if duplicates(subtypes):
        errors.append(f"{room_id}: duplicate subtypes: {duplicates(subtypes)}")
    if duplicates(modifiers):
        errors.append(f"{room_id}: duplicate modifiers: {duplicates(modifiers)}")

    allowed_subtypes = set(rules["subtypes"].get(main_type, []))
    for subtype in subtypes:
        if subtype not in allowed_subtypes:
            if subtype not in {value for values in rules["subtypes"].values() for value in values}:
                errors.append(f"{room_id}: unknown subtype '{subtype}'")

    known_subtypes = {
        value
        for values in rules["subtypes"].values()
        for value in values
    }
    unknown_modifiers = set(modifiers) - (
        set(rules["general_modifiers"])
        | set(rules["environment_modifiers"])
        | set(rules["trap_modifiers"])
        | known_subtypes
        | set(rules["main_types"])
    )
    for modifier in sorted(unknown_modifiers):
        errors.append(f"{room_id}: unknown modifier '{modifier}'")

    environment = [value for value in modifiers if value in rules["environment_modifiers"]]
    if len(environment) > 1:
        errors.append(f"{room_id}: more than one environment modifier")

    if size is not None:
        if size not in rules["size_modifiers"]:
            errors.append(f"{room_id}: unknown size '{size}'")
        if modifiers.count(size) > 1:
            errors.append(f"{room_id}: duplicate size modifier")

    if isinstance(exit_count, int):
        if main_type == "corridor" and exit_count not in (3, 4):
            errors.append(f"{room_id}: corridor exit_count must be 3 or 4")
        elif main_type != "corridor" and not 0 <= exit_count <= 2:
            errors.append(f"{room_id}: non-corridor exit_count must be 0 to 2")

    if main_type == "exit" and (subtypes or modifiers or size or environment):
        errors.append(f"{room_id}: exit blocks subtypes, modifiers, environment, and size")

    if main_type == "rest":
        blocked = set(rules["rest_blacklist"])
        conflicts = blocked.intersection(set(subtypes) | set(modifiers))
        if conflicts:
            errors.append(f"{room_id}: rest conflicts with {sorted(conflicts)}")
        if door.get("back_color") != "green":
            errors.append(f"{room_id}: rest room must use green back_color")
        if door.get("back_color") == "red":
            errors.append(f"{room_id}: red door may not apply to rest")

    if main_type == "corridor":
        blocked = set(rules["corridor_blacklist"])
        conflicts = blocked.intersection(set(subtypes) | set(modifiers))
        if conflicts:
            errors.append(f"{room_id}: corridor conflicts with {sorted(conflicts)}")
        if subtypes:
            errors.append(f"{room_id}: corridor may not have subtypes")

    if main_type == "puzzle":
        conflicts = set(rules["puzzle_blacklist"]).intersection(set(subtypes) | set(modifiers))
        if conflicts:
            errors.append(f"{room_id}: puzzle conflicts with {sorted(conflicts)}")

    if "boss" in subtypes and main_type != "combat":
        errors.append(f"{room_id}: boss is allowed only in combat rooms")
    if "boss" in modifiers:
        errors.append(f"{room_id}: boss may not be used as a modifier")

    if "duel" in subtypes:
        conflicts = set(rules["duel_blocks"]).intersection(set(subtypes) | set(modifiers))
        if conflicts:
            errors.append(f"{room_id}: duel conflicts with {sorted(conflicts)}")

    if "boss" in subtypes:
        conflicts = set(rules["boss_blocks"]).intersection(set(subtypes) | set(modifiers))
        if conflicts:
            errors.append(f"{room_id}: boss conflicts with {sorted(conflicts)}")

    for pair in rules["environment_mutual_blockers"]:
        if pair[0] in modifiers and pair[1] in modifiers:
            errors.append(f"{room_id}: environment conflict: {pair[0]} and {pair[1]}")

    if size is not None:
        for pair in rules["size_mutual_blockers"]:
            if size in pair:
                others = set(pair) - {size}
                if others.intersection(modifiers):
                    errors.append(f"{room_id}: size conflict: {size}")

    if door:
        if door.get("back_color") not in rules["door_colors"]:
            errors.append(f"{room_id}: unknown door back_color")
        if door.get("symbol_brightness") not in rules["magic_states"]:
            errors.append(f"{room_id}: unknown door symbol_brightness")
        if door.get("back_color") == "red" and main_type in ("rest", "exit"):
            errors.append(f"{room_id}: red door may not apply to rest or exit")
        if door.get("back_color") == "green" and main_type == "exit":
            errors.append(f"{room_id}: green door may not apply to exit")

    visual = room.get("visual")
    if visual is not None:
        if visual.get("form") not in {f"form-{number:02d}" for number in range(1, 7)}:
            errors.append(f"{room_id}: unknown visual form '{visual.get('form')}'")
        if visual.get("main_symbol") != main_type:
            errors.append(f"{room_id}: visual main_symbol does not match main_type")
        if visual.get("brightness") != door.get("symbol_brightness"):
            errors.append(f"{room_id}: visual brightness does not match door")
        if visual.get("subtype") not in (subtypes + [None]):
            errors.append(f"{room_id}: visual subtype is not assigned to the room")
        if not set(visual.get("modifiers", [])).issubset(set(modifiers)):
            errors.append(f"{room_id}: visual modifiers do not match room modifiers")
        if visual.get("size") != size:
            errors.append(f"{room_id}: visual size does not match room size")

    return errors


def validate_catalog(catalog, rules):
    errors = []
    records = catalog.get("records", [])
    ids = [record.get("id") for record in records]

    for duplicate in duplicates(ids):
        errors.append(f"catalog: duplicate id '{duplicate}'")

    for record in records:
        record_id = record.get("id", "<missing>")
        required = ("id", "category", "subcategory", "difficulty", "source", "source_text")
        for field in required:
            if field not in record:
                errors.append(f"{record_id}: missing required field '{field}'")

        if record.get("difficulty") not in rules["difficulties"] + [None]:
            errors.append(f"{record_id}: unknown difficulty '{record.get('difficulty')}'")

        source = record.get("source", {})
        if source.get("file") != "Room_options.docx":
            errors.append(f"{record_id}: source file must be Room_options.docx")
        if not isinstance(source.get("paragraph_index"), int):
            errors.append(f"{record_id}: source paragraph_index must be an integer")
        if len(source.get("checksum_sha256", "")) != 64:
            errors.append(f"{record_id}: source checksum_sha256 must be 64 hexadecimal characters")
        if not record.get("source_text"):
            errors.append(f"{record_id}: source_text is empty")

    return errors


def validate_sector(sector, rules):
    errors = []
    sector_id = sector.get("id", "<missing>")
    rooms = sector.get("rooms", [])
    edges = sector.get("edges", [])
    room_ids = [room.get("id") for room in rooms]

    if len(room_ids) != len(set(room_ids)):
        errors.append(f"{sector_id}: duplicate room ids")

    rooms_by_id = {room["id"]: room for room in rooms if room.get("id")}
    for room in rooms:
        room_errors = validate_room(room, rules)
        errors.extend(room_errors)

    normalized_edges = set()
    degrees = {room_id: 0 for room_id in room_ids}
    for edge_index, edge in enumerate(edges):
        from_id = edge.get("from")
        to_id = edge.get("to")
        if from_id not in rooms_by_id:
            errors.append(f"{sector_id}: edge {edge_index} references missing room '{from_id}'")
        if to_id not in rooms_by_id:
            errors.append(f"{sector_id}: edge {edge_index} references missing room '{to_id}'")
        if from_id == to_id:
            errors.append(f"{sector_id}: edge {edge_index} is a self-edge")
        if from_id in rooms_by_id and to_id in rooms_by_id:
            pair = frozenset((from_id, to_id))
            if pair in normalized_edges:
                errors.append(f"{sector_id}: duplicate edge '{from_id}' <-> '{to_id}'")
            normalized_edges.add(pair)
            degrees[from_id] += 1
            if edge.get("bidirectional", True):
                degrees[to_id] += 1

    for room_id, degree in degrees.items():
        room = rooms_by_id.get(room_id)
        if not room:
            continue
        exit_count = room.get("exit_count")
        if isinstance(exit_count, int) and degree != exit_count:
            errors.append(
                f"{sector_id}: room {room_id} declares {exit_count} exits but graph degree is {degree}"
            )
        if room.get("main_type") == "exit" and degree != 1:
            errors.append(f"{sector_id}: exit room {room_id} must have exactly one graph continuation")

    return errors


def main():
    rules = read_json(REPOSITORY / "data" / "rules.json")
    catalog_path = REPOSITORY / "data" / "english" / "room_options.json"
    catalog_errors = []

    if catalog_path.exists():
        catalog_errors = validate_catalog(read_json(catalog_path), rules)

    sector_errors = []
    generated_sector_path = REPOSITORY / "data" / "generated" / "sectors.json"
    if generated_sector_path.exists():
        sectors_document = read_json(generated_sector_path)
        for sector in sectors_document.get("sectors", []):
            sector_errors.extend(validate_sector(sector, rules))

    room_errors = []
    fixtures_dir = REPOSITORY / "tests" / "fixtures"
    for fixture in sorted(fixtures_dir.glob("valid-*.room.json")):
        room_errors.extend(validate_room(read_json(fixture), rules))

    errors = catalog_errors + room_errors + sector_errors
    if errors:
        print("Labyrinth validation FAILED:")
        for error in errors:
            print(f"- {error}")
        return 1

    print("Labyrinth validation passed")
    print(f"- catalog records: {len(read_json(catalog_path)['records']) if catalog_path.exists() else 0}")
    print(f"- valid room fixtures: {len(list(fixtures_dir.glob('valid-*.room.json')))}")
    if generated_sector_path.exists():
        print(f"- generated sectors: {len(sectors_document.get('sectors', []))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
