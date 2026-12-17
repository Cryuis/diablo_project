from pathlib import Path
import tempfile
import unittest

import pygame

from main import GridGame
from obj.fence.fence import FENCE_VARIANTS, Fence
from obj.house.house import (
    House,
    collision_tiles,
    footprint_tiles,
    house_door_exit_tile,
    house_door_tile,
)
from obj.house.interior import HouseInterior
from obj.player_tent.player_tent import PlayerTent
from obj.statue.statue import STATUE_VARIANTS, Statue
from obj.tent.tent import TENT_VARIANTS, Tent, tent_collision_tiles
from world_editor.world_data import (
    GRID_HEIGHT,
    GRID_WIDTH,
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

    def test_statue_loads_all_variants_and_blocks_movement(self):
        statue = Statue()
        for variant, spec in STATUE_VARIANTS.items():
            self.assertIn(variant, statue.images)
            self.assertIn(variant, statue.preview_images)
            self.assertEqual(spec["size"], statue.images[variant].get_size())

        self.game.world["tiles"][1][1]["object"] = "statue_head"
        path = self.game.find_path((0, 1), (2, 1))
        self.assertIsNotNone(path)
        self.assertNotIn((1, 1), path)
        self.assertEqual((2, 1), path[-1])

    def test_tent_loads_all_variants(self):
        tent = Tent()
        for variant in TENT_VARIANTS:
            self.assertIn(variant, tent.images)
            self.assertIn(variant, tent.preview_images)

    def test_player_tent_uses_a_wide_tent_sprite_and_fitted_interior(self):
        tent = Tent()
        player_tent = PlayerTent(tent.images["tent"])

        self.assertGreater(
            player_tent.exterior.get_width(),
            player_tent.exterior.get_height(),
        )
        self.assertLessEqual(
            player_tent.interior.get_width(),
            player_tent.exterior.get_width(),
        )
        self.assertLessEqual(
            player_tent.interior.get_height(),
            player_tent.exterior.get_height(),
        )

    def test_house_covers_and_blocks_a_five_by_five_footprint(self):
        house = House()
        self.assertEqual(
            [
                (5, 5),
                (6, 5),
                (7, 5),
                (8, 5),
                (9, 5),
                (5, 6),
                (6, 6),
                (7, 6),
                (8, 6),
                (9, 6),
                (5, 7),
                (6, 7),
                (7, 7),
                (8, 7),
                (9, 7),
                (5, 8),
                (6, 8),
                (7, 8),
                (8, 8),
                (9, 8),
                (5, 9),
                (6, 9),
                (7, 9),
                (8, 9),
                (9, 9),
            ],
            footprint_tiles(5, 5, (5, 5)),
        )
        # The drawn front-left wall base overhangs the block by one tile row.
        self.assertEqual(
            footprint_tiles(5, 5, (5, 5)) + [(6, 10), (7, 10), (8, 10), (9, 10)],
            collision_tiles(5, 5, "house"),
        )
        # The walls meet the ground at the front corner of the 5 x 5 block.
        self.assertEqual((100, 208), house.ground_anchor((100, 100)))

        self.game.world["tiles"][5][5]["object"] = "house"
        door_tile = house_door_tile(5, 5, "house")
        self.assertEqual((10, 7), door_tile)
        self.assertNotIn(door_tile, collision_tiles(5, 5, "house"))
        self.assertFalse(self.game.is_blocked(*door_tile))
        for tile in collision_tiles(5, 5, "house"):
            self.assertTrue(self.game.is_blocked(*tile))
        self.assertFalse(self.game.is_blocked(11, 5))
        self.assertFalse(self.game.is_blocked(5, 11))
        self.assertFalse(self.game.is_blocked(11, 10))

    def test_house_doorway_opens_into_a_furnished_room(self):
        interior = HouseInterior()

        self.assertFalse(interior.is_blocked(*interior.door_tile))
        self.assertFalse(interior.is_blocked(*interior.spawn_tile))
        # The border is blocked, and the far edges are also dressed with walls.
        self.assertTrue(interior.is_blocked(*next(iter(interior.border_tiles))))
        self.assertTrue(interior.wall_panels)
        self.assertIsNotNone(interior.door_image)
        self.assertGreater(interior.door_image.get_height(), 0)
        self.assertTrue(
            any(
                interior.is_blocked(*tile)
                for piece in interior.furnishings
                if piece["blocks"]
                for tile in piece["tiles"]
            )
        )
        # The room is furnished with interior sprites, not world objects.
        self.assertEqual(
            {
                "hearth",
                "firewood",
                "bed",
                "chest",
                "table",
                "stool",
                "pots",
                "barrel",
            },
            {piece["name"] for piece in interior.furnishings},
        )
        self.assertFalse(
            any(
                tile.get("object") is not None
                for row in interior.world["tiles"]
                for tile in row
            )
        )
        floor_tiles = [
            tile
            for row in interior.world["tiles"]
            for tile in row
            if tile["ground"] is not None
        ]
        self.assertGreater(len(floor_tiles), 60)

        # Furnishings should not overlap one another or block the doorway path.
        all_tiles = [
            tile for piece in interior.furnishings for tile in piece["tiles"]
        ]
        self.assertEqual(len(all_tiles), len(set(all_tiles)))
        self.assertNotIn(interior.door_tile, all_tiles)
        self.assertNotIn(interior.spawn_tile, all_tiles)

        # Chimney reaches above the 132 px back wall; cutaway walls frame the door.
        hearth = next(p for p in interior.furnishings if p["name"] == "hearth")
        self.assertGreater(hearth["image"].get_height(), 132)
        self.assertEqual(3, len(interior.cutaway_walls))
        self.assertEqual(3, len(interior.corner_posts))
        self.assertEqual(1, len(interior.cutaway_posts))

    def test_interior_door_draws_in_front_of_player_near_doorway(self):
        interior = HouseInterior()
        surface = pygame.Surface((2000, 1200), pygame.SRCALPHA)
        door_rect = interior.door_image.get_rect(midbottom=interior.door_position)

        # Simulate a bright marker drawn as the player behind the door.
        interior.draw_furnishings(surface, interior.spawn_tile, before_player=True)
        pygame.draw.rect(surface, (255, 0, 255, 255), door_rect)
        interior.draw_furnishings(surface, interior.spawn_tile, before_player=False)

        # Center of the door should be covered by the door sprite, not magenta.
        center_color = surface.get_at(door_rect.center)
        self.assertNotEqual((255, 0, 255, 255), tuple(center_color))

    def test_walking_onto_a_house_doorway_enters_the_room(self):
        self.game.world["tiles"][5][5]["object"] = "house"
        self.game.scene = "outdoor"
        self.game.outdoor_world = self.game.world
        self.game.interior = HouseInterior()
        self.game.interior_anchor = None
        self.game.player = type(
            "FakePlayer",
            (),
            {
                "x": 0.0,
                "y": 0.0,
                "move_start": None,
                "move_target": None,
                "move_elapsed": 0.0,
                "animation": type("Anim", (), {"stop": lambda self: None})(),
            },
        )()
        self.game.move_path = []
        self.game.mouse_move_held = False
        self.game.mouse_destination = None
        self.game.held_movement_keys = set()
        self.game.hover_tile = None
        self.game.house_alpha = {}
        self.game.cancel_attack = lambda: None
        self.game.center_camera_on_player = lambda: None

        self.game.player.x, self.game.player.y = house_door_tile(5, 5, "house")
        self.game.update_scene_transitions()

        self.assertEqual("interior", self.game.scene)
        self.assertIs(self.game.interior.world, self.game.world)
        self.assertEqual(
            self.game.interior.spawn_tile,
            (round(self.game.player.x), round(self.game.player.y)),
        )

        self.game.player.x, self.game.player.y = self.game.interior.door_tile
        self.game.update_scene_transitions()

        self.assertEqual("outdoor", self.game.scene)
        self.assertIs(self.game.outdoor_world, self.game.world)
        self.assertEqual(
            house_door_exit_tile(5, 5, variant="house"),
            (round(self.game.player.x), round(self.game.player.y)),
        )

    def test_tent_blocks_its_multi_tile_footprint(self):
        self.game.world["tiles"][5][5]["object"] = "tent"
        for tile in tent_collision_tiles(5, 5, "tent"):
            self.assertTrue(self.game.is_blocked(*tile))
        # Surrounding ground outside the tent canvas remains walkable.
        self.assertFalse(self.game.is_blocked(6, 5))
        self.assertFalse(self.game.is_blocked(5, 6))
        self.assertFalse(self.game.is_blocked(3, 5))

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
        self.assertEqual(GRID_WIDTH, world["width"])
        self.assertEqual(GRID_HEIGHT, world["height"])
        objects = {
            cell.get("object")
            for row in world["tiles"]
            for cell in row
            if cell.get("object") is not None
        }
        self.assertTrue(any(obj in FENCE_VARIANTS for obj in objects))
        self.assertTrue(any(obj in STATUE_VARIANTS for obj in objects))

        self.game.world = world
        self.game._rock_collision_world = None
        self.game._rock_blocked_tiles = set()
        self.game._footprint_collision_world = None
        self.game._footprint_blocked_tiles = set()
        self.game._house_doors = None
        self.game._house_doors_world = None
        path = self.game.find_path((50, 32), (25, 39))
        self.assertIsNotNone(path)
        self.assertEqual((25, 39), path[-1])


if __name__ == "__main__":
    unittest.main()
