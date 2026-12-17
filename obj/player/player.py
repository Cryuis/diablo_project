"""Player position and movement for the isometric grid."""

import math

from animation.char.player import PlayerAnimation


WALK_SPEED = 100.0
MAX_HEALTH = 100
MAX_MANA = 100
HEALTH_REGEN_PER_SECOND = 1.5
MANA_REGEN_PER_SECOND = 8.0
ATTACK_MANA_COST = 4.0
MELEE_DAMAGE = 10


class Player:
    def __init__(self, x, y, tile_width, tile_height):
        self.x = float(x)
        self.y = float(y)
        self.half_tile_width = tile_width // 2
        self.half_tile_height = tile_height // 2
        self.animation = PlayerAnimation(tile_width, tile_height)

        self.max_health = MAX_HEALTH
        self.health = float(MAX_HEALTH)
        self.max_mana = MAX_MANA
        self.mana = float(MAX_MANA)
        self.level = 1
        self.gold = 0
        self.experience = 0
        self.damage_text = f"{MELEE_DAMAGE} - {MELEE_DAMAGE}"

        self.move_start = None
        self.move_target = None
        self.move_elapsed = 0.0
        self.move_duration = 0.0

    def update_resources(self, delta_seconds):
        self.health = min(
            self.max_health,
            self.health + HEALTH_REGEN_PER_SECOND * delta_seconds,
        )
        self.mana = min(
            self.max_mana,
            self.mana + MANA_REGEN_PER_SECOND * delta_seconds,
        )

    def spend_mana(self, amount):
        self.mana = max(0.0, self.mana - amount)

    def move_to(self, destination):
        # Moving cancels an in-progress attack or till swing so the warrior does
        # not keep showing the old facing while walking away.
        animation = getattr(self, "animation", None)
        if animation is not None:
            if hasattr(animation, "attack_remaining"):
                animation.attack_remaining = 0.0
            if hasattr(animation, "attack_frame"):
                animation.attack_frame = None
            if hasattr(animation, "till_remaining"):
                animation.till_remaining = 0.0
            if hasattr(animation, "till_frame"):
                animation.till_frame = None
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
        return self.step_movement(delta_seconds, continue_walking=continue_walking)

    def step_movement(self, delta_seconds, continue_walking=False):
        if self.move_target is None:
            return 0.0
        if (
            getattr(self.animation, "attack_frame", None) is not None
            or getattr(self.animation, "till_frame", None) is not None
        ):
            return 0.0

        previous_screen_x = (self.x - self.y) * self.half_tile_width
        previous_screen_y = (self.x + self.y) * self.half_tile_height
        next_elapsed = self.move_elapsed + delta_seconds
        unused_seconds = max(0.0, next_elapsed - self.move_duration)
        self.move_elapsed = min(next_elapsed, self.move_duration)
        progress = self.move_elapsed / self.move_duration
        self.x = self.move_start[0] + (
            self.move_target[0] - self.move_start[0]
        ) * progress
        self.y = self.move_start[1] + (
            self.move_target[1] - self.move_start[1]
        ) * progress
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
            return unused_seconds
        return 0.0

    def attack(self, delta_x, delta_y):
        self.animation.start_attack(delta_x, delta_y)

    def till(self, delta_x, delta_y):
        self.animation.start_till(delta_x, delta_y)

    def get_rect(self, ground_position):
        return self.animation.get_rect(
            ground_position,
            walking=self.move_target is not None,
        )

    def draw(self, screen, ground_position):
        self.animation.draw(
            screen,
            ground_position,
            walking=self.move_target is not None,
        )
