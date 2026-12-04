import unittest
from types import SimpleNamespace
from unittest.mock import Mock, call

import pygame

from main import GridGame


class DiagonalInputTests(unittest.TestCase):
    def setUp(self):
        self.game = GridGame.__new__(GridGame)
        self.game.held_movement_keys = set()
        self.game.player = SimpleNamespace(x=4.0, y=4.0)
        self.game.move_player_to = Mock()

    def test_two_held_direction_keys_move_diagonally(self):
        self.game.handle_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_w)
        )
        self.game.handle_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_d)
        )

        self.assertEqual(
            self.game.move_player_to.call_args_list,
            [call((4, 3)), call((5, 3))],
        )

    def test_released_direction_is_not_included_in_the_next_step(self):
        self.game.handle_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_w)
        )
        self.game.handle_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_d)
        )
        self.game.handle_event(
            pygame.event.Event(pygame.KEYUP, key=pygame.K_w)
        )
        self.game.handle_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_d)
        )

        self.assertEqual(self.game.move_player_to.call_args_list[-1], call((5, 4)))


if __name__ == "__main__":
    unittest.main()
