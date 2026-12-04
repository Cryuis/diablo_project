from pathlib import Path
import tempfile
import unittest

from main import GridGame
from world_editor.world_data import (
    load_world,
    new_world,
    save_world,
    validate_world,
)


class TreeCollisionTests(unittest.TestCase):
    def setUp(self):
        self.game = GridGame.__new__(GridGame)
        self.game.world = new_world()

    def test_path_routes_around_tree(self):
        self.game.world["tiles"][1][1]["tree"] = True

        path = self.game.find_path((0, 1), (2, 1))

        self.assertIsNotNone(path)
        self.assertNotIn((1, 1), path)
        self.assertEqual((2, 1), path[-1])

    def test_path_routes_around_practice_dummy(self):
        self.game.world["tiles"][1][1]["practice_dummy"] = True

        path = self.game.find_path((0, 1), (2, 1))

        self.assertIsNotNone(path)
        self.assertNotIn((1, 1), path)
        self.assertEqual((2, 1), path[-1])

    def test_blocked_destination_has_no_path(self):
        self.game.world["tiles"][1][1]["tree"] = True

        self.assertIsNone(self.game.find_path((0, 1), (1, 1)))

    def test_open_diagonal_uses_a_single_grid_step(self):
        self.assertEqual([(1, 1)], self.game.find_path((0, 0), (1, 1)))

    def test_diagonal_cannot_cut_between_two_trees(self):
        self.game.world["tiles"][0][1]["tree"] = True
        self.game.world["tiles"][1][0]["tree"] = True

        self.assertIsNone(self.game.find_path((0, 0), (1, 1)))

    def test_legacy_worlds_get_unblocked_tree_defaults(self):
        world = new_world()
        for row in world["tiles"]:
            for tile in row:
                del tile["tree"]
                del tile["practice_dummy"]

        validate_world(world)

        self.assertFalse(world["tiles"][0][0]["tree"])
        self.assertFalse(world["tiles"][0][0]["practice_dummy"])

    def test_tree_value_must_be_boolean(self):
        world = new_world()
        world["tiles"][0][0]["tree"] = 1

        with self.assertRaisesRegex(ValueError, "tree value must be a boolean"):
            validate_world(world)

    def test_practice_dummy_value_must_be_boolean(self):
        world = new_world()
        world["tiles"][0][0]["practice_dummy"] = 1

        with self.assertRaisesRegex(
            ValueError,
            "practice_dummy value must be a boolean",
        ):
            validate_world(world)

    def test_tree_is_preserved_when_world_is_saved_and_loaded(self):
        world = new_world()
        world["tiles"][2][3]["tree"] = True

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "world.json"
            save_world(world, path)
            loaded_world = load_world(path)

        self.assertTrue(loaded_world["tiles"][2][3]["tree"])

    def test_practice_dummy_is_preserved_when_world_is_saved_and_loaded(self):
        world = new_world()
        world["tiles"][2][3]["practice_dummy"] = True

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "world.json"
            save_world(world, path)
            loaded_world = load_world(path)

        self.assertTrue(loaded_world["tiles"][2][3]["practice_dummy"])


if __name__ == "__main__":
    unittest.main()
