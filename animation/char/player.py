"""Diablo 1 warrior sprite loading, 8-way facing, and animation rendering."""

import math
from pathlib import Path

import pygame


WARRIOR_SHEET_ASSET = "assets/char/warrior.png"
BACKGROUND_COLOR = (255, 255, 255)

DIRECTION_COUNT = 8
DIRECTION_NAMES = ("s", "sw", "w", "nw", "n", "ne", "e", "se")

# Block coordinates in assets/char/warrior.png:
# (x, y, cell_width, cell_height, row_step, frame_count, anchor_x, anchor_y)
IDLE_SPEC = (0, 1045, 96, 96, 97, 10, 48, 84)
WALK_SPEC = (2882, 1045, 96, 96, 97, 8, 48, 84)
ATTACK_SPEC = (0, 7, 128, 128, 129, 16, 64, 116)

SPRITE_SCALE = 1.0
IDLE_FRAME_COUNT = IDLE_SPEC[5]
IDLE_FRAME_RATE = 10
WALK_FRAME_COUNT = WALK_SPEC[5]
WALK_CYCLE_DISTANCE = 52.0
WALK_FRAME_RATE = 8
WALK_DIRECTION_COUNT = DIRECTION_COUNT
WALK_DIRECTIONS = DIRECTION_NAMES
ATTACK_DIRECTION_COUNT = DIRECTION_COUNT
ATTACK_FRAME_COUNT = ATTACK_SPEC[5]
ATTACK_FRAME_RATE = 28
ATTACK_DURATION = ATTACK_FRAME_COUNT / ATTACK_FRAME_RATE
# The sheet has no dedicated hoe animation, so tilling reuses the same swing
# frames played slower, which reads as a deliberate chop into the soil.
TILL_FRAME_COUNT = ATTACK_FRAME_COUNT
TILL_FRAME_RATE = 16
TILL_DURATION = TILL_FRAME_COUNT / TILL_FRAME_RATE


