import unittest

from animation.char.player import (
    ATTACK_DURATION,
    ATTACK_FRAME_RATE,
    PlayerAnimation,
)


class PlayerAttackAnimationTests(unittest.TestCase):
    def test_attack_animation_faces_target_and_expires(self):
        animation = PlayerAnimation.__new__(PlayerAnimation)
        animation.half_tile_width = 24
        animation.half_tile_height = 12
        animation.facing = "front"
        animation.attack_remaining = 0.0
        animation.attack_frame = None

        animation.start_attack(1, 0)

        self.assertEqual("right", animation.facing)
        self.assertEqual(1, animation.attack_direction_row)
        self.assertGreater(animation.attack_remaining, 0.0)
        self.assertEqual(0, animation.attack_frame)

        animation.update(2 / ATTACK_FRAME_RATE)

        self.assertEqual(2, animation.attack_frame)

        animation.update(ATTACK_DURATION)

        self.assertEqual(0.0, animation.attack_remaining)
        self.assertIsNone(animation.attack_frame)


if __name__ == "__main__":
    unittest.main()
