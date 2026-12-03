"""Player movement and warrior sprite animation."""

import math
from pathlib import Path

import pygame


SPRITE_WIDTH = 56
SPRITE_HEIGHT = 64
SPRITE_SCALE = 1.25
WALK_FRAME_COUNT = 8
WALK_SPEED = 110.0
WALK_CYCLE_DISTANCE = 56.0

SPRITE_ROW_BY_FACING = {
    "front": 0,
    "left": 1,
    "back": 2,
    "right": 3,
}


class Player:
    def __init__(self, x, y, tile_width, tile_height):
        self.x = float(x)
        self.y = float(y)
        self.half_tile_width = tile_width // 2
        self.half_tile_height = tile_height // 2

        asset_path = (
            Path(__file__).resolve().parents[2]
            / "assets"
            / "char"
            / "generated"
            / "warrior_walk.png"
        )
        self.sprite_sheet = pygame.image.load(str(asset_path)).convert_alpha()
        self.walk_sprites = {
            direction: [
                self.crop_sprite(frame_index, row_index)
                for frame_index in range(WALK_FRAME_COUNT)
            ]
            for direction, row_index in SPRITE_ROW_BY_FACING.items()
        }

        self.facing = "front"
        self.animation_distance = 0.0
        self.animation_frame = 0
        self.move_start = None
        self.move_target = None
        self.move_elapsed = 0.0
        self.move_duration = 0.0

    def crop_sprite(self, frame_index, row_index):
        rectangle = pygame.Rect(
            frame_index * SPRITE_WIDTH,
            row_index * SPRITE_HEIGHT,
            SPRITE_WIDTH,
            SPRITE_HEIGHT,
        )
        sprite = self.sprite_sheet.subsurface(rectangle).copy()
        return pygame.transform.scale_by(sprite, SPRITE_SCALE)

    def direction_for_delta(self, dx, dy):
        screen_dx = (dx - dy) * self.half_tile_width
        screen_dy = (dx + dy) * self.half_tile_height
        if abs(screen_dx) > abs(screen_dy):
            return "right" if screen_dx > 0 else "left"
        return "front" if screen_dy > 0 else "back"

    def move_to(self, destination):
        target_x, target_y = destination
        delta_x = target_x - self.x
        delta_y = target_y - self.y
        screen_dx = (delta_x - delta_y) * self.half_tile_width
        screen_dy = (delta_x + delta_y) * self.half_tile_height
        distance = math.hypot(screen_dx, screen_dy)
        if distance < 1:
            self.move_target = None
            return

        self.move_start = (self.x, self.y)
        self.move_target = (float(target_x), float(target_y))
        self.move_elapsed = 0.0
        self.move_duration = distance / WALK_SPEED
        self.facing = self.direction_for_delta(delta_x, delta_y)
        self.animation_distance = 0.0
        self.animation_frame = 0

    def update(self, delta_seconds):
        if self.move_target is None:
            return

        previous_screen_x = (self.x - self.y) * self.half_tile_width
        previous_screen_y = (self.x + self.y) * self.half_tile_height
        self.move_elapsed = min(
            self.move_elapsed + delta_seconds,
            self.move_duration,
        )
        progress = self.move_elapsed / self.move_duration
        self.x = self.move_start[0] + (
            self.move_target[0] - self.move_start[0]
        ) * progress
        self.y = self.move_start[1] + (
            self.move_target[1] - self.move_start[1]
        ) * progress
        current_screen_x = (self.x - self.y) * self.half_tile_width
        current_screen_y = (self.x + self.y) * self.half_tile_height
        self.animation_distance += math.hypot(
            current_screen_x - previous_screen_x,
            current_screen_y - previous_screen_y,
        )
        frame_distance = WALK_CYCLE_DISTANCE / WALK_FRAME_COUNT
        self.animation_frame = int(self.animation_distance / frame_distance) % (
            WALK_FRAME_COUNT
        )

        if progress >= 1:
            self.x, self.y = self.move_target
            self.move_target = None
            self.animation_frame = 0

    def draw(self, screen, ground_position):
        center = (round(ground_position[0]), round(ground_position[1]))
        pygame.draw.ellipse(
            screen,
            "#09090a",
            (center[0] - 10, center[1] - 4, 20, 6),
        )
        frame_index = self.animation_frame if self.move_target is not None else 0
        sprite = self.walk_sprites[self.facing][frame_index]
        screen.blit(sprite, sprite.get_rect(midbottom=center))