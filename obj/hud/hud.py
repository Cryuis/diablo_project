"""Bottom HUD in carved wood, gold and weaving, after the old Philippines.

The pictures are painted by tools/make_precolonial_hud.py.
"""

import math
from pathlib import Path

import pygame

from obj.hud.trade_panel import TradePanel
from obj.hud.chest_panel import ChestPanel, draw_item_count, draw_quality, load_icon, loot_icon
from obj.hud.farm_panel import FarmPanel
from obj.terrain.terrain import build_overview


HUD_DIR = Path(__file__).resolve().parents[2] / "assets" / "HUD"
ART_DIR = HUD_DIR / "precolonial"
PANEL_PATH = ART_DIR / "panel.png"
HEALTH_LIQUID_PATH = ART_DIR / "health.png"
MANA_LIQUID_PATH = ART_DIR / "mana.png"
ENERGY_LIQUID_PATH = ART_DIR / "energy.png"
WINDOW_PATH = ART_DIR / "window.png"
SMALL_WINDOW_PATH = ART_DIR / "window_small.png"
FONT_DIR = Path(__file__).resolve().parents[2] / "font"
TITLE_FONT_PATH = FONT_DIR / "caesar-dressing.ttf"
TEXT_FONT_PATH = FONT_DIR / "kurale.ttf"
HUD_ROW_WIDTH = 642
HUD_ROW_HEIGHT = 130
# The globes rise this far above the panel in panel.png.
CREST_HEIGHT = 18

# Globe geometry in panel.png, measured from the top of the panel itself.
HEALTH_ORB_CENTER = (139, 29)
MANA_ORB_CENTER = (506, 28)
ORB_RADIUS = 41
ENERGY_ORB_CENTER = (597, 97)
ENERGY_ORB_RADIUS = 25

# Gold buttons along the left and right edges, matched to the painted frames
# in panel.png (outer gold bevel at x=8/x=559 and across the listed rows).
HUD_BUTTONS = (
    ("char", "CHAR", (8, 6, 76, 26)),
    ("quests", "QUESTS", (8, 31, 76, 27)),
    ("map", "MAP", (8, 72, 76, 26)),
    ("menu", "MENU", (8, 97, 76, 27)),
    ("inv", "INV", (559, 6, 76, 26)),
    ("spells", "SPELLS", (559, 31, 76, 27)),
)

# The eight item slots painted along the top of the HUD panel itself.
ITEM_SLOT_ORIGIN = (207, 8)
ITEM_SLOT_SIZE = (27, 28)
ITEM_SLOT_PITCH = 29
ITEM_SLOT_LABELS = ("1", "2", "3", "4", "5", "6", "7", "0")
ITEM_SLOT_COUNT = len(ITEM_SLOT_LABELS)
SLOT_SELECTED_PATHS = (ART_DIR / "slot_selected.png",) * ITEM_SLOT_COUNT
# Press 1-7 / 0 to ready or stow the matching belt slot.
KEY_TO_SLOT = {
    pygame.K_1: 0,
    pygame.K_2: 1,
    pygame.K_3: 2,
    pygame.K_4: 3,
    pygame.K_5: 4,
    pygame.K_6: 5,
    pygame.K_7: 6,
    pygame.K_0: 7,
}
# HUD button visual states.
BUTTON_SELECTED_TINT = (74, 52, 18)
BUTTON_HOVER_TINT = (28, 20, 8)
BUTTON_SELECTED_EDGE = (238, 194, 108)
WATERING_CAN_CAPACITY = 5
HOE_ICON_PATH = Path(__file__).resolve().parents[2] / "assets/HUD/hoe.png"
AXE_ICON_PATH = Path(__file__).resolve().parents[2] / "assets/HUD/axe.png"
PICKAXE_ICON_PATH = Path(__file__).resolve().parents[2] / "assets/HUD/pickaxe.png"
WATERED_CAN_ICON_PATH = Path(__file__).resolve().parents[2] / "assets/HUD/watered can.png"
EMPTY_CAN_ICON_PATH = Path(__file__).resolve().parents[2] / "assets/HUD/watering can.png"
CABBAGE_SEED_ICON_PATH = (
    Path(__file__).resolve().parents[2] / "assets/items/cabbage_seeds.png"
)
DATE_IMAGE_PATH = ART_DIR / "date.png"
DATE_PANEL_PATH = DATE_IMAGE_PATH
DATE_HUD_PATH = DATE_IMAGE_PATH
TIME_HUD_IMAGE_PATH = DATE_IMAGE_PATH
# Scale factor for the date/day HUD, independent of its placement on screen.
DATE_HUD_SCALE_FACTOR = 0.75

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
# The two sunken text windows in date.png (left, top, width, height).
DATE_TEXT_SLOT = (128, 31, 110, 32)
CLOCK_TEXT_SLOT = (259, 30, 109, 33)

