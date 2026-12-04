import unittest

from animation.char.player import (
    ATTACK_DURATION,
    ATTACK_FRAME_RATE,
    IDLE_FRAME_COUNT,
    IDLE_FRAME_RATE,
    PlayerAnimation,
)


class PlayerAttackAnimationTests(unittest.TestCase):
    def make_animation(self):
        animation = PlayerAnimation.__new__(PlayerAnimation)
        animation.half_tile_width = 24
        animation.half_tile_height = 12
        animation.direction_row = 0
        animation.facing = "s"
        animation.idle_elapsed = 0.0
        animation.idle_frame = 0
        animation.animation_distance = 0.0
        animation.animation_frame = 0
        animation.attack_remaining = 0.0
        animation.attack_frame = None
        animation.attack_direction_row = 0
        return animation

    def test_attack_animation_faces_target_and_expires(self):
        animation = self.make_animation()

        animation.start_attack(1, 0)

        self.assertEqual("se", animation.facing)
        self.assertEqual(7, animation.attack_direction_row)
        self.assertGreater(animation.attack_remaining, 0.0)
        self.assertEqual(0, animation.attack_frame)

        animation.update(2 / ATTACK_FRAME_RATE)

        self.assertEqual(2, animation.attack_frame)

        animation.update(ATTACK_DURATION)

        self.assertEqual(0.0, animation.attack_remaining)
        self.assertIsNone(animation.attack_frame)

    def test_eight_way_isometric_directions_match_diablo_sheet_rows(self):
        animation = self.make_animation()
        expected = [
            ((1, 1), 0, "s"),
            ((0, 1), 1, "sw"),
            ((-1, 1), 2, "w"),
            ((-1, 0), 3, "nw"),
            ((-1, -1), 4, "n"),
            ((0, -1), 5, "ne"),
            ((1, -1), 6, "e"),
            ((1, 0), 7, "se"),
        ]
        for (dx, dy), expected_row, expected_name in expected:
            self.assertEqual(expected_row, animation.direction_row_for_delta(dx, dy))
            self.assertEqual(expected_name, animation.direction_for_delta(dx, dy))

    def test_idle_animation_advances_and_loops_when_not_attacking(self):
        animation = self.make_animation()

        animation.update(1 / IDLE_FRAME_RATE)
        self.assertEqual(1, animation.idle_frame)

        animation.update(IDLE_FRAME_COUNT / IDLE_FRAME_RATE)
        self.assertEqual(1, animation.idle_frame)


if __name__ == "__main__":
    unittest.main()
