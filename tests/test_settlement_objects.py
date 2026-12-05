from pathlib import Path
import tempfile
import unittest

import pygame

from main import GridGame
from obj.fence.fence import FENCE_VARIANTS, Fence
from obj.tent.tent import TENT_VARIANTS, Tent
from world_editor.world_data import (
    load_world,
    new_world,
    save_world,
    validate_world,
)


class SettlementObjectTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.game = GridGame.__new__(GridGame)
        self.game.world = new_world()

    def test_fence_loads_all_variants(self):
        fence = Fence()
        for variant in FENCE_VARIANTS:
            self.assertIn(variant, fence.images)
            self.assertIn(variant, fence.preview_images)
            self.assertEqual((64, 125), fence.images[variant].get_size())

    def test_tent_loads_all_variants(self):
        tent = Tent()
        for variant in TENT_VARIANTS:
            self.assertIn(variant, tent.images)
            self.assertIn(variant, tent.preview_images)

    def test_path_routes_around_fence_and_tent(self):
        self.game.world["tiles"][1][1]["object"] = "fence_ne"
        self.game.world["tiles"][1][2]["object"] = "tent"

        path = self.game.find_path((0, 1), (3, 1))

        self.assertIsNotNone(path)
        self.assertNotIn((1, 1), path)
        self.assertNotIn((2, 1), path)
        self.assertEqual((3, 1), path[-1])

    def test_object_and_tree_cannot_share_a_tile(self):
        world = new_world()
        world["tiles"][0][0]["tree"] = True
        world["tiles"][0][0]["object"] = "fence_ne"

        with self.assertRaisesRegex(ValueError, "combine an object"):
            validate_world(world)

    def test_unsupported_object_is_rejected(self):
        world = new_world()
        world["tiles"][0][0]["object"] = "unknown_prop"

        with self.assertRaisesRegex(ValueError, "Unsupported world object"):
            validate_world(world)

    def test_object_is_preserved_when_world_is_saved_and_loaded(self):
        world = new_world()
        world["tiles"][2][3]["object"] = "tent"
        world["tiles"][2][4]["object"] = "fence_corner"

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "world.json"
            save_world(world, path)
            loaded_world = load_world(path)

        self.assertEqual("tent", loaded_world["tiles"][2][3]["object"])
        self.assertEqual("fence_corner", loaded_world["tiles"][2][4]["object"])

    def test_project_world_json_loads_and_validates(self):
        world = load_world()
        self.assertEqual(40, world["width"])
        self.assertEqual(24, world["height"])


if __name__ == "__main__":
    unittest.main()
