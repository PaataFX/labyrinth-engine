import json
import sys
import unittest
import random
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from validate_labyrinth import validate_catalog, validate_room, validate_sector
from generate_labyrinth import generate_room, generate_sector, OptionDeck
from session_state import init_state, enter_room, complete_room, leave_room, load_sector, neighbors


class LabyrinthValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = json.loads((ROOT / "data" / "rules.json").read_text(encoding="utf-8"))

    def test_valid_puzzle(self):
        room = json.loads((ROOT / "tests" / "fixtures" / "valid-puzzle.room.json").read_text(encoding="utf-8"))
        self.assertEqual(validate_room(room, self.rules), [])

    def test_valid_combat_with_deal(self):
        room = json.loads((ROOT / "tests" / "fixtures" / "valid-combat.room.json").read_text(encoding="utf-8"))
        self.assertEqual(validate_room(room, self.rules), [])

    def test_invalid_rest_conflicts(self):
        room = json.loads((ROOT / "tests" / "fixtures" / "invalid-rest.room.json").read_text(encoding="utf-8"))
        errors = validate_room(room, self.rules)
        self.assertTrue(any("rest conflicts" in error for error in errors))
        self.assertTrue(any("rest room must use green" in error for error in errors))

    def test_valid_corridor_exit_count(self):
        room = json.loads((ROOT / "tests" / "fixtures" / "valid-corridor.room.json").read_text(encoding="utf-8"))
        self.assertEqual(validate_room(room, self.rules), [])

    def test_catalog_has_source_rows(self):
        catalog = json.loads((ROOT / "data" / "english" / "room_options.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(catalog["records"]), 540)
        self.assertEqual(validate_catalog(catalog, self.rules), [])

    def test_boss_is_not_a_modifier(self):
        room = {
            "id": "invalid-boss-modifier",
            "main_type": "puzzle",
            "subtypes": [],
            "modifiers": ["boss"],
            "size": "small",
            "exit_count": 1,
            "door": {
                "shape": "stone",
                "symbol": "puzzle",
                "back_color": "blue",
                "symbol_brightness": "dim",
                "other_symbols": ["boss"],
            },
        }
        errors = validate_room(room, self.rules)
        self.assertTrue(any("boss may not be used as a modifier" in error for error in errors))

    def test_generated_rooms_are_valid_for_fixed_seed(self):
        config = json.loads((ROOT / "data" / "generation_config.json").read_text(encoding="utf-8"))
        catalog = json.loads((ROOT / "data" / "room_options_catalog.json").read_text(encoding="utf-8"))
        rng = random.Random(12345)
        sector = generate_sector(rng, config, self.rules, catalog, 1, 20)
        self.assertEqual(len(sector["rooms"]), 20)
        for room in sector["rooms"]:
            self.assertEqual(validate_room(room, self.rules), [])

    def test_option_deck_cycles_without_duplicates(self):
        catalog = json.loads((ROOT / "data" / "room_options_catalog.json").read_text(encoding="utf-8"))
        rng = random.Random(7)
        deck = OptionDeck(rng, catalog["records"])
        first = deck.take(category="combat", subcategory="duel", difficulty="easy")
        second = deck.take(category="combat", subcategory="duel", difficulty="easy")
        self.assertIsNotNone(first)
        self.assertIsNotNone(second)
        self.assertNotEqual(first["id"], second["id"])

    def test_generated_sector_has_valid_graph(self):
        config = json.loads((ROOT / "data" / "generation_config.json").read_text(encoding="utf-8"))
        catalog = json.loads((ROOT / "data" / "room_options_catalog.json").read_text(encoding="utf-8"))
        sector = generate_sector(random.Random(2026), config, self.rules, catalog, 1, 12)
        self.assertEqual(validate_sector(sector, self.rules), [])

    def test_sector_generation_is_deterministic(self):
        config = json.loads((ROOT / "data" / "generation_config.json").read_text(encoding="utf-8"))
        catalog = json.loads((ROOT / "data" / "room_options_catalog.json").read_text(encoding="utf-8"))
        first = generate_sector(random.Random(99), config, self.rules, catalog, 1, 12)
        second = generate_sector(random.Random(99), config, self.rules, catalog, 1, 12)
        self.assertEqual(first, second)

    def test_blue_room_resets_only_for_full_party_same_door(self):
        sector = load_sector("sector-0001")
        state = init_state("sector-0001", party_size=4)
        first_room = sector["rooms"][0]
        second_room_id = neighbors(sector, first_room["id"])[0]
        second_room = next(room for room in sector["rooms"] if room["id"] == second_room_id)
        enter_room(state, sector, first_room["id"], "door-a")
        complete_room(state, sector, first_room["id"])
        leave_room(state, sector, first_room["id"], second_room["id"], "same", True)
        if first_room["door"]["back_color"] == "blue":
            self.assertEqual(state["rooms"][first_room["id"]]["status"], "reset")

    def test_red_room_reopens_only_after_completion(self):
        sector = load_sector("sector-0001")
        state = init_state("sector-0001", party_size=3)
        red_candidates = [
            room for room in sector["rooms"]
            if room["door"]["back_color"] == "red"
        ]
        if red_candidates:
            room = red_candidates[0]
            enter_room(state, sector, room["id"], "rear")
            self.assertTrue(state["rooms"][room["id"]]["rear_door_locked"])
            complete_room(state, sector, room["id"])
            self.assertFalse(state["rooms"][room["id"]]["rear_door_locked"])


if __name__ == "__main__":
    unittest.main()
