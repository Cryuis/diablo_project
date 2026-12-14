"""Practice-dummy sprite rendering for the world and editor."""

from pathlib import Path

import pygame

from animation.dummy.dummy import DummyIdleAnimation


PRACTICE_DUMMY_ASSET = "assets/char/mummy.png"
PRACTICE_DUMMY_MAX_HEALTH = 100
PRACTICE_DUMMY_DAMAGE_TEXT_DURATION = 0.7
PRACTICE_DUMMY_RESPAWN_DELAY = 1.5
PRACTICE_DUMMY_IMAGE_PATH = (
    Path(__file__).resolve().parents[2] / PRACTICE_DUMMY_ASSET
)
DIABLO_FONT_PATH = Path(__file__).resolve().parents[2] / "font/diablo.ttf"


class PracticeDummy:
    def __init__(self):
        sheet = pygame.image.load(str(PRACTICE_DUMMY_IMAGE_PATH)).convert()
        self.animation = DummyIdleAnimation(sheet)
        self.preview_image = self.animation.preview_image
        self.health = PRACTICE_DUMMY_MAX_HEALTH
        self.damage_amount = 0
        self.damage_text_remaining = 0.0
        self.respawn_remaining = 0.0
        self.damage_font = pygame.font.Font(str(DIABLO_FONT_PATH), 13)

    def update(self, delta_seconds):
        self.animation.update(delta_seconds)
        self.damage_text_remaining = max(
            0.0,
            self.damage_text_remaining - delta_seconds,
        )
        if self.respawn_remaining:
            self.respawn_remaining = max(
                0.0,
                self.respawn_remaining - delta_seconds,
            )
            if not self.respawn_remaining:
                self.health = PRACTICE_DUMMY_MAX_HEALTH

    def take_damage(self, amount):
        if self.respawn_remaining:
            return 0

        damage = min(max(amount, 0), self.health)
        if not damage:
            return 0

        self.health -= damage
        self.damage_amount = damage
        self.damage_text_remaining = PRACTICE_DUMMY_DAMAGE_TEXT_DURATION
        if not self.health:
            self.respawn_remaining = PRACTICE_DUMMY_RESPAWN_DELAY
            self.animation.trigger_death(PRACTICE_DUMMY_RESPAWN_DELAY)
        else:
            self.animation.trigger_damage()
        return damage

    def get_rect(self, ground_position):
        return self.animation.frames[0].get_rect(midbottom=ground_position)

    def draw(self, surface, ground_position):
        image = self.animation.image
        rectangle = self.get_rect(ground_position)
        draw_rect = self.animation.get_draw_rect(ground_position)
        draw_rect.x += self.animation.damage_offset
        surface.blit(image, draw_rect)

        if self.health < PRACTICE_DUMMY_MAX_HEALTH:
            bar = pygame.Rect(rectangle.centerx - 16, rectangle.top - 5, 32, 3)
            pygame.draw.rect(surface, "#302626", bar)
            bar.width = round(30 * self.health / PRACTICE_DUMMY_MAX_HEALTH)
            bar.x += 1
            pygame.draw.rect(surface, "#d25d4f", bar)

        if self.damage_text_remaining:
            progress = 1 - (
                self.damage_text_remaining / PRACTICE_DUMMY_DAMAGE_TEXT_DURATION
            )
            damage_text = self.damage_font.render(
                f"-{self.damage_amount}",
                True,
                "#f2d27b",
            )
            text_rectangle = damage_text.get_rect(
                midbottom=(
                    rectangle.centerx,
                    rectangle.top - 7 - round(progress * 12),
                )
            )
            surface.blit(damage_text, text_rectangle)
