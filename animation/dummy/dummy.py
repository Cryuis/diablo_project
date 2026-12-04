"""Idle animation playback for the mummy practice dummy."""

import math

import pygame


IDLE_FRAME_ORIGIN = (2262, 849)
IDLE_FRAME_SIZE = (40, 73)
IDLE_FRAME_STEP = 41
IDLE_FRAME_COUNT = 14
FRAME_DURATION = 1 / 8
RENDER_SIZE = (32, 56)
PREVIEW_SIZE = (24, 43)
TRANSPARENT_COLOR = (255, 0, 153)
BACKGROUND_COLOR = (0, 128, 128)
DAMAGE_ANIMATION_DURATION = 0.24


class DummyIdleAnimation:
    def __init__(self, sheet):
        self.frames = [
            self.load_frame(sheet, frame_index)
            for frame_index in range(IDLE_FRAME_COUNT)
        ]
        self.animation_frame = 0
        self.animation_elapsed = 0.0
        self.damage_remaining = 0.0
        self.image = self.frames[0]
        self.preview_image = pygame.transform.smoothscale(
            self.image,
            PREVIEW_SIZE,
        )

    @staticmethod
    def load_frame(sheet, frame_index):
        x = IDLE_FRAME_ORIGIN[0] + frame_index * IDLE_FRAME_STEP
        y = IDLE_FRAME_ORIGIN[1]
        width, height = IDLE_FRAME_SIZE
        source = sheet.subsurface((x, y, width, height)).copy()
        pixels = pygame.PixelArray(source)
        pixels.replace(
            source.map_rgb(BACKGROUND_COLOR),
            source.map_rgb(TRANSPARENT_COLOR),
        )
        del pixels
        source.set_colorkey(TRANSPARENT_COLOR)

        transparent_image = pygame.Surface(source.get_size(), pygame.SRCALPHA)
        transparent_image.blit(source, (0, 0))
        return pygame.transform.smoothscale(transparent_image, RENDER_SIZE)

    def update(self, delta_seconds):
        self.animation_elapsed += delta_seconds
        while self.animation_elapsed >= FRAME_DURATION:
            self.animation_elapsed -= FRAME_DURATION
            self.animation_frame = (self.animation_frame + 1) % len(self.frames)
        self.damage_remaining = max(
            0.0,
            self.damage_remaining - delta_seconds,
        )
        self.image = self.frames[self.animation_frame]
        if self.damage_remaining:
            self.image = self.image.copy()
            self.image.fill(
                (120, 20, 20, 0),
                special_flags=pygame.BLEND_RGBA_ADD,
            )

    def trigger_damage(self):
        self.damage_remaining = DAMAGE_ANIMATION_DURATION

    @property
    def damage_offset(self):
        if not self.damage_remaining:
            return 0
        progress = 1 - self.damage_remaining / DAMAGE_ANIMATION_DURATION
        return round(math.sin(progress * math.pi * 10) * (1 - progress) * 3)