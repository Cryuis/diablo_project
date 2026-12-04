"""Warrior sprite loading, facing, and animation rendering."""

import math
from pathlib import Path

import pygame


SPRITE_WIDTH = 56
SPRITE_HEIGHT = 64
SPRITE_SCALE = 1.25
WALK_FRAME_COUNT = 8
WALK_CYCLE_DISTANCE = 56.0
ATTACK_DIRECTION_COUNT = 8
ATTACK_FRAME_COUNT = 16
ATTACK_FRAME_WIDTH = 72
ATTACK_FRAME_HEIGHT = 80
ATTACK_FRAME_RATE = 30
ATTACK_DURATION = ATTACK_FRAME_COUNT / ATTACK_FRAME_RATE

SPRITE_ROW_BY_FACING = {
    "front": 0,
    "left": 1,
    "back": 2,
    "right": 3,
}


class PlayerAnimation:
    def __init__(self, tile_width, tile_height):
        self.half_tile_width = tile_width // 2
        self.half_tile_height = tile_height // 2

        assets_path = (
            Path(__file__).resolve().parents[2]
            / "assets"
            / "char"
            / "generated"
        )
        self.sprite_sheet = pygame.image.load(
            str(assets_path / "warrior_walk.png")
        ).convert_alpha()
        self.walk_sprites = {
            direction: [
                self.crop_sprite(frame_index, row_index)
                for frame_index in range(WALK_FRAME_COUNT)
            ]
            for direction, row_index in SPRITE_ROW_BY_FACING.items()
        }
        attack_sheet_path = assets_path / "warrior_attack.png"
        self.attack_sprite_sheet = pygame.image.load(
            str(attack_sheet_path)
        ).convert_alpha()
        self.attack_sprites = [
            [
                self.crop_attack_sprite(frame_index, direction_index)
                for frame_index in range(ATTACK_FRAME_COUNT)
            ]
            for direction_index in range(ATTACK_DIRECTION_COUNT)
        ]

        self.facing = "front"
        self.animation_distance = 0.0
        self.animation_frame = 0
        self.attack_remaining = 0.0
        self.attack_frame = None
        self.attack_direction_row = 0

    def crop_sprite(self, frame_index, row_index):
        rectangle = pygame.Rect(
            frame_index * SPRITE_WIDTH,
            row_index * SPRITE_HEIGHT,
            SPRITE_WIDTH,
            SPRITE_HEIGHT,
        )
        sprite = self.sprite_sheet.subsurface(rectangle).copy()
        return pygame.transform.scale_by(sprite, SPRITE_SCALE)

    def crop_attack_sprite(self, frame_index, direction_index):
        rectangle = pygame.Rect(
            frame_index * ATTACK_FRAME_WIDTH,
            direction_index * ATTACK_FRAME_HEIGHT,
            ATTACK_FRAME_WIDTH,
            ATTACK_FRAME_HEIGHT,
        )
        return self.attack_sprite_sheet.subsurface(rectangle).copy()

    def direction_for_delta(self, dx, dy):
        screen_dx = (dx - dy) * self.half_tile_width
        screen_dy = (dx + dy) * self.half_tile_height
        if abs(screen_dx) > abs(screen_dy):
            return "right" if screen_dx > 0 else "left"
        return "front" if screen_dy > 0 else "back"

    def start_walking(self, dx, dy):
        self.facing = self.direction_for_delta(dx, dy)
        frame_distance = WALK_CYCLE_DISTANCE / WALK_FRAME_COUNT
        self.animation_frame = int(self.animation_distance / frame_distance)

    def advance(self, distance):
        self.animation_distance = (
            self.animation_distance + distance
        ) % WALK_CYCLE_DISTANCE
        frame_distance = WALK_CYCLE_DISTANCE / WALK_FRAME_COUNT
        self.animation_frame = int(self.animation_distance / frame_distance) % (
            WALK_FRAME_COUNT
        )

    def stop(self):
        self.animation_frame = 0
        self.animation_distance = 0.0

    def start_attack(self, dx, dy):
        screen_dx = (dx - dy) * self.half_tile_width
        screen_dy = (dx + dy) * self.half_tile_height
        angle = math.atan2(screen_dx, screen_dy)
        self.attack_direction_row = round(angle / (math.pi / 4)) % (
            ATTACK_DIRECTION_COUNT
        )
        self.facing = self.direction_for_delta(dx, dy)
        self.attack_remaining = ATTACK_DURATION
        self.attack_frame = 0

    def update(self, delta_seconds):
        self.attack_remaining = max(
            0.0,
            self.attack_remaining - delta_seconds,
        )
        if self.attack_remaining:
            elapsed = ATTACK_DURATION - self.attack_remaining
            self.attack_frame = min(
                int(elapsed * ATTACK_FRAME_RATE),
                ATTACK_FRAME_COUNT - 1,
            )
        else:
            self.attack_frame = None

    def draw(self, screen, ground_position, walking):
        center = (round(ground_position[0]), round(ground_position[1]))
        pygame.draw.ellipse(
            screen,
            "#09090a",
            (center[0] - 10, center[1] - 4, 20, 6),
        )
        if self.attack_frame is not None:
            sprite = self.attack_sprites[self.attack_direction_row][
                self.attack_frame
            ]
        else:
            frame_index = self.animation_frame if walking else 0
            sprite = self.walk_sprites[self.facing][frame_index]
        screen.blit(sprite, sprite.get_rect(midbottom=center))
