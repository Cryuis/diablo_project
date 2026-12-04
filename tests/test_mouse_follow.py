import unittest
from unittest.mock import Mock, call

import pygame

from main import GridGame
from world_editor.world_data import new_world


class MouseFollowTests(unittest.TestCase):
    def setUp(self):
        self.game = GridGame.__new__(GridGame)
        self.game.mouse_move_held = False
        self.game.mouse_destination = None
        self.game.attack_target = None
        self.game.world = new_world()
        self.game.move_player_to = Mock()

    def test_drag_retargets_only_when_the_hovered_tile_changes(self):
        self.game.mouse_move_held = True

        self.game.update_mouse_move((4, 4))
        self.game.update_mouse_move((4, 4))
        self.game.update_mouse_move((5, 4))

        self.assertEqual(
            self.game.move_player_to.call_args_list,
            [call((4, 4)), call((5, 4))],
        )

    def test_left_button_release_stops_mouse_follow(self):
        self.game.pick_tile = Mock(return_value=(3, 2))
        self.game.handle_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(100, 100),
            )
        )
        self.game.handle_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONUP,
                button=1,
                pos=(100, 100),
            )
        )
        self.game.update_mouse_move((4, 2))

        self.assertFalse(self.game.mouse_move_held)
        self.assertEqual(self.game.move_player_to.call_args_list, [call((3, 2))])


if __name__ == "__main__":
    unittest.main()
