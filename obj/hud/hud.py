"""Visual HUD with 10 numbered slots (1–0) and keyboard highlight.

Draws the HUD panel and belt slots on screen.  Pressing keys 1–0 highlights
the corresponding slot visually.  No gameplay state is touched — this is
design-only.
"""

from pathlib import Path

import pygame

DIABLO_FONT_PATH = Path(__file__).resolve().parents[2] / "font/diablo.ttf"

# Constants main.py imports directly (crafting, fonts, icons, capacity).
CRAFTING_RECIPES = {
    "healing_potion": {
        "name": "Healing Potion",
        "ingredients": (("Spinach", 1), ("Logs", 1)),
        "effect": "Restores 35 health",
    },
    "mana_potion": {
        "name": "Mana Potion",
        "ingredients": (("Spinach Seeds", 1), ("Sapling", 1)),
        "effect": "Restores 35 mana",
    },
}

WATERING_CAN_CAPACITY = 5

HOE_ICON_PATH = Path(__file__).resolve().parents[2] / "assets/HUD/hoe.png"
AXE_ICON_PATH = Path(__file__).resolve().parents[2] / "assets/HUD/axe.png"
PICKAXE_ICON_PATH = Path(__file__).resolve().parents[2] / "assets/HUD/pickaxe.png"
WATERED_CAN_ICON_PATH = (
    Path(__file__).resolve().parents[2] / "assets/HUD/watered can.png"
)
EMPTY_CAN_ICON_PATH = (
    Path(__file__).resolve().parents[2] / "assets/HUD/watering can.png"
)
CABBAGE_SEED_ICON_PATH = (
    Path(__file__).resolve().parents[2] / "assets/HUD/cabbage.jpeg"
)
DATE_IMAGE_PATH = Path(__file__).resolve().parents[2] / "assets/HUD/date.png"

TEXT_COLOR = (224, 210, 182)
GOLD_COLOR = (206, 170, 104)
PANEL_BG = (18, 14, 11, 246)
PANEL_EDGE = (122, 98, 58)
PANEL_INNER_EDGE = (66, 52, 32)

# HUD panel geometry.
HUD_PANEL_PATH = (
    Path(__file__).resolve().parents[2] / "assets/HUD/hud_slot_panel.png"
)
HUD_PANEL_SIZE = (642, 130)

# Slot layout: 10 slots (1-9, 0) across the top of the panel.
SLOT_SIZE = (44, 44)
SLOT_PITCH = 60
SLOT_ORIGIN_X = 50
SLOT_ORIGIN_Y = 28

# Key -> slot index mapping (K_1..K_9 -> 0..8, K_0 -> 9).
KEY_TO_SLOT = {
    pygame.K_1: 0,
    pygame.K_2: 1,
    pygame.K_3: 2,
    pygame.K_4: 3,
    pygame.K_5: 4,
    pygame.K_6: 5,
    pygame.K_7: 6,
    pygame.K_8: 7,
    pygame.K_9: 8,
    pygame.K_0: 9,
}

# Slot number label for each index (index 8 -> 9, index 9 -> 0).
SLOT_LABELS = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "0")

# Texture sheet that holds the 10 numbered item-slot faces (top row).
SLOT_TEXTURE_PATH = (
    Path(__file__).resolve().parents[2] / "assets" / "HUD" / "slot.png"
)
# Per-slot textures cut from the sheet above (one per numbered slot).
SLOT_IMAGE_PATHS = tuple(
    Path(__file__).resolve().parents[2] / "assets" / "HUD" / f"slot{label}.png"
    for label in SLOT_LABELS
)
SLOT_HIGHLIGHT_IMAGE_PATHS = tuple(
    Path(__file__).resolve().parents[2] / "assets" / "HUD" / f"slot{label}_selected.png"
    for label in SLOT_LABELS
)


class _ChestPanelStub:
    is_open = False