# Black message well in the middle of the panel (native coordinates).
LOG_AREA = pygame.Rect(194, 41, 256, 66)
LOG_LIFETIME = 8.0
LOG_FADE = 1.5
LOG_MAX_LINES = 4

# Tools are kept one to a slot; everything else piles up into stacks.
# Marks that the anvil leaves on a tool.
TOOL_CHANGES = ("title", "power", "capacity", "quality")
UNSTACKABLE_ITEMS = frozenset(("Hoe", "Axe", "Pickaxe", "Watering Can", "Kampilan"))
PACK_COLUMNS = 10
PACK_ROWS = 4
PACK_SIZE = PACK_COLUMNS * PACK_ROWS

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

TEXT_COLOR = (238, 222, 186)
DIM_TEXT_COLOR = (176, 148, 108)
GOLD_COLOR = (244, 196, 92)
PANEL_EDGE = (184, 132, 54)
PANEL_INNER_EDGE = (104, 66, 34)

# Player marker on the map.
MINIMAP_PLAYER = (255, 214, 110)
MINIMAP_PLAYER_EDGE = (20, 12, 6)


def _scaled_rect(rect, scale):
    return pygame.Rect(
        round(rect[0] * scale),
        round(rect[1] * scale),
        round(rect[2] * scale),
        round(rect[3] * scale),
    )


def _wrap_text(font, text, max_width):
    """Split text into lines that fit max_width."""
    lines = []
    line = ""
    for word in text.split():
        candidate = f"{line} {word}" if line else word
        if line and font.size(candidate)[0] > max_width:
            lines.append(line)
            line = word
        else:
            line = candidate
    return lines + [line] if line else lines


