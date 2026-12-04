import unittest
from unittest.mock import patch

from obj.player.player import Player


class AnimationStub:
    def __init__(self):
        self.start_count = 0
        self.distance_moved = 0.0
        self.directions = []
        self.stop_count = 0
        self.attacks = []

    def start_walking(self, delta_x, delta_y):
        self.start_count += 1
        self.directions.append((delta_x, delta_y))

    def start_attack(self, delta_x, delta_y):
        self.attacks.append((delta_x, delta_y))

    def update(self, delta_seconds):
        pass

    def advance(self, distance):
        self.distance_moved += distance

    def stop(self):
        self.stop_count += 1


class PlayerMovementTests(unittest.TestCase):
    def create_player(self, animation):
        with patch("obj.player.player.PlayerAnimation", return_value=animation):
            return Player(0, 0, 48, 24)

    def test_motion_moves_linearly_and_reaches_the_destination(self):
        player = self.create_player(AnimationStub())
        player.move_to((1, 0))
        duration = player.move_duration

        player.update(duration * 0.25)
        self.assertAlmostEqual(player.x, 0.25)

        leftover = player.update(duration * 0.75 + 0.05)
        self.assertEqual(player.x, 1.0)
        self.assertAlmostEqual(leftover, 0.05)
        self.assertIsNone(player.move_target)

    def test_queued_steps_do_not_stop_the_walk_cycle(self):
        animation = AnimationStub()
        player = self.create_player(animation)
        player.move_to((1, 0))

        player.update(player.move_duration, continue_walking=True)
        self.assertEqual(animation.stop_count, 0)

        player.move_to((2, 0))
        self.assertEqual(animation.start_count, 2)
        self.assertEqual(animation.directions[-1], (1, 0))
        player.update(player.move_duration)
        self.assertEqual(animation.stop_count, 1)
        self.assertGreater(animation.distance_moved, 0)

    def test_attack_starts_the_player_attack_animation(self):
        animation = AnimationStub()
        player = self.create_player(animation)

        player.attack(1, -1)

        self.assertEqual([(1, -1)], animation.attacks)

    def test_continuous_walking_moves_at_steady_speed_without_tile_stutter(self):
        animation = AnimationStub()
        player = self.create_player(animation)
        player.move_to((1, 0))
        duration = player.move_duration

        player.update(duration * 0.25, continue_walking=True)
        self.assertAlmostEqual(player.x, 0.25)

        player.update(duration * 0.75, continue_walking=True)
        self.assertEqual(player.x, 1.0)
        self.assertEqual(animation.stop_count, 0)


if __name__ == "__main__":
    unittest.main()