class PlayerAnimation:
    def __setattr__(self, name, value):
        super().__setattr__(name, value)
        if name == "animation_frame":
            super().__setattr__("walk_frame", value)
        elif name == "walk_frame":
            super().__setattr__("animation_frame", value)
        elif name == "direction_row":
            super().__setattr__("walk_direction_row", value)
        elif name == "walk_direction_row":
            super().__setattr__("direction_row", value)
    def __init__(self, tile_width, tile_height):
        self.half_tile_width = tile_width // 2
        self.half_tile_height = tile_height // 2

        sheet_path = Path(__file__).resolve().parents[2] / WARRIOR_SHEET_ASSET
        sheet = pygame.image.load(str(sheet_path))
        if pygame.display.get_surface() is not None:
            sheet = sheet.convert()
        self.sprite_sheet = sheet

        self.idle_sprites, self.idle_anchor = self._load_block(IDLE_SPEC)
        self.walk_sprites, self.walk_anchor = self._load_block(WALK_SPEC)
        self.attack_sprites, self.attack_anchor = self._load_block(ATTACK_SPEC)

        self.direction_row = 0
        self.facing = DIRECTION_NAMES[self.direction_row]
        self.walking = False
        self.idle_elapsed = 0.0
        self.idle_frame = 0
        self.animation_distance = 0.0
        self.animation_frame = 0
        self.attack_remaining = 0.0
        self.attack_frame = None
        self.attack_direction_row = 0
        self.till_remaining = 0.0
        self.till_frame = None
        self.till_direction_row = 0

    def _load_block(self, spec):
        origin_x, origin_y, cell_w, cell_h, row_step, frame_count, anchor_x, anchor_y = spec
        rows = [
            [
                self._crop_cell(
                    origin_x + frame_index * cell_w,
                    origin_y + direction_index * row_step,
                    cell_w,
                    cell_h,
                )
                for frame_index in range(frame_count)
            ]
            for direction_index in range(DIRECTION_COUNT)
        ]
        anchor = (round(anchor_x * SPRITE_SCALE), round(anchor_y * SPRITE_SCALE))
        return rows, anchor

    def _crop_cell(self, x, y, width, height):
        source = self.sprite_sheet.subsurface((x, y, width, height)).copy()
        source.set_colorkey(BACKGROUND_COLOR)
        sprite = pygame.Surface((width, height), pygame.SRCALPHA)
        sprite.blit(source, (0, 0))
        if SPRITE_SCALE != 1.0:
            sprite = pygame.transform.scale_by(sprite, SPRITE_SCALE)
        if pygame.display.get_surface() is not None:
            sprite = sprite.convert_alpha()
        return sprite

    def direction_row_for_delta(self, dx, dy):
        screen_dx = (dx - dy) * self.half_tile_width
        screen_dy = (dx + dy) * self.half_tile_height
        if screen_dx == 0 and screen_dy == 0:
            return getattr(self, "direction_row", 0)
        # Rows in warrior.png run clockwise from screen South:
        # 0:S, 1:SW, 2:W, 3:NW, 4:N, 5:NE, 6:E, 7:SE.
        angle = math.atan2(-screen_dx, screen_dy)
        return round(angle / (math.pi / 4)) % DIRECTION_COUNT

    def direction_for_delta(self, dx, dy):
        return DIRECTION_NAMES[self.direction_row_for_delta(dx, dy)]

    def start_walking(self, dx, dy):
        self.direction_row = self.direction_row_for_delta(dx, dy)
        self.facing = DIRECTION_NAMES[self.direction_row]
        self.walking = True
        frame_distance = WALK_CYCLE_DISTANCE / WALK_FRAME_COUNT
        self.animation_frame = (
            int(self.animation_distance / frame_distance) % WALK_FRAME_COUNT
        )

    def advance(self, distance):
        self.walking = True
        self.animation_distance = (
            self.animation_distance + distance
        ) % WALK_CYCLE_DISTANCE
        frame_distance = WALK_CYCLE_DISTANCE / WALK_FRAME_COUNT
        self.animation_frame = (
            int(self.animation_distance / frame_distance) % WALK_FRAME_COUNT
        )

    def stop(self):
        self.walking = False
        self.animation_frame = 0
        self.animation_distance = 0.0
        self.idle_elapsed = 0.0
        self.idle_frame = 0

    def start_attack(self, dx, dy):
        row = self.direction_row_for_delta(dx, dy)
        self.direction_row = row
        self.attack_direction_row = row
        self.facing = DIRECTION_NAMES[row]
        self.till_remaining = 0.0
        self.till_frame = None
        self.attack_remaining = ATTACK_DURATION
        self.attack_frame = 0
        self.idle_elapsed = 0.0
        self.idle_frame = 0

    def start_till(self, dx, dy):
        row = self.direction_row_for_delta(dx, dy)
        self.direction_row = row
        self.till_direction_row = row
        self.facing = DIRECTION_NAMES[row]
        self.attack_remaining = 0.0
        self.attack_frame = None
        self.till_remaining = TILL_DURATION
        self.till_frame = 0
        self.idle_elapsed = 0.0
        self.idle_frame = 0

    def update(self, delta_seconds):
        self.till_remaining = max(
            0.0,
            getattr(self, "till_remaining", 0.0) - delta_seconds,
        )
        if self.till_remaining:
            elapsed = TILL_DURATION - self.till_remaining
            self.till_frame = min(
                int(elapsed * TILL_FRAME_RATE + 1e-9),
                TILL_FRAME_COUNT - 1,
            )
        else:
            self.till_frame = None
        self.attack_remaining = max(
            0.0,
            self.attack_remaining - delta_seconds,
        )
        if self.attack_remaining:
            elapsed = ATTACK_DURATION - self.attack_remaining
            self.attack_frame = min(
                int(elapsed * ATTACK_FRAME_RATE + 1e-9),
                ATTACK_FRAME_COUNT - 1,
            )
        elif self.till_frame is not None:
            self.attack_frame = None
        else:
            self.attack_frame = None
            idle_duration = 1.0 / IDLE_FRAME_RATE
            idle_elapsed = getattr(self, "idle_elapsed", 0.0) + delta_seconds
            idle_frame = getattr(self, "idle_frame", 0)
            while idle_elapsed >= idle_duration:
                idle_elapsed -= idle_duration
                idle_frame = (idle_frame + 1) % IDLE_FRAME_COUNT
            self.idle_elapsed = idle_elapsed
            self.idle_frame = idle_frame

    def current_sprite(self, walking):
        """Return the sprite and its anchor for the frame being shown."""
        till_frame = getattr(self, "till_frame", None)
        if till_frame is not None:
            sprite = self.attack_sprites[
                getattr(self, "till_direction_row", self.direction_row)
            ][till_frame]
            return sprite, self.attack_anchor
        if self.attack_frame is not None:
            sprite = self.attack_sprites[self.attack_direction_row][
                self.attack_frame
            ]
            return sprite, self.attack_anchor
        if walking:
            sprite = self.walk_sprites[self.direction_row][
                self.animation_frame
            ]
            return sprite, self.walk_anchor
        sprite = self.idle_sprites[self.direction_row][self.idle_frame]
        return sprite, self.idle_anchor

    def get_rect(self, ground_position, walking=False):
        sprite, (anchor_x, anchor_y) = self.current_sprite(walking)
        return sprite.get_rect(
            topleft=(
                round(ground_position[0]) - anchor_x,
                round(ground_position[1]) - anchor_y,
            )
        )

    def draw(self, screen, ground_position, walking):
        center_x = round(ground_position[0])
        center_y = round(ground_position[1])
        sprite, (anchor_x, anchor_y) = self.current_sprite(walking)
        screen.blit(sprite, (center_x - anchor_x, center_y - anchor_y))


PlayerAnimation.start_walk = PlayerAnimation.start_walking
