"""The loot window that opens when the cottage chest is clicked.

assets/HUD/chest_inventory.jpeg is concept art for two windows side by side:
an open chest on the left and an equipment inventory on the right. Only the
chest window is used. The left panel is cropped out of the sheet, scaled to fit
above the HUD, and the painted 10 x 4 item grid, the TAKE ALL / CLOSE buttons
and the corner X are mapped back onto that scaled art as clickable rectangles.
"""

from pathlib import Path

import pygame


SHEET_PATH = (
    Path(__file__).resolve().parents[2]
    / "assets/HUD/chest_inventory.jpeg"
)
# The left window of the two-panel concept sheet, in sheet pixels.
PANEL_CROP = pygame.Rect(0, 0, 512, 742)
# Painted item grid and buttons, relative to the crop.
GRID_RECT = pygame.Rect(40, 465, 412, 165)
GRID_COLUMNS = 10
GRID_ROWS = 4
TAKE_ALL_RECT = pygame.Rect(80, 658, 148, 36)
CLOSE_RECT = pygame.Rect(260, 658, 150, 36)
CLOSE_X_RECT = pygame.Rect(450, 4, 44, 38)
# Wide painted frames around the loot card art.
LOOT_CARD_CROP = pygame.Rect(18, 18, 988, 988)

MAX_SCALE = 0.86
TEXT_COLOR = (224, 210, 182)
DIM_TEXT_COLOR = (150, 136, 112)
HOVER_COLOR = (255, 226, 150, 54)

BUTTONS = (
    ("take_all", TAKE_ALL_RECT),
    ("close", CLOSE_RECT),
    ("close_x", CLOSE_X_RECT),
)

_icon_cache = {}


def loot_icon(path):
    """Load a loot card image, trimmed to the art inside its painted frame.

    Already-loaded surfaces (for example belt items carried back into the
    pack) are returned unchanged so callers do not have to track whether an
    item's icon is a path or a surface.
    """
    if isinstance(path, pygame.Surface):
        return path
    icon = _icon_cache.get(path)
    if icon is not None:
        return icon
    card = pygame.image.load(
        str(Path(__file__).resolve().parents[2] / path)
    ).convert_alpha()
    # Full 1024 px concept cards carry a painted frame; trimmed art does not.
    if (
        card.get_width() > LOOT_CARD_CROP.right
        and card.get_height() > LOOT_CARD_CROP.bottom
    ):
        card = card.subsurface(LOOT_CARD_CROP.clip(card.get_rect())).copy()
    _icon_cache[path] = card
    return card


