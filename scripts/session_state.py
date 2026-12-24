#!/usr/bin/env python3

import argparse
import json
import sys
from pathlib import Path


REPOSITORY = Path(__file__).resolve().parent.parent


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_sector(sector_id):
    sectors_path = REPOSITORY / "data" / "generated" / "sectors.json"
    if not sectors_path.exists():
        raise RuntimeError("Generated sectors not found")
    document = read_json(sectors_path)
    for sector in document["sectors"]:
        if sector["id"] == sector_id:
            return sector
    raise RuntimeError(f"Unknown sector '{sector_id}'")


def init_state(sector_id, party_size):
    sector = load_sector(sector_id)
    rooms = {}
    for room in sector["rooms"]:
        rooms[room["id"]] = {
            "status": "unvisited",
            "rear_door_locked": False,
            "parallel_doors_locked": False,
            "entered_through": None,
            "completion_count": 0,
        }
    return {
        "schema": "labyrinth.session_state.v1",
        "sector_id": sector_id,
        "party_size": party_size,
        "current_room_id": None,
        "rooms": rooms,
    }


def find_room(sector, room_id):
    for room in sector["rooms"]:
        if room["id"] == room_id:
            return room
    raise RuntimeError(f"Unknown room '{room_id}'")


def neighbors(sector, room_id):
    result = []
    for edge in sector["edges"]:
        if edge["from"] == room_id:
            result.append(edge["to"])
        elif edge.get("bidirectional", True) and edge["to"] == room_id:
            result.append(edge["from"])
    return sorted(set(result))


def enter_room(state, sector, room_id, door_id):
    room = find_room(sector, room_id)
    room_state = state["rooms"][room_id]
    room_state["entered_through"] = door_id
    state["current_room_id"] = room_id

    if room_state["status"] == "unvisited":
        room_state["status"] = "active"

    if room["door"]["back_color"] == "red":
        room_state["rear_door_locked"] = True

    if room["main_type"] in ("combat", "puzzle"):
        room_state["parallel_doors_locked"] = True

    return state


def complete_room(state, sector, room_id):
    room = find_room(sector, room_id)
    room_state = state["rooms"][room_id]
    room_state["status"] = "cleared"
    room_state["completion_count"] += 1
    room_state["parallel_doors_locked"] = False
    room_state["rear_door_locked"] = False
    return state


def leave_room(state, sector, room_id, target_room_id, direction, full_party):
    room = find_room(sector, room_id)
    room_state = state["rooms"][room_id]
    if target_room_id not in neighbors(sector, room_id):
        raise RuntimeError(f"Rooms '{room_id}' and '{target_room_id}' are not connected")

    if direction == "same":
        if room_state["status"] == "active":
            room_state["parallel_doors_locked"] = False
            room_state["rear_door_locked"] = (
                room["door"]["back_color"] == "red"
            )
        if room["door"]["back_color"] == "blue" and full_party:
            room_state["status"] = "reset"
            room_state["completion_count"] = 0
        elif room["door"]["back_color"] == "green":
            room_state["status"] = "fixed"
        elif room["door"]["back_color"] == "red":
            room_state["status"] = "active"
    else:
        if room_state["status"] != "cleared":
            room_state["status"] = "fixed"
        elif room["door"]["back_color"] == "green":
            room_state["status"] = "fixed"

    state["current_room_id"] = target_room_id
    return state


def main():
    parser = argparse.ArgumentParser(description="Maintain labyrinth session room state")
    subcommands = parser.add_subparsers(dest="command", required=True)

    init = subcommands.add_parser("init")
    init.add_argument("--sector", required=True)
    init.add_argument("--party-size", type=int, default=1)
    init.add_argument("--output", type=Path, required=True)

    enter = subcommands.add_parser("enter")
    enter.add_argument("--sector", required=True)
    enter.add_argument("--room", required=True)
    enter.add_argument("--door", required=True)
    enter.add_argument("--state", type=Path, required=True)

    complete = subcommands.add_parser("complete")
    complete.add_argument("--sector", required=True)
    complete.add_argument("--room", required=True)
    complete.add_argument("--state", type=Path, required=True)

    leave = subcommands.add_parser("leave")
    leave.add_argument("--sector", required=True)
    leave.add_argument("--room", required=True)
    leave.add_argument("--target", required=True)
    leave.add_argument("--direction", choices=["same", "forward"], required=True)
    leave.add_argument("--full-party", action="store_true")
    leave.add_argument("--state", type=Path, required=True)

    show = subcommands.add_parser("show")
    show.add_argument("--state", type=Path, required=True)

    args = parser.parse_args()

    if args.command == "init":
        if args.party_size < 1:
            raise RuntimeError("party-size must be at least 1")
        state = init_state(args.sector, args.party_size)
        write_json(args.output, state)
        print(json.dumps(state, ensure_ascii=False, indent=2))
        return 0

    state = read_json(args.state)
    if args.command == "show":
        print(json.dumps(state, ensure_ascii=False, indent=2))
        return 0

    sector = load_sector(args.sector)

    if args.command == "enter":
        state = enter_room(state, sector, args.room, args.door)
    elif args.command == "complete":
        state = complete_room(state, sector, args.room)
    elif args.command == "leave":
        state = leave_room(
            state,
            sector,
            args.room,
            args.target,
            args.direction,
            args.full_party,
        )
    write_json(args.state, state)
    print(json.dumps(state, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as error:
        print(f"Error: {error}", file=sys.stderr)
        raise SystemExit(1)
