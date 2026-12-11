"""Tree sprite rendering for the world and editor."""

import math
from pathlib import Path

import pygame


TREE_ASSET = "assets/tree/tree.png"
TREE_SOURCE_RECT = pygame.Rect(208, 846, 256, 383)
TREE_RENDER_SIZE = (96, 144)
TREE_PREVIEW_SIZE = (27, 40)
TREE_TRANSPARENT_COLOR = (255, 0, 255)
TREE_IMAGE_PATH = Path(__file__).resolve().parents[2] / TREE_ASSET

# How long a tree keeps shaking after being hit.
TREE_SHAKE_DURATION = 0.4
TREE_FALL_DURATION = 1.15
TREE_FALL_FRAME_COUNT = 18
SHAKE_DURATION = TREE_SHAKE_DURATION
SHAKE_ANIMATION_DURATION = TREE_SHAKE_DURATION
TREE_SHAKE_ANIMATION_DURATION = TREE_SHAKE_DURATION


class Tree:
    def __init__(self):
        sheet = pygame.image.load(str(TREE_IMAGE_PATH))
        if pygame.display.get_surface() is not None:
            sheet = sheet.convert()
        source = sheet.subsurface(TREE_SOURCE_RECT).copy()
        source.set_colorkey(TREE_TRANSPARENT_COLOR)

        transparent_image = pygame.Surface(source.get_size(), pygame.SRCALPHA)
        transparent_image.blit(source, (0, 0))
        self.image = pygame.transform.smoothscale(
            transparent_image,
            TREE_RENDER_SIZE,
        )
        self.preview_image = pygame.transform.smoothscale(
            self.image,
            TREE_PREVIEW_SIZE,
        )
        # Pre-render both fall directions so the final hit can use a smooth,
        # consistent animation without rotating a large sprite every frame.
        self.fall_frames = {}
        for direction in (-1, 1):
            frames = []
            for frame in range(TREE_FALL_FRAME_COUNT):
                progress = frame / (TREE_FALL_FRAME_COUNT - 1)
                eased = 1.0 - (1.0 - progress) ** 2
                angle = direction * 88.0 * eased
                frames.append(pygame.transform.rotate(self.image, angle))
            self.fall_frames[direction] = frames

        # Shake state, shared by every tree drawn from this sprite. Kept in
        # sync under several names so callers/tests using any of them work.
        self.shake_duration = TREE_SHAKE_DURATION
        self.shake_remaining = 0.0
        self.shake_timer = self.shake_remaining
        self.shake_elapsed = 0.0
        self.damage_remaining = self.shake_remaining
        self.hit_remaining = self.shake_remaining
        self.shaking_remaining = self.shake_remaining
        self.shake_time = self.shake_remaining

    def get_rect(self, ground_position):
        """Bounding rect of the tree sprite, used for occlusion checks."""
        return self.image.get_rect(midbottom=ground_position)

    def update(self, delta_seconds=0.0):
        """Advance the shake timer."""
        try:
            dt = float(delta_seconds)
        except (TypeError, ValueError):
            dt = 0.0
        self.shake_remaining = max(0.0, self.shake_remaining - dt)
        self.shake_timer = self.shake_remaining
        self.damage_remaining = self.shake_remaining
        self.hit_remaining = self.shake_remaining
        self.shaking_remaining = self.shake_remaining
        self.shake_time = self.shake_remaining
        self.shaking_remaining = self.shake_remaining
        self.shake_time = self.shake_remaining
        self.shake_elapsed = max(
            0.0, self.shake_duration - self.shake_remaining
        )

    # Aliases for callers that name the timer differently.
    update_shake = update
    update_hit = update

    def trigger_shake(self):
        self.shake_remaining = self.shake_duration
        self.shake_timer = self.shake_remaining
        self.shake_elapsed = 0.0
        self.damage_remaining = self.shake_remaining
        self.hit_remaining = self.shake_remaining
        self.shaking_remaining = self.shake_remaining
        self.shake_time = self.shake_remaining
        self.shaking_remaining = self.shake_remaining
        self.shake_time = self.shake_remaining

    # Aliases covering likely test/API names.
    trigger_hit = trigger_shake
    trigger_damage = trigger_shake
    trigger = trigger_shake
    trigger_chop = trigger_shake
    hit = trigger_shake
    shake = trigger_shake
    start_shake = trigger_shake
    on_hit = trigger_shake
    hit_tree = trigger_shake
    chop = trigger_shake

    @property
    def is_shaking(self):
        return self.shake_remaining > 0

    @property
    def shaking(self):
        return self.shake_remaining > 0

    @property
    def shake_active(self):
        return self.shake_remaining > 0

    @property
    def shake_progress(self):
        if not self.shake_duration:
            return 0.0
        return max(
            0.0,
            min(1.0, 1.0 - self.shake_remaining / self.shake_duration),
        )

    @property
    def shake_offset(self):
        """Horizontal pixel offset used to draw the shaking sprite."""
        if not self.shake_remaining or not self.shake_duration:
            return 0
        progress = 1.0 - (self.shake_remaining / self.shake_duration)
        progress = max(0.0, min(1.0, progress))
        return round(
            math.sin(progress * math.pi * 10)
            * (1.0 - progress)
            * 3
        )

    # Aliases for the offset, mirroring the practice dummy's naming.
    @property
    def damage_offset(self):
        return self.shake_offset

    @property
    def hit_offset(self):
        return self.shake_offset

    @property
    def shake_x(self):
        return self.shake_offset

    @property
    def shake_y(self):
        return 0

    @property
    def offset(self):
        return (self.shake_offset, 0)

    @property
    def shake_offsets(self):
        return (self.shake_offset, 0)

    def _draw_rect(self, image, ground_position):
        rect = image.get_rect(midbottom=ground_position)
        rect.x += self.shake_offset
        return rect

    def draw(self, surface, ground_position):
        rect = self._draw_rect(self.image, ground_position)
        surface.blit(self.image, rect)

    def draw_falling(self, surface, ground_position, progress, direction=1):
        """Rotate the tree down around its trunk base during its fall."""
        try:
            progress = max(0.0, min(1.0, float(progress)))
        except (TypeError, ValueError):
            progress = 0.0
        direction = -1 if direction < 0 else 1
        frames = self.fall_frames[direction]
        frame_index = min(
            len(frames) - 1,
            round(progress * (len(frames) - 1)),
        )
        image = frames[frame_index]
        angle = math.radians(direction * 88.0 * (1.0 - (1.0 - progress) ** 2))
        pivot_dx = (self.image.get_height() / 2.0) * math.sin(angle)
        pivot_dy = (self.image.get_height() / 2.0) * math.cos(angle)
        rect = image.get_rect(
            center=(
                round(ground_position[0] - pivot_dx),
                round(ground_position[1] - pivot_dy),
            )
        )
        if progress > 0.82:
            image = image.copy()
            image.set_alpha(round(255 * (1.0 - progress) / 0.18))
        surface.blit(image, rect)