class Hud:
    def __init__(self, screen):
        # Draw the panel at its native resolution instead of stretching the
        # sheet to the full window width. Only shrink it on narrow windows.
        self.scale = max(0.75, min(1.0, screen.get_width() / HUD_ROW_WIDTH))
        art = pygame.image.load(str(PANEL_PATH)).convert_alpha()

        def scaled(surface):
            return pygame.transform.smoothscale(
                surface,
                (
                    round(surface.get_width() * self.scale),
                    round(surface.get_height() * self.scale),
                ),
            )

        self.panel = scaled(
            art.subsurface((0, CREST_HEIGHT, HUD_ROW_WIDTH, HUD_ROW_HEIGHT))
        )
        # The globe tops stand above the panel, outside its clickable area.
        self.crest = scaled(art.subsurface((0, 0, HUD_ROW_WIDTH, CREST_HEIGHT)))
        orb_size = (round(ORB_RADIUS * self.scale) * 2,) * 2
        self._health_liquid, self._mana_liquid = (
            pygame.transform.smoothscale(
                pygame.image.load(str(path)).convert_alpha(), orb_size
            )
            for path in (HEALTH_LIQUID_PATH, MANA_LIQUID_PATH)
        )
        self._energy_liquid = pygame.transform.smoothscale(
            pygame.image.load(str(ENERGY_LIQUID_PATH)).convert_alpha(),
            (round(ENERGY_ORB_RADIUS * self.scale) * 2,) * 2,
        )
        self._window_art = {}
        self._overview = None
        self.width, self.height = self.panel.get_size()
        self.rect = pygame.Rect(0, 0, self.width, self.height)
        self.hud_height = self.height
        self.slot_selected_faces = self._load_slot_faces(SLOT_SELECTED_PATHS)
        self._button_state_cache = self._build_button_states()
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
        self.energy_orb_center = self._scaled_point(ENERGY_ORB_CENTER)
        self.orb_radius = round(ORB_RADIUS * self.scale)
        self.energy_orb_radius = round(ENERGY_ORB_RADIUS * self.scale)
        self.buttons = []

        self.log_font = pygame.font.Font(
            str(TEXT_FONT_PATH), max(10, round(14 * self.scale))
        )
        self.font = pygame.font.Font(
            str(TEXT_FONT_PATH), max(11, round(16 * self.scale))
        )
        self.title_font = pygame.font.Font(
            str(TITLE_FONT_PATH), max(16, round(26 * self.scale))
        )
        self.time_font = pygame.font.Font(
            str(TITLE_FONT_PATH), max(10, round(20 * self.date_scale))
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
            "healing_potion": load_icon("assets/items/healing_potion.png"),
            "mana_potion": load_icon("assets/items/mana_potion.png"),
        }
        self.chest_panel = ChestPanel()
        self.screen_size = screen.get_size()
        self.trade = TradePanel(self)
        self.farm = FarmPanel(self)
        self.save_callback = None  # only set when the game is being saved
        self.sure_to_restart = False
        self.restart_requested = False
        self.item_slots = [None] * ITEM_SLOT_COUNT
        self.time_info = None
        self.item_slots[0] = {
            "name": "Hoe",
            "description": "An iron hoe. Good for working the soil.",
            "icon": load_icon(HOE_ICON_PATH),
        }
        try:
            _axe_icon = load_icon(AXE_ICON_PATH)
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
            "description": "Plant them in tilled soil.",
            "icon": CABBAGE_SEED_ICON_PATH,
            "count": 5,
        }
        try:
            _pickaxe_icon = load_icon(PICKAXE_ICON_PATH)
        except (pygame.error, FileNotFoundError, OSError):
            _pickaxe_icon = None
        self.item_slots[4] = {
            "name": "Pickaxe",
            "description": "A miner's pickaxe. Good for breaking stone.",
            "icon": _pickaxe_icon if _pickaxe_icon is not None else PICKAXE_ICON_PATH,
        }
        self.item_slots[5] = {
            "name": "Kampilan",
            "description": "A long sword of the old chiefs. Ready it, then click an enemy, or press Space.",
            "icon": load_icon("assets/items/kampilan.png"),
        }
        self.quit_requested = False
        self._panel_buttons = []
        self._panel_rect = pygame.Rect(0, 0, 0, 0)

    def _load_slot_faces(self, paths):
        size = (
            max(1, round(ITEM_SLOT_SIZE[0] * self.scale)),
            max(1, round(ITEM_SLOT_SIZE[1] * self.scale)),
        )
        faces = []
        for path in paths:
            try:
                face = pygame.image.load(str(path)).convert_alpha()
                faces.append(pygame.transform.smoothscale(face, size))
            except (pygame.error, FileNotFoundError, OSError):
                faces.append(None)
        return faces

    def _build_button_states(self):
        """Pre-render lit, gold-edged variants of the painted HUD buttons."""
        cache = {}
        for key, _, rect in HUD_BUTTONS:
            crop = self.panel.subsurface(pygame.Rect(rect)).copy()
            for state in ("hover", "selected"):
                lit = crop.copy()
                tint = (
                    BUTTON_SELECTED_TINT
                    if state == "selected"
                    else BUTTON_HOVER_TINT
                )
                lit.fill(tint, special_flags=pygame.BLEND_RGB_ADD)
                if state == "selected":
                    # Let the painted gold frame define the button's shape;
                    # only add a subtle lit rim inside it.
                    border = lit.get_rect().inflate(-4, -4)
                    pygame.draw.rect(
                        lit,
                        (*BUTTON_SELECTED_EDGE, 170),
                        border,
                        width=1,
                        border_radius=2,
                    )
                cache[(key, state)] = lit
        return cache

    def place(self, screen):
        self.rect.midbottom = (screen.get_width() // 2, screen.get_height())
        self.health_orb_center = self._scaled_point(HEALTH_ORB_CENTER)
        self.mana_orb_center = self._scaled_point(MANA_ORB_CENTER)
        self.energy_orb_center = self._scaled_point(ENERGY_ORB_CENTER)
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
        if self.trade.is_open or self.farm.is_open:
            return True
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
        return self.trade.is_open or self.farm.is_open or self.panel_key in ("menu", "craft")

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
        target = (
            self.item_slots
            if self.selected_slot is None
            else [self.item_slots[self.selected_slot]]
        )
        stack = self._stack_for(item, target)
        if stack is not None:
            stack["count"] = stack.get("count", 1) + item.get("count", 1)
            del self.inventory[inventory_index]
            self.add_message(f"You add the {item['name'].lower()} to the belt.")
            return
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
            stack = self._stack_for(previous, self.inventory)
            if stack is not None:
                stack["count"] = stack.get("count", 1) + previous.get("count", 1)
            else:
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
        belt_item.update({key: item[key] for key in TOOL_CHANGES if key in item})
        if isinstance(belt_item["icon"], (str, Path)):
            belt_item["icon"] = loot_icon(belt_item["icon"])
        return belt_item

    def orb_at(self, position):
        for name, center, radius in (
            ("health", self.health_orb_center, self.orb_radius),
            ("mana", self.mana_orb_center, self.orb_radius),
            ("energy", self.energy_orb_center, self.energy_orb_radius),
        ):
            dx = position[0] - center[0]
            dy = position[1] - center[1]
            if dx * dx + dy * dy <= radius * radius:
                return name
        return None

    def toggle_panel(self, key):
        self.panel_key = None if self.panel_key == key else key
        self.sure_to_restart = False
        # Draw the map again each time it is opened.
        self._overview = None
        self._clear_panel_hover()

    def _clear_panel_hover(self):
        """Forget the last panel's buttons so they cannot glow or be clicked."""
        self.hovered_panel_button = None
        self._panel_buttons = []

    def open_chest(self, items):
        self.panel_key = None
        self._clear_panel_hover()
        self.hovered_slot = None
        self.hovered_orb = None
        self.hovered_button = None
        self.chest_panel.open(items)

    def take_all_chest(self):
        """Move the chest's remaining loot into the pack."""
        if not self.chest_panel.items:
            self.add_message("The chest is empty.")
            return
        index = 0
        while index < len(self.chest_panel.items):
            if not self.has_room_for(self.chest_panel.items[index]):
                index += 1
                continue
            self.take_chest_item(index)
        if self.chest_panel.items:
            self.add_message("Your pack is full.")

    def take_chest_item(self, index):
        """Move one clicked or dragged item from the chest into the pack."""
        items = self.chest_panel.items
        if 0 <= index < len(items) and not self.has_room_for(items[index]):
            self.chest_panel.cancel_drag()
            self.add_message("Your pack is full.")
            return
        item = self.chest_panel.take_item(index)
        if item is None:
            return
        self._add_to_inventory(item)
        self.add_message(f"You take {item['name']}.")

    def _stack_for(self, item, items):
        """Return the entry in items that this item can pile onto."""
        if item["name"] in UNSTACKABLE_ITEMS:
            return None
        for entry in items:
            if (
                entry is not None
                and entry["name"] == item["name"]
                and entry.get("quality", 0) == item.get("quality", 0)
            ):
                return entry
        return None

    def has_room_for(self, item):
        return (
            len(self.inventory) < PACK_SIZE
            or self._stack_for(item, self.inventory) is not None
        )

    def _add_to_inventory(self, item):
        crafting_materials = {
            name
            for recipe in CRAFTING_RECIPES.values()
            for name, _ in recipe["ingredients"]
        }
        if item.get("name") in crafting_materials:
            self.discovered_materials.add(item["name"])
        stack = self._stack_for(item, self.inventory)
        if stack is not None:
            stack["count"] = stack.get("count", 1) + item.get("count", 1)
            return
        entry = {
            "name": item["name"],
            "description": item.get("description", ""),
            "icon": item.get("icon"),
            "count": item.get("count", 1),
        }
        # Keep watering-can charge state so a half-full can stays half-full
        # when it moves between the chest, the pack, and the belt.
        for key in ("filled", "water_charges", *TOOL_CHANGES):
            if key in item:
                entry[key] = item[key]
        self.inventory.append(entry)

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
            # Plain ones go first, so that silver and gold are kept for selling.
            stacks = [item for item in reversed(self.inventory) if item.get("name") == name]
            for item in sorted(stacks, key=lambda entry: entry.get("quality", 0)):
                used = min(needed, item.get("count", 1))
                item["count"] = item.get("count", 1) - used
                needed -= used
                if item["count"] <= 0:
                    self.inventory[:] = [entry for entry in self.inventory if entry is not item]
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
        if (self.trade.is_open or self.farm.is_open) and event.type in (
            pygame.KEYDOWN,
            pygame.KEYUP,
            pygame.MOUSEMOTION,
            pygame.MOUSEBUTTONDOWN,
            pygame.MOUSEBUTTONUP,
            pygame.MOUSEWHEEL,
        ):
            return (self.trade if self.trade.is_open else self.farm).handle_event(event)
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
        if (
            event.type == pygame.KEYDOWN
            and not self.is_modal()
            and event.key in KEY_TO_SLOT
        ):
            slot = KEY_TO_SLOT[event.key]
            if self.item_slots[slot] is not None:
                self.select_item_slot(slot)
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
                self._clear_panel_hover()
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
            self._clear_panel_hover()
        elif action == "quit":
            self.quit_requested = True
        elif action == "save":
            self.panel_key = None
            self._clear_panel_hover()
            self.save_callback()
        elif action == "restart":
            # Asked twice, since it puts the old farm away.
            if self.sure_to_restart:
                self.restart_requested = True
            self.sure_to_restart = not self.sure_to_restart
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
        screen.blit(self.crest, self.crest.get_rect(bottomleft=self.rect.topleft))
        self._draw_orb(
            screen,
            self.health_orb_center,
            player.health / player.max_health,
            self._health_liquid,
            (255, 128, 96),
        )
        self._draw_orb(
            screen,
            self.mana_orb_center,
            player.mana / player.max_mana,
            self._mana_liquid,
            (142, 226, 236),
        )
        tired = player.energy < player.max_energy * 0.15
        self._draw_orb(
            screen,
            self.energy_orb_center,
            player.energy / player.max_energy,
            self._energy_liquid,
            # Nearly empty, its surface blinks.
            (255, 196, 92) if tired and pygame.time.get_ticks() % 600 < 300 else (186, 244, 128),
            self.energy_orb_radius,
        )
        self._draw_messages(screen)
        self._draw_button_highlights(screen)
        self._draw_item_slots(screen)
        self._draw_orb_tooltip(screen, player)
        self._draw_slot_tooltip(screen)
        if self.panel_key is not None:
            self._draw_panel(screen, player, world, scene)
        self._draw_time(screen)
        self._draw_gold(screen, player)
        self.trade.draw(screen)
        self.farm.draw(screen)
        self.chest_panel.draw(screen, self.hud_height, self.font, self.log_font)
        cell = self.chest_panel.hovered_cell
        if (
            self.chest_panel.is_open
            and self.chest_panel.drag_item is None
            and cell is not None
            and cell < len(self.chest_panel.items)
        ):
            self._draw_item_tooltip(
                screen,
                self.chest_panel.items[cell],
                self.chest_panel.cell_rect(cell),
            )

    def _draw_gold(self, screen, player):
        """The purse, on a small plate under the date panel."""
        text = self.font.render(f"{player.gold} gold", True, GOLD_COLOR)
        plate = text.get_rect().inflate(20, 8)
        plate.topright = (screen.get_width() - 12, 112)
        weather = (getattr(self, "time_info", None) or {}).get("weather")
        if weather:
            words = self.log_font.render(weather, True, (168, 190, 208))
            rain = words.get_rect().inflate(20, 8)
            rain.topright = (plate.right, plate.bottom + 5)
            pygame.draw.rect(screen, (22, 15, 10), rain)
            pygame.draw.rect(screen, PANEL_INNER_EDGE, rain, 1)
            screen.blit(words, words.get_rect(center=rain.center))
        pygame.draw.rect(screen, (22, 15, 10), plate)
        pygame.draw.rect(screen, PANEL_INNER_EDGE, plate, 1)
        screen.blit(text, text.get_rect(center=plate.center))

    def _draw_time(self, screen):
        info = getattr(self, "time_info", None)
        if not info:
            return
        season = info.get("season", "")
        day = info.get("day", 1)
        hour = int(info.get("hour", 0))
        minute = int(info.get("minute", 0))
        lines = [f"{season} Day {day}", f"{hour:02d}:{minute:02d}"]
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
                x + round(DATE_TEXT_SLOT[0] * self.date_scale),
                y + round(DATE_TEXT_SLOT[1] * self.date_scale),
                round(DATE_TEXT_SLOT[2] * self.date_scale),
                round(DATE_TEXT_SLOT[3] * self.date_scale),
            )
            right_slot = pygame.Rect(
                x + round(CLOCK_TEXT_SLOT[0] * self.date_scale),
                y + round(CLOCK_TEXT_SLOT[1] * self.date_scale),
                round(CLOCK_TEXT_SLOT[2] * self.date_scale),
                round(CLOCK_TEXT_SLOT[3] * self.date_scale),
            )
            for slot, surface in zip(
                (left_slot, right_slot), surfaces
            ):
                if surface.get_width() > slot.width:
                    surface = pygame.transform.smoothscale(
                        surface,
                        (
                            slot.width,
                            round(surface.get_height() * slot.width / surface.get_width()),
                        ),
                    )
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
        days = max(1, int(info.get("days", 3))) if isinstance(info, dict) else 3
        angle = math.radians((day - 1) * 360.0 / days)
        # Wheel face.
        pygame.draw.circle(screen, (30, 18, 13), center, radius)
        pygame.draw.circle(screen, PANEL_EDGE, center, radius, width=2)
        for tick in range(days):
            tick_angle = math.radians(tick * 360.0 / days)
            inner = radius - round((6 if days < 8 else 4) * date_scale)
            start = (
                center[0] + round(math.cos(tick_angle) * inner),
                center[1] + round(math.sin(tick_angle) * inner),
            )
            end = (
                center[0] + round(math.cos(tick_angle) * radius),
                center[1] + round(math.sin(tick_angle) * radius),
            )
            pygame.draw.line(screen, GOLD_COLOR, start, end, 2 if days < 8 else 1)
        # Pointer for the current day.
        pointer_length = radius - round(4 * date_scale)
        # The hand starts outside the day number so both can be read.
        hub = radius * 0.45
        start, tip = (
            (
                center[0] + round(math.cos(angle) * length),
                center[1] + round(math.sin(angle) * length),
            )
            for length in (hub, pointer_length)
        )
        pygame.draw.line(screen, (232, 196, 120), start, tip, 3)
        label = self.font.render(str(day), True, TEXT_COLOR)
        screen.blit(label, label.get_rect(center=center))

    def _draw_orb(self, screen, center, fraction, liquid, surface_color, radius=None):
        """Fill the empty glass globe painted on the panel with liquid."""
        radius = self.orb_radius if radius is None else radius
        size = radius * 2
        drained = size - round(size * max(0.0, min(1.0, fraction)))
        left = center[0] - radius
        top = center[1] - radius
        screen.blit(
            liquid, (left, top + drained), (0, drained, size, size - drained)
        )
        self._draw_liquid_surface(
            screen, (left, top), drained, liquid, surface_color, radius
        )

    def _draw_liquid_surface(self, screen, topleft, drained, glass, color, radius):
        """Draw the liquid's top edge, as wide as the globe is at that height."""
        if not 0 < drained < radius * 2:
            return
        half_width = round(math.sqrt(max(0, radius**2 - (radius - drained) ** 2))) - 1
        if half_width < 3:
            return
        height = max(2, round(half_width * 0.14))
        line = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.ellipse(
            line,
            color,
            (radius - half_width, drained - height // 2, half_width * 2, height),
        )
        # Keep it behind the figures standing in front of the globes.
        mask = pygame.mask.from_surface(glass, 100).to_surface(
            setcolor=(255, 255, 255, 255), unsetcolor=(255, 255, 255, 0)
        )
        line.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        screen.blit(line, topleft)

    def _draw_messages(self, screen):
        if not self.messages:
            return
        area = _scaled_rect(LOG_AREA, self.scale)
        area.left += self.rect.left
        area.top += self.rect.top
        visible = [
            (line, remaining)
            for text, remaining in self.messages
            for line in _wrap_text(self.log_font, text, area.width)
        ][-LOG_MAX_LINES:]
        line_height = min(
            self.log_font.get_linesize(), area.height // LOG_MAX_LINES
        )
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
            state = None
            if key == self.panel_key:
                state = "selected"
            elif key == self.hovered_button:
                state = "hover"
            if state is not None:
                face = self._button_state_cache.get((key, state))
                if face is not None:
                    screen.blit(face, rect.topleft)

    def _draw_item_slots(self, screen):
        for index, rect in enumerate(self._item_slot_rects):
            # The unused/ready slot frames come from the HUD panel art; a
            # readied slot gets its lit selected face on top.
            if index == self.selected_slot:
                face = self.slot_selected_faces[index]
                if face is not None:
                    screen.blit(face, rect.topleft)
                else:
                    pygame.draw.rect(screen, GOLD_COLOR, rect, width=2)
            if index == self.hovered_slot and index != self.selected_slot:
                overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
                overlay.fill((255, 226, 150, 44))
                screen.blit(overlay, rect.topleft)
            item = self.item_slots[index]
            if item is None:
                continue
            icon = self._slot_icon(item["icon"], rect)
            screen.blit(icon, icon.get_rect(center=rect.center))
            draw_quality(screen, rect, item)
            count = item.get("count", 1)
            if count > 1:
                self._draw_slot_count(screen, rect, count, inset_x=3, inset_y=2)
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

    def _draw_slot_count(self, screen, rect, count, inset_x=0, inset_y=0):
        """Draw a crisp stack count with a thin dark outline, no black box."""
        draw_item_count(
            screen,
            rect,
            count,
            self.log_font,
            inset_x=round(inset_x * self.scale),
            inset_y=round(inset_y * self.scale),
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
        self._draw_item_tooltip(
            screen, item, self._item_slot_rects[self.hovered_slot]
        )

    def _draw_item_tooltip(self, screen, item, anchor):
        """Show an item's name and description above its slot."""
        title = item.get("title", item["name"])
        if item.get("count", 1) > 1:
            title = f"{title} x{item['count']}"
        surfaces = [self.font.render(title, True, GOLD_COLOR)]
        surfaces += [
            self.log_font.render(line, True, TEXT_COLOR)
            for line in _wrap_text(
                self.log_font, item.get("description", ""), round(260 * self.scale)
            )
        ]
        padding = round(8 * self.scale)
        box = pygame.Rect(
            0,
            0,
            max(surface.get_width() for surface in surfaces) + padding * 2,
            sum(surface.get_height() for surface in surfaces) + padding * 2,
        )
        box.midbottom = (anchor.centerx, anchor.top - round(4 * self.scale))
        box.left = max(4, min(box.left, screen.get_width() - box.width - 4))
        box.top = max(4, box.top)
        pygame.draw.rect(screen, (12, 9, 7), box, border_radius=3)
        pygame.draw.rect(screen, PANEL_EDGE, box, width=1, border_radius=3)
        y = box.top + padding
        for surface in surfaces:
            screen.blit(surface, (box.centerx - surface.get_width() // 2, y))
            y += surface.get_height()

    def _draw_orb_tooltip(self, screen, player):
        if self.hovered_orb is None or not self.is_over_ui(pygame.mouse.get_pos()):
            return
        if self.hovered_orb == "health":
            text = f"Health {round(player.health)} / {player.max_health}"
            anchor = self.health_orb_center
        elif self.hovered_orb == "energy":
            text = f"Energy {round(player.energy)} / {player.max_energy}"
            anchor = self.energy_orb_center
        else:
            text = f"Mana {round(player.mana)} / {player.max_mana}"
            anchor = self.mana_orb_center
        surface = self.font.render(text, True, TEXT_COLOR)
        box = surface.get_rect(
            midbottom=(
                anchor[0],
                anchor[1]
                - (self.energy_orb_radius if self.hovered_orb == "energy" else self.orb_radius)
                - round(6 * self.scale),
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
        width = min(
            screen.get_width() - 60,
            round((680 if self.panel_key == "map" else 440) * self.scale),
        )
        preferred_height = {"map": 530, "quests": 394, "menu": 350, "char": 388}.get(self.panel_key, 320)
        height = min(
            screen.get_height() - self.hud_height - 40,
            round(preferred_height * self.scale),
        )
        panel = pygame.Rect(0, 0, width, height)
        panel.center = (
            screen.get_width() // 2,
            (screen.get_height() - self.hud_height) // 2,
        )
        self._panel_rect = panel

        shadow = panel.inflate(round(12 * self.scale), round(12 * self.scale))
        shade = pygame.Surface(shadow.size, pygame.SRCALPHA)
        shade.fill((0, 0, 0, 120))
        screen.blit(shade, shadow.topleft)

        self.draw_window(screen, panel)

        title = self.title_font.render(
            PANEL_TITLES.get(self.panel_key, ""),
            True,
            GOLD_COLOR,
        )
        screen.blit(title, title.get_rect(center=(panel.centerx, panel.top + round(34 * self.scale))))
        pygame.draw.line(
            screen,
            PANEL_INNER_EDGE,
            (panel.left + 24, panel.top + round(54 * self.scale)),
            (panel.right - 24, panel.top + round(54 * self.scale)),
        )

        content_top = panel.top + round(70 * self.scale)
        content = panel.inflate(-round(56 * self.scale), 0)
        content.top = content_top
        content.height = panel.bottom - content_top - round(22 * self.scale)

        if self.panel_key == "char":
            self._draw_char_panel(screen, player, content)
        elif self.panel_key == "inv":
            self._draw_inventory_panel(screen, content)
        elif self.panel_key == "spells":
            self._draw_text_panel(screen, content, "No spells learned.")
        elif self.panel_key == "quests":
            self.farm.draw_journal(screen, content)
        elif self.panel_key == "map":
            self._draw_map_panel(screen, player, world, scene, content)
        elif self.panel_key == "menu":
            self._draw_menu_panel(screen, content)
        elif self.panel_key == "craft":
            self._draw_crafting_panel(screen, content)

        # Highlight the hovered button after the panel, or it would be hidden.
        if self.hovered_panel_button is not None:
            for action, rect in self._panel_buttons:
                if action == self.hovered_panel_button:
                    overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
                    overlay.fill((255, 226, 150, 46))
                    screen.blit(overlay, rect.topleft)

    def draw_window(self, screen, rect, small=False):
        """Draw the carved window board, also used by the sleep screens."""
        path = SMALL_WINDOW_PATH if small else WINDOW_PATH
        key = (path, rect.size)
        if key not in self._window_art:
            art = pygame.image.load(str(path)).convert_alpha()
            height = min(
                art.get_height(),
                round(rect.height * art.get_width() / rect.width),
            )
            if height < art.get_height():
                # Take the extra height out of the middle, not the carving.
                bottom = min(40, height // 2)
                short = pygame.Surface((art.get_width(), height), pygame.SRCALPHA)
                short.blit(art, (0, 0), (0, 0, art.get_width(), height - bottom))
                short.blit(
                    art,
                    (0, height - bottom),
                    (0, art.get_height() - bottom, art.get_width(), bottom),
                )
                art = short
            self._window_art[key] = pygame.transform.smoothscale(art, rect.size)
        screen.blit(self._window_art[key], rect)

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

        row_height = max(72, round(98 * self.scale))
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
            material_lines = [
                self.log_font.render(
                    f"{name} {self.item_count(name)}/{count}",
                    True,
                    TEXT_COLOR if self.item_count(name) >= count else DIM_TEXT_COLOR,
                )
                for name, count in recipe["ingredients"]
            ]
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
            line_y = rect.top + 4 + title.get_height()
            for line in material_lines:
                screen.blit(line, (text_x, line_y))
                line_y += round(17 * self.scale)
            screen.blit(effect, (text_x, rect.bottom - effect.get_height() - 5))
            screen.set_clip(previous_clip)
            if available:
                self._panel_buttons.append((f"craft:{recipe_key}", button_rect))

    def _draw_char_panel(self, screen, player, content):
        rows = [
            ("Level", str(player.level)),
            ("Health", f"{round(player.health)} / {player.max_health}"),
            ("Mana", f"{round(player.mana)} / {player.max_mana}"),
            ("Energy", f"{round(player.energy)} / {player.max_energy}"),
            ("Damage", player.damage_text),
            ("Gold", str(player.gold)),
            ("Experience", str(player.experience)),
            ("Farming level", str(player.farm_level)),
        ]
        y = content.top
        line_height = self.font.get_linesize() + round(14 * self.scale)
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
        columns, rows = PACK_COLUMNS, PACK_ROWS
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
                draw_quality(screen, cell, item)
            count = item.get("count", 1)
            if count > 1:
                self._draw_slot_count(screen, cell, count)
        hovered = self.inventory_item_at(pygame.mouse.get_pos())
        if hovered is not None:
            self._draw_item_tooltip(screen, self.inventory[hovered], cells[hovered])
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
        if self._overview is None or self._overview[0] is not world:
            self._overview = (world, build_overview(world))
        screen.blit(
            pygame.transform.scale(self._overview[1], (map_width, map_height)),
            (left, top),
        )
        for place in world.get("places", ()):
            # Just the short name; the English one would crowd the map.
            name = place["name"].split(" (")[0]
            label = self.log_font.render(name, True, TEXT_COLOR)
            rect = label.get_rect(
                center=(
                    round(left + (place["at"][0] + 0.5) * tile_size),
                    round(top + (place["at"][1] + 0.5) * tile_size),
                )
            )
            rect.clamp_ip((left, top, map_width, map_height))
            outline = self.log_font.render(name, True, (12, 8, 6))
            for offset in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                screen.blit(outline, rect.move(offset))
            screen.blit(label, rect)
        marker = (
            round(left + (player.x + 0.5) * tile_size),
            round(top + (player.y + 0.5) * tile_size),
        )
        pygame.draw.circle(screen, MINIMAP_PLAYER_EDGE, marker, 5)
        pygame.draw.circle(screen, MINIMAP_PLAYER, marker, 3)

    def menu_choices(self):
        if self.save_callback is None:
            return (("resume", "Resume"), ("quit", "Quit"))
        again = "Erase and start over?" if self.sure_to_restart else "New game"
        return (("resume", "Resume"), ("save", "Save game"), ("restart", again), ("quit", "Save and quit"))

    def _draw_menu_panel(self, screen, content):
        note = self.font.render("Game paused.", True, TEXT_COLOR)
        screen.blit(
            note,
            note.get_rect(center=(content.centerx, content.top + note.get_height())),
        )
        button_width = min(content.width, round(210 * self.scale))
        button_height = round(30 * self.scale)
        gap = round(12 * self.scale)
        y = content.top + note.get_height() * 2 + round(22 * self.scale)
        for action, label in self.menu_choices():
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