class ChestPanel:
    """The chest window and the loot still inside it."""

    def __init__(self):
        sheet = pygame.image.load(str(SHEET_PATH))
        if pygame.display.get_surface() is not None:
            sheet = sheet.convert()
        self.panel = sheet.subsurface(PANEL_CROP).copy()
        self.is_open = False
        self.items = []
        self.hovered_button = None
        self.hovered_cell = None
        self.drag_index = None
        self.drag_item = None
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.scale = 1.0
        self._scaled_panel = None
        self._icon_cache = {}

    # ------------------------------------------------------------------
    # State
    # ------------------------------------------------------------------
    def open(self, items):
        """Show the window, keeping any loot left from an earlier visit."""
        if not self.items:
            self.items = [
                dict(item) for item in items if item.get("count", 0) > 0
            ]
        self.is_open = True
        self.hovered_button = None
        self.cancel_drag()

    def close(self):
        self.is_open = False
        self.hovered_button = None
        self.hovered_cell = None
        self.cancel_drag()

    def take_all(self):
        taken = self.items
        self.items = []
        self.hovered_cell = None
        self.cancel_drag()
        return taken

    def begin_drag(self, index):
        """Remember an item picked up from a grid cell."""
        if 0 <= index < len(self.items):
            self.drag_index = index
            self.drag_item = self.items[index]
            self.hovered_cell = None

    def cancel_drag(self):
        self.drag_index = None
        self.drag_item = None

    def take_item(self, index):
        """Remove one item from the chest and return it, or None."""
        if not 0 <= index < len(self.items):
            return None
        item = self.items.pop(index)
        self.hovered_cell = None
        self.cancel_drag()
        return item

    def item_count(self):
        return sum(item.get("count", 1) for item in self.items)

    # ------------------------------------------------------------------
    # Geometry
    # ------------------------------------------------------------------
    def layout(self, screen, hud_height):
        """Fit the window above the HUD and scale it into place."""
        available_height = max(120, screen.get_height() - hud_height - 20)
        available_width = max(120, screen.get_width() - 20)
        scale = min(
            available_height / self.panel.get_height(),
            available_width / self.panel.get_width(),
            MAX_SCALE,
        )
        width = max(1, round(self.panel.get_width() * scale))
        height = max(1, round(self.panel.get_height() * scale))
        self.rect = pygame.Rect(0, 0, width, height)
        self.rect.centerx = screen.get_width() // 2
        self.rect.bottom = screen.get_height() - hud_height - 8
        if scale != self.scale or self._scaled_panel is None:
            self.scale = scale
            self._scaled_panel = pygame.transform.smoothscale(
                self.panel,
                (width, height),
            )

    def _scaled_rect(self, rect):
        return pygame.Rect(
            self.rect.left + round(rect.x * self.scale),
            self.rect.top + round(rect.y * self.scale),
            max(1, round(rect.width * self.scale)),
            max(1, round(rect.height * self.scale)),
        )

    def button_at(self, position):
        if not self.is_open or not self.rect.collidepoint(position):
            return None
        for action, rect in BUTTONS:
            if self._scaled_rect(rect).collidepoint(position):
                return action
        return None

    def cell_at(self, position):
        """Index of the loot cell under the cursor, or None."""
        if not self.is_open or not self._scaled_rect(GRID_RECT).collidepoint(
            position
        ):
            return None
        for index in range(len(self.items[: GRID_COLUMNS * GRID_ROWS])):
            if self.cell_rect(index).collidepoint(position):
                return index
        return None

    def cell_rect(self, index):
        column = index % GRID_COLUMNS
        row = index // GRID_COLUMNS
        cell_width = GRID_RECT.width / GRID_COLUMNS
        cell_height = GRID_RECT.height / GRID_ROWS
        return self._scaled_rect(
            pygame.Rect(
                round(GRID_RECT.left + column * cell_width),
                round(GRID_RECT.top + row * cell_height),
                round(cell_width),
                round(cell_height),
            )
        )

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def draw(self, screen, hud_height, label_font, count_font):
        if not self.is_open:
            return
        self.layout(screen, hud_height)
        screen.blit(self._scaled_panel, self.rect)
        for index, item in enumerate(self.items[: GRID_COLUMNS * GRID_ROWS]):
            if index == self.hovered_cell:
                hover = self.cell_rect(index)
                overlay = pygame.Surface(hover.size, pygame.SRCALPHA)
                overlay.fill(HOVER_COLOR)
                screen.blit(overlay, hover.topleft)
            self._draw_item(screen, index, item, count_font)
        if not self.items:
            note = label_font.render("The chest is empty.", True, DIM_TEXT_COLOR)
            screen.blit(note, note.get_rect(center=self._scaled_rect(GRID_RECT).center))
        for action, rect in BUTTONS:
            if action == self.hovered_button:
                hover = self._scaled_rect(rect)
                overlay = pygame.Surface(hover.size, pygame.SRCALPHA)
                overlay.fill(HOVER_COLOR)
                screen.blit(overlay, hover.topleft)
        if self.drag_item is not None:
            self._draw_dragged_item(screen)

    def _draw_dragged_item(self, screen):
        """Paint the picked-up item under the cursor while dragging."""
        icon_path = self.drag_item.get("icon")
        if icon_path is None:
            return
        cell = self.cell_rect(0)
        icon = self._fitted_icon(icon_path, cell)
        ghost = icon.copy()
        ghost.set_alpha(190)
        screen.blit(ghost, ghost.get_rect(center=pygame.mouse.get_pos()))

    def _draw_item(self, screen, index, item, count_font):
        cell = self.cell_rect(index)
        count = item.get("count", 1)
        label = None
        if count > 1:
            label = count_font.render(str(count), True, TEXT_COLOR)
        icon = item.get("icon")
        if icon is not None:
            # Keep the icon and its count in separate parts of the cell so the
            # number never paints over the item art.
            icon_cell = cell
            if label is not None:
                icon_cell = pygame.Rect(
                    cell.left,
                    cell.top,
                    max(1, cell.width - label.get_width() - round(2 * self.scale)),
                    cell.height,
                )
            surface = self._fitted_icon(icon, icon_cell)
            screen.blit(surface, surface.get_rect(center=icon_cell.center))
        if label is not None:
            shadow = count_font.render(str(count), True, (12, 9, 7))
            position = (
                cell.right - label.get_width(),
                cell.centery - label.get_height() // 2,
            )
            screen.blit(shadow, (position[0] + 1, position[1] + 1))
            screen.blit(label, position)

    def _fitted_icon(self, path, cell):
        max_width = max(1, cell.width - round(4 * self.scale))
        max_height = max(1, cell.height - round(4 * self.scale))
        cache_key = path if isinstance(path, (str, Path)) else id(path)
        key = (cache_key, max_width, max_height)
        if key not in self._icon_cache:
            icon = loot_icon(path)
            width, height = icon.get_size()
            factor = min(max_width / width, max_height / height)
            self._icon_cache[key] = pygame.transform.smoothscale(
                icon,
                (max(1, round(width * factor)), max(1, round(height * factor))),
            )
        return self._icon_cache[key]
