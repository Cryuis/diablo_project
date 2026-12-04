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

    def test_hit_and_death_sequences_play_then_recover_to_idle(self):
        animation = DummyIdleAnimation.__new__(DummyIdleAnimation)
        animation.frames = [pygame.Surface((2, 2), pygame.SRCALPHA)]
        animation.hit_frames = [
            pygame.Surface((3, 3), pygame.SRCALPHA),
            pygame.Surface((4, 4), pygame.SRCALPHA),
        ]
        animation.death_frames = [
            pygame.Surface((5, 5), pygame.SRCALPHA),
            pygame.Surface((6, 6), pygame.SRCALPHA),
        ]
        animation.standup_frames = [
            pygame.Surface((7, 7), pygame.SRCALPHA),
        ]
        animation.animation_frame = 0
        animation.animation_elapsed = 0.0
        animation.damage_remaining = 0.0
        animation.death_elapsed = 0.0
        animation.death_duration = 0.0
        animation.image = animation.frames[0]

        animation.trigger_damage()
        animation.update(0.15)
        self.assertEqual((4, 4), animation.image.get_size())

        animation.trigger_death(1.5)
        animation.update(0.1)
        self.assertIs(animation.death_frames[0], animation.image)

        animation.update(1.1)
        self.assertIs(animation.standup_frames[0], animation.image)

        animation.update(0.5)
        self.assertEqual(0.0, animation.death_duration)
        self.assertIs(animation.frames[0], animation.image)


if __name__ == "__main__":
    unittest.main()
