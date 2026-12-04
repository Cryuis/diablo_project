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

    def test_retargeting_mid_step_keeps_current_step_and_routes_from_step_target(self):
        game = GridGame.__new__(GridGame)
        game.world = new_world()
        game.move_path = []
        game.player = Mock()
        game.player.x = 2.4
        game.player.y = 2.0
        game.player.move_target = (3.0, 2.0)
        game.player.animation = Mock(attack_frame=None)

        game.move_player_to((5, 2))

        game.player.move_to.assert_not_called()
        self.assertEqual([(4, 2), (5, 2)], game.move_path)

    def test_clicking_blocked_tile_walks_to_closest_reachable_tile(self):
        game = GridGame.__new__(GridGame)
        game.world = new_world()
        game.world["tiles"][2][4]["tree"] = True
        game.move_path = []
        game.player = Mock()
        game.player.x = 1.0
        game.player.y = 2.0
        game.player.move_target = None
        game.player.animation = Mock(attack_frame=None)

        game.move_player_to((4, 2))

        game.player.move_to.assert_called_once()
        final_tile = game.move_path[-1] if game.move_path else game.player.move_to.call_args[0][0]
        self.assertEqual(1, max(abs(final_tile[0] - 4), abs(final_tile[1] - 2)))
        self.assertFalse(game.is_blocked(*final_tile))

    def test_shift_left_click_stands_and_attacks_toward_cursor(self):
        game = GridGame.__new__(GridGame)
        game.world = new_world()
        game.world["tiles"][2][3]["practice_dummy"] = True
        game.move_path = [(5, 5)]
        game.mouse_move_held = True
        game.mouse_destination = (5, 5)
        game.attack_target = None
        game.attack_button_held = False
        game.attack_pending = False
        game.attack_cooldown = 0.0
        game.practice_dummy = Mock()
        game.player = Mock()
        game.player.x = 2.0
        game.player.y = 2.0

        target_pos = game.tile_center(3, 2)
        game.stand_and_attack(target_pos)

        self.assertEqual([], game.move_path)
        self.assertFalse(game.mouse_move_held)
        game.player.attack.assert_called_once()
        game.practice_dummy.take_damage.assert_called_once()


if __name__ == "__main__":
    unittest.main()