class Hud:
    """Visual-only HUD with 10 keyboard-highlightable slots."""

    def __init__(self, screen):
        self.screen = screen
        self.scale = 1.0
        self.time_info = None
        self.panel_key = None
        self.quit_requested = False
        self.inventory = []
        self.potion_icons = {}
        self.chest_panel = _ChestPanelStub()

        # Which slot index is currently highlighted (None = none).
        self.highlighted_slot = None

        # Base panel with all 10 empty slots baked in.
        try:
            self.panel = pygame.image.load(str(HUD_PANEL_PATH)).convert_alpha()
        except (pygame.error, FileNotFoundError, OSError):
            self.panel = pygame.Surface(HUD_PANEL_SIZE, pygame.SRCALPHA)
            self.panel.fill((0, 0, 0, 0))
        self.rect = self.panel.get_rect()

        # Per-slot textures taken from slot.png / slot_<n>.png so each item
        # slot can be drawn from the texture instead of the baked panel.
        self.slot_texture = None
        try:
            self.slot_texture = pygame.image.load(
                str(SLOT_TEXTURE_PATH)
            ).convert_alpha()
        except (pygame.error, FileNotFoundError, OSError):
            self.slot_texture = None

        # Crop the top row of slot.png into one face per numbered slot.
        self.slot_sheet_images = [None] * 10
        if self.slot_texture is not None:
            sheet = self.slot_texture
            for index in range(10):
                try:
                    face = sheet.subsurface(
                        pygame.Rect(index * 131, 0, 119, 118)
                    ).copy()
                    self.slot_sheet_images[index] = face
                except (ValueError, pygame.error):
                    self.slot_sheet_images[index] = None

        # Prefer the dedicated per-slot textures where they exist.
        self.slot_images = [None] * 10
        self.slot_highlight_images = [None] * 10
        for index in range(10):
            try:
                self.slot_images[index] = pygame.image.load(
                    str(SLOT_IMAGE_PATHS[index])
                ).convert_alpha()
            except (pygame.error, FileNotFoundError, OSError):
                # Fall back to the matching face cut from slot.png.
                self.slot_images[index] = self.slot_sheet_images[index]
            try:
                self.slot_highlight_images[index] = pygame.image.load(
                    str(SLOT_HIGHLIGHT_IMAGE_PATHS[index])
                ).convert_alpha()
            except (pygame.error, FileNotFoundError, OSError):
                self.slot_highlight_images[index] = None

        # Aliases used by different callers / tests.
        self.slot_textures = self.slot_images
        self.item_slot_images = self.slot_images
        self.item_slots_images = self.slot_images
        self.slot_faces = self.slot_images

    # ------------------------------------------------------------------
    # Keyboard input — sets the highlighted slot visually.
    # ------------------------------------------------------------------
    def handle_key(self, key):
        """Called when a key is pressed.  Returns True if a slot was set."""
        if key in KEY_TO_SLOT:
            self.highlighted_slot = KEY_TO_SLOT[key]
            return True
        return False

    def clear_highlight(self):
        self.highlighted_slot = None

    # ------------------------------------------------------------------
    # No-op state — nothing affects gameplay.
    # ------------------------------------------------------------------
    def add_message(self, text):
        pass

    def add_to_inventory(self, item):
        return item

    def _add_to_inventory(self, item):
        pass

    def open_chest(self, items):
        pass

    def open_crafting_station(self, callback):
        pass

    def has_items(self, ingredients):
        return False

    def consume_items(self, ingredients):
        return False

    def consume_selected_item(self):
        pass

    def selected_item(self):
        return None

    # ------------------------------------------------------------------
    # Input — never intercepts or blocks game input.
    # ------------------------------------------------------------------
    def handle_event(self, event):
        return False

    def is_modal(self):
        return False

    def is_over_ui(self, position):
        return False

    def update(self, delta_seconds):
        pass

    # ------------------------------------------------------------------
    # Drawing — visuals only.
    # ------------------------------------------------------------------
    def draw(self, screen, player, world, scene):
        self.place(screen)
        screen.blit(self.panel, self.rect)
        # Draw each item slot from its texture.  If this slot is highlighted,
        # use its selected variant; otherwise use the regular slot face.
        for index in range(10):
            face = self.slot_highlight_images[index] \
                if self.highlighted_slot == index else self.slot_images[index]
            if face is None:
                continue
            try:
                scaled = pygame.transform.smoothscale(
                    face,
                    (
                        max(1, round(SLOT_SIZE[0] * self.scale)),
                        max(1, round(SLOT_SIZE[1] * self.scale)),
                    ),
                )
            except (pygame.error, ValueError):
                scaled = face
            slot_rect = pygame.Rect(
                self.rect.left
                + round((SLOT_ORIGIN_X + index * SLOT_PITCH) * self.scale),
                self.rect.top + round(SLOT_ORIGIN_Y * self.scale),
                round(SLOT_SIZE[0] * self.scale),
                round(SLOT_SIZE[1] * self.scale),
            )
            screen.blit(scaled, slot_rect.topleft)

    def place(self, screen):
        self.rect.midbottom = (screen.get_width() // 2, screen.get_height())
