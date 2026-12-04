import unittest

import pygame

from animation.dummy.dummy import (
    DummyIdleAnimation,
    FRAME_DURATION,
)


class PracticeDummyAnimationTests(unittest.TestCase):
    def test_idle_animation_advances_and_loops(self):
        animation = DummyIdleAnimation.__new__(DummyIdleAnimation)
        animation.frames = [
            pygame.Surface((1, 1))
            for _ in range(3)
        ]
        animation.animation_frame = 0
        animation.animation_elapsed = 0.0
        animation.damage_remaining = 0.0
        animation.image = animation.frames[0]

        animation.update(FRAME_DURATION)
        self.assertEqual(1, animation.animation_frame)
        self.assertIs(animation.frames[1], animation.image)

        animation.update(FRAME_DURATION * 2)
        self.assertEqual(0, animation.animation_frame)
        self.assertIs(animation.frames[0], animation.image)

    def test_damage_trigger_flashes_sprite_then_returns_to_idle(self):
        animation = DummyIdleAnimation.__new__(DummyIdleAnimation)
        animation.frames = [pygame.Surface((1, 1), pygame.SRCALPHA)]
        animation.animation_frame = 0
        animation.animation_elapsed = 0.0
        animation.damage_remaining = 0.0
        animation.image = animation.frames[0]

        animation.trigger_damage()
        animation.update(0.05)

        self.assertGreater(animation.damage_remaining, 0)
        self.assertIsNot(animation.frames[0], animation.image)

        animation.update(0.3)

        self.assertEqual(0.0, animation.damage_remaining)
        self.assertIs(animation.frames[0], animation.image)


if __name__ == "__main__":
    unittest.main()
