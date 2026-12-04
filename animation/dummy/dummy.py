"""Diablo 1 mummy animation playback (idle, get-hit, death, stand-up)."""

import math

import pygame


IDLE_FRAME_ORIGIN = (2262, 849)
IDLE_FRAME_SIZE = (40, 73)
IDLE_FRAME_STEP = 41
IDLE_FRAME_COUNT = 14
IDLE_ANCHOR = (16, 56)

HIT_FRAME_ORIGIN = (1792, 17)
HIT_FRAME_SIZE = (54, 73)
HIT_FRAME_STEP = 55
HIT_FRAME_COUNT = 6
HIT_RENDER_SIZE = (43, 56)
HIT_ANCHOR = (22, 56)

DEATH_FRAME_ORIGIN = (1, 1769)
DEATH_FRAME_SIZE = (133, 143)
DEATH_FRAME_STEP = 134
DEATH_FRAME_COUNT = 22
DEATH_RENDER_SIZE = (106, 110)
DEATH_ANCHOR = (53, 88)

STANDUP_FRAME_ORIGIN = (1, 3741)
STANDUP_FRAME_SIZE = (127, 96)
STANDUP_FRAME_STEP = 128
STANDUP_FRAME_COUNT = 19
STANDUP_RENDER_SIZE = (102, 74)
STANDUP_ANCHOR = (50, 56)

FRAME_DURATION = 1 / 8
RENDER_SIZE = (32, 56)
PREVIEW_SIZE = (24, 43)
TRANSPARENT_COLOR = (255, 0, 153)
BACKGROUND_COLOR = (0, 128, 128)
DAMAGE_ANIMATION_DURATION = 0.24
DEATH_PLAY_DURATION = 0.85
CORPSE_HOLD_DURATION = 0.20


class DummyIdleAnimation:
    def __init__(self, sheet):
        self.frames = self._load_sequence(
            sheet,
            IDLE_FRAME_ORIGIN,
            IDLE_FRAME_SIZE,
            IDLE_FRAME_STEP,
            IDLE_FRAME_COUNT,
            RENDER_SIZE,
        )
        self.hit_frames = self._load_sequence(
            sheet,
            HIT_FRAME_ORIGIN,
            HIT_FRAME_SIZE,
            HIT_FRAME_STEP,
            HIT_FRAME_COUNT,
            HIT_RENDER_SIZE,
        )
        self.death_frames = self._load_sequence(
            sheet,
            DEATH_FRAME_ORIGIN,
            DEATH_FRAME_SIZE,
            DEATH_FRAME_STEP,
            DEATH_FRAME_COUNT,
            DEATH_RENDER_SIZE,
        )
        self.standup_frames = self._load_sequence(
            sheet,
            STANDUP_FRAME_ORIGIN,
            STANDUP_FRAME_SIZE,
            STANDUP_FRAME_STEP,
            STANDUP_FRAME_COUNT,
            STANDUP_RENDER_SIZE,
        )
        self.animation_frame = 0
        self.animation_elapsed = 0.0
        self.damage_remaining = 0.0
        self.death_elapsed = 0.0
        self.death_duration = 0.0
        self.anchor = IDLE_ANCHOR
        self.image = self.frames[0]
        self.preview_image = pygame.transform.smoothscale(
            self.image,
            PREVIEW_SIZE,
        )

    @classmethod
    def _load_sequence(
        cls,
        sheet,
        origin,
        frame_size,
        step,
        count,
        render_size,
    ):
        return [
            cls.load_frame_region(
                sheet,
                origin[0] + frame_index * step,
                origin[1],
                frame_size,
                render_size,
            )
            for frame_index in range(count)
        ]

    @staticmethod
    def load_frame(sheet, frame_index):
        x = IDLE_FRAME_ORIGIN[0] + frame_index * IDLE_FRAME_STEP
        y = IDLE_FRAME_ORIGIN[1]
        return DummyIdleAnimation.load_frame_region(
            sheet,
            x,
            y,
            IDLE_FRAME_SIZE,
            RENDER_SIZE,
        )

    @staticmethod
    def load_frame_region(sheet, x, y, frame_size, render_size):
        width, height = frame_size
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
        return pygame.transform.smoothscale(transparent_image, render_size)

    def update(self, delta_seconds):
        self.animation_elapsed += delta_seconds
        while self.animation_elapsed >= FRAME_DURATION:
            self.animation_elapsed -= FRAME_DURATION
            self.animation_frame = (self.animation_frame + 1) % len(self.frames)

        self.damage_remaining = max(
            0.0,
            self.damage_remaining - delta_seconds,
        )

        death_duration = getattr(self, "death_duration", 0.0)
        death_frames = getattr(self, "death_frames", None)
        if death_duration > 0.0 and death_frames:
            self.death_elapsed = min(
                self.death_elapsed + delta_seconds,
                death_duration,
            )
            if self.death_elapsed >= death_duration:
                self.death_duration = 0.0
                self.death_elapsed = 0.0
            else:
                self._apply_death_frame()
                return

        hit_frames = getattr(self, "hit_frames", None)
        if self.damage_remaining:
            if hit_frames:
                progress = 1.0 - (
                    self.damage_remaining / DAMAGE_ANIMATION_DURATION
                )
                hit_index = min(
                    int(progress * len(hit_frames)),
                    len(hit_frames) - 1,
                )
                base_frame = hit_frames[hit_index]
                self.anchor = HIT_ANCHOR
            else:
                base_frame = self.frames[self.animation_frame]
                self.anchor = IDLE_ANCHOR
            self.image = base_frame.copy()
            self.image.fill(
                (120, 20, 20, 0),
                special_flags=pygame.BLEND_RGBA_ADD,
            )
        else:
            self.anchor = IDLE_ANCHOR
            self.image = self.frames[self.animation_frame]

    def _apply_death_frame(self):
        standup_frames = getattr(self, "standup_frames", None)
        standup_start = DEATH_PLAY_DURATION + CORPSE_HOLD_DURATION
        if (
            standup_frames
            and self.death_duration > standup_start
            and self.death_elapsed >= standup_start
        ):
            standup_duration = self.death_duration - standup_start
            progress = (self.death_elapsed - standup_start) / standup_duration
            index = min(
                int(progress * len(standup_frames)),
                len(standup_frames) - 1,
            )
            self.image = standup_frames[index]
            self.anchor = STANDUP_ANCHOR
            return

        progress = min(1.0, self.death_elapsed / DEATH_PLAY_DURATION)
        index = min(
            int(progress * len(self.death_frames)),
            len(self.death_frames) - 1,
        )
        self.image = self.death_frames[index]
        self.anchor = DEATH_ANCHOR

    def trigger_damage(self):
        self.damage_remaining = DAMAGE_ANIMATION_DURATION

    def trigger_death(self, duration):
        self.damage_remaining = 0.0
        self.death_elapsed = 0.0
        self.death_duration = max(0.0, duration)

    def get_draw_rect(self, ground_position):
        anchor_x, anchor_y = getattr(self, "anchor", IDLE_ANCHOR)
        rect = self.image.get_rect()
        rect.topleft = (
            round(ground_position[0]) - anchor_x,
            round(ground_position[1]) - anchor_y,
        )
        return rect

    @property
    def damage_offset(self):
        if getattr(self, "hit_frames", None):
            return 0
        if not self.damage_remaining:
            return 0
        progress = 1 - self.damage_remaining / DAMAGE_ANIMATION_DURATION
        return round(math.sin(progress * math.pi * 10) * (1 - progress) * 3)
