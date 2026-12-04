"""Player position and movement for the isometric grid."""

import math

from animation.char.player import PlayerAnimation


WALK_SPEED = 90.0


class Player:
    def __init__(self, x, y, tile_width, tile_height):
        self.x = float(x)
        self.y = float(y)
        self.half_tile_width = tile_width // 2
        self.half_tile_height = tile_height // 2
        self.animation = PlayerAnimation(tile_width, tile_height)

        self.move_start = None
        self.move_target = None
        self.move_elapsed = 0.0
        self.move_duration = 0.0

    def move_to(self, destination):
        target_x, target_y = destination
        delta_x = target_x - self.x
        delta_y = target_y - self.y
        screen_dx = (delta_x - delta_y) * self.half_tile_width
        screen_dy = (delta_x + delta_y) * self.half_tile_height
        distance = math.hypot(screen_dx, screen_dy)
        if distance < 1:
            self.move_target = None
            self.animation.stop()
            return

        self.move_start = (self.x, self.y)
        self.move_target = (float(target_x), float(target_y))
        self.move_elapsed = 0.0
        self.move_duration = distance / WALK_SPEED
        self.animation.start_walking(delta_x, delta_y)

    def update(self, delta_seconds, continue_walking=False):
        self.animation.update(delta_seconds)
        if self.move_target is None:
            return

        previous_screen_x = (self.x - self.y) * self.half_tile_width
        previous_screen_y = (self.x + self.y) * self.half_tile_height
        self.move_elapsed = min(
            self.move_elapsed + delta_seconds,
            self.move_duration,
        )
        progress = self.move_elapsed / self.move_duration
        eased_progress = progress * progress * (3 - 2 * progress)
        self.x = self.move_start[0] + (
            self.move_target[0] - self.move_start[0]
        ) * eased_progress
        self.y = self.move_start[1] + (
            self.move_target[1] - self.move_start[1]
        ) * eased_progress
        current_screen_x = (self.x - self.y) * self.half_tile_width
        current_screen_y = (self.x + self.y) * self.half_tile_height
        self.animation.advance(
            math.hypot(
                current_screen_x - previous_screen_x,
                current_screen_y - previous_screen_y,
            )
        )

        if progress >= 1:
            self.x, self.y = self.move_target
            self.move_target = None
            if not continue_walking:
                self.animation.stop()

    def attack(self, delta_x, delta_y):
        self.animation.start_attack(delta_x, delta_y)

    def draw(self, screen, ground_position):
        self.animation.draw(
            screen,
            ground_position,
            walking=self.move_target is not None,
        )