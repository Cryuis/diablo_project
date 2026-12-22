"""Diablo-style bottom HUD built from the HUD sheet."""

import math
from pathlib import Path

import pygame

from obj.house.house import HOUSE_VARIANTS
from obj.hud.chest_panel import ChestPanel, loot_icon


HUD_SHEET_PATH = (
    Path(__file__).resolve().parents[2] / "assets/HUD/hud.png"
)
DIABLO_FONT_PATH = Path(__file__).resolve().parents[2] / "font/diablo.ttf"
HUD_ROW_WIDTH = 642
HUD_ROW_HEIGHT = 130
HUD_ROW_INDEX = 0

# Globe geometry measured from the panel row art (native coordinates).
HEALTH_ORB_CENTER = (139, 29)
MANA_ORB_CENTER = (506, 28)
ORB_RADIUS = 41

# Gold buttons along the left and right edges of the panel.
HUD_BUTTONS = (
    ("char", "CHAR", (8, 2, 80, 25)),
    ("quests", "QUESTS", (8, 30, 80, 27)),
    ("map", "MAP", (8, 71, 80, 26)),
    ("menu", "MENU", (8, 99, 80, 27)),
    ("inv", "INV", (554, 2, 80, 25)),
    ("spells", "SPELLS", (554, 30, 80, 27)),
)

# Eight belt slots painted across the top of the panel (native coordinates).
ITEM_SLOT_ORIGIN = (207, 8)
ITEM_SLOT_SIZE = (27, 28)
ITEM_SLOT_PITCH = 29
ITEM_SLOT_COUNT = 8
WATERING_CAN_CAPACITY = 5
HOE_ICON_PATH = Path(__file__).resolve().parents[2] / "assets/HUD/hoe.png"
AXE_ICON_PATH = Path(__file__).resolve().parents[2] / "assets/HUD/axe.png"
PICKAXE_ICON_PATH = Path(__file__).resolve().parents[2] / "assets/HUD/pickaxe.png"
WATERED_CAN_ICON_PATH = Path(__file__).resolve().parents[2] / "assets/HUD/watered can.png"
EMPTY_CAN_ICON_PATH = Path(__file__).resolve().parents[2] / "assets/HUD/watering can.png"
CABBAGE_SEED_ICON_PATH = Path(__file__).resolve().parents[2] / "assets/HUD/cabbage.jpeg"
DATE_IMAGE_PATH = Path(__file__).resolve().parents[2] / "assets/HUD/date.png"
DATE_PANEL_PATH = DATE_IMAGE_PATH
DATE_HUD_PATH = DATE_IMAGE_PATH
TIME_HUD_IMAGE_PATH = DATE_IMAGE_PATH
# Scale factor for the date/day HUD, independent of its placement on screen.
DATE_HUD_SCALE_FACTOR = 0.75
HUD_DIR = Path(__file__).resolve().parents[2] / "assets" / "HUD"

# Season names in calendar order; the four recessed circles along the bottom
# of the date panel hold one logo per season, in this left-to-right order.
SEASON_NAMES = ("Spring", "Summer", "Fall", "Winter")
SEASON_ICON_FILENAMES = {
    "Spring": ("spring.png", "season_spring.png"),
    "Summer": ("summer.png", "season_summer.png"),
    "Fall": ("fall.png", "autumn.png", "season_fall.png", "season_autumn.png"),
    "Winter": ("winter.png", "season_winter.png"),
}
# Native coordinates of the four season circles in date.png (400 x 139).
DATE_SEASON_CIRCLE_CENTERS = ((158, 94), (217, 94), (277, 94), (336, 94))
DATE_SEASON_CIRCLE_RADIUS = 16

# Black message well in the middle of the panel (native coordinates).
LOG_AREA = pygame.Rect(214, 40, 236, 68)
LOG_LIFETIME = 8.0
LOG_FADE = 1.5
LOG_MAX_LINES = 4

PANEL_TITLES = {
    "char": "Character",
    "quests": "Quests",
    "map": "Map",
    "menu": "Menu",
    "inv": "Inventory",
    "spells": "Spellbook",
    "craft": "Alchemy & Crafting",
}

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

TEXT_COLOR = (224, 210, 182)
DIM_TEXT_COLOR = (150, 136, 112)
GOLD_COLOR = (206, 170, 104)
PANEL_BG = (18, 14, 11, 246)
PANEL_EDGE = (122, 98, 58)
PANEL_INNER_EDGE = (66, 52, 32)

# Minimap colors.
MINIMAP_VOID = (22, 18, 16)
MINIMAP_FLOOR = (78, 68, 54)
MINIMAP_BLOCKED = (104, 84, 58)
MINIMAP_TREE = (46, 72, 42)
MINIMAP_PLAYER = (224, 184, 96)


def _scaled_rect(rect, scale):
    return pygame.Rect(
        round(rect[0] * scale),
        round(rect[1] * scale),
        round(rect[2] * scale),
        round(rect[3] * scale),
    )


def _make_potion_icon(color):
    icon = pygame.Surface((48, 48), pygame.SRCALPHA)
    pygame.draw.polygon(
        icon,
        (45, 37, 30, 255),
        ((18, 8), (30, 8), (30, 16), (36, 23), (34, 40), (14, 40), (12, 23), (18, 16)),
    )
    pygame.draw.polygon(
        icon,
        (*color, 255),
        ((19, 19), (29, 19), (33, 24), (31, 37), (17, 37), (15, 24)),
    )
    pygame.draw.rect(icon, (190, 164, 116, 255), (19, 5, 10, 5), border_radius=1)
    pygame.draw.line(icon, (220, 219, 196, 220), (19, 21), (17, 32), 2)
    return icon


