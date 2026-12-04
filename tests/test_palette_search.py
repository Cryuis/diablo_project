import unittest

import pygame

from world_editor.worldeditor import WorldEditor
from world_editor.world_data import new_world


class PaletteSearchTests(unittest.TestCase):
    def setUp(self):
        self.editor = WorldEditor.__new__(WorldEditor)
        self.editor.palette = [
            {"name": "Tree (blocks)", "layer": "tree", "asset": "tree.png"},
            {"name": "grass", "layer": "ground", "asset": "grass.png"},
            {
                "name": "Practice dummy",
                "layer": "practice_dummy",
                "asset": "assets/char/mummy.png",
            },
        ]
        self.editor.palette_search = ""
        self.editor.palette_area = pygame.Rect(10, 10, 288, 264)
        self.editor.palette_scroll = 0

    def test_search_matches_names_layers_and_asset_paths(self):
        self.editor.palette_search = "mUmMy"

        self.assertEqual([2], self.editor.filtered_palette_indices())

    def test_filtered_cell_maps_to_original_palette_index(self):
        self.editor.palette_search = "dummy"
        position = self.editor.palette_rect(0).center

        self.assertEqual(2, self.editor.palette_index_at(position))

    def test_painting_dummy_sets_blocking_marker(self):
        self.editor.world = new_world()
        self.editor.palette_search = "dummy"
        self.editor.selected_index = self.editor.palette_index_at(
            self.editor.palette_rect(0).center
        )

        self.editor.paint_tile((3, 4))

        tile = self.editor.world["tiles"][4][3]
        self.assertTrue(tile["practice_dummy"])
        self.assertFalse(tile["tree"])


if __name__ == "__main__":
    unittest.main()