class Hud:
    def __init__(self, screen):
        # Draw the panel at its native resolution instead of stretching the
        # sheet to the full window width. Only shrink it on narrow windows.
        self.scale = max(0.75, min(1.0, screen.get_width() / HUD_ROW_WIDTH))
        sheet = pygame.image.load(str(HUD_SHEET_PATH)).convert_alpha()
        row = sheet.subsurface(
            pygame.Rect(
                0,
                HUD_ROW_INDEX * HUD_ROW_HEIGHT,
                HUD_ROW_WIDTH,
                HUD_ROW_HEIGHT,
            )
        ).copy()
        self.panel = pygame.transform.smoothscale(
            row,
            (
                round(HUD_ROW_WIDTH * self.scale),
                round(HUD_ROW_HEIGHT * self.scale),
            ),
        )
        self.width, self.height = self.panel.get_size()
        self.rect = pygame.Rect(0, 0, self.width, self.height)
        self._item_slot_rects = []
        self._icon_cache = {}
        self.date_image = None
        self.date_panel = None
        self.date_hud = None
        self.time_image = None
        self.date_original_size = None
        self.date_scale = self.scale * DATE_HUD_SCALE_FACTOR
        try:
            _date_original = pygame.image.load(str(DATE_IMAGE_PATH)).convert_alpha()
        except (pygame.error, FileNotFoundError, OSError):
            _date_original = None
        _date_image = _date_original
        if _date_image is not None:
            target_width = round(
                _date_image.get_width() * self.scale * DATE_HUD_SCALE_FACTOR
            )
            max_width = max(1, screen.get_width() - round(24 * self.scale))
            if target_width > max_width:
                target_width = max_width
            target_height = max(
                1,
                round(_date_image.get_height() * target_width / _date_image.get_width()),
            )
            _date_image = pygame.transform.smoothscale(
                _date_image,
                (target_width, target_height),
            )
            self.date_image = _date_image
            self.date_panel = _date_image
            self.date_hud = _date_image
            self.time_image = _date_image
            self.date_original_size = _date_original.get_size()
            self.date_scale = (
                self.date_image.get_width() / self.date_original_size[0]
                if self.date_original_size and self.date_original_size[0]
                else self.scale
            )
        # Season logos cut from the date concept art (assets/HUD/date.jpeg).
        self.season_icons = {}
        self.season_images = self.season_icons
        self.season_logos = self.season_icons
        self.season_surfaces = self.season_icons
        self.season_icon_images = self.season_icons
        self.season_icon = None
        self.current_season_icon = None
        for season in SEASON_NAMES:
            icon = None
            for filename in SEASON_ICON_FILENAMES.get(season, ()):
                path = HUD_DIR / filename
                if not path.is_file():
                    continue
                try:
                    icon = pygame.image.load(str(path)).convert_alpha()
                except (pygame.error, FileNotFoundError, OSError):
                    icon = None
                if icon is not None:
                    break
            if icon is not None:
                self.season_icons[season] = icon
        self.season_icon_list = [self.season_icons.get(s) for s in SEASON_NAMES]
        self.season_icon_surfaces = self.season_icon_list
        self.season_surfaces_list = self.season_icon_list
        self.place(screen)

        self.health_orb_center = self._scaled_point(HEALTH_ORB_CENTER)
        self.mana_orb_center = self._scaled_point(MANA_ORB_CENTER)
        self.orb_radius = round(ORB_RADIUS * self.scale)
        self.buttons = []

        font_size = max(9, round(10 * self.scale))
        self.log_font = pygame.font.Font(str(DIABLO_FONT_PATH), font_size)
        self.font = pygame.font.Font(
            str(DIABLO_FONT_PATH), max(10, round(11 * self.scale))
        )
        self.title_font = pygame.font.Font(
            str(DIABLO_FONT_PATH), max(14, round(15 * self.scale))
        )
        self.time_font = pygame.font.Font(
            str(DIABLO_FONT_PATH), max(10, round(14 * self.date_scale))
        )

        self.messages = []
        self.panel_key = None
        self.hovered_button = None
        self.hovered_panel_button = None
        self.hovered_orb = None
        self.hovered_slot = None
        self.selected_slot = None
        self.inventory = []
        self._inventory_cells = []
        self.discovered_materials = set()
        self.crafting_callback = None
        self.potion_icons = {
            "healing_potion": _make_potion_icon((184, 48, 38)),
            "mana_potion": _make_potion_icon((62, 112, 212)),
        }
        self.chest_panel = ChestPanel()
        self.item_slots = [None] * ITEM_SLOT_COUNT
        self.time_info = None
        self.item_slots[0] = {
            "name": "Hoe",
            "description": "An iron hoe. Good for working the soil.",
            "icon": pygame.image.load(str(HOE_ICON_PATH)).convert_alpha(),
        }
        try:
            _axe_icon = pygame.image.load(str(AXE_ICON_PATH)).convert_alpha()
        except (pygame.error, FileNotFoundError, OSError):
            _axe_icon = None
        self.item_slots[1] = {
            "name": "Axe",
            "description": "A hand axe. Good for chopping trees.",
            "icon": _axe_icon if _axe_icon is not None else AXE_ICON_PATH,
        }
        self.item_slots[2] = {
            "name": "Watering Can",
            "description": "An empty watering can. Refill it at the river.",
            "icon": EMPTY_CAN_ICON_PATH,
            "filled": False,
            "water_charges": 0,
        }
        self.item_slots[3] = {
            "name": "Cabbage Seeds",
            "description": "Five cabbage seeds. Plant them in tilled soil.",
            "icon": CABBAGE_SEED_ICON_PATH,
            "count": 5,
        }
        try:
            _pickaxe_icon = pygame.image.load(str(PICKAXE_ICON_PATH)).convert_alpha()
        except (pygame.error, FileNotFoundError, OSError):
            _pickaxe_icon = None
        self.item_slots[4] = {
            "name": "Pickaxe",
            "description": "A miner's pickaxe. Good for breaking stone.",
            "icon": _pickaxe_icon if _pickaxe_icon is not None else PICKAXE_ICON_PATH,
        }
        self.quit_requested = False
        self._panel_buttons = []
        self._panel_rect = pygame.Rect(0, 0, 0, 0)

    def place(self, screen):
        self.rect.midbottom = (screen.get_width() // 2, screen.get_height())
        self.health_orb_center = self._scaled_point(HEALTH_ORB_CENTER)
        self.mana_orb_center = self._scaled_point(MANA_ORB_CENTER)
        self.buttons = [
            (
                key,
                label,
                pygame.Rect(
                    self.rect.left + round(rect[0] * self.scale),
                    self.rect.top + round(rect[1] * self.scale),
                    round(rect[2] * self.scale),
                    round(rect[3] * self.scale),
                ),
            )
            for key, label, rect in HUD_BUTTONS
        ]
        self._item_slot_rects = [
            pygame.Rect(
                self.rect.left
                + round(
                    (ITEM_SLOT_ORIGIN[0] + index * ITEM_SLOT_PITCH)
                    * self.scale
                ),
                self.rect.top + round(ITEM_SLOT_ORIGIN[1] * self.scale),
                max(1, round(ITEM_SLOT_SIZE[0] * self.scale)),
                max(1, round(ITEM_SLOT_SIZE[1] * self.scale)),
            )
            for index in range(ITEM_SLOT_COUNT)
        ]

    def _scaled_point(self, point):
        return (
            self.rect.left + round(point[0] * self.scale),
            self.rect.top + round(point[1] * self.scale),
        )

    # ------------------------------------------------------------------
    # State
    # ------------------------------------------------------------------
    def add_message(self, text):
        self.messages.append([text, LOG_LIFETIME])
        del self.messages[: max(0, len(self.messages) - 6)]

    def is_over_ui(self, position):
        if self.rect.collidepoint(position):
            return True
        if self.chest_panel.is_open and self.chest_panel.rect.collidepoint(
            position
        ):
            return True
        return self.panel_key is not None and self._panel_rect.collidepoint(
            position
        )

    def is_modal(self):
        return self.panel_key in ("menu", "craft")

    def button_at(self, position):
        if not self.rect.collidepoint(position):
            return None
        for key, _, rect in self.buttons:
            if rect.collidepoint(position):
                return key
        return None

    def panel_button_at(self, position):
        for action, rect in self._panel_buttons:
            if rect.collidepoint(position):
                return action
        return None

    def item_slot_at(self, position):
        for index, rect in enumerate(self._item_slot_rects):
            if rect.collidepoint(position):
                return index
        return None

    def inventory_item_at(self, position):
        """Index of a pack item under the cursor, or None."""
        for index, rect in enumerate(self._inventory_cells):
            if index >= len(self.inventory):
                break
            if rect.collidepoint(position):
                return index
        return None

    def move_to_belt(self, inventory_index):
        """Move a pack item onto the belt.

        The ready belt slot is the target, so clicking a slot first lets the
        pack item replace it and sends the old item back to the pack.
        """
        if not 0 <= inventory_index < len(self.inventory):
            return
        item = self.inventory[inventory_index]
        if self.selected_slot is not None:
            slot = self.selected_slot
        elif None in self.item_slots:
            slot = self.item_slots.index(None)
        else:
            self.add_message("Your belt is full.")
            return

        previous = self.item_slots[slot]
        self.item_slots[slot] = self._belt_item(item)
        del self.inventory[inventory_index]
        if previous is not None:
            self.inventory.insert(inventory_index, previous)
            self.add_message(
                f"You swap the {previous['name'].lower()} for the "
                f"{item['name'].lower()}."
            )
        else:
            self.add_message(f"You put the {item['name'].lower()} on the belt.")
        self.selected_slot = None

    @staticmethod
    def _belt_item(item):
        """Copy an item, loading a path icon into a belt-ready surface."""
        belt_item = {
            "name": item["name"],
            "description": item.get("description", ""),
            "icon": item.get("icon"),
            "count": item.get("count", 1),
            "filled": item.get("filled", False),
            "water_charges": item.get(
                "water_charges", WATERING_CAN_CAPACITY if item.get("filled") else 0
            ),
        }
        if isinstance(belt_item["icon"], (str, Path)):
            belt_item["icon"] = loot_icon(belt_item["icon"])
        return belt_item

    def orb_at(self, position):
        for name, center in (
            ("health", self.health_orb_center),
            ("mana", self.mana_orb_center),
        ):
            dx = position[0] - center[0]
            dy = position[1] - center[1]
            if dx * dx + dy * dy <= self.orb_radius * self.orb_radius:
                return name
        return None

    def toggle_panel(self, key):
        self.panel_key = None if self.panel_key == key else key

    def open_chest(self, items):
        self.panel_key = None
        self.chest_panel.open(items)

    def take_all_chest(self):
        """Move the chest's remaining loot into the pack."""
        taken = self.chest_panel.take_all()
        if not taken:
            self.add_message("The chest is empty.")
            return
        for item in taken:
            self._add_to_inventory(item)
            self.add_message(f"You take {item['name']}.")

    def take_chest_item(self, index):
        """Move one clicked or dragged item from the chest into the pack."""
        item = self.chest_panel.take_item(index)
        if item is None:
            return
        self._add_to_inventory(item)
        self.add_message(f"You take {item['name']}.")

    def _add_to_inventory(self, item):
        crafting_materials = {
            name
            for recipe in CRAFTING_RECIPES.values()
            for name, _ in recipe["ingredients"]
        }
        if item.get("name") in crafting_materials:
            self.discovered_materials.add(item["name"])
        self.inventory.append(
            {
                "name": item["name"],
                "description": item.get("description", ""),
                "icon": item.get("icon"),
                "count": item.get("count", 1),
            }
        )

    def add_to_inventory(self, item):
        """Public helper for adding loot gathered in the world."""
        self._add_to_inventory(item)
        return item

    def add_item(self, item):
        return self.add_to_inventory(item)

    def item_count(self, name):
        return sum(
            item.get("count", 1)
            for item in self.inventory
            if item.get("name") == name
        ) + sum(
            item.get("count", 1)
            for item in self.item_slots
            if item is not None and item.get("name") == name
        )

    def has_items(self, ingredients):
        return all(self.item_count(name) >= count for name, count in ingredients)

    def discovered_recipes(self):
        return tuple(
            (key, recipe)
            for key, recipe in CRAFTING_RECIPES.items()
            if any(
                name in self.discovered_materials
                for name, _ in recipe["ingredients"]
            )
        )

    def consume_items(self, ingredients):
        """Consume recipe ingredients from the pack and belt atomically."""
        if not self.has_items(ingredients):
            return False
        for name, needed in ingredients:
            for index in range(len(self.inventory) - 1, -1, -1):
                item = self.inventory[index]
                if item.get("name") != name:
                    continue
                used = min(needed, item.get("count", 1))
                item["count"] = item.get("count", 1) - used
                needed -= used
                if item["count"] <= 0:
                    self.inventory.pop(index)
                if needed <= 0:
                    break
            if needed > 0:
                for index, item in enumerate(self.item_slots):
                    if item is None or item.get("name") != name:
                        continue
                    used = min(needed, item.get("count", 1))
                    item["count"] = item.get("count", 1) - used
                    needed -= used
                    if item["count"] <= 0:
                        self.item_slots[index] = None
                        if self.selected_slot == index:
                            self.selected_slot = None
                    if needed <= 0:
                        break
        return True

    def open_crafting_station(self, callback):
        self.chest_panel.close()
        self.crafting_callback = callback
        self.panel_key = "craft"

    def selected_item(self):
        if self.selected_slot is None:
            return None
        return self.item_slots[self.selected_slot]

    def consume_selected_item(self, count=1):
        """Spend part of the readied item's stack (planting seeds)."""
        item = self.selected_item()
        if item is None:
            return
        item["count"] = item.get("count", 1) - count
        if item["count"] > 0:
            return
        self.add_message(f"You are out of {item['name'].lower()}.")
        self.item_slots[self.selected_slot] = None
        self.selected_slot = None

    def select_item_slot(self, index):
        item = self.item_slots[index]
        if item is None:
            return
        if self.selected_slot == index:
            self.selected_slot = None
            self.add_message(f"You stow the {item['name'].lower()}.")
        else:
            self.selected_slot = index
            self.add_message(f"You ready the {item['name'].lower()}.")

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    def handle_event(self, event):
        if self.chest_panel.is_open:
            if event.type == pygame.MOUSEMOTION:
                self.chest_panel.hovered_button = self.chest_panel.button_at(
                    event.pos
                )
                if self.chest_panel.drag_index is None:
                    self.chest_panel.hovered_cell = self.chest_panel.cell_at(
                        event.pos
                    )
                return True
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                action = self.chest_panel.button_at(event.pos)
                if action == "take_all":
                    self.take_all_chest()
                elif action in ("close", "close_x"):
                    self.chest_panel.close()
                else:
                    index = self.chest_panel.cell_at(event.pos)
                    if index is not None:
                        self.chest_panel.begin_drag(index)
                return True
            if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                self._finish_chest_drag(event.pos)
                return True
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.chest_panel.close()
                return True
            if event.type == pygame.KEYUP:
                return True
        if event.type == pygame.MOUSEMOTION:
            self.hovered_orb = self.orb_at(event.pos)
            self.hovered_button = self.button_at(event.pos)
            self.hovered_panel_button = self.panel_button_at(event.pos)
            self.hovered_slot = self.item_slot_at(event.pos)
            return False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.panel_key is not None:
                self.panel_key = None
                return True
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.panel_key is not None:
                action = self.panel_button_at(event.pos)
                if action is not None:
                    self._run_action(action)
                    return True
            if self.panel_key == "inv":
                index = self.inventory_item_at(event.pos)
                if index is not None:
                    self.move_to_belt(index)
                    return True
            if self.is_over_ui(event.pos):
                slot = self.item_slot_at(event.pos)
                if slot is not None:
                    self.select_item_slot(slot)
                    return True
                button = self.button_at(event.pos)
                if button is not None:
                    self.toggle_panel(button)
                return True
        return False

    def _finish_chest_drag(self, position):
        """Take the dragged item when it is dropped on the window or HUD."""
        index = self.chest_panel.drag_index
        if index is None:
            return
        over_target = (
            self.chest_panel.rect.collidepoint(position)
            or self.rect.collidepoint(position)
            or (
                self.panel_key is not None
                and self._panel_rect.collidepoint(position)
            )
        )
        if over_target:
            self.take_chest_item(index)
        else:
            self.chest_panel.cancel_drag()

    def _run_action(self, action):
        if action == "resume":
            self.panel_key = None
        elif action == "quit":
            self.quit_requested = True
        elif action.startswith("craft:") and callable(self.crafting_callback):
            self.crafting_callback(action.split(":", 1)[1])

    def update(self, delta_seconds):
        for message in self.messages:
            message[1] = max(0.0, message[1] - delta_seconds)
        self.messages = [message for message in self.messages if message[1] > 0]

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def draw(self, screen, player, world, scene):
        self.place(screen)
        screen.blit(self.panel, self.rect)
        # Keep the globes clipped to the panel artwork.
        screen.set_clip(self.rect)
        self._draw_orb(
            screen,
            self.health_orb_center,
            player.health / player.max_health,
            empty_color=(20, 6, 6, 196),
            liquid_color=(188, 34, 26, 70),
            meniscus_color=(232, 110, 80, 210),
            base_liquid=True,
        )
        self._draw_orb(
            screen,
            self.mana_orb_center,
            player.mana / player.max_mana,
            empty_color=(6, 7, 12, 208),
            liquid_color=(36, 78, 196, 150),
            meniscus_color=(148, 196, 255, 210),
        )
        screen.set_clip(None)
        self._draw_messages(screen)
        self._draw_button_highlights(screen)
        self._draw_item_slots(screen)
        self._draw_orb_tooltip(screen, player)
        self._draw_slot_tooltip(screen)
        if self.panel_key is not None:
            self._draw_panel(screen, player, world, scene)
        self._draw_time(screen)
        self.chest_panel.draw(screen, self.height, self.font, self.log_font)

    def _draw_time(self, screen):
        info = getattr(self, "time_info", None)
        if not info:
            return
        season = info.get("season", "")
        day = info.get("day", 1)
        hour = int(info.get("hour", 0))
        minute = int(info.get("minute", 0))
        lines = [f"{season}  Day {day}", f"{hour:02d}:{minute:02d}"]
        surfaces = [
            self.time_font.render(line, True, TEXT_COLOR) for line in lines
        ]
        image = (
            getattr(self, "date_image", None)
            or getattr(self, "date_panel", None)
            or getattr(self, "date_hud", None)
            or getattr(self, "time_image", None)
        )
        current_season = str(season).strip().title()
        self.season_icon = self.season_icons.get(current_season)
        self.current_season_icon = self.season_icon
        if image is not None:
            width, height = image.get_size()
            x = screen.get_width() - width - round(12 * self.date_scale)
            y = round(12 * self.date_scale)
            screen.blit(image, (x, y))
            # Paint the season logos into the four recessed circles along the
            # bottom of the panel; the current season's logo is highlighted.
            self._draw_season_icons(screen, x, y, current_season)
            # Fill the recessed day wheel on the left of the panel with a
            # rotating indicator so the day of the season is visible.
            self._draw_day_wheel(screen, x, y, info)
            # The asset has two recessed slots side by side at the top;
            # place each text line in its own slot instead of stacking them
            # over the whole panel.
            left_slot = pygame.Rect(
                x + round(124 * self.date_scale),
                y + round(26 * self.date_scale),
                round(117 * self.date_scale),
                round(39 * self.date_scale),
            )
            right_slot = pygame.Rect(
                x + round(255 * self.date_scale),
                y + round(22 * self.date_scale),
                round(118 * self.date_scale),
                round(44 * self.date_scale),
            )
            for slot, surface in zip(
                (left_slot, right_slot), surfaces
            ):
                screen.blit(surface, surface.get_rect(center=slot.center))
            return
        padding = round(8 * self.date_scale)
        width = max(s.get_width() for s in surfaces) + padding * 2
        height = (
            sum(s.get_height() for s in surfaces)
            + padding * 2
            + (len(surfaces) - 1) * 2
        )
        x = screen.get_width() - width - round(12 * self.date_scale)
        y = round(12 * self.date_scale)
        panel = pygame.Rect(x, y, width, height)
        bg = pygame.Surface(panel.size, pygame.SRCALPHA)
        bg.fill((12, 9, 7, 190))
        screen.blit(bg, panel.topleft)
        pygame.draw.rect(screen, PANEL_EDGE, panel, width=1, border_radius=3)
        yy = panel.top + padding
        for s in surfaces:
            screen.blit(
                s,
                (panel.centerx - s.get_width() // 2, yy),
            )
            yy += s.get_height() + 2

    def _draw_season_icons(self, screen, image_x, image_y, current_season):
        """Paint each season's logo into its recessed circle on the date panel."""
        if not self.season_icons:
            return
        date_scale = getattr(self, "date_scale", self.scale)
        current = str(current_season).strip().title()
        for index, (cx, cy) in enumerate(DATE_SEASON_CIRCLE_CENTERS):
            if index >= len(SEASON_NAMES):
                break
            season = SEASON_NAMES[index]
            icon = self.season_icons.get(season)
            if icon is None:
                continue
            center = (
                image_x + round(cx * date_scale),
                image_y + round(cy * date_scale),
            )
            radius = max(1, round(DATE_SEASON_CIRCLE_RADIUS * date_scale))
            is_current = season == current
            diameter = max(1, radius * 2 - (2 if is_current else 6))
            scaled = pygame.transform.smoothscale(icon, (diameter, diameter))
            if not is_current:
                scaled = scaled.copy()
                scaled.set_alpha(90)
            screen.blit(scaled, scaled.get_rect(center=center))
            if is_current:
                pygame.draw.circle(
                    screen, GOLD_COLOR, center, radius + 2, width=2
                )

    def _draw_day_wheel(self, screen, image_x, image_y, info):
        """Draw a rotating day indicator in the recessed wheel on the left."""
        date_scale = getattr(self, "date_scale", self.scale)
        # Centre of the circular recess measured from date.png.
        center = (
            image_x + round(68 * date_scale),
            image_y + round(69 * date_scale),
        )
        radius = max(4, round(34 * date_scale))
        day = 1
        if isinstance(info, dict):
            try:
                day = int(info.get("day", 1))
            except (TypeError, ValueError):
                day = 1
        # Three days per season, so each day is one third of a turn.
        angle = math.radians((day - 1) * 120.0)
        # Wheel face.
        pygame.draw.circle(screen, (28, 22, 16), center, radius)
        pygame.draw.circle(screen, PANEL_EDGE, center, radius, width=2)
        for tick in range(3):
            tick_angle = math.radians(tick * 120.0)
            inner = radius - round(6 * date_scale)
            start = (
                center[0] + round(math.cos(tick_angle) * inner),
                center[1] + round(math.sin(tick_angle) * inner),
            )
            end = (
                center[0] + round(math.cos(tick_angle) * radius),
                center[1] + round(math.sin(tick_angle) * radius),
            )
            pygame.draw.line(screen, GOLD_COLOR, start, end, 2)
        # Pointer for the current day.
        pointer_length = radius - round(4 * date_scale)
        tip = (
            center[0] + round(math.cos(angle) * pointer_length),
            center[1] + round(math.sin(angle) * pointer_length),
        )
        pygame.draw.line(screen, (232, 196, 120), center, tip, 3)
        pygame.draw.circle(screen, GOLD_COLOR, center, max(2, round(4 * date_scale)))
        label = self.time_font.render(str(day), True, TEXT_COLOR)
        screen.blit(label, label.get_rect(center=center))

    def _draw_orb(
        self,
        screen,
        center,
        fraction,
        empty_color,
        liquid_color,
        meniscus_color,
        base_liquid=False,
    ):
        fraction = max(0.0, min(1.0, fraction))
        radius = self.orb_radius
        size = radius * 2
        overlay = pygame.Surface((size, size), pygame.SRCALPHA)
        liquid_height = round(size * fraction)
        if liquid_height < size:
            pygame.draw.rect(
                overlay,
                empty_color,
                (0, 0, size, size - liquid_height),
            )
        if liquid_height:
            if not base_liquid:
                pygame.draw.rect(
                    overlay,
                    liquid_color,
                    (0, size - liquid_height, size, liquid_height),
                )
            if 0 < liquid_height < size:
                pygame.draw.ellipse(
                    overlay,
                    meniscus_color,
                    (2, size - liquid_height - 3, size - 4, 7),
                )
        mask = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), (radius, radius), radius)
        overlay.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

        screen.blit(
            overlay,
            (center[0] - radius, center[1] - radius),
        )

    def _draw_messages(self, screen):
        if not self.messages:
            return
        area = _scaled_rect(LOG_AREA, self.scale)
        area.left += self.rect.left
        area.top += self.rect.top
        visible = self.messages[-LOG_MAX_LINES:]
        line_height = self.log_font.get_linesize()
        y = area.bottom - line_height * len(visible)
        for text, remaining in visible:
            alpha = 255
            if remaining < LOG_FADE:
                alpha = round(255 * remaining / LOG_FADE)
            if alpha <= 0:
                continue
            surface = self.log_font.render(text, True, TEXT_COLOR)
            surface.set_alpha(alpha)
            screen.blit(
                surface,
                (area.centerx - surface.get_width() // 2, y),
            )
            y += line_height

    def _draw_button_highlights(self, screen):
        for key, _, rect in self.buttons:
            if key == self.hovered_button or key == self.panel_key:
                overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
                overlay.fill((255, 226, 150, 54))
                screen.blit(overlay, rect.topleft)
        if self.hovered_panel_button is not None:
            for action, rect in self._panel_buttons:
                if action == self.hovered_panel_button:
                    overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
                    overlay.fill((255, 226, 150, 46))
                    screen.blit(overlay, rect.topleft)

    def _draw_item_slots(self, screen):
        for index, rect in enumerate(self._item_slot_rects):
            if index == self.hovered_slot:
                overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
                overlay.fill((255, 226, 150, 60))
                screen.blit(overlay, rect.topleft)
            if index == self.selected_slot:
                pygame.draw.rect(screen, GOLD_COLOR, rect, width=2)
            item = self.item_slots[index]
            if item is None:
                continue
            icon = self._slot_icon(item["icon"], rect)
            screen.blit(icon, icon.get_rect(center=rect.center))
            if item.get("name") == "Watering Can":
                segments = WATERING_CAN_CAPACITY
                gap = max(1, round(self.scale))
                bar_height = max(3, round(4 * self.scale))
                bar_width = max(1, (rect.width - 4 - gap * (segments - 1)) // segments)
                charges = max(0, min(segments, int(item.get("water_charges", 0))))
                for segment in range(segments):
                    segment_rect = pygame.Rect(
                        rect.left + 2 + segment * (bar_width + gap),
                        rect.bottom - bar_height - 2,
                        bar_width,
                        bar_height,
                    )
                    pygame.draw.rect(screen, (20, 28, 39), segment_rect)
                    if segment < charges:
                        pygame.draw.rect(
                            screen,
                            (66, 177, 244),
                            segment_rect.inflate(-1, -1),
                        )

    def _slot_icon(self, icon, rect):
        if isinstance(icon, (str, Path)):
            icon = loot_icon(icon)
        scale = self.scale
        max_width = max(1, rect.width - round(6 * scale))
        max_height = max(1, rect.height - round(6 * scale))
        key = (id(icon), max_width, max_height)
        if key not in self._icon_cache:
            width, height = icon.get_size()
            factor = min(max_width / width, max_height / height)
            self._icon_cache[key] = pygame.transform.smoothscale(
                icon,
                (max(1, round(width * factor)), max(1, round(height * factor))),
            )
        return self._icon_cache[key]

    def _draw_slot_tooltip(self, screen):
        if self.hovered_slot is None:
            return
        item = self.item_slots[self.hovered_slot]
        if item is None or not self.is_over_ui(pygame.mouse.get_pos()):
            return
        name = self.font.render(item["name"], True, GOLD_COLOR)
        description = self.log_font.render(item["description"], True, TEXT_COLOR)
        padding = round(8 * self.scale)
        box = pygame.Rect(
            0,
            0,
            max(name.get_width(), description.get_width()) + padding * 2,
            name.get_height() + description.get_height() + padding * 2,
        )
        anchor = self._item_slot_rects[self.hovered_slot]
        box.midbottom = (
            anchor.centerx,
            anchor.top - round(4 * self.scale),
        )
        box.left = max(4, min(box.left, screen.get_width() - box.width - 4))
        box.top = max(4, box.top)
        pygame.draw.rect(screen, (12, 9, 7), box, border_radius=3)
        pygame.draw.rect(screen, PANEL_EDGE, box, width=1, border_radius=3)
        screen.blit(name, (box.centerx - name.get_width() // 2, box.top + padding))
        screen.blit(
            description,
            (
                box.centerx - description.get_width() // 2,
                box.top + padding + name.get_height(),
            ),
        )

    def _draw_orb_tooltip(self, screen, player):
        if self.hovered_orb is None or not self.is_over_ui(pygame.mouse.get_pos()):
            return
        if self.hovered_orb == "health":
            text = f"Health {round(player.health)} / {player.max_health}"
            anchor = self.health_orb_center
        else:
            text = f"Mana {round(player.mana)} / {player.max_mana}"
            anchor = self.mana_orb_center
        surface = self.font.render(text, True, TEXT_COLOR)
        box = surface.get_rect(
            midbottom=(
                anchor[0],
                anchor[1] - self.orb_radius - round(6 * self.scale),
            )
        ).inflate(round(16 * self.scale), round(10 * self.scale))
        pygame.draw.rect(screen, (12, 9, 7), box, border_radius=3)
        pygame.draw.rect(screen, PANEL_EDGE, box, width=1, border_radius=3)
        screen.blit(surface, surface.get_rect(center=box.center))

    # ------------------------------------------------------------------
    # Panels
    # ------------------------------------------------------------------
    def _draw_panel(self, screen, player, world, scene):
        self._panel_buttons = []
        width = min(screen.get_width() - 60, round(320 * self.scale))
        preferred_height = 270 if self.panel_key == "craft" else 230
        height = min(
            screen.get_height() - self.height - 40,
            round(preferred_height * self.scale),
        )
        panel = pygame.Rect(0, 0, width, height)
        panel.center = (
            screen.get_width() // 2,
            (screen.get_height() - self.height) // 2,
        )
        self._panel_rect = panel

        shadow = panel.inflate(round(12 * self.scale), round(12 * self.scale))
        shade = pygame.Surface(shadow.size, pygame.SRCALPHA)
        shade.fill((0, 0, 0, 120))
        screen.blit(shade, shadow.topleft)

        background = pygame.Surface(panel.size, pygame.SRCALPHA)
        background.fill(PANEL_BG)
        screen.blit(background, panel.topleft)
        pygame.draw.rect(screen, PANEL_EDGE, panel, width=3)
        pygame.draw.rect(screen, PANEL_INNER_EDGE, panel.inflate(-10, -10), width=1)

        title = self.title_font.render(
            PANEL_TITLES.get(self.panel_key, ""),
            True,
            GOLD_COLOR,
        )
        screen.blit(title, title.get_rect(center=(panel.centerx, panel.top + round(30 * self.scale))))
        pygame.draw.line(
            screen,
            PANEL_INNER_EDGE,
            (panel.left + 24, panel.top + round(52 * self.scale)),
            (panel.right - 24, panel.top + round(52 * self.scale)),
        )

        content_top = panel.top + round(70 * self.scale)
        content = panel.inflate(-round(56 * self.scale), 0)
        content.top = content_top
        content.height = panel.bottom - content_top - round(16 * self.scale)

        if self.panel_key == "char":
            self._draw_char_panel(screen, player, content)
        elif self.panel_key == "inv":
            self._draw_inventory_panel(screen, content)
        elif self.panel_key == "spells":
            self._draw_text_panel(screen, content, "No spells learned.")
        elif self.panel_key == "quests":
            self._draw_text_panel(screen, content, "No active quests.")
        elif self.panel_key == "map":
            self._draw_map_panel(screen, player, world, scene, content)
        elif self.panel_key == "menu":
            self._draw_menu_panel(screen, content)
        elif self.panel_key == "craft":
            self._draw_crafting_panel(screen, content)

    def _draw_crafting_panel(self, screen, content):
        self._panel_buttons = []
        recipes = self.discovered_recipes()
        if not recipes:
            title = self.font.render("No recipes yet", True, TEXT_COLOR)
            lines = (
                "You haven't discovered any materials",
                "to craft with yet.",
            )
            line_surfaces = [
                self.log_font.render(line, True, DIM_TEXT_COLOR)
                for line in lines
            ]
            total_height = title.get_height() + sum(
                line.get_height() for line in line_surfaces
            ) + round(10 * self.scale)
            y = content.centery - total_height // 2
            screen.blit(
                title,
                title.get_rect(
                    center=(content.centerx, y + title.get_height() // 2)
                ),
            )
            y += title.get_height() + round(10 * self.scale)
            for line in line_surfaces:
                screen.blit(
                    line,
                    line.get_rect(
                        center=(content.centerx, y + line.get_height() // 2)
                    ),
                )
                y += line.get_height()
            return

        row_height = max(60, round(74 * self.scale))
        gap = round(8 * self.scale)
        for index, (recipe_key, recipe) in enumerate(recipes):
            rect = pygame.Rect(
                content.left,
                content.top + index * (row_height + gap),
                content.width,
                row_height,
            )
            available = self.has_items(recipe["ingredients"])
            fill = (43, 35, 25) if available else (30, 26, 22)
            pygame.draw.rect(screen, fill, rect)
            pygame.draw.rect(screen, PANEL_INNER_EDGE, rect, width=1)

            button_width = min(round(70 * self.scale), rect.width // 3)
            button_rect = pygame.Rect(
                rect.right - button_width - 7,
                rect.centery - round(15 * self.scale),
                button_width,
                round(30 * self.scale),
            )
            button_color = (99, 73, 39) if available else (38, 33, 28)
            pygame.draw.rect(screen, button_color, button_rect, border_radius=3)
            pygame.draw.rect(
                screen,
                PANEL_EDGE if available else PANEL_INNER_EDGE,
                button_rect,
                width=1,
                border_radius=3,
            )
            button_label = self.log_font.render(
                "Craft" if available else "Missing",
                True,
                TEXT_COLOR if available else DIM_TEXT_COLOR,
            )
            screen.blit(button_label, button_label.get_rect(center=button_rect.center))

            title = self.font.render(
                recipe["name"],
                True,
                TEXT_COLOR if available else DIM_TEXT_COLOR,
            )
            materials = "  •  ".join(
                f"{name} {self.item_count(name)}/{count}"
                for name, count in recipe["ingredients"]
            )
            material_text = self.log_font.render(
                materials,
                True,
                TEXT_COLOR if available else DIM_TEXT_COLOR,
            )
            effect = self.log_font.render(recipe["effect"], True, GOLD_COLOR)
            text_x = rect.left + 9
            text_clip = pygame.Rect(
                text_x,
                rect.top,
                max(0, button_rect.left - text_x - 7),
                rect.height,
            )
            previous_clip = screen.get_clip()
            screen.set_clip(text_clip)
            screen.blit(title, (text_x, rect.top + 5))
            screen.blit(material_text, (text_x, rect.top + 29))
            screen.blit(effect, (text_x, rect.bottom - effect.get_height() - 5))
            screen.set_clip(previous_clip)
            if available:
                self._panel_buttons.append((f"craft:{recipe_key}", button_rect))

    def _draw_char_panel(self, screen, player, content):
        rows = [
            ("Level", str(player.level)),
            ("Health", f"{round(player.health)} / {player.max_health}"),
            ("Mana", f"{round(player.mana)} / {player.max_mana}"),
            ("Damage", player.damage_text),
            ("Gold", str(player.gold)),
            ("Experience", str(player.experience)),
        ]
        y = content.top
        line_height = self.font.get_linesize() + round(4 * self.scale)
        for label, value in rows:
            label_surface = self.font.render(label, True, DIM_TEXT_COLOR)
            value_surface = self.font.render(value, True, TEXT_COLOR)
            screen.blit(label_surface, (content.left, y))
            screen.blit(
                value_surface,
                (content.right - value_surface.get_width(), y),
            )
            y += line_height

    def _draw_inventory_panel(self, screen, content):
        columns, rows = 10, 4
        gap = round(4 * self.scale)
        slot = (
            content.width - gap * (columns - 1)
        ) // columns
        slot = max(18, min(slot, (content.height - gap * (rows - 1)) // rows))
        grid_width = slot * columns + gap * (columns - 1)
        x = content.centerx - grid_width // 2
        y = content.top
        cells = []
        for row in range(rows):
            for column in range(columns):
                cell = pygame.Rect(
                    x + column * (slot + gap),
                    y + row * (slot + gap),
                    slot,
                    slot,
                )
                cells.append(cell)
                pygame.draw.rect(screen, (9, 7, 6), cell)
                pygame.draw.rect(screen, PANEL_INNER_EDGE, cell, width=1)
        self._inventory_cells = cells
        if self._inventory_cells:
            hovered = self.inventory_item_at(pygame.mouse.get_pos())
            if hovered is not None:
                overlay = pygame.Surface(cells[hovered].size, pygame.SRCALPHA)
                overlay.fill((255, 226, 150, 60))
                screen.blit(overlay, cells[hovered].topleft)
        for cell, item in zip(cells, self.inventory):
            if item.get("icon"):
                icon = self._slot_icon(loot_icon(item["icon"]), cell)
                screen.blit(icon, icon.get_rect(center=cell.center))
            count = item.get("count", 1)
            if count > 1:
                label = self.log_font.render(str(count), True, TEXT_COLOR)
                shadow = self.log_font.render(str(count), True, (12, 9, 7))
                position = (
                    cell.right - label.get_width(),
                    cell.bottom - label.get_height(),
                )
                screen.blit(shadow, (position[0] + 1, position[1] + 1))
                screen.blit(label, position)
        if not self.inventory:
            note = self.font.render("Your pack is empty.", True, DIM_TEXT_COLOR)
            screen.blit(
                note,
                note.get_rect(
                    center=(content.centerx, content.bottom - note.get_height() // 2)
                ),
            )

    def _draw_text_panel(self, screen, content, text):
        surface = self.font.render(text, True, TEXT_COLOR)
        screen.blit(surface, surface.get_rect(center=content.center))

    def _draw_map_panel(self, screen, player, world, scene, content):
        tiles = world["tiles"]
        world_height = len(tiles)
        world_width = len(tiles[0]) if world_height else 0
        if not world_width:
            return
        area = content.inflate(-round(16 * self.scale), -round(16 * self.scale))
        tile_size = min(
            area.width / world_width,
            area.height / world_height,
        )
        map_width = max(1, round(tile_size * world_width))
        map_height = max(1, round(tile_size * world_height))
        left = content.centerx - map_width // 2
        top = content.centery - map_height // 2
        pygame.draw.rect(
            screen,
            (8, 6, 5),
            (left - 4, top - 4, map_width + 8, map_height + 8),
        )
        for grid_y, row in enumerate(tiles):
            for grid_x, tile in enumerate(row):
                color = self._map_tile_color(tile, scene)
                rectangle = pygame.Rect(
                    round(left + grid_x * tile_size),
                    round(top + grid_y * tile_size),
                    max(1, math_ceil(tile_size)),
                    max(1, math_ceil(tile_size)),
                )
                pygame.draw.rect(screen, color, rectangle)
        marker_size = max(3, round(tile_size))
        pygame.draw.rect(
            screen,
            MINIMAP_PLAYER,
            (
                round(left + round(player.x) * tile_size),
                round(top + round(player.y) * tile_size),
                marker_size,
                marker_size,
            ),
        )

    @staticmethod
    def _map_tile_color(tile, scene):
        if tile.get("object") in HOUSE_VARIANTS:
            return MINIMAP_BLOCKED
        if tile.get("object") is not None:
            return MINIMAP_BLOCKED
        if tile.get("tree"):
            return MINIMAP_TREE
        if tile.get("practice_dummy"):
            return (126, 84, 70)
        if tile.get("ground") is not None:
            return MINIMAP_FLOOR
        return MINIMAP_VOID

    def _draw_menu_panel(self, screen, content):
        note = self.font.render("Game paused.", True, TEXT_COLOR)
        screen.blit(
            note,
            note.get_rect(center=(content.centerx, content.top + note.get_height())),
        )
        button_width = min(content.width, round(150 * self.scale))
        button_height = round(30 * self.scale)
        gap = round(12 * self.scale)
        y = content.centery
        for action, label in (("resume", "Resume"), ("quit", "Quit")):
            rect = pygame.Rect(0, 0, button_width, button_height)
            rect.center = (content.centerx, y)
            pygame.draw.rect(screen, (34, 26, 18), rect)
            pygame.draw.rect(screen, PANEL_EDGE, rect, width=2)
            text = self.font.render(label, True, TEXT_COLOR)
            screen.blit(text, text.get_rect(center=rect.center))
            self._panel_buttons.append((action, rect))
            y += button_height + gap


def math_ceil(value):
    return int(value) + (0 if value == int(value) else 1)
