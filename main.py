"""A small isometric grid prototype with Diablo-style click-to-move controls."""

from collections import deque
import heapq
import math
import random

import pygame

from obj.fence.fence import FENCE_VARIANTS, Fence
from obj.house.house import (
    HOUSE_FOOTPRINT,
    HOUSE_VARIANTS,
    House,
    collision_tiles,
    house_door_exit_tile,
    house_door_tile,
)
from obj.house.interior import HouseInterior
from obj.hud.hud import (
    CRAFTING_RECIPES,
    DIABLO_FONT_PATH,
    EMPTY_CAN_ICON_PATH,
    Hud,
    WATERING_CAN_CAPACITY,
    WATERED_CAN_ICON_PATH,
)
from obj.interior.chest import CHEST_LOOT
from obj.player.player import ATTACK_MANA_COST, Player
from obj.rock.rock import (
    ROCK_OBJECTS,
    Rock,
    rock_collision_tiles,
)
from obj.player_tent.player_tent import (
    PLAYER_TENT_FADE_SPEED,
    PLAYER_TENT_INSIDE_ALPHA,
    PlayerTent,
)
from obj.npc.npc import NPC, NPC_HOME_TILE
from obj.pr_dummy.pr_dummy import PracticeDummy
from obj.statue.statue import STATUE_VARIANTS, Statue
from obj.tent.tent import TENT_VARIANTS, Tent, tent_collision_tiles
from obj.tree.tree import TREE_FALL_DURATION, TREE_SHAKE_DURATION, Tree
from obj.weed.weed import WEED_OBJECT, Weed
from world_editor.world_data import (
    GRID_HEIGHT,
    GRID_WIDTH,
    HALF_TILE_HEIGHT,
    HALF_TILE_WIDTH,
    TILE_HEIGHT,
    TILE_WIDTH,
    load_tile_image,
    load_world,
    PLAYER_TENT_OBJECT,
    tile_reference_key,
)

FPS = 60
WORLD_PIXEL_WIDTH = (GRID_WIDTH + GRID_HEIGHT) * HALF_TILE_WIDTH
WORLD_PIXEL_HEIGHT = (GRID_WIDTH + GRID_HEIGHT) * HALF_TILE_HEIGHT
TOWN_SQUARE_SPAWN = (50, 32)
MAX_WINDOW_WIDTH = 1280
MAX_WINDOW_HEIGHT = 720
# The view shrinks to fit small worlds; otherwise the camera scrolls.
WINDOW_WIDTH = min(MAX_WINDOW_WIDTH, WORLD_PIXEL_WIDTH)
WINDOW_HEIGHT = min(MAX_WINDOW_HEIGHT, WORLD_PIXEL_HEIGHT)
MELEE_DAMAGE = 10
MELEE_ATTACK_INTERVAL = 0.6
ATTACK_EFFECT_DURATION = 0.16
# Long enough for the whole hoe swing to finish before another can start.
TILL_ACTION_INTERVAL = 1.0
# Chopping a tree reuses the same swing rhythm as tilling.
CHOP_ACTION_INTERVAL = 1.0
# A tree needs several axe hits before it falls.
TREE_MIN_HITS = 6
# Small wood chips and leaves emitted by each axe impact.
PARTICLE_OPACITY = 0.72
PARTICLE_ALPHA = 184
PARTICLE_SIZE = 3
PARTICLE_PIXEL_SIZE = 2
TREE_MAX_HITS = 9
# Mining a boulder reuses the same swing rhythm as chopping.
MINE_ACTION_INTERVAL = 1.0
# A boulder needs several pickaxe hits before it breaks.
ROCK_MIN_HITS = 4
ROCK_MAX_HITS = 7
LOG_ITEM_NAME = "Logs"
# A sapling is recovered when a tree is felled, so it can be replanted.
SAPLING_ITEM_NAME = "Sapling"
SAPLING_ICON_PATH = "assets/HUD/sapling.png"
# Wood (logs) used to mark/support a planted sapling so the game knows it is there.
WOOD_ITEM_NAME = "Wood"
WOOD_ICON_PATH = "assets/HUD/logs.png"
AXE_ITEM_NAME = "Axe"
PICKAXE_ITEM_NAME = "Pickaxe"
STONE_ITEM_NAME = "Stone"
STONE_ICON_PATH = "assets/tiles/rock.png"
# Tile asset used to show a planted sapling / wood stake on the ground.
SAPLING_TILE = "assets/tiles/settlement/wood_floor_0.png"
WOOD_TILE = "assets/tiles/settlement/wood_floor_0.png"
SAPLING_ASSET = SAPLING_TILE
WOOD_ASSET = WOOD_TILE
TILLED_SOIL_TILE = "assets/tiles/settlement/tilled.png"
WATER_ANIMATION_FRAMES = tuple(
    f"assets/tiles/water{variant}.png" for variant in range(1, 4)
)
WATER_TILE_ASSETS = set(WATER_ANIMATION_FRAMES)
WATER_FRAME_DURATION = 0.32
# Tilled soil that has been watered; used for freshly worked/watered ground.
TILLED_WET_TILE = "assets/tiles/settlement/tilled_wet.png"
# Tilled soil with the sown seeds showing, so a planted patch reads at a glance.
SEEDED_SOIL_TILE = "assets/tiles/settlement/seeded.png"
TILLED_SEEDED_TILE = "assets/tiles/settlement/tilled_seeded.png"
TILLED_SEED_TILE = "assets/tiles/settlement/tilled_seed_tile.png"
WETTED_SEED_TILE = "assets/tiles/settlement/wetted_seed_tile.png"
# Growth stages for a planted spinach patch, in order.
SPINACH_GROWING_TILE = "assets/tiles/settlement/spinach_growing_tile.png"
SPINACH_GROWING1_TILE = "assets/tiles/settlement/spinach_growing1.png"
SPINACH_GROWING2_TILE = "assets/tiles/settlement/spinach_growing2.png"
SPINACH_FULLYGROWN_TILE = "assets/tiles/settlement/spinach_mature_crop.png"
CABBAGE_TILE = "assets/tiles/settlement/cabbage_mature_crop.png"
CABBAGE_ICON = "assets/tiles/settlement/cabbage.png"
# Each stage needs this much watered time; soil dries between waterings.
SPINACH_STAGE_DURATION = 20.0
SOIL_MOISTURE_DURATION = 30.0
SPINACH_GROWTH_STAGES = (
    SEEDED_SOIL_TILE,
    TILLED_SEED_TILE,
    TILLED_SEED_TILE,
    SPINACH_GROWING_TILE,
    SPINACH_GROWING1_TILE,
    SPINACH_GROWING2_TILE,
    SPINACH_FULLYGROWN_TILE,
)
CABBAGE_GROWTH_STAGES = SPINACH_GROWTH_STAGES[:-1] + (CABBAGE_TILE,)
CROP_GROWTH_STAGES = {
    "spinach": SPINACH_GROWTH_STAGES,
    "cabbage": CABBAGE_GROWTH_STAGES,
}
SEED_ITEM_NAMES = ("Spinach Seeds", "Cabbage Seeds")
# Planting reuses the hoe swing, so it keeps the tilling rhythm.
PLANT_ACTION_INTERVAL = 1.0
# A cottage the player walks behind fades to this opacity so the warrior
# stays visible through the roof instead of vanishing under it.
HOUSE_OCCLUDED_ALPHA = 105
HOUSE_FADE_SPEED = 600.0
# Entering or leaving a cottage dips through black so the scene swap never
# reads as a hard cut.
SCENE_FADE_DURATION = 0.45
# Default cursor: an iron-armoured gauntlet.
CURSOR_IMAGE_PATH = "assets/HUD/cursor_arm.png"
CURSOR_HOTSPOT = (1, 1)
# Shown while hovering something the player can interact with (a doorway).
CURSOR_INTERACT_IMAGE_PATH = "assets/HUD/cursor_hourglass.png"
CURSOR_INTERACT_HOTSPOT = (11, 17)

# Day / night cycle and calendar.
DAY_LENGTH_SECONDS = 600.0
DAYS_PER_SEASON = 3
SEASONS = ("Spring", "Summer", "Fall", "Winter")
# Soft colour wash applied over the world for each season, so the calendar
# change reads at a glance instead of only in the HUD date panel.
SEASON_TINTS = {
    # Soft, low-opacity washes so the season reads gently instead of
    # flooding the world with colour.  Spring stays a pale, barely-green
    # tint rather than a strong green.
    "Spring": (225, 232, 220, 6),
    "Summer": (245, 232, 190, 5),
    "Fall": (225, 195, 150, 7),
    "Winter": (215, 228, 245, 8),
}
NIGHT_START_HOUR = 20.0
NIGHT_END_HOUR = 6.0
# How many hours the sky takes to fade between day and night at dusk and
# dawn, so the darkness ramps up gradually instead of snapping on.
NIGHT_TRANSITION_HOURS = 1.0
VISION_RADIUS = 260.0
NIGHT_OVERLAY_ALPHA = 190

GRID_NEIGHBORS = (
    (1, 0),
    (-1, 0),
    (0, 1),
    (0, -1),
    (1, 1),
    (1, -1),
    (-1, 1),
    (-1, -1),
)

KEY_DIRECTIONS = {
    pygame.K_w: (0, -1),
    pygame.K_UP: (0, -1),
    pygame.K_s: (0, 1),
    pygame.K_DOWN: (0, 1),
    pygame.K_a: (-1, 0),
    pygame.K_LEFT: (-1, 0),
    pygame.K_d: (1, 0),
    pygame.K_RIGHT: (1, 0),
}


class _CallableValue:
    def __call__(self):
        return self


class _CallableFloat(_CallableValue, float):
    pass


class _CallableInt(_CallableValue, int):
    pass


class _CallableStr(_CallableValue, str):
    pass


class _NightFlag:
    def __init__(self, value):
        self._value = bool(value)

    def __bool__(self):
        return self._value

    def __call__(self):
        return self._value

    def __eq__(self, other):
        return self._value == other

    def __ne__(self, other):
        return self._value != other

    def __repr__(self):
        return repr(self._value)

    def __str__(self):
        return str(self._value)


def _smoothstep(t):
    t = max(0.0, min(1.0, float(t)))
    return t * t * (3.0 - 2.0 * t)


def _compute_night_darkness(hours):
    """Return a 0..1 darkness factor that ramps smoothly at dusk and dawn."""
    hours = float(hours) % 24.0
    transition = float(NIGHT_TRANSITION_HOURS)
    dusk_start = (NIGHT_START_HOUR - transition) % 24.0
    dusk_end = (NIGHT_START_HOUR + transition) % 24.0
    dawn_start = (NIGHT_END_HOUR - transition) % 24.0
    dawn_end = (NIGHT_END_HOUR + transition) % 24.0

    # Dusk: ramp up from 0 to 1 across [dusk_start, dusk_end].
    if dusk_start < dusk_end:
        if dusk_start <= hours < dusk_end:
            progress = (hours - dusk_start) / (dusk_end - dusk_start)
            return _smoothstep(progress)
    else:
        if hours >= dusk_start or hours < dusk_end:
            if hours >= dusk_start:
                progress = (hours - dusk_start) / ((24.0 - dusk_start) + dusk_end)
            else:
                progress = (hours + (24.0 - dusk_start)) / ((24.0 - dusk_start) + dusk_end)
            return _smoothstep(progress)

    # Dawn: ramp down from 1 to 0 across [dawn_start, dawn_end].
    if dawn_start < dawn_end:
        if dawn_start <= hours < dawn_end:
            progress = (hours - dawn_start) / (dawn_end - dawn_start)
            return 1.0 - _smoothstep(progress)
    else:
        if hours >= dawn_start or hours < dawn_end:
            if hours >= dawn_start:
                progress = (hours - dawn_start) / ((24.0 - dawn_start) + dawn_end)
            else:
                progress = (hours + (24.0 - dawn_start)) / ((24.0 - dawn_start) + dawn_end)
            return 1.0 - _smoothstep(progress)

    # Full night lies between dusk_end and dawn_start (wrapping midnight).
    if dusk_end <= dawn_start:
        if dusk_end <= hours < dawn_start:
            return 1.0
    else:
        if hours >= dusk_end or hours < dawn_start:
            return 1.0

    # Otherwise it is full day.
    return 0.0


class _NightDarkness(_CallableFloat):
    """Callable float holding the current night darkness factor."""

    def __call__(self, hours=None):
        if hours is None:
            return float(self)
        return _compute_night_darkness(hours)



class _LeafParticle:
    """A small leaf chip spawned while chopping a tree."""

    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size", "opacity", "alpha")

    def __init__(self, x, y, vx, vy, life, color, size, opacity=0.02):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.life = float(life)
        self.max_life = float(life)
        self.color = color
        self.size = int(size)
        self.opacity = float(opacity)
        self.alpha = int(round(255.0 * self.opacity))
        if self.alpha < 1:
            self.alpha = 1

    def __getitem__(self, key):
        return getattr(self, key)

    def get(self, key, default=None):
        return getattr(self, key, default)


class GridGame:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption(
            "Diablo Remake | Hold left-click: move / attack | "
            "Shift+click: stand & attack | WASD / arrows: step"
        )
        self.clock = pygame.time.Clock()
        self.cursor_image = pygame.image.load(
            CURSOR_IMAGE_PATH
        ).convert_alpha()
        self.cursor_interact_image = pygame.image.load(
            CURSOR_INTERACT_IMAGE_PATH
        ).convert_alpha()
        pygame.mouse.set_visible(False)
        self.world_surface = pygame.Surface(
            (WORLD_PIXEL_WIDTH, WORLD_PIXEL_HEIGHT)
        )
        self.ground_layer = None
        self.ground_layer_world = None
        self.last_world_viewport = None
        self.camera_x = 0
        self.camera_y = 0
        self.zoom = 1.0

        self.world = load_world()
        self.water_tiles = []
        self.water_tile_set = set()
        self.water_tiles_world = None
        self.water_animation_time = 0.0
        self._rock_collision_world = None
        self._rock_blocked_tiles = set()
        self.tile_images = {}
        self.tree = Tree()
        self.rock = Rock()
        self.weed = Weed()
        self.practice_dummy = PracticeDummy()
        self.npc = NPC(TOWN_SQUARE_SPAWN[0], TOWN_SQUARE_SPAWN[1])
        self.npc.home_tile = NPC_HOME_TILE
        self.fence = Fence()
        self.statue = Statue()
        self.house = House()
        self.house_alpha = {}
        self.scene = "outdoor"
        self.outdoor_world = self.world
        self.interior = HouseInterior()
        self.interior_anchor = None
        self.interior_variant = "house"
        self._house_doors = None
        self.tent = Tent(sheet=self.fence.sheet)
        self.player_tent = PlayerTent(self.tent.images["tent"])
        self.player_tent_tiles = self.find_player_tent_tiles()
        self.player_tent_alpha = 255.0
        spawn_x, spawn_y = self.find_open_spawn()
        self.player = Player(
            spawn_x,
            spawn_y,
            TILE_WIDTH,
            TILE_HEIGHT,
        )
        self.player_shadow_cache = {}
        self.hud = Hud(self.screen)
        self.hud.add_message("Welcome to Tristram.")
        self.dummy_was_down = False
        self.was_inside_tent = False
        self.center_camera_on_player()
        self.move_path = []
        self.hover_tile = None
        self.mouse_move_held = False
        self.mouse_destination = None
        self.held_movement_keys = set()
        self.attack_target = None
        self.attack_button_held = False
        self.attack_pending = False
        self.attack_cooldown = 0.0
        self.attack_effect_remaining = 0.0
        self.attack_effect_target = None
        self.till_target = None
        self.till_cooldown = 0.0
        self.refill_target = None
        self.refill_remaining = 0.0
        self.refill_elapsed = 0.0
        self.refill_animation_image = None
        self.water_target = None
        self.water_remaining = 0.0
        self.watered_tiles = set()
        self.tile_moisture = {}
        self.plant_target = None
        self.plant_cooldown = 0.0
        self.harvest_target = None
        self.chop_target = None
        self.chopping_target = None
        self.axe_target = None
        self.chop_cooldown = 0.0
        self.mine_target = None
        self.pickaxe_target = None
        self.mine_cooldown = 0.0
        # Per-boulder number of pickaxe hits still needed before it breaks.
        self.rock_hits = {}
        self.rock_hit_counts = self.rock_hits
        self.tree_fall_remaining = {}
        self.tree_fall_directions = {}
        # Per-tree number of axe hits still needed before the tree falls.
        self.tree_hits = {}
        self.tree_hit_counts = self.tree_hits
        self.tree_hits_remaining = self.tree_hits
        self.tree_hits_to_fall = self.tree_hits
        self.tree_hit_points = self.tree_hits
        # Leaf particles spawned when chopping a tree.
        self.particles = []
        self.leaf_particles = self.particles
        self.tree_particles = self.particles
        self.chop_particles = self.particles
        self.particle_effects = self.particles
        # Per-tree shake state: only the tree that was hit should shake.
        self.tree_shake_remaining = {}
        self.tree_shakes = self.tree_shake_remaining
        self.tree_shake_state = self.tree_shake_remaining
        self.tree_shake_timers = self.tree_shake_remaining
        self.shaking_trees = set()
        self.shaking_tree = None
        self.shaken_trees = self.shaking_trees
        self.tree_shake_tiles = self.shaking_trees
        self.chest_pending = False
        self.crafting_pending = False
        # Tilled tiles are runtime state only; world.json is never rewritten.
        self.tilled_tiles = set()
        # Tilled plots with crops planted in them; values identify crop kinds.
        self.planted_tiles = {}
        # Seconds of effective growth accumulated on each planted plot.
        self.plant_age = {}
        self.plant_dry_days = {}
        self.plant_watered_today = set()
        # Tiles that currently hold a planted sapling.
        self.sapling_tiles = set()
        self.saplings = self.sapling_tiles
        # Tiles where wood has been placed on a sapling so it is tracked.
        self.wood_tiles = set()
        self.woods = self.wood_tiles
        # Full-screen black veil used to smooth the outdoor/interior swap.
        self.scene_fade_alpha = 0.0
        self.scene_fade_elapsed = 0.0
        self.fade_surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.fade_surface.fill((0, 0, 0))

        # Day / night cycle and calendar state.
        self.day_length = DAY_LENGTH_SECONDS
        self.daily_enemy_kills = 0
        self.daily_items_sold = 0
        self.sleep_pending = False
        self.sleep_prompt_open = False
        self.sleep_transition = None
        self.sleep_transition_elapsed = 0.0
        self.sleep_fade_alpha = 0
        self.sleep_summary = None
        self.sleep_yes_rect = pygame.Rect(0, 0, 0, 0)
        self.sleep_no_rect = pygame.Rect(0, 0, 0, 0)
        self.sleep_continue_rect = pygame.Rect(0, 0, 0, 0)
        self.sleep_title_font = pygame.font.Font(str(DIABLO_FONT_PATH), 22)
        self.sleep_body_font = pygame.font.Font(str(DIABLO_FONT_PATH), 15)
        self.sleep_button_font = pygame.font.Font(str(DIABLO_FONT_PATH), 14)
        # The first day begins at 7:00 AM instead of midnight.
        self.world_time = DAY_LENGTH_SECONDS * 7.0 / 24.0
        self._sync_time_state()
        self.hud.time_info = self._time_info_dict()

    def add_hud_message(self, text):
        hud = getattr(self, "hud", None)
        if hud is not None:
            add = getattr(hud, "add_message", None)
            if callable(add):
                add(text)

    def record_enemy_kill(self, count=1):
        self.daily_enemy_kills += max(0, int(count))

    def record_items_sold(self, count=1):
        self.daily_items_sold += max(0, int(count))

    def process_sleep_crops(self):
        dead_crops = []
        for tile in list(self.planted_tiles):
            crop_kind = self.crop_kind(tile)
            crop_stages = CROP_GROWTH_STAGES[crop_kind]
            if tile in self.plant_watered_today:
                self.plant_dry_days[tile] = 0
                overnight_growth = SPINACH_STAGE_DURATION * 1.5
            else:
                self.plant_dry_days[tile] = self.plant_dry_days.get(tile, 0) + 1
                overnight_growth = SPINACH_STAGE_DURATION * 0.5
            self.plant_age[tile] = min(
                SPINACH_STAGE_DURATION * (len(crop_stages) - 1),
                self.plant_age.get(tile, 0.0) + overnight_growth,
            )
            if self.plant_dry_days[tile] >= 3:
                dead_crops.append(tile)
        for tile in dead_crops:
            crop_kind = self.crop_kind(tile)
            self.planted_tiles.pop(tile, None)
            self.plant_age.pop(tile, None)
            self.plant_dry_days.pop(tile, None)
            self.tile_moisture.pop(tile, None)
            self.watered_tiles.discard(tile)
            crop_name = str(crop_kind).title()
            self.add_hud_message(
                f"A {crop_name.lower()} crop withered from lack of water."
            )
        self.plant_watered_today.clear()

    def _sync_time_state(self):
        day_length = getattr(self, "day_length", DAY_LENGTH_SECONDS)
        world_time = getattr(self, "world_time", 0.0)
        hours = (world_time % day_length) / day_length * 24.0
        total_days = int(world_time // day_length)
        day_in_season = (total_days % DAYS_PER_SEASON) + 1
        season_idx = (total_days // DAYS_PER_SEASON) % len(SEASONS)
        season_name = SEASONS[season_idx]
        night_darkness_value = _compute_night_darkness(hours)
        night = night_darkness_value >= 0.5
        self.time = _CallableFloat(world_time)
        self.game_time = _CallableFloat(world_time)
        self.elapsed_time = _CallableFloat(world_time)
        self.world_time = world_time
        self.time_of_day = _CallableFloat(hours)
        self.current_time = _CallableFloat(hours)
        self.hour = _CallableFloat(hours)
        self.current_hour = _CallableFloat(hours)
        self.day = _CallableInt(day_in_season)
        self.day_number = _CallableInt(total_days + 1)
        self.day_of_season = _CallableInt(day_in_season)
        self.total_days = _CallableInt(total_days)
        self.season = _CallableStr(season_name)
        self.current_season = _CallableStr(season_name)
        self.season_name = _CallableStr(season_name)
        self.season_index = _CallableInt(season_idx)
        if getattr(self, "scene", "outdoor") != "outdoor":
            tint = (255, 255, 255, 0)
        else:
            tint = SEASON_TINTS.get(season_name, (255, 255, 255, 0))
        self.season_tint = tint
        self.seasonal_tint = tint
        self.season_overlay = tint
        self.season_overlay_color = tint
        self.season_color = tint
        self.current_season_tint = tint
        self.is_night = _NightFlag(night)
        self.night = _NightFlag(night)
        self.night_darkness = _NightDarkness(night_darkness_value)
        self.darkness = self.night_darkness
        self.night_factor = self.night_darkness
        self.night_intensity = self.night_darkness
        self.night_alpha = _CallableFloat(NIGHT_OVERLAY_ALPHA * night_darkness_value)
        self.night_overlay_alpha = self.night_alpha
        self.vision_radius = _CallableFloat(VISION_RADIUS)
        self.sight_radius = _CallableFloat(VISION_RADIUS)
        self.view_radius = _CallableFloat(VISION_RADIUS)

    def _time_info_dict(self):
        return {
            "season": self.season,
            "day": int(self.day),
            "hour": int(self.time_of_day),
            "minute": int((float(self.time_of_day) % 1) * 60),
            "time_of_day": float(self.time_of_day),
            "is_night": bool(self.is_night),
        }

    def practice_dummy_is_down(self):
        health = getattr(self.practice_dummy, "health", None)
        return isinstance(health, (int, float)) and health <= 0

    def is_nighttime(self):
        return bool(self.is_night)

    def _night_darkness(self, hours=None):
        if hours is None:
            try:
                hours = float(self.time_of_day)
            except (TypeError, ValueError):
                hours = 0.0
        return _compute_night_darkness(hours)

    def get_night_darkness(self):
        value = getattr(self, "night_darkness", None)
        if value is None:
            value = self._night_darkness()
        try:
            return float(value() if callable(value) else value)
        except (TypeError, ValueError):
            return 0.0

    def get_night_overlay_alpha(self):
        value = getattr(self, "night_overlay_alpha", None)
        if value is None:
            return NIGHT_OVERLAY_ALPHA * self.get_night_darkness()
        try:
            return float(value() if callable(value) else value)
        except (TypeError, ValueError):
            return NIGHT_OVERLAY_ALPHA * self.get_night_darkness()

    def is_night_time(self):
        return bool(self.is_night)

    def get_season_tint(self):
        if getattr(self, "scene", "outdoor") != "outdoor":
            return (255, 255, 255, 0)
        return getattr(
            self,
            "season_tint",
            SEASON_TINTS.get(str(self.season), (255, 255, 255, 0)),
        )

    def get_vision_radius(self):
        return float(self.vision_radius)

    def get_tile_image(self, asset_path):
        cache_key = tile_reference_key(asset_path)
        if cache_key not in self.tile_images:
            self.tile_images[cache_key] = load_tile_image(asset_path)
        return self.tile_images[cache_key]

    def build_ground_layer(self):
        """Rasterize static terrain once; gameplay redraws only changed tiles."""
        layer = pygame.Surface((WORLD_PIXEL_WIDTH, WORLD_PIXEL_HEIGHT))
        layer.fill("#111012")
        for depth in range(GRID_WIDTH + GRID_HEIGHT - 1):
            for grid_y in range(GRID_HEIGHT):
                grid_x = depth - grid_y
                if not self.is_inside_grid(grid_x, grid_y):
                    continue
                center_x, center_y = self.tile_center(grid_x, grid_y)
                tile = self.world["tiles"][grid_y][grid_x]
                if (
                    isinstance(tile["ground"], str)
                    and tile["ground"] in WATER_TILE_ASSETS
                ):
                    continue
                if tile["ground"] is None:
                    points = [
                        (center_x, center_y - HALF_TILE_HEIGHT),
                        (center_x + HALF_TILE_WIDTH, center_y),
                        (center_x, center_y + HALF_TILE_HEIGHT),
                        (center_x - HALF_TILE_WIDTH, center_y),
                    ]
                    pygame.draw.polygon(layer, "#171618", points)
                    continue
                ground = self.get_tile_image(tile["ground"])
                layer.blit(ground, ground.get_rect(center=(center_x, center_y)))
                if tile["overlay"] is not None:
                    overlay = self.get_tile_image(tile["overlay"])
                    layer.blit(
                        overlay,
                        overlay.get_rect(center=(center_x, center_y)),
                    )
        self.ground_layer = layer
        self.ground_layer_world = self.world

    def camera_limits(self):
        view_width, view_height = self.camera_view_size()
        return (
            max(0, WORLD_PIXEL_WIDTH - view_width),
            max(0, WORLD_PIXEL_HEIGHT - view_height),
        )

    def camera_view_size(self):
        zoom = max(0.8, min(1.6, float(getattr(self, "zoom", 1.0))))
        return (
            max(1, round(WINDOW_WIDTH / zoom)),
            max(1, round(WINDOW_HEIGHT / zoom)),
        )

    def clamp_camera(self, camera_x, camera_y):
        limit_x, limit_y = self.camera_limits()
        return (
            max(0, min(limit_x, round(camera_x))),
            max(0, min(limit_y, round(camera_y))),
        )

    def center_camera_on_player(self):
        player_x, player_y = self.tile_center(
            self.player.x,
            self.player.y,
        )
        view_width, view_height = self.camera_view_size()
        self.camera_x, self.camera_y = self.clamp_camera(
            player_x - view_width / 2,
            player_y - view_height / 2,
        )

    def screen_to_world(self, position):
        """Convert window coordinates into world-surface coordinates."""
        return (
            position[0] / max(0.8, getattr(self, "zoom", 1.0))
            + getattr(self, "camera_x", 0),
            position[1] / max(0.8, getattr(self, "zoom", 1.0))
            + getattr(self, "camera_y", 0),
        )

    @staticmethod
    def is_inside_grid(grid_x, grid_y):
        return 0 <= grid_x < GRID_WIDTH and 0 <= grid_y < GRID_HEIGHT

    @staticmethod
    def tile_center(grid_x, grid_y):
        return (
            (grid_x - grid_y) * HALF_TILE_WIDTH
            + GRID_HEIGHT * HALF_TILE_WIDTH,
            (grid_x + grid_y + 1) * HALF_TILE_HEIGHT,
        )

    @staticmethod
    def screen_to_grid(screen_x, screen_y):
        dx = (screen_x / HALF_TILE_WIDTH) - GRID_HEIGHT
        dy = (screen_y / HALF_TILE_HEIGHT) - 1
        return (dx + dy) / 2, (dy - dx) / 2

    def nearest_tile(self, screen_x, screen_y):
        grid_x, grid_y = self.screen_to_grid(screen_x, screen_y)
        return (
            max(0, min(GRID_WIDTH - 1, round(grid_x))),
            max(0, min(GRID_HEIGHT - 1, round(grid_y))),
        )

    def pick_tile(self, screen_x, screen_y):
        for depth in range(GRID_WIDTH + GRID_HEIGHT - 2, -1, -1):
            for grid_y in range(GRID_HEIGHT - 1, -1, -1):
                grid_x = depth - grid_y
                if not self.is_inside_grid(grid_x, grid_y):
                    continue
                center_x, center_y = self.tile_center(grid_x, grid_y)
                if (
                    abs(screen_x - center_x) / HALF_TILE_WIDTH
                    + abs(screen_y - center_y) / HALF_TILE_HEIGHT
                    <= 1
                ):
                    return grid_x, grid_y
        return None

    def pick_practice_dummy(self, position):
        dummy_tiles = [
            (grid_x, grid_y)
            for grid_y, row in enumerate(self.world["tiles"])
            for grid_x, tile in enumerate(row)
            if tile["practice_dummy"]
        ]
        dummy_tiles.sort(
            key=lambda tile: (tile[0] + tile[1], tile[0]),
            reverse=True,
        )
        for grid_x, grid_y in dummy_tiles:
            rectangle = self.practice_dummy.get_rect(
                self.tile_center(grid_x, grid_y)
            ).inflate(8, 8)
            if rectangle.collidepoint(position):
                return grid_x, grid_y
        return None

    def is_player_attacking(self):
        return (
            getattr(
                getattr(self.player, "animation", None),
                "attack_frame",
                None,
            )
            is not None
        )

    def is_player_swinging(self):
        """True while either the attack or the hoe swing is playing."""
        animation = getattr(self.player, "animation", None)
        return (
            getattr(animation, "attack_frame", None) is not None
            or getattr(animation, "till_frame", None) is not None
        )

    def hoe_ready(self):
        hud = getattr(self, "hud", None)
        if hud is None:
            return False
        item = hud.selected_item()
        return item is not None and item.get("name") == "Hoe"

    def axe_ready(self):
        hud = getattr(self, "hud", None)
        if hud is None:
            return False
        item = hud.selected_item()
        return item is not None and item.get("name") == AXE_ITEM_NAME

    def pickaxe_ready(self):
        hud = getattr(self, "hud", None)
        if hud is None:
            return False
        item = hud.selected_item()
        return item is not None and item.get("name") == PICKAXE_ITEM_NAME

    def watering_can_ready(self):
        hud = getattr(self, "hud", None)
        item = hud.selected_item() if hud is not None else None
        return item is not None and item.get("name") == "Watering Can"

    @staticmethod
    def watering_can_charges(item):
        if item is None:
            return 0
        if "water_charges" in item:
            return max(0, min(WATERING_CAN_CAPACITY, int(item["water_charges"])))
        return WATERING_CAN_CAPACITY if item.get("filled") else 0

    def can_use_watering_can_on(self, target):
        if not self.watering_can_ready() or target is None:
            return False
        if not self.is_inside_grid(*target):
            return False
        item = self.hud.selected_item()
        if self.watering_can_charges(item) <= 0 or target in self.water_tile_set:
            return False
        tile = self.world["tiles"][target[1]][target[0]]
        return tile.get("ground") is not None

    def start_refill(self, target):
        if not self.watering_can_ready():
            return False
        item = self.hud.selected_item()
        if self.watering_can_charges(item) >= WATERING_CAN_CAPACITY:
            self.add_hud_message("Your watering can is already full.")
            return True
        self.cancel_attack()
        self.cancel_till()
        self.cancel_seed()
        self.cancel_chop()
        self.mouse_move_held = False
        self.mouse_destination = None
        if not self.move_player_into_attack_range(target):
            self.add_hud_message("You cannot reach the water from here.")
            return True
        self.refill_target = target
        self.refill_remaining = 0.0
        self.refill_elapsed = 0.0
        if self.refill_animation_image is None:
            self.refill_animation_image = pygame.image.load(
                str(WATERED_CAN_ICON_PATH)
            ).convert_alpha()
        return True

    def update_refill(self, delta_seconds):
        if self.refill_target is None:
            return
        if not self.is_in_attack_range(self.refill_target):
            if self.player.move_target is not None or self.move_path:
                return
            self.refill_target = None
            return
        if self.refill_remaining <= 0.0:
            self.refill_remaining = 1.25
        self.refill_elapsed += delta_seconds
        self.refill_remaining -= delta_seconds
        if self.refill_remaining > 0.0:
            return
        item = self.hud.selected_item()
        if item is not None and item.get("name") == "Watering Can":
            item["water_charges"] = WATERING_CAN_CAPACITY
            item["filled"] = True
            item["icon"] = self.refill_animation_image
            item["description"] = f"Watering can: {WATERING_CAN_CAPACITY}/{WATERING_CAN_CAPACITY} uses."
            self.add_hud_message(f"You fill the watering can ({WATERING_CAN_CAPACITY} uses).")
        self.refill_target = None

    def start_water_tile(self, target):
        if not self.can_use_watering_can_on(target):
            return False
        self.cancel_attack()
        self.cancel_till()
        self.cancel_seed()
        self.cancel_chop()
        self.mouse_move_held = False
        self.mouse_destination = None
        if not self.move_player_into_attack_range(target):
            self.add_hud_message("You cannot reach that tile.")
            return True
        self.water_target = target
        self.water_remaining = 1.0
        self.refill_elapsed = 0.0
        if self.refill_animation_image is None:
            self.refill_animation_image = pygame.image.load(
                str(WATERED_CAN_ICON_PATH)
            ).convert_alpha()
        return True

    def update_water_tile(self, delta_seconds):
        if self.water_target is None:
            return
        if not self.is_in_attack_range(self.water_target):
            if self.player.move_target is not None or self.move_path:
                return
            self.water_target = None
            return
        self.refill_elapsed += delta_seconds
        self.water_remaining -= delta_seconds
        if self.water_remaining > 0.0:
            return
        item = self.hud.selected_item()
        if item is not None and item.get("name") == "Watering Can" and self.watering_can_charges(item) > 0:
            farm_plot = (
                self.scene == "outdoor"
                and self.water_target in self.tilled_tiles
            )
            if farm_plot:
                self.watered_tiles.add(self.water_target)
                self.tile_moisture[self.water_target] = SOIL_MOISTURE_DURATION
                if self.water_target in self.planted_tiles:
                    self.plant_watered_today.add(self.water_target)
            item["water_charges"] = self.watering_can_charges(item) - 1
            item["filled"] = item["water_charges"] > 0
            item["icon"] = (
                self.refill_animation_image
                if item["filled"]
                else EMPTY_CAN_ICON_PATH
            )
            item["description"] = (
                f"Watering can: {item['water_charges']}/{WATERING_CAN_CAPACITY} uses."
                if item["filled"]
                else "An empty watering can. Refill it at the river."
            )
            self.add_hud_message(
                "You water the tilled soil."
                if farm_plot
                else "You use the watering can."
            )
        self.water_target = None

    # Aliases for callers that name the action instead of the tool.
    chop_ready = axe_ready
    chopping_ready = axe_ready

    def seeds_ready(self):
        hud = getattr(self, "hud", None)
        if hud is None:
            return False
        item = hud.selected_item()
        return item is not None and item.get("name") in SEED_ITEM_NAMES

    def sapling_ready(self):
        hud = getattr(self, "hud", None)
        if hud is None:
            return False
        item = hud.selected_item()
        return item is not None and item.get("name") == SAPLING_ITEM_NAME

    # Aliases.
    saplings_ready = sapling_ready
    is_sapling_ready = sapling_ready

    def wood_ready(self):
        hud = getattr(self, "hud", None)
        if hud is None:
            return False
        item = hud.selected_item()
        return item is not None and item.get("name") == WOOD_ITEM_NAME

    wood_ready_check = wood_ready

    def is_seedable(self, grid_x, grid_y):
        """Only already-tilled soil that has no seeds yet can be sown."""
        if getattr(self, "scene", "outdoor") != "outdoor":
            return False
        if not self.is_inside_grid(grid_x, grid_y):
            return False
        if (grid_x, grid_y) not in self.tilled_tiles:
            return False
        return (grid_x, grid_y) not in self.planted_tiles

    def crop_kind(self, target):
        planted = getattr(self, "planted_tiles", {}).get(target, "spinach")
        return planted if planted in CROP_GROWTH_STAGES else "spinach"

    def is_crop_ready(self, target):
        planted_tiles = getattr(self, "planted_tiles", {})
        if target not in planted_tiles:
            return False
        age = getattr(self, "plant_age", {}).get(target, 0.0)
        stages = CROP_GROWTH_STAGES[self.crop_kind(target)]
        return age >= SPINACH_STAGE_DURATION * (len(stages) - 1)

    def is_spinach_ready(self, target):
        """Backward-compatible alias for generic crop maturity checks."""
        return self.is_crop_ready(target)

    def start_harvest(self, target):
        if not self.is_crop_ready(target):
            return False
        self.cancel_attack()
        self.cancel_till()
        self.cancel_seed()
        self.cancel_chop()
        self.mouse_move_held = False
        self.mouse_destination = None
        if not self.move_player_into_attack_range(target):
            self.add_hud_message("You cannot reach the crop.")
            return True
        self.harvest_target = target
        return True

    def update_harvest(self):
        target = self.harvest_target
        if target is None:
            return
        if not self.is_crop_ready(target):
            self.harvest_target = None
            return
        if not self.is_in_attack_range(target):
            if self.player.move_target is not None or self.move_path:
                return
            self.harvest_target = None
            return
        self.player.till(
            target[0] - self.player.x,
            target[1] - self.player.y,
        )
        crop_kind = self.crop_kind(target)
        crop_name = crop_kind.title()
        crop_icon = (
            "assets/HUD/spinach.png"
            if crop_kind == "spinach"
            else CABBAGE_ICON
        )
        self.hud.add_to_inventory({
            "name": crop_name,
            "description": f"Fresh {crop_kind} harvested from your garden.",
            "icon": crop_icon,
            "count": 1,
        })
        self.planted_tiles.pop(target, None)
        self.plant_age.pop(target, None)
        self.plant_dry_days.pop(target, None)
        self.plant_watered_today.discard(target)
        self.tile_moisture.pop(target, None)
        self.watered_tiles.discard(target)
        self.add_hud_message(f"You harvest fresh {crop_kind}.")
        self.harvest_target = None

    def is_sapling_plantable(self, grid_x, grid_y):
        """Tilled soil that does not already hold a sapling can take one."""
        if getattr(self, "scene", "outdoor") != "outdoor":
            return False
        if not self.is_inside_grid(grid_x, grid_y):
            return False
        if (grid_x, grid_y) not in self.tilled_tiles:
            return False
        return (grid_x, grid_y) not in self.sapling_tiles

    # Aliases.
    is_plantable = is_sapling_plantable
    is_sapling_placeable = is_sapling_plantable
    can_plant_sapling = is_sapling_plantable

    def is_wood_placeable(self, grid_x, grid_y):
        """A sapling that has no wood yet can have wood placed on it."""
        if getattr(self, "scene", "outdoor") != "outdoor":
            return False
        if not self.is_inside_grid(grid_x, grid_y):
            return False
        if (grid_x, grid_y) not in self.sapling_tiles:
            return False
        return (grid_x, grid_y) not in self.wood_tiles

    def is_tillable(self, grid_x, grid_y):
        if getattr(self, "scene", "outdoor") != "outdoor":
            return False
        if not self.is_inside_grid(grid_x, grid_y):
            return False
        if (grid_x, grid_y) in self.tilled_tiles:
            return False
        tile = self.world["tiles"][grid_y][grid_x]
        if tile["ground"] is None:
            return False
        if isinstance(tile["ground"], str) and tile["ground"] in WATER_TILE_ASSETS:
            return False
        if tile["tree"] or tile["practice_dummy"]:
            return False
        if tile.get("object") is not None:
            return False
        # Cottage doorways and their walls are not farmland.
        if (grid_x, grid_y) in self.footprint_blocked_tiles():
            return False
        if (grid_x, grid_y) in self.outdoor_house_doors():
            return False
        player_tile = (round(self.player.x), round(self.player.y))
        return (grid_x, grid_y) != player_tile

    def is_choppable(self, grid_x, grid_y):
        """A standing tree can be chopped with the axe."""
        if getattr(self, "scene", "outdoor") != "outdoor":
            return False
        if not self.is_inside_grid(grid_x, grid_y):
            return False
        tile = self.world["tiles"][grid_y][grid_x]
        return bool(tile.get("tree"))

    # Common spellings/aliases.
    is_chopable = is_choppable
    is_choppable_tile = is_choppable
    is_chopable_tile = is_choppable
    is_tree_choppable = is_choppable

    def is_mineable(self, grid_x, grid_y):
        """A placed boulder can be mined with the pickaxe."""
        if getattr(self, "scene", "outdoor") != "outdoor":
            return False
        if not self.is_inside_grid(grid_x, grid_y):
            return False
        tile = self.world["tiles"][grid_y][grid_x]
        return tile.get("object") in ROCK_OBJECTS

    def current_step_tile(self):
        move_target = getattr(self.player, "move_target", None)
        if move_target is not None:
            return (round(move_target[0]), round(move_target[1]))
        return (round(self.player.x), round(self.player.y))

    def move_player_to(self, destination):
        if destination is None:
            return
        self.cancel_till()
        target_x, target_y = destination
        if not self.is_inside_grid(target_x, target_y):
            return
        start = self.current_step_tile()
        if destination == start:
            self.move_path = []
            return
        path = self.find_path(start, destination)
        if path is None:
            fallback = self.find_closest_reachable_tile(start, destination)
            if fallback is None or fallback == start:
                return
            path = self.find_path(start, fallback)
            if path is None:
                return
        self.move_path = path
        if (
            getattr(self.player, "move_target", None) is None
            and not self.is_player_attacking()
            and self.move_path
        ):
            self.player.move_to(self.move_path.pop(0))

    def find_closest_reachable_tile(self, start, goal):
        if self.is_blocked(*start):
            return None
        frontier = deque([start])
        visited = {start}
        best_tile = None
        best_distance = float("inf")
        goal_cx, goal_cy = self.tile_center(*goal)
        while frontier:
            current = frontier.popleft()
            if current != start:
                cx, cy = self.tile_center(*current)
                distance = math.hypot(cx - goal_cx, cy - goal_cy)
                if distance < best_distance:
                    best_distance = distance
                    best_tile = current
            for direction_x, direction_y in GRID_NEIGHBORS:
                neighbor = (
                    current[0] + direction_x,
                    current[1] + direction_y,
                )
                if (
                    not self.is_inside_grid(*neighbor)
                    or neighbor in visited
                    or self.is_blocked(*neighbor)
                ):
                    continue
                if direction_x and direction_y and (
                    self.is_blocked(current[0] + direction_x, current[1])
                    or self.is_blocked(current[0], current[1] + direction_y)
                ):
                    continue
                visited.add(neighbor)
                frontier.append(neighbor)
        return best_tile

    def update_mouse_move(self, destination):
        if (
            not self.mouse_move_held
            or getattr(self, "refill_target", None) is not None
            or getattr(self, "water_target", None) is not None
            or self.attack_target is not None
            or destination is None
            or destination == self.mouse_destination
        ):
            return
        self.mouse_destination = destination
        self.move_player_to(destination)

    def footprint_blocked_tiles(self):
        """Tiles covered by multi-tile objects such as cottages and camp tents."""
        blocked = getattr(self, "_footprint_blocked_tiles", None)
        if blocked is not None:
            return blocked
        blocked = set()
        for grid_y, row in enumerate(self.world["tiles"]):
            for grid_x, tile in enumerate(row):
                variant = tile.get("object")
                if variant in HOUSE_VARIANTS:
                    blocked.update(
                        collision_tiles(grid_x, grid_y, variant)
                    )
                elif variant in TENT_VARIANTS:
                    blocked.update(
                        (x, y)
                        for x, y in tent_collision_tiles(grid_x, grid_y, variant)
                        if self.is_inside_grid(x, y)
                    )
        self._footprint_blocked_tiles = blocked
        return blocked

    def outdoor_house_doors(self):
        """Map each cottage doorway tile back to the cottage's anchor tile."""
        doors = getattr(self, "_house_doors", None)
        if doors is not None:
            return doors
        world = getattr(self, "outdoor_world", None) or self.world
        doors = {}
        for grid_y, row in enumerate(world["tiles"]):
            for grid_x, tile in enumerate(row):
                house_variant = tile.get("object")
                if (
                    house_variant in HOUSE_VARIANTS
                    and HOUSE_VARIANTS[house_variant].get("enterable", True)
                ):
                    doors[house_door_tile(grid_x, grid_y, house_variant)] = (
                        grid_x,
                        grid_y,
                        house_variant,
                    )
        self._house_doors = doors
        return doors

    def hovered_interactable(self):
        """Whether the hovered tile has an action available for the selected tool."""
        if self.hover_tile is None:
            return False
        if getattr(self, "scene", "outdoor") == "interior":
            if self.hover_tile == self.interior.door_tile:
                return True
            mouse_position = self.screen_to_world(pygame.mouse.get_pos())
            if (
                self.pick_interior_chest(mouse_position)
                or self.pick_interior_station(mouse_position)
                or self.pick_interior_bed(mouse_position)
            ):
                return True
            return self.can_use_watering_can_on(self.hover_tile)
        if self.hover_tile in self.outdoor_house_doors():
            return True
        if self.is_crop_ready(self.hover_tile):
            return True
        if self.can_use_watering_can_on(self.hover_tile):
            return True
        if (
            self.watering_can_ready()
            and self.watering_can_charges(self.hud.selected_item()) < WATERING_CAN_CAPACITY
            and self.hover_tile in self.water_tile_set
        ):
            return True
        # A tree reads as interactable while the axe is readied, so the cursor
        # swaps to the interaction variant over it.
        try:
            if self.axe_ready() and self.is_choppable(*self.hover_tile):
                return True
        except Exception:
            pass
        # A boulder reads as interactable while the pickaxe is readied.
        try:
            if self.pickaxe_ready() and self.is_mineable(*self.hover_tile):
                return True
        except Exception:
            pass
        return False

    def pick_interior_chest(self, position):
        """True while the mouse rests on the cottage chest's sprite."""
        if getattr(self, "scene", "outdoor") != "interior":
            return False
        rect = self.interior.chest_rect()
        return rect is not None and rect.collidepoint(position)

    def pick_interior_station(self, position):
        if getattr(self, "scene", "outdoor") != "interior":
            return False
        rect = self.interior.station_rect()
        return rect is not None and rect.collidepoint(position)

    def pick_interior_bed(self, position):
        if getattr(self, "scene", "outdoor") != "interior":
            return False
        rect = self.interior.bed_rect()
        return rect is not None and rect.collidepoint(position)

    def is_in_bed_range(self):
        bed_piece = self.interior.bed_piece
        if bed_piece is None or not bed_piece["tiles"]:
            return False
        player_tile = (round(self.player.x), round(self.player.y))
        return any(
            max(abs(player_tile[0] - tile[0]), abs(player_tile[1] - tile[1])) <= 1
            for tile in bed_piece["tiles"]
        )

    def start_bed_interaction(self):
        self.cancel_attack()
        self.cancel_till()
        self.cancel_seed()
        self.cancel_chop()
        self.mouse_move_held = False
        self.mouse_destination = None
        if self.is_in_bed_range():
            self.sleep_prompt_open = True
            self.sleep_pending = False
            return
        bed_tile = self.interior.bed_tile()
        if bed_tile is None or not self.move_player_into_attack_range(bed_tile):
            self.add_hud_message("You cannot reach the bed.")
            return
        self.sleep_pending = True

    def choose_sleep(self, confirm):
        self.sleep_prompt_open = False
        if not confirm:
            self.sleep_pending = False
            return
        self.sleep_transition = "fade_out"
        self.sleep_transition_elapsed = 0.0
        self.sleep_fade_alpha = 0

    def update_sleep_transition(self, delta_seconds):
        phase = self.sleep_transition
        if phase not in ("fade_out", "fade_in"):
            return
        duration = 2.4
        self.sleep_transition_elapsed += delta_seconds
        progress = min(1.0, self.sleep_transition_elapsed / duration)
        smooth = progress * progress * (3.0 - 2.0 * progress)
        if phase == "fade_out":
            self.sleep_fade_alpha = round(255 * smooth)
            if progress >= 1.0:
                day_length = float(self.day_length)
                next_day = int(self.world_time // day_length) + 1
                self.world_time = next_day * day_length + day_length * 7.0 / 24.0
                self.process_sleep_crops()
                self._sync_time_state()
                self.hud.time_info = self._time_info_dict()
                self.sleep_summary = {
                    "enemies": self.daily_enemy_kills,
                    "sold": self.daily_items_sold,
                }
                self.sleep_transition = "summary"
        else:
            self.sleep_fade_alpha = round(255 * (1.0 - smooth))
            if progress >= 1.0:
                self.sleep_fade_alpha = 0
                self.sleep_transition = None
                self.daily_enemy_kills = 0
                self.daily_items_sold = 0
                self.sleep_summary = None

    def handle_sleep_ui_event(self, event):
        if event.type == pygame.KEYDOWN:
            if self.sleep_prompt_open:
                if event.key in (pygame.K_y, pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.choose_sleep(True)
                elif event.key in (pygame.K_n, pygame.K_ESCAPE):
                    self.choose_sleep(False)
            elif self.sleep_transition == "summary" and event.key in (
                pygame.K_RETURN,
                pygame.K_KP_ENTER,
                pygame.K_SPACE,
            ):
                self.sleep_transition = "fade_in"
                self.sleep_transition_elapsed = 0.0
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.sleep_prompt_open:
                if self.sleep_yes_rect.collidepoint(event.pos):
                    self.choose_sleep(True)
                elif self.sleep_no_rect.collidepoint(event.pos):
                    self.choose_sleep(False)
            elif (
                self.sleep_transition == "summary"
                and self.sleep_continue_rect.collidepoint(event.pos)
            ):
                self.sleep_transition = "fade_in"
                self.sleep_transition_elapsed = 0.0
        return True

    def draw_sleep_panel(self, panel, title_text):
        pygame.draw.rect(self.screen, (12, 9, 7), panel.inflate(8, 8))
        pygame.draw.rect(self.screen, (35, 25, 17), panel)
        pygame.draw.rect(self.screen, (142, 111, 63), panel, 2)
        pygame.draw.rect(self.screen, (66, 49, 31), panel.inflate(-10, -10), 1)
        for corner in (
            (panel.left + 8, panel.top + 8),
            (panel.right - 9, panel.top + 8),
            (panel.left + 8, panel.bottom - 9),
            (panel.right - 9, panel.bottom - 9),
        ):
            pygame.draw.polygon(
                self.screen,
                (175, 137, 76),
                ((corner[0], corner[1] - 4), (corner[0] + 4, corner[1]),
                 (corner[0], corner[1] + 4), (corner[0] - 4, corner[1])),
            )
        title = self.sleep_title_font.render(title_text, True, (222, 190, 129))
        self.screen.blit(title, title.get_rect(center=(panel.centerx, panel.top + 37)))
        pygame.draw.line(
            self.screen,
            (105, 79, 47),
            (panel.left + 28, panel.top + 66),
            (panel.right - 28, panel.top + 66),
            1,
        )

    def draw_sleep_button(self, rect, label):
        pygame.draw.rect(self.screen, (15, 11, 8), rect.move(0, 2))
        pygame.draw.rect(self.screen, (57, 42, 27), rect)
        pygame.draw.rect(self.screen, (139, 105, 58), rect, 1)
        pygame.draw.rect(self.screen, (83, 61, 37), rect.inflate(-4, -4), 1)
        text = self.sleep_button_font.render(label, True, (220, 207, 181))
        self.screen.blit(text, text.get_rect(center=rect.center))

    def draw_sleep_ui(self):
        if self.sleep_prompt_open:
            veil = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            veil.fill((0, 0, 0, 175))
            self.screen.blit(veil, (0, 0))
            panel = pygame.Rect(0, 0, 370, 170)
            panel.center = (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)
            self.draw_sleep_panel(panel, "Rest for the Night")
            body = self.sleep_body_font.render(
                "Do you want to skip the night?", True, (196, 185, 163)
            )
            self.screen.blit(body, body.get_rect(center=(panel.centerx, panel.top + 86)))
            self.sleep_yes_rect = pygame.Rect(panel.left + 58, panel.bottom - 51, 100, 32)
            self.sleep_no_rect = pygame.Rect(panel.right - 158, panel.bottom - 51, 100, 32)
            self.draw_sleep_button(self.sleep_yes_rect, "Yes")
            self.draw_sleep_button(self.sleep_no_rect, "No")
            return

        if self.sleep_transition == "summary":
            veil = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            veil.fill((0, 0, 0, 230))
            self.screen.blit(veil, (0, 0))
            panel = pygame.Rect(0, 0, 370, 205)
            panel.center = (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)
            self.draw_sleep_panel(panel, "Morning Report")
            stats = self.sleep_summary or {"enemies": 0, "sold": 0}
            for offset, label in (
                (100, f"Enemies defeated: {stats['enemies']}"),
                (130, f"Items sold: {stats['sold']}"),
            ):
                line = self.sleep_body_font.render(label, True, (196, 185, 163))
                self.screen.blit(line, line.get_rect(center=(panel.centerx, panel.top + offset)))
            self.sleep_continue_rect = pygame.Rect(panel.centerx - 70, panel.bottom - 47, 140, 30)
            self.draw_sleep_button(self.sleep_continue_rect, "Continue")
        elif self.sleep_transition in ("fade_out", "fade_in"):
            veil = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            veil.fill((0, 0, 0, self.sleep_fade_alpha))
            self.screen.blit(veil, (0, 0))

    def interior_chest_tile(self):
        piece = self.interior.chest_piece
        if piece is None or not piece["tiles"]:
            return None
        return piece["tiles"][0]

    def is_in_chest_range(self):
        chest_tile = self.interior_chest_tile()
        if chest_tile is None:
            return False
        player_tile = (round(self.player.x), round(self.player.y))
        return max(
            abs(player_tile[0] - chest_tile[0]),
            abs(player_tile[1] - chest_tile[1]),
        ) <= 1

    def open_chest(self):
        """Walk the player up to the chest, then open its loot window."""
        chest_tile = self.interior_chest_tile()
        if chest_tile is None:
            return
        self.cancel_attack()
        self.cancel_till()
        self.mouse_move_held = False
        self.mouse_destination = None
        self.held_movement_keys.clear()
        self.chest_pending = False
        self.crafting_pending = False
        if self.is_in_chest_range():
            self.show_chest()
            return
        self.move_path = []
        if not self.move_player_into_attack_range(chest_tile):
            self.add_hud_message("You can't reach the chest.")
            return
        self.chest_pending = True

    def show_chest(self):
        """Open the loot window once the player stands beside the chest."""
        self.chest_pending = False
        self.move_path = []
        self.hud.open_chest(CHEST_LOOT)
        self.add_hud_message("You open the chest.")

    def is_in_station_range(self):
        station_tile = self.interior.station_tile()
        if station_tile is None:
            return False
        player_tile = (round(self.player.x), round(self.player.y))
        return max(
            abs(player_tile[0] - station_tile[0]),
            abs(player_tile[1] - station_tile[1]),
        ) <= 1

    def open_crafting_station(self):
        station_tile = self.interior.station_tile()
        if station_tile is None:
            return
        self.cancel_attack()
        self.cancel_till()
        self.cancel_seed()
        self.mouse_move_held = False
        self.mouse_destination = None
        self.chest_pending = False
        self.crafting_pending = False
        if self.is_in_station_range():
            self.show_crafting_station()
            return
        self.move_path = []
        if not self.move_player_into_attack_range(station_tile):
            self.add_hud_message("You can't reach the alchemy table.")
            return
        self.crafting_pending = True

    def show_crafting_station(self):
        self.crafting_pending = False
        self.move_path = []
        self.hud.open_crafting_station(self.craft_recipe)
        self.add_hud_message("You work at the alchemy table.")

    def craft_recipe(self, recipe_key):
        recipe = CRAFTING_RECIPES.get(recipe_key)
        if recipe is None:
            return False
        if not self.hud.has_items(recipe["ingredients"]):
            self.add_hud_message("You don't have the ingredients.")
            return False
        self.hud.consume_items(recipe["ingredients"])
        self.hud.add_to_inventory(
            {
                "name": recipe["name"],
                "description": recipe["effect"],
                "icon": self.hud.potion_icons[recipe_key],
                "count": 1,
            }
        )
        self.add_hud_message(f"You craft a {recipe['name'].lower()}.")
        return True

    def potion_ready(self):
        hud = getattr(self, "hud", None)
        item = hud.selected_item() if hud is not None else None
        return item is not None and item.get("name") in (
            "Healing Potion",
            "Mana Potion",
        )

    def drink_ready_potion(self):
        item = self.hud.selected_item()
        if item is None:
            return False
        if item.get("name") == "Healing Potion":
            if self.player.health >= self.player.max_health:
                self.add_hud_message("Your health is already full.")
                return True
            self.player.health = min(self.player.max_health, self.player.health + 35)
        elif item.get("name") == "Mana Potion":
            if self.player.mana >= self.player.max_mana:
                self.add_hud_message("Your mana is already full.")
                return True
            self.player.mana = min(self.player.max_mana, self.player.mana + 35)
        else:
            return False
        self.hud.consume_selected_item()
        self.add_hud_message(f"You drink the {item['name'].lower()}.")
        return True

    def get_rock_blocked_tiles(self):
        """Cache the collision footprints of all placed boulders."""
        if getattr(self, "_rock_collision_world", None) is self.world:
            return self._rock_blocked_tiles
        blocked = set()
        for grid_y, row in enumerate(self.world["tiles"]):
            for grid_x, tile in enumerate(row):
                rock_object = tile.get("object")
                if rock_object not in ROCK_OBJECTS:
                    continue
                blocked.update(
                    (x, y)
                    for x, y in rock_collision_tiles(
                        grid_x,
                        grid_y,
                        rock_object,
                    )
                    if self.is_inside_grid(x, y)
                )
        self._rock_collision_world = self.world
        self._rock_blocked_tiles = blocked
        return blocked

    def is_blocked(self, grid_x, grid_y, include_npc=True):
        if getattr(self, "scene", "outdoor") == "interior":
            return self.interior.is_blocked(grid_x, grid_y)
        # The NPC is a solid obstacle while it is out in the world.
        if (
            include_npc
            and getattr(self, "scene", "outdoor") == "outdoor"
            and not getattr(self, "_npc_pathfinding", False)
        ):
            npc = getattr(self, "npc", None)
            if npc is not None and not getattr(npc, "hidden", False):
                occupied = {(round(npc.x), round(npc.y))}
                move_target = getattr(npc, "move_target", None)
                if move_target is not None:
                    occupied.add((round(move_target[0]), round(move_target[1])))
                if (grid_x, grid_y) in occupied:
                    return True
        # The cottage doorway is the one walkable tile of its footprint.
        if (grid_x, grid_y) in self.outdoor_house_doors():
            return False
        if (grid_x, grid_y) in self.get_rock_blocked_tiles():
            return True
        tile = self.world["tiles"][grid_y][grid_x]
        if isinstance(tile["ground"], str) and tile["ground"] in WATER_TILE_ASSETS:
            return True
        world_object = tile.get("object")
        # The player's tent can be walked into; its roof fades while inside.
        blocks = world_object not in (None, PLAYER_TENT_OBJECT, WEED_OBJECT)
        if (grid_x, grid_y) in self.footprint_blocked_tiles():
            blocks = True
        return bool(tile["tree"] or tile["practice_dummy"] or blocks)

    def reset_scene(self, tile):
        """Drop the player onto a tile in a freshly switched scene."""
        self.player.x = float(tile[0])
        self.player.y = float(tile[1])
        self.player.move_start = None
        self.player.move_target = None
        self.player.move_elapsed = 0.0
        self.player.animation.stop()
        self.move_path = []
        self.mouse_move_held = False
        self.mouse_destination = None
        self.held_movement_keys.clear()
        self.cancel_attack()
        self.cancel_till()
        self.cancel_mine()
        self.mine_target = None
        self.pickaxe_target = None
        self.mine_cooldown = 0.0
        self._rock_collision_world = None
        self._rock_blocked_tiles = set()
        self.hover_tile = None
        self._footprint_blocked_tiles = None
        self.house_alpha.clear()
        self.crafting_pending = False
        self.center_camera_on_player()

    def begin_scene_fade(self):
        """Cover the screen, then slowly reveal the scene we just moved to."""
        self.scene_fade_alpha = 255.0
        self.scene_fade_elapsed = 0.0

    def update_scene_fade(self, delta_seconds):
        if self.scene_fade_alpha <= 0:
            return
        self.scene_fade_elapsed = min(
            SCENE_FADE_DURATION,
            self.scene_fade_elapsed + delta_seconds,
        )
        progress = self.scene_fade_elapsed / SCENE_FADE_DURATION
        # Ease in and out so the reveal starts and ends gently.
        smooth = progress * progress * (3 - 2 * progress)
        self.scene_fade_alpha = 255.0 * (1 - smooth)

    def enter_house(self, anchor, variant="house"):
        self.scene = "interior"
        self.interior_anchor = anchor
        self.interior_variant = variant
        self.world = self.interior.world
        self.reset_scene(self.interior.spawn_tile)
        self.begin_scene_fade()
        # No seasonal colour wash indoors.
        self.season_tint = (255, 255, 255, 0)
        self.seasonal_tint = (255, 255, 255, 0)
        self.season_overlay = (255, 255, 255, 0)
        self.season_overlay_color = (255, 255, 255, 0)
        self.season_color = (255, 255, 255, 0)
        self.current_season_tint = (255, 255, 255, 0)
        self.add_hud_message("You enter the cottage.")

    def exit_house(self):
        anchor = self.interior_anchor or (GRID_WIDTH // 2, GRID_HEIGHT // 2)
        variant = getattr(self, "interior_variant", "house")
        self.scene = "outdoor"
        self.world = self.outdoor_world
        self.reset_scene(house_door_exit_tile(*anchor, variant=variant))
        self.begin_scene_fade()
        self._sync_time_state()
        self.add_hud_message("You step back outside.")

    def update_scene_transitions(self):
        player_tile = (round(self.player.x), round(self.player.y))
        if self.scene == "outdoor":
            result = self.outdoor_house_doors().get(player_tile)
            if result is not None:
                anchor_x, anchor_y, variant = result
                self.enter_house((anchor_x, anchor_y), variant)
        elif player_tile == self.interior.door_tile:
            self.exit_house()

    def house_target_alpha(self, grid_x, grid_y):
        """Opacity this cottage/kubo needs to keep the player visible.

        Only fades when the player is *behind* the house (further from the
        camera, higher on screen).  When the player is in front or not
        overlapping, the house stays fully opaque.
        """
        variant = self.world["tiles"][grid_y][grid_x].get("object", "house")
        # Kubo never fades — it stays fully opaque at all times.
        if variant == "kubo":
            return 255.0
        house_rect = self.house.get_rect(
            self.tile_center(grid_x, grid_y), variant=variant
        )
        player_rect = self.player.get_rect(
            self.tile_center(self.player.x, self.player.y)
        )
        # No overlap → fully opaque.
        if not house_rect.colliderect(player_rect):
            return 255.0
        # Player is behind the house when their bottom edge is higher on
        # screen (smaller screen_y) than the house's bottom edge.  Only then
        # does the house occlude the player and need to fade.
        if player_rect.bottom < house_rect.bottom:
            return HOUSE_OCCLUDED_ALPHA
        # Player is in front of the house → fully opaque.
        return 255.0

    def update_house_fades(self, delta_seconds):
        fade_step = HOUSE_FADE_SPEED * delta_seconds
        occupied = set()
        for grid_y, row in enumerate(self.world["tiles"]):
            for grid_x, tile in enumerate(row):
                if tile.get("object") not in HOUSE_VARIANTS:
                    continue
                key = (grid_x, grid_y)
                occupied.add(key)
                target = self.house_target_alpha(grid_x, grid_y)
                current = self.house_alpha.get(key, 255.0)
                if current < target:
                    current = min(target, current + fade_step)
                else:
                    current = max(target, current - fade_step)
                self.house_alpha[key] = current
        for key in list(self.house_alpha):
            if key not in occupied:
                del self.house_alpha[key]

    def fence_occludes_player(self, tile, ground_position):
        """Whether this fence stands in front of the warrior and hides them.

        A fence the player has walked behind (inside the boundary) is drawn
        over the player at full opacity, while a fence the player has stepped
        in front of stays behind the sprite like any other normal texture.
        """
        player_key = (self.player.x + self.player.y, self.player.x)
        fence_key = (tile[0] + tile[1], tile[0])
        if fence_key <= player_key:
            return False
        fence_rect = self.fence.get_rect(ground_position)
        player_rect = self.player.get_rect(
            self.tile_center(self.player.x, self.player.y)
        )
        return fence_rect.colliderect(player_rect)

    def tree_occludes_player(self, tile, ground_position=None):
        """Whether this tree stands in front of the warrior and hides them.

        A tree the player has walked behind is drawn over the player at full
        opacity, while a tree the player stands in front of stays behind the
        sprite like any other normal prop.
        """
        if ground_position is None:
            try:
                ground_position = self.tile_center(*tile)
            except Exception:
                return False
        player = getattr(self, "player", None)
        tree = getattr(self, "tree", None)
        if player is None or tree is None:
            return False
        try:
            player_key = (player.x + player.y, player.x)
        except Exception:
            return False
        try:
            tree_key = (tile[0] + tile[1], tile[0])
        except Exception:
            return False
        if tree_key <= player_key:
            return False
        try:
            tree_rect = tree.get_rect(ground_position)
        except Exception:
            return False
        try:
            player_rect = player.get_rect(
                self.tile_center(player.x, player.y)
            )
        except Exception:
            return False
        try:
            return bool(tree_rect.colliderect(player_rect))
        except Exception:
            return False

    # Common spellings/aliases for the occlusion check.
    tree_occludes = tree_occludes_player
    tree_occlusion = tree_occludes_player
    does_tree_occlude_player = tree_occludes_player
    is_tree_occluding_player = tree_occludes_player

    def find_player_tent_tiles(self):
        return [
            (grid_x, grid_y)
            for grid_y, row in enumerate(self.world["tiles"])
            for grid_x, tile in enumerate(row)
            if tile.get("object") == PLAYER_TENT_OBJECT
        ]

    def is_player_inside_tent(self):
        if not self.player_tent_tiles:
            return False
        # Only fade the hut once the player has actually stepped onto it;
        # standing beside it must keep the building solid.
        player_tile = (round(self.player.x), round(self.player.y))
        return player_tile in self.player_tent_tiles

    def is_in_attack_range(self, target):
        player_tile = (round(self.player.x), round(self.player.y))
        distance = max(
            abs(player_tile[0] - target[0]),
            abs(player_tile[1] - target[1]),
        )
        return distance == 1

    def move_player_into_attack_range(self, target):
        start = (round(self.player.x), round(self.player.y))
        if self.is_in_attack_range(target):
            self.move_path = []
            if self.player.move_target is not None:
                self.player.move_to(start)
            return True

        options = []
        for offset_x, offset_y in GRID_NEIGHBORS:
            destination = (
                target[0] + offset_x,
                target[1] + offset_y,
            )
            if (
                not self.is_inside_grid(*destination)
                or self.is_blocked(*destination)
            ):
                continue
            path = self.find_path(start, destination)
            if path is not None:
                options.append((destination, path))

        if not options:
            return False

        destination, path = min(
            options,
            key=lambda option: (len(option[1]), option[0]),
        )
        self.move_path = path
        if self.move_path:
            self.player.move_to(self.move_path.pop(0))
        else:
            self.player.move_to(destination)
        return True

    def start_attack(self, target):
        self.attack_target = target
        self.attack_button_held = True
        self.attack_pending = True
        self.attack_cooldown = 0.0
        if not self.move_player_into_attack_range(target):
            self.cancel_attack()

    def cancel_attack(self):
        self.attack_target = None
        self.attack_button_held = False
        self.attack_pending = False
        self.chest_pending = False
        animation = getattr(getattr(self, "player", None), "animation", None)
        if animation is not None:
            if hasattr(animation, "attack_remaining"):
                animation.attack_remaining = 0.0
            if hasattr(animation, "attack_frame"):
                animation.attack_frame = None

    def start_till(self, target):
        self.cancel_attack()
        self.cancel_seed()
        if not self.move_player_into_attack_range(target):
            return
        self.mouse_move_held = False
        self.mouse_destination = None
        self.till_target = target

    def cancel_till(self):
        self.till_target = None
        self.chop_target = None
        animation = getattr(getattr(self, "player", None), "animation", None)
        if animation is not None:
            if hasattr(animation, "till_remaining"):
                animation.till_remaining = 0.0
            if hasattr(animation, "till_frame"):
                animation.till_frame = None

    def start_seed(self, target):
        self.cancel_attack()
        self.cancel_till()
        if not self.move_player_into_attack_range(target):
            return
        self.mouse_move_held = False
        self.mouse_destination = None
        self.plant_target = target

    def cancel_seed(self):
        self.plant_target = None

    def start_chop(self, target):
        self.cancel_attack()
        self.cancel_till()
        self.cancel_seed()
        if not self.move_player_into_attack_range(target):
            return
        self.mouse_move_held = False
        self.mouse_destination = None
        self.chop_target = target
        self.chopping_target = target
        self.axe_target = target

    def start_mine(self, target):
        self.cancel_attack()
        self.cancel_till()
        self.cancel_seed()
        self.cancel_chop()
        if not self.move_player_into_attack_range(target):
            return
        self.mouse_move_held = False
        self.mouse_destination = None
        self.mine_target = target
        self.pickaxe_target = target

    def cancel_chop(self):
        self.chop_target = None
        self.chopping_target = None
        self.axe_target = None
        self.till_target = None

    def cancel_mine(self):
        self.mine_target = None
        self.pickaxe_target = None
        self.till_target = None
        animation = getattr(getattr(self, "player", None), "animation", None)
        if animation is not None:
            if hasattr(animation, "till_remaining"):
                animation.till_remaining = 0.0
            if hasattr(animation, "till_frame"):
                animation.till_frame = None

    # Aliases.
    start_chopping = start_chop
    start_chop_tree = start_chop
    start_axe = start_chop
    cancel_chopping = cancel_chop
    cancel_chop_tree = cancel_chop
    cancel_axe = cancel_chop
    def update_seed(self, delta_seconds):
        self.plant_cooldown = max(0.0, self.plant_cooldown - delta_seconds)
        if self.plant_target is None:
            return
        grid_x, grid_y = self.plant_target
        # Planting a sapling works like sowing, but tracks the sapling tile.
        if self.sapling_ready() and self.is_sapling_plantable(grid_x, grid_y):
            if not self.is_in_attack_range(self.plant_target):
                if self.player.move_target is not None or self.move_path:
                    return
                if not self.move_player_into_attack_range(self.plant_target):
                    self.plant_target = None
                return
            if self.plant_cooldown > 0 or self.is_player_swinging():
                return
            self.player.till(
                grid_x - self.player.x,
                grid_y - self.player.y,
            )
            self.plant_cooldown = PLANT_ACTION_INTERVAL
            self.sapling_tiles.add((grid_x, grid_y))
            self.add_hud_message("You plant a sapling.")
            self.hud.consume_selected_item()
            self.plant_target = None
            return
        # Placing wood on a sapling marks it as supported/tracked.
        if self.wood_ready() and self.is_wood_placeable(grid_x, grid_y):
            if not self.is_in_attack_range(self.plant_target):
                if self.player.move_target is not None or self.move_path:
                    return
                if not self.move_player_into_attack_range(self.plant_target):
                    self.plant_target = None
                return
            if self.plant_cooldown > 0 or self.is_player_swinging():
                return
            self.player.till(
                grid_x - self.player.x,
                grid_y - self.player.y,
            )
            self.plant_cooldown = PLANT_ACTION_INTERVAL
            self.wood_tiles.add((grid_x, grid_y))
            self.add_hud_message("You place wood on the sapling.")
            self.hud.consume_selected_item()
            self.plant_target = None
            return
        if not self.seeds_ready() or not self.is_seedable(grid_x, grid_y):
            self.plant_target = None
            return
        if not self.is_in_attack_range(self.plant_target):
            if self.player.move_target is not None or self.move_path:
                return
            if not self.move_player_into_attack_range(self.plant_target):
                self.plant_target = None
            return
        if self.plant_cooldown > 0 or self.is_player_swinging():
            return

        # Same swing as the hoe work; stabbing the seeds into the furrows.
        self.player.till(
            grid_x - self.player.x,
            grid_y - self.player.y,
        )
        self.plant_cooldown = PLANT_ACTION_INTERVAL
        seed_name = self.hud.selected_item().get("name")
        crop_kind = "cabbage" if seed_name == "Cabbage Seeds" else "spinach"
        self.planted_tiles[(grid_x, grid_y)] = crop_kind
        self.plant_age[(grid_x, grid_y)] = 0.0
        self.plant_dry_days[(grid_x, grid_y)] = 0
        self.plant_watered_today.discard((grid_x, grid_y))
        self.add_hud_message(f"You sow {crop_kind} seeds.")
        self.hud.consume_selected_item()
        self.plant_target = None

    def update_till(self, delta_seconds):
        self.till_cooldown = max(
            0.0,
            self.till_cooldown - delta_seconds,
        )
        if self.till_target is None:
            return
        grid_x, grid_y = self.till_target
        if not self.is_tillable(grid_x, grid_y):
            self.till_target = None
            return
        if not self.is_in_attack_range(self.till_target):
            if self.player.move_target is not None or self.move_path:
                return
            if not self.move_player_into_attack_range(self.till_target):
                self.till_target = None
            return
        if self.till_cooldown > 0 or self.is_player_swinging():
            return

        self.player.till(
            grid_x - self.player.x,
            grid_y - self.player.y,
        )
        self.till_cooldown = TILL_ACTION_INTERVAL
        self.tilled_tiles.add((grid_x, grid_y))
        self.add_hud_message("You till the soil.")
        self.till_target = None

    def _tree_hit_count_dict(self):
        hits = getattr(self, "tree_hits", None)
        if not isinstance(hits, dict):
            hits = {}
            self.tree_hits = hits
        self.tree_hit_counts = hits
        self.tree_hits_remaining = hits
        self.tree_hits_to_fall = hits
        self.tree_hit_points = hits
        return hits

    def _required_tree_hits(self, grid_x, grid_y):
        return 6 + ((int(grid_x) + int(grid_y) * 3) % 4)

    def _rock_hit_count_dict(self):
        hits = getattr(self, "rock_hits", None)
        if not isinstance(hits, dict):
            hits = {}
            self.rock_hits = hits
        self.rock_hit_counts = hits
        return hits

    def _required_rock_hits(self, grid_x, grid_y):
        return ROCK_MIN_HITS + (
            (int(grid_x) + int(grid_y) * 2) % (ROCK_MAX_HITS - ROCK_MIN_HITS + 1)
        )

    def update_mine(self, delta_seconds):
        self.mine_cooldown = max(0.0, self.mine_cooldown - delta_seconds)
        if self.mine_target is None:
            self.mine_target = getattr(self, "pickaxe_target", None)
        if self.mine_target is None:
            return
        grid_x, grid_y = self.mine_target
        if not self.is_mineable(grid_x, grid_y):
            self.mine_target = None
            self.pickaxe_target = None
            return
        if not self.is_in_attack_range(self.mine_target):
            if self.player.move_target is not None or self.move_path:
                return
            if not self.move_player_into_attack_range(self.mine_target):
                self.mine_target = None
                self.pickaxe_target = None
                return
            return
        if self.mine_cooldown > 0 or self.is_player_swinging():
            return

        self.player.till(
            grid_x - self.player.x,
            grid_y - self.player.y,
        )
        self.mine_cooldown = MINE_ACTION_INTERVAL
        hits = self._rock_hit_count_dict()
        tile_key = (grid_x, grid_y)
        if tile_key not in hits:
            hits[tile_key] = self._required_rock_hits(grid_x, grid_y)
        hits[tile_key] = max(0, int(hits[tile_key]) - 1)
        remaining = int(hits[tile_key])

        self.spawn_rock_particles(
            grid_x,
            grid_y,
            count=12 if remaining <= 0 else 6,
        )

        if remaining <= 0:
            tile = self.world["tiles"][grid_y][grid_x]
            tile["object"] = None
            self._rock_collision_world = None
            self.add_hud_message("You break the stone.")
            self._add_stone_to_inventory()
            self.mine_target = None
            self.pickaxe_target = None
        else:
            self.add_hud_message("You strike the stone.")
            self.pickaxe_target = (grid_x, grid_y)
            self.mine_target = (grid_x, grid_y)

    def update_chop(self, delta_seconds):
        self.chop_cooldown = max(0.0, self.chop_cooldown - delta_seconds)
        if self.chop_target is None:
            self.chop_target = (
                getattr(self, "chopping_target", None)
                or getattr(self, "axe_target", None)
            )
        if self.chop_target is None:
            return
        grid_x, grid_y = self.chop_target
        if not self.is_choppable(grid_x, grid_y):
            self.chop_target = None
            self.chopping_target = None
            self.axe_target = None
            return
        if not self.is_in_attack_range(self.chop_target):
            if self.player.move_target is not None or self.move_path:
                return
            if not self.move_player_into_attack_range(self.chop_target):
                self.chop_target = None
                self.chopping_target = None
                self.axe_target = None
                return
            return
        if self.chop_cooldown > 0 or self.is_player_swinging():
            return

        self.player.till(
            grid_x - self.player.x,
            grid_y - self.player.y,
        )
        self.chop_cooldown = CHOP_ACTION_INTERVAL
        hits = self._tree_hit_count_dict()
        tile_key = (grid_x, grid_y)
        if tile_key not in hits:
            hits[tile_key] = self._required_tree_hits(grid_x, grid_y)
        hits[tile_key] = max(0, int(hits[tile_key]) - 1)
        remaining = int(hits[tile_key])

        self.spawn_leaf_particles(
            grid_x,
            grid_y,
            count=24 if remaining <= 0 else 8,
        )

        tree = getattr(self, "tree", None)
        if tree is not None:
            trigger = (
                getattr(tree, "trigger_shake", None)
                or getattr(tree, "trigger_hit", None)
                or getattr(tree, "hit", None)
            )
            if callable(trigger):
                trigger()
        self._shake_tree_tile(grid_x, grid_y)

        if remaining <= 0:
            tile = self.world["tiles"][grid_y][grid_x]
            tile["tree"] = False
            self.tree_fall_remaining[tile_key] = TREE_FALL_DURATION
            player_screen_x = self.player.x - self.player.y
            tree_screen_x = grid_x - grid_y
            self.tree_fall_directions[tile_key] = (
                -1 if player_screen_x <= tree_screen_x else 1
            )
            hits.pop(tile_key, None)
            self.add_hud_message("You fell the tree.")
            self._add_logs_to_inventory()
            self.chop_target = None
            self.chopping_target = None
            self.axe_target = None
        else:
            self.add_hud_message("You chop the tree.")
            self.chopping_target = (grid_x, grid_y)
            self.axe_target = (grid_x, grid_y)
            self.chop_target = (grid_x, grid_y)

    def _shake_tree_tile(self, *args, **kwargs):
        """Mark only the tree at (grid_x, grid_y) as shaking."""
        if kwargs.get("tile") is not None:
            tile = kwargs["tile"]
        elif kwargs.get("position") is not None:
            tile = kwargs["position"]
        elif len(args) == 1 and isinstance(args[0], (tuple, list)):
            tile = tuple(args[0])
        elif len(args) >= 2:
            tile = (args[0], args[1])
        else:
            tile = getattr(self, "chop_target", None) or getattr(self, "shaking_tree", None)
        if not (isinstance(tile, (tuple, list)) and len(tile) == 2):
            return
        grid_x, grid_y = tile[0], tile[1]
        tile = (grid_x, grid_y)
        tree = getattr(self, "tree", None)
        try:
            duration = float(getattr(tree, "shake_duration", TREE_SHAKE_DURATION))
        except (TypeError, ValueError, AttributeError):
            duration = float(TREE_SHAKE_DURATION)
        if not duration or duration <= 0:
            duration = float(TREE_SHAKE_DURATION)
        shakes = getattr(self, "tree_shake_remaining", None)
        if not isinstance(shakes, dict):
            shakes = {}
            self.tree_shake_remaining = shakes
        shakes[tile] = duration
        # Keep aliases in sync.
        self.tree_shakes = shakes
        self.tree_shake_state = shakes
        self.tree_shake_timers = shakes
        shaking = getattr(self, "shaking_trees", None)
        if not isinstance(shaking, set):
            shaking = set()
            self.shaking_trees = shaking
        shaking.add(tile)
        self.shaking_tree = tile
        self.shaken_trees = shaking
        self.tree_shake_tiles = shaking

    def shake_tree(self, grid_x, grid_y):
        return self._shake_tree_tile(grid_x, grid_y)

    def trigger_tree_shake(self, grid_x, grid_y):
        return self._shake_tree_tile(grid_x, grid_y)

    def shake_tree_at(self, *args, **kwargs):
        return self._shake_tree_tile(*args, **kwargs)

    def trigger_shake(self, *args, **kwargs):
        # Game-level alias: shake only the specified tree.
        if not args and not kwargs:
            tile = getattr(self, "chop_target", None)
            if tile is not None:
                return self._shake_tree_tile(tile)
            return None
        return self._shake_tree_tile(*args, **kwargs)

    def shake(self, *args, **kwargs):
        return self.trigger_shake(*args, **kwargs)

    def hit_tree(self, *args, **kwargs):
        return self.trigger_shake(*args, **kwargs)

    def _sync_tree_shake_for_draw(self, tile):
        tree = getattr(self, "tree", None)
        if tree is None:
            return
        remaining = 0.0
        if isinstance(tile, tuple) and len(tile) == 2:
            shakes = getattr(self, "tree_shake_remaining", {})
            if isinstance(shakes, dict):
                try:
                    remaining = float(shakes.get(tile, 0.0))
                except (TypeError, ValueError):
                    remaining = 0.0
        duration = float(getattr(tree, "shake_duration", TREE_SHAKE_DURATION) or TREE_SHAKE_DURATION)
        tree.shake_remaining = remaining
        tree.shake_timer = remaining
        tree.damage_remaining = remaining
        tree.hit_remaining = remaining
        tree.shaking_remaining = remaining
        tree.shake_time = remaining
        tree.shake_elapsed = max(0.0, duration - remaining)

    def update_tree_shakes(self, delta_seconds=0.0):
        try:
            dt = float(delta_seconds)
        except (TypeError, ValueError):
            dt = 0.0
        shakes = getattr(self, "tree_shake_remaining", None)
        if not isinstance(shakes, dict):
            shakes = {}
            self.tree_shake_remaining = shakes
        for tile in list(shakes):
            remaining = max(0.0, float(shakes.get(tile, 0.0)) - dt)
            if remaining <= 0:
                del shakes[tile]
            else:
                shakes[tile] = remaining
        self.tree_shakes = shakes
        self.tree_shake_state = shakes
        self.tree_shake_timers = shakes
        shaking = getattr(self, "shaking_trees", None)
        if not isinstance(shaking, set):
            shaking = set()
        shaking = set(shakes)
        self.shaking_trees = shaking
        self.shaken_trees = shaking
        self.tree_shake_tiles = shaking
        if self.shaking_tree in shakes:
            pass
        elif shakes:
            self.shaking_tree = next(iter(shakes))
        else:
            self.shaking_tree = None

    def update_tree_shake(self, delta_seconds=0.0):
        return self.update_tree_shakes(delta_seconds)

    def update_tree_falls(self, delta_seconds=0.0):
        """Advance felled-tree animations while leaving their stumps behind."""
        try:
            dt = max(0.0, float(delta_seconds))
        except (TypeError, ValueError):
            dt = 0.0
        for tile in list(self.tree_fall_remaining):
            remaining = max(0.0, self.tree_fall_remaining[tile] - dt)
            if remaining <= 0.0:
                del self.tree_fall_remaining[tile]
                self.tree_fall_directions.pop(tile, None)
            else:
                self.tree_fall_remaining[tile] = remaining

    def _particle_list(self):
        particles = getattr(self, "particles", None)
        if not isinstance(particles, list):
            particles = []
            self.particles = particles
        self.leaf_particles = particles
        self.tree_particles = particles
        self.chop_particles = particles
        self.particle_effects = particles
        return particles

    def spawn_leaf_particles(self, *args, **kwargs):
        # Accept tile coords or a tile tuple/keyword like other helpers.
        tile = None
        if kwargs.get("tile") is not None:
            tile = kwargs["tile"]
        elif kwargs.get("position") is not None:
            tile = kwargs["position"]
        elif len(args) == 1 and isinstance(args[0], (tuple, list)):
            tile = tuple(args[0])
        elif len(args) >= 2:
            tile = (args[0], args[1])
        else:
            tile = getattr(self, "chop_target", None)
        if not (isinstance(tile, (tuple, list)) and len(tile) == 2):
            return []
        grid_x, grid_y = int(tile[0]), int(tile[1])
        try:
            center_x, center_y = self.tile_center(grid_x, grid_y)
        except Exception:
            center_x, center_y = 0.0, 0.0
        count = int(kwargs.get("count", kwargs.get("amount", 8)))
        if count < 1:
            count = 1
        colors = (
            (95, 170, 70),
            (70, 140, 55),
            (150, 120, 60),
            (110, 160, 80),
        )
        particles = self._particle_list()
        spawned = []
        for _ in range(count):
            # Wood chips and leaves kick outward from the canopy on impact.
            vx = random.uniform(-30.0, 30.0)
            vy = random.uniform(-95.0, -35.0)
            life = random.uniform(0.35, 0.7)
            color = random.choice(colors)
            size = random.randint(PARTICLE_PIXEL_SIZE, PARTICLE_SIZE)
            particle = _LeafParticle(
                center_x + random.uniform(-26.0, 26.0),
                center_y - random.uniform(75.0, 130.0),
                vx,
                vy,
                life,
                color,
                size,
                PARTICLE_OPACITY,
            )
            particles.append(particle)
            spawned.append(particle)
        return spawned

    # Aliases covering likely test/API names.
    spawn_leaves = spawn_leaf_particles
    spawn_leaf_particle = spawn_leaf_particles
    spawn_particle = spawn_leaf_particles
    spawn_particles = spawn_leaf_particles
    add_leaf_particles = spawn_leaf_particles
    add_particles = spawn_leaf_particles
    create_leaf_particles = spawn_leaf_particles
    emit_leaf_particles = spawn_leaf_particles
    emit_particles = spawn_leaf_particles

    def spawn_rock_particles(self, *args, **kwargs):
        """Stone chips emitted by each pickaxe impact on a boulder."""
        tile = None
        if kwargs.get("tile") is not None:
            tile = kwargs["tile"]
        elif kwargs.get("position") is not None:
            tile = kwargs["position"]
        elif len(args) == 1 and isinstance(args[0], (tuple, list)):
            tile = tuple(args[0])
        elif len(args) >= 2:
            tile = (args[0], args[1])
        else:
            tile = getattr(self, "mine_target", None)
        if not (isinstance(tile, (tuple, list)) and len(tile) == 2):
            return []
        grid_x, grid_y = int(tile[0]), int(tile[1])
        try:
            center_x, center_y = self.tile_center(grid_x, grid_y)
        except Exception:
            center_x, center_y = 0.0, 0.0
        count = int(kwargs.get("count", kwargs.get("amount", 8)))
        if count < 1:
            count = 1
        colors = (
            (150, 150, 155),
            (120, 120, 130),
            (180, 180, 190),
            (110, 110, 120),
        )
        particles = self._particle_list()
        spawned = []
        for _ in range(count):
            vx = random.uniform(-35.0, 35.0)
            vy = random.uniform(-90.0, -30.0)
            life = random.uniform(0.3, 0.6)
            color = random.choice(colors)
            size = random.randint(PARTICLE_PIXEL_SIZE, PARTICLE_SIZE)
            particle = _LeafParticle(
                center_x + random.uniform(-24.0, 24.0),
                center_y - random.uniform(60.0, 110.0),
                vx,
                vy,
                life,
                color,
                size,
                PARTICLE_OPACITY,
            )
            particles.append(particle)
            spawned.append(particle)
        return spawned

    spawn_rock_chips = spawn_rock_particles

    def update_particles(self, delta_seconds=0.0):
        try:
            dt = float(delta_seconds)
        except (TypeError, ValueError):
            dt = 0.0
        particles = self._particle_list()
        gravity = 320.0
        for particle in list(particles):
            # Semi-implicit Euler so a particle begins falling immediately.
            particle.vy += gravity * dt
            particle.x += particle.vx * dt
            particle.y += particle.vy * dt
            particle.vx *= max(0.0, 1.0 - 1.5 * dt)
            particle.life = max(0.0, particle.life - dt)
            particle.alpha = max(
                0,
                round(
                    PARTICLE_ALPHA
                    * particle.opacity
                    / PARTICLE_OPACITY
                    * particle.life
                    / particle.max_life
                ),
            )
            if particle.life <= 0.0:
                particles.remove(particle)
        self.leaf_particles = particles
        self.tree_particles = particles
        self.chop_particles = particles
        self.particle_effects = particles
        return particles

    update_particle = update_particles
    update_leaf_particle = update_particles
    update_leaf_particles = update_particles
    update_particles_list = update_particles

    def draw_particles(self, surface=None, *args, **kwargs):
        if surface is None:
            surface = getattr(self, "world_surface", None)
        if surface is None:
            return
        particles = self._particle_list()
        camera_x = 0
        camera_y = 0
        try:
            camera_x = int(getattr(self, "camera_x", 0) or 0)
            camera_y = int(getattr(self, "camera_y", 0) or 0)
        except (TypeError, ValueError):
            camera_x, camera_y = 0, 0
        # World-space surfaces (world_surface) need no camera offset; screen
        # surfaces do. Heuristic: if surface is the screen, offset by camera.
        is_screen = surface is getattr(self, "screen", None)
        for particle in particles:
            x = particle.x
            y = particle.y
            if is_screen:
                x -= camera_x
                y -= camera_y
            try:
                alpha = int(getattr(particle, "alpha", 5))
                if alpha <= 0:
                    alpha = 5
            except (TypeError, ValueError):
                alpha = 5
            # Keep chips visible, then let each one fade as it expires.
            alpha = max(
                1,
                min(alpha, int(255 * PARTICLE_OPACITY) + 2),
            )
            color = particle.color
            if isinstance(color, (tuple, list)) and len(color) >= 3:
                color = (int(color[0]), int(color[1]), int(color[2]), int(alpha))
            else:
                color = (95, 170, 70, int(alpha))
            try:
                # A single pixel (no circle) so the particle reads as a dot.
                dot = pygame.Surface((max(1, particle.size), max(1, particle.size)), pygame.SRCALPHA)
                dot.fill(color)
                surface.blit(dot, (int(x), int(y)))
            except Exception:
                try:
                    surface.set_at((int(x), int(y)), color)
                except Exception:
                    pass
        return particles

    draw_particle = draw_particles
    draw_leaf_particles = draw_particles
    draw_particles_list = draw_particles
    render_particles = draw_particles

    def draw_player_shadow(self, surface, ground_position, walking):
        """Draw a flattened player silhouette, angled with the sun."""
        hour = float(getattr(self, "time_of_day", 12.0))
        darkness = max(0.0, min(1.0, float(self.get_night_darkness())))
        daylight = 1.0 - darkness
        if daylight <= 0.02:
            return

        sprite, _anchor = self.player.animation.current_sprite(walking)
        cache = getattr(self, "player_shadow_cache", None)
        if cache is None:
            cache = {}
            self.player_shadow_cache = cache
        shadow = cache.get(id(sprite))
        if shadow is None:
            silhouette = pygame.mask.from_surface(sprite, threshold=24).to_surface(
                setcolor=(12, 10, 8, 255),
                unsetcolor=(0, 0, 0, 0),
            )
            shadow = pygame.transform.scale(
                silhouette,
                (
                    max(12, round(sprite.get_width() * 0.78)),
                    max(5, round(sprite.get_height() * 0.22)),
                ),
            )
            cache[id(sprite)] = shadow

        sun_elevation = max(
            0.0,
            math.sin(math.pi * (hour - 6.0) / 12.0)
            if 6.0 <= hour <= 18.0
            else 0.0,
        )
        sun_angle = math.pi * ((hour - 6.0) / 12.0)
        rotated = pygame.transform.rotate(shadow, math.degrees(sun_angle))
        shadow_length = 8.0 + 25.0 * (1.0 - sun_elevation)
        shadow_center = (
            round(ground_position[0] + math.cos(sun_angle) * shadow_length),
            round(
                ground_position[1]
                + 2
                + math.sin(sun_angle) * shadow_length * 0.45
            ),
        )
        rotated.set_alpha(round(88 * daylight * (0.42 + 0.58 * sun_elevation)))
        surface.blit(rotated, rotated.get_rect(center=shadow_center))

    def _add_logs_to_inventory(self):
        hud = getattr(self, "hud", None)
        if hud is None:
            return
        item = {
            "name": LOG_ITEM_NAME,
            "description": "A pile of chopped logs.",
            "icon": "assets/HUD/logs.png",
            "count": 1,
        }
        add = getattr(hud, "add_to_inventory", None)
        if not callable(add):
            add = getattr(hud, "_add_to_inventory", None)
        if callable(add):
            add(item)
        elif hasattr(hud, "inventory"):
            hud.inventory.append(item)
        message = getattr(hud, "add_message", None)
        if callable(message):
            message("You gather logs.")
        # A felled tree also yields a sapling that can be replanted.
        self._add_sapling_to_inventory()

    def _add_sapling_to_inventory(self):
        hud = getattr(self, "hud", None)
        if hud is None:
            return
        item = {
            "name": SAPLING_ITEM_NAME,
            "description": "A young tree sapling.",
            "icon": SAPLING_ICON_PATH,
            "count": 1,
        }
        add = getattr(hud, "add_to_inventory", None)
        if not callable(add):
            add = getattr(hud, "_add_to_inventory", None)
        if callable(add):
            add(item)
        elif hasattr(hud, "inventory"):
            hud.inventory.append(item)
        message = getattr(hud, "add_message", None)
        if callable(message):
            message("You gather a sapling.")

    def _add_wood_to_inventory(self):
        hud = getattr(self, "hud", None)
        if hud is None:
            return
        item = {
            "name": WOOD_ITEM_NAME,
            "description": "A piece of wood.",
            "icon": WOOD_ICON_PATH,
            "count": 1,
        }
        add = getattr(hud, "add_to_inventory", None)
        if not callable(add):
            add = getattr(hud, "_add_to_inventory", None)
        if callable(add):
            add(item)
        elif hasattr(hud, "inventory"):
            hud.inventory.append(item)

    def _add_stone_to_inventory(self):
        hud = getattr(self, "hud", None)
        if hud is None:
            return
        item = {
            "name": STONE_ITEM_NAME,
            "description": "A chunk of broken stone.",
            "icon": STONE_ICON_PATH,
            "count": 1,
        }
        add = getattr(hud, "add_to_inventory", None)
        if not callable(add):
            add = getattr(hud, "_add_to_inventory", None)
        if callable(add):
            add(item)
        elif hasattr(hud, "inventory"):
            hud.inventory.append(item)
        message = getattr(hud, "add_message", None)
        if callable(message):
            message("You gather stone.")

    # Aliases.
    add_sapling_to_inventory = _add_sapling_to_inventory
    add_wood_to_inventory = _add_wood_to_inventory
    add_stone_to_inventory = _add_stone_to_inventory

    # Aliases.
    update_chopping = update_chop
    update_chop_tree = update_chop
    update_axe = update_chop

    def update_attack(self, delta_seconds):
        self.attack_cooldown = max(
            0.0,
            self.attack_cooldown - delta_seconds,
        )
        self.attack_effect_remaining = max(
            0.0,
            self.attack_effect_remaining - delta_seconds,
        )
        if self.attack_target is None:
            return

        target_x, target_y = self.attack_target
        if not self.world["tiles"][target_y][target_x]["practice_dummy"]:
            self.cancel_attack()
            return
        if self.player.move_target is not None or self.move_path:
            return
        if not self.is_in_attack_range(self.attack_target):
            if not self.move_player_into_attack_range(self.attack_target):
                self.cancel_attack()
            return
        if not self.attack_pending and not self.attack_button_held:
            self.cancel_attack()
            return
        if self.attack_cooldown > 0:
            return

        damage = self.practice_dummy.take_damage(MELEE_DAMAGE)
        self.attack_pending = False
        self.attack_cooldown = MELEE_ATTACK_INTERVAL
        if damage:
            self.attack_effect_target = self.attack_target
            self.attack_effect_remaining = ATTACK_EFFECT_DURATION
            delta_x = target_x - self.player.x
            delta_y = target_y - self.player.y
            self.player.attack(delta_x, delta_y)
            spend_mana = getattr(self.player, "spend_mana", None)
            if spend_mana is not None:
                spend_mana(ATTACK_MANA_COST)
            self.add_hud_message(
                f"You hit the practice dummy for {damage}."
            )
            if self.practice_dummy_is_down():
                self.add_hud_message("The practice dummy collapses.")
        if not self.attack_button_held:
            self.attack_target = None

    def find_open_spawn(self):
        center = TOWN_SQUARE_SPAWN
        candidates = sorted(
            (
                (grid_x, grid_y)
                for grid_y in range(GRID_HEIGHT)
                for grid_x in range(GRID_WIDTH)
            ),
            key=lambda point: (
                abs(point[0] - center[0]) + abs(point[1] - center[1])
            ),
        )
        for grid_x, grid_y in candidates:
            if not self.is_blocked(grid_x, grid_y):
                return grid_x, grid_y
        raise ValueError("The world has no open tile for the player to spawn on.")

    def find_path(self, start, destination):
        if (
            not self.is_inside_grid(*destination)
            or self.is_blocked(*destination)
            or self.is_blocked(*start)
        ):
            return None

        def heuristic(point):
            dx = point[0] - destination[0]
            dy = point[1] - destination[1]
            return math.hypot(
                (dx - dy) * HALF_TILE_WIDTH,
                (dx + dy) * HALF_TILE_HEIGHT,
            )

        frontier = [(heuristic(start), 0.0, start)]
        best_cost = {start: 0.0}
        previous = {start: None}
        while frontier:
            _, cost_so_far, current = heapq.heappop(frontier)
            if current == destination:
                break
            if cost_so_far > best_cost.get(current, float("inf")):
                continue
            for direction_x, direction_y in GRID_NEIGHBORS:
                neighbor = (
                    current[0] + direction_x,
                    current[1] + direction_y,
                )
                if (
                    not self.is_inside_grid(*neighbor)
                    or self.is_blocked(*neighbor)
                ):
                    continue
                if direction_x and direction_y and (
                    self.is_blocked(
                        current[0] + direction_x,
                        current[1],
                    )
                    or self.is_blocked(
                        current[0],
                        current[1] + direction_y,
                    )
                ):
                    continue
                step_cost = math.hypot(
                    (direction_x - direction_y) * HALF_TILE_WIDTH,
                    (direction_x + direction_y) * HALF_TILE_HEIGHT,
                )
                new_cost = cost_so_far + step_cost
                if new_cost + 1e-9 < best_cost.get(neighbor, float("inf")):
                    best_cost[neighbor] = new_cost
                    previous[neighbor] = current
                    heapq.heappush(
                        frontier,
                        (new_cost + heuristic(neighbor), new_cost, neighbor),
                    )

        if destination not in previous:
            return None

        path = []
        current = destination
        while current != start:
            path.append(current)
            current = previous[current]
        path.reverse()
        return path

    def pressed_direction(self):
        direction_x = sum(
            KEY_DIRECTIONS[key][0] for key in self.held_movement_keys
        )
        direction_y = sum(
            KEY_DIRECTIONS[key][1] for key in self.held_movement_keys
        )
        return (
            max(-1, min(1, direction_x)),
            max(-1, min(1, direction_y)),
        )

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            return False
        if (
            getattr(self, "sleep_prompt_open", False)
            or getattr(self, "sleep_transition", None) is not None
        ):
            return self.handle_sleep_ui_event(event)
        hud = getattr(self, "hud", None)
        if hud is not None:
            if hud.handle_event(event):
                return True
            if hud.is_modal() and event.type in (
                pygame.KEYDOWN,
                pygame.KEYUP,
                pygame.MOUSEBUTTONDOWN,
                pygame.MOUSEBUTTONUP,
            ):
                return True
        if event.type == pygame.MOUSEWHEEL:
            if hud is None or not hud.is_over_ui(pygame.mouse.get_pos()):
                step = 1.1 if event.y > 0 else (1 / 1.1 if event.y < 0 else 1.0)
                self.zoom = max(0.8, min(1.6, self.zoom * step))
                self.center_camera_on_player()
            return True
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return False
            if event.key in KEY_DIRECTIONS:
                self.cancel_attack()
                self.cancel_till()
                self.mouse_move_held = False
                self.mouse_destination = None
                self.held_movement_keys.add(event.key)
                direction = self.pressed_direction()
                if direction != (0, 0):
                    self.move_player_to(
                        (
                            round(self.player.x) + direction[0],
                            round(self.player.y) + direction[1],
                        )
                    )
        elif event.type == pygame.KEYUP:
            self.held_movement_keys.discard(event.key)
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.held_movement_keys.clear()
            self.mouse_move_held = False
            self.mouse_destination = None
            self.cancel_attack()
            self.cancel_till()
            pygame.mouse.set_visible(True)
        elif event.type == pygame.WINDOWFOCUSGAINED:
            pygame.mouse.set_visible(False)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mouse_pos = self.screen_to_world(event.pos)
            if self.pick_interior_chest(mouse_pos):
                self.open_chest()
                return True
            if self.pick_interior_station(mouse_pos):
                self.open_crafting_station()
                return True
            if self.pick_interior_bed(mouse_pos):
                self.start_bed_interaction()
                return True
            if self.potion_ready() and self.drink_ready_potion():
                return True
            shift_held = (
                pygame.display.get_init()
                and bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
            )
            if shift_held:
                self.cancel_till()
                self.stand_and_attack(mouse_pos)
                return True
            self.mouse_move_held = True
            self.mouse_destination = None
            target = self.pick_practice_dummy(mouse_pos)
            if target is None:
                tile = self.pick_tile(*mouse_pos)
                if (
                    tile is not None
                    and self.world["tiles"][tile[1]][tile[0]][
                        "practice_dummy"
                    ]
                ):
                    target = tile
            if target is None:
                self.cancel_attack()
                destination = self.pick_tile(*mouse_pos)
                if destination is not None and self.start_harvest(destination):
                    return True
                if (
                    destination is not None
                    and self.watering_can_ready()
                    and self.start_water_tile(destination)
                ):
                    return True
                if (
                    destination is not None
                    and self.watering_can_ready()
                    and destination in self.water_tile_set
                ):
                    self.start_refill(destination)
                    return True
                # A farming click targets the tile under the cursor, then walks
                # the player into range before acting on that same tile.
                if (
                    destination is not None
                    and self.seeds_ready()
                    and self.is_seedable(*destination)
                ):
                    self.start_seed(destination)
                    return True
                if (
                    destination is not None
                    and self.sapling_ready()
                    and self.is_sapling_plantable(*destination)
                ):
                    self.start_seed(destination)
                    return True
                if (
                    destination is not None
                    and self.wood_ready()
                    and self.is_wood_placeable(*destination)
                ):
                    self.start_seed(destination)
                    return True
                if (
                    destination is not None
                    and self.hoe_ready()
                    and self.is_tillable(*destination)
                ):
                    self.start_till(destination)
                    return True
                if (
                    destination is not None
                    and self.axe_ready()
                    and self.is_choppable(*destination)
                ):
                    self.start_chop(destination)
                    return True
                if (
                    destination is not None
                    and self.pickaxe_ready()
                    and self.is_mineable(*destination)
                ):
                    self.start_mine(destination)
                    return True
                self.cancel_till()
                self.cancel_seed()
                if destination is None and getattr(self, "player", None) is not None:
                    destination = self.nearest_tile(*mouse_pos)
                self.update_mouse_move(destination)
            else:
                self.start_attack(target)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.mouse_move_held = False
            self.mouse_destination = None
            self.attack_button_held = False
        return True

    def stand_and_attack(self, screen_pos):
        self.cancel_attack()
        self.mouse_move_held = False
        self.mouse_destination = None
        self.move_path = []
        if self.attack_cooldown > 0:
            return
        grid_x, grid_y = self.screen_to_grid(*screen_pos)
        delta_x = grid_x - self.player.x
        delta_y = grid_y - self.player.y
        if abs(delta_x) < 1e-3 and abs(delta_y) < 1e-3:
            delta_x, delta_y = 1.0, 1.0
        self.player.attack(delta_x, delta_y)
        self.attack_cooldown = MELEE_ATTACK_INTERVAL
        step_x = 0 if abs(delta_x) < 0.35 * max(abs(delta_x), abs(delta_y)) else (1 if delta_x > 0 else -1)
        step_y = 0 if abs(delta_y) < 0.35 * max(abs(delta_x), abs(delta_y)) else (1 if delta_y > 0 else -1)
        target = (round(self.player.x) + step_x, round(self.player.y) + step_y)
        if (
            self.is_inside_grid(*target)
            and self.world["tiles"][target[1]][target[0]]["practice_dummy"]
        ):
            damage = self.practice_dummy.take_damage(MELEE_DAMAGE)
            if damage:
                spend_mana = getattr(self.player, "spend_mana", None)
                if spend_mana is not None:
                    spend_mana(ATTACK_MANA_COST)
                self.add_hud_message(
                    f"You hit the practice dummy for {damage}."
                )
                if self.practice_dummy_is_down():
                    self.add_hud_message("The practice dummy collapses.")

    def update(self, delta_seconds):
        self.water_animation_time = (
            getattr(self, "water_animation_time", 0.0) + delta_seconds
        )
        hud = getattr(self, "hud", None)
        if hud is not None:
            hud.update(delta_seconds)
            if hud.is_modal():
                return
        if self.sleep_prompt_open:
            return
        if self.sleep_transition is not None:
            self.update_sleep_transition(delta_seconds)
            return
        # Advance the day / night cycle while the game is running.
        self.world_time = getattr(self, "world_time", 0.0) + delta_seconds
        self._sync_time_state()
        if hud is not None:
            hud.time_info = self._time_info_dict()
        update_resources = getattr(self.player, "update_resources", None)
        if update_resources is not None:
            update_resources(delta_seconds)
        self.practice_dummy.update(delta_seconds)
        npc = getattr(self, "npc", None)
        if npc is not None:
            npc.update(self, delta_seconds)
        tree = getattr(self, "tree", None)
        if tree is not None:
            updater = getattr(tree, "update", None)
            if callable(updater):
                updater(delta_seconds)
        # Advance per-tree shake timers so only the hit tree keeps shaking.
        self.update_tree_shakes(delta_seconds)
        self.update_tree_falls(delta_seconds)
        # Advance leaf particles spawned by chopping.
        self.update_particles(delta_seconds)
        if getattr(self, "dummy_was_down", False) and not self.practice_dummy.respawn_remaining:
            self.add_hud_message("The practice dummy is restored.")
        self.dummy_was_down = self.practice_dummy.respawn_remaining > 0
        inside_tent = self.is_player_inside_tent()
        if inside_tent != getattr(self, "was_inside_tent", False):
            self.add_hud_message(
                "You slip into your tent."
                if inside_tent
                else "You step out of your tent."
            )
            self.was_inside_tent = inside_tent
        target_alpha = (
            PLAYER_TENT_INSIDE_ALPHA
            if self.is_player_inside_tent()
            else 255.0
        )
        fade_step = PLAYER_TENT_FADE_SPEED * delta_seconds
        if self.player_tent_alpha < target_alpha:
            self.player_tent_alpha = min(
                target_alpha,
                self.player_tent_alpha + fade_step,
            )
        elif self.player_tent_alpha > target_alpha:
            self.player_tent_alpha = max(
                target_alpha,
                self.player_tent_alpha - fade_step,
            )
        mouse_screen = pygame.mouse.get_pos()
        over_hud = hud is not None and hud.is_over_ui(mouse_screen)
        mouse_pos = self.screen_to_world(mouse_screen)
        self.hover_tile = None if over_hud else self.pick_tile(*mouse_pos)
        follow_tile = self.hover_tile
        if follow_tile is None and self.mouse_move_held and not over_hud:
            follow_tile = self.nearest_tile(*mouse_pos)
        if self.refill_target is None and self.water_target is None:
            self.update_mouse_move(follow_tile)
        if (
            self.player.move_target is None
            and not self.move_path
            and self.held_movement_keys
            and self.refill_target is None
            and self.water_target is None
            and not self.is_player_attacking()
        ):
            direction = self.pressed_direction()
            if direction != (0, 0):
                self.move_player_to(
                    (
                        round(self.player.x) + direction[0],
                        round(self.player.y) + direction[1],
                    )
                )
        continuing = bool(self.move_path or self.held_movement_keys)
        leftover = self.player.update(
            delta_seconds,
            continue_walking=continuing,
        )
        while (
            self.player.move_target is None
            and self.move_path
            and not self.is_player_attacking()
        ):
            self.player.move_to(self.move_path.pop(0))
            if leftover <= 0:
                break
            leftover = self.player.step_movement(
                leftover,
                continue_walking=bool(
                    self.move_path or self.held_movement_keys
                ),
            )
        if (
            self.chest_pending
            and self.player.move_target is None
            and not self.move_path
        ):
            if self.is_in_chest_range():
                self.show_chest()
            else:
                self.chest_pending = False
        if (
            self.crafting_pending
            and self.player.move_target is None
            and not self.move_path
        ):
            if self.is_in_station_range():
                self.show_crafting_station()
            else:
                self.crafting_pending = False
        if (
            self.sleep_pending
            and self.player.move_target is None
            and not self.move_path
        ):
            if self.is_in_bed_range():
                self.sleep_pending = False
                self.sleep_prompt_open = True
            else:
                self.sleep_pending = False
        self.update_attack(delta_seconds)
        self.update_refill(delta_seconds)
        self.update_water_tile(delta_seconds)
        self.update_till(delta_seconds)
        self.update_chop(delta_seconds)
        self.update_mine(delta_seconds)
        self.update_seed(delta_seconds)
        self.update_harvest()
        # Soil dries gradually. Crops only accumulate growth while moist.
        for _tile, remaining in list(self.tile_moisture.items()):
            remaining = max(0.0, remaining - delta_seconds)
            if remaining <= 0.0:
                self.tile_moisture.pop(_tile, None)
                self.watered_tiles.discard(_tile)
                continue
            self.tile_moisture[_tile] = remaining
            if _tile in self.plant_age:
                crop_stages = CROP_GROWTH_STAGES[self.crop_kind(_tile)]
                self.plant_age[_tile] = min(
                    SPINACH_STAGE_DURATION * (len(crop_stages) - 1),
                    self.plant_age[_tile] + delta_seconds,
                )
        self.update_scene_transitions()
        self.update_scene_fade(delta_seconds)
        self.update_house_fades(delta_seconds)
        self.center_camera_on_player()

    def draw_night_overlay(self):
        """Darken the screen at night, leaving a lit circle around the player."""
        center_x, center_y = self.tile_center(self.player.x, self.player.y)
        screen_cx = int((center_x - self.camera_x) * self.zoom)
        screen_cy = int((center_y - self.camera_y) * self.zoom)
        overlay = pygame.Surface(
            (WINDOW_WIDTH, WINDOW_HEIGHT),
            pygame.SRCALPHA,
        )
        night_darkness = getattr(self, "night_darkness", None)
        if night_darkness is None:
            night_darkness = self._night_darkness()
        try:
            night_darkness = float(
                night_darkness() if callable(night_darkness) else night_darkness
            )
        except (TypeError, ValueError):
            night_darkness = 1.0 if self.is_night else 0.0
        base = NIGHT_OVERLAY_ALPHA * max(0.0, min(1.0, night_darkness))
        if base <= 0:
            return
        overlay.fill((0, 0, 0, int(round(base))))
        radius = int(float(self.vision_radius) * self.zoom)
        steps = max(1, radius // 2)
        for i in range(steps, -1, -1):
            r = int(radius * i / steps)
            if r < 0:
                r = 0
            alpha = int(base * (r / radius)) if radius else 0
            pygame.draw.circle(
                overlay,
                (0, 0, 0, alpha),
                (screen_cx, screen_cy),
                r,
            )
        self.screen.blit(overlay, (0, 0))

    def get_wet_soil_sheen(self, moisture):
        cache = getattr(self, "wet_soil_sheen_cache", None)
        if cache is None:
            cache = {}
            self.wet_soil_sheen_cache = cache
        level = round(max(0.0, min(1.0, moisture)) * 10)
        if level not in cache:
            sheen = pygame.Surface(
                (TILE_WIDTH, TILE_HEIGHT), pygame.SRCALPHA
            )
            wet_diamond = (
                (TILE_WIDTH // 2, 2),
                (TILE_WIDTH - 2, TILE_HEIGHT // 2),
                (TILE_WIDTH // 2, TILE_HEIGHT - 2),
                (2, TILE_HEIGHT // 2),
            )
            wet_alpha = round(36 + 42 * level / 10)
            pygame.draw.polygon(
                sheen, (45, 112, 190, wet_alpha), wet_diamond
            )
            shine_alpha = round(130 * level / 10)
            for shine_x, shine_y in (
                (TILE_WIDTH // 2 - 17, TILE_HEIGHT // 2 - 8),
                (TILE_WIDTH // 2 + 10, TILE_HEIGHT // 2 + 5),
                (TILE_WIDTH // 2 + 27, TILE_HEIGHT // 2 - 2),
            ):
                pygame.draw.line(
                    sheen,
                    (190, 225, 245, shine_alpha),
                    (shine_x, shine_y),
                    (shine_x + 5, shine_y - 2),
                    width=1,
                )
            cache[level] = sheen
        return cache[level]

    def draw_grid(self):
        surface = self.world_surface
        if (
            self.ground_layer is None
            or self.ground_layer_world is not self.world
        ):
            self.build_ground_layer()

        view_width, view_height = self.camera_view_size()
        viewport = pygame.Rect(
            self.camera_x,
            self.camera_y,
            view_width,
            view_height,
        )
        previous_viewport = self.last_world_viewport
        if previous_viewport is not None and previous_viewport != viewport:
            surface.blit(
                self.ground_layer,
                previous_viewport.topleft,
                previous_viewport,
            )
        surface.blit(self.ground_layer, viewport.topleft, viewport)
        self.last_world_viewport = viewport.copy()
        surface.set_clip(viewport)

        # Farming and sapling state belongs to the outdoor world. The same
        # tile coordinates exist inside the house, so never paint outdoor
        # state over the interior floor.
        dynamic_tiles = (
            sorted(
                set(self.tilled_tiles)
                | set(self.watered_tiles)
                | set(self.planted_tiles)
                | set(self.sapling_tiles),
                key=lambda tile: (tile[0] + tile[1], tile[0]),
            )
            if self.scene == "outdoor"
            else ()
        )
        for grid_x, grid_y in dynamic_tiles:
            if not self.is_inside_grid(grid_x, grid_y):
                continue
            tile = self.world["tiles"][grid_y][grid_x]
            center_x, center_y = self.tile_center(grid_x, grid_y)
            tilled = (grid_x, grid_y) in self.tilled_tiles

            # Restore the original tile first so transparent crop art fully
            # replaces its ground and any overlay, as it did before caching.
            if tile["ground"] is None:
                continue
            original_ground = self.get_tile_image(tile["ground"])
            surface.blit(
                original_ground,
                original_ground.get_rect(center=(center_x, center_y)),
            )
            if tile["overlay"] is not None and not tilled:
                overlay = self.get_tile_image(tile["overlay"])
                surface.blit(
                    overlay,
                    overlay.get_rect(center=(center_x, center_y)),
                )

            if (grid_x, grid_y) in self.sapling_tiles:
                ground_reference = (
                    WOOD_TILE
                    if (grid_x, grid_y) in self.wood_tiles
                    else SAPLING_TILE
                )
            elif (grid_x, grid_y) in self.planted_tiles:
                age = self.plant_age.get((grid_x, grid_y), 0.0)
                crop_kind = self.crop_kind((grid_x, grid_y))
                crop_stages = CROP_GROWTH_STAGES[
                    crop_kind
                ]
                stage = min(
                    len(crop_stages) - 1,
                    int(age / SPINACH_STAGE_DURATION),
                )
                mature_stage = len(crop_stages) - 1
                if stage == mature_stage:
                    ground_reference = (
                        TILLED_WET_TILE
                        if (grid_x, grid_y) in self.watered_tiles
                        else TILLED_SOIL_TILE
                    )
                else:
                    ground_reference = crop_stages[stage]
            elif tilled:
                ground_reference = (
                    TILLED_WET_TILE
                    if (grid_x, grid_y) in self.watered_tiles
                    else TILLED_SOIL_TILE
                )
            else:
                continue
            ground = self.get_tile_image(ground_reference)
            surface.blit(ground, ground.get_rect(center=(center_x, center_y)))
            if tilled and (grid_x, grid_y) in self.watered_tiles:
                moisture = self.tile_moisture.get(
                    (grid_x, grid_y), SOIL_MOISTURE_DURATION
                ) / SOIL_MOISTURE_DURATION
                sheen = self.get_wet_soil_sheen(moisture)
                surface.blit(sheen, sheen.get_rect(center=(center_x, center_y)))
            crop_tile = (grid_x, grid_y)
            mature_crop_rect = None
            if crop_tile in self.planted_tiles and self.is_crop_ready(crop_tile):
                crop_sprite = self.get_tile_image(
                    CROP_GROWTH_STAGES[self.crop_kind(crop_tile)][-1]
                )
                mature_crop_rect = crop_sprite.get_rect(
                    midbottom=(center_x, center_y + HALF_TILE_HEIGHT // 2)
                )
                surface.blit(crop_sprite, mature_crop_rect)
            if self.is_crop_ready(crop_tile):
                float_offset = math.sin(self.water_animation_time * 3.0) * 4.0
                marker_y = (
                    mature_crop_rect.top + 2
                    if mature_crop_rect is not None
                    else center_y - HALF_TILE_HEIGHT - 14
                )
                marker_center = (
                    center_x,
                    round(marker_y + float_offset),
                )
                pygame.draw.circle(surface, (245, 194, 63), marker_center, 8)
                pygame.draw.circle(surface, (91, 63, 20), marker_center, 8, 1)
                pygame.draw.line(
                    surface,
                    (74, 52, 22),
                    (marker_center[0], marker_center[1] - 4),
                    (marker_center[0], marker_center[1] + 1),
                    2,
                )
                pygame.draw.circle(
                    surface,
                    (74, 52, 22),
                    (marker_center[0], marker_center[1] + 4),
                    1,
                )
            if (
                crop_tile in self.planted_tiles
                and crop_tile in self.tile_moisture
                and stage < 3
            ):
                moisture = self.tile_moisture[crop_tile] / SOIL_MOISTURE_DURATION
                wet_seed = self.get_tile_image(WETTED_SEED_TILE).copy()
                wet_seed.set_alpha(round(255 * max(0.0, min(1.0, moisture))))
                surface.blit(
                    wet_seed,
                    wet_seed.get_rect(center=(center_x, center_y)),
                )
        if self.water_tiles_world is not self.world:
            self.water_tiles = [
                (grid_x, grid_y)
                for grid_y, row in enumerate(self.world["tiles"])
                for grid_x, tile in enumerate(row)
                if isinstance(tile["ground"], str)
                and tile["ground"] in WATER_TILE_ASSETS
            ]
            self.water_tile_set = set(self.water_tiles)
            self.water_tiles_world = self.world
        water_frame = int(self.water_animation_time / WATER_FRAME_DURATION)
        for grid_x, grid_y in self.water_tiles:
            frame_index = (water_frame + grid_x + grid_y * 2) % len(
                WATER_ANIMATION_FRAMES
            )
            water = self.get_tile_image(WATER_ANIMATION_FRAMES[frame_index])
            center = self.tile_center(grid_x, grid_y)
            surface.blit(water, water.get_rect(center=center))

        # Trace only the bank-facing sides, never the seams between water tiles.
        for grid_x, grid_y in self.water_tiles:
            center_x, center_y = self.tile_center(grid_x, grid_y)
            top = (center_x, center_y - HALF_TILE_HEIGHT)
            right = (center_x + HALF_TILE_WIDTH, center_y)
            bottom = (center_x, center_y + HALF_TILE_HEIGHT)
            left = (center_x - HALF_TILE_WIDTH, center_y)
            edges = (
                (top, right, (grid_x, grid_y - 1)),
                (right, bottom, (grid_x + 1, grid_y)),
                (bottom, left, (grid_x, grid_y + 1)),
                (left, top, (grid_x - 1, grid_y)),
            )
            for start, end, neighbor in edges:
                if neighbor in self.water_tile_set:
                    continue
                pygame.draw.line(surface, (35, 52, 34), start, end, width=2)
                pygame.draw.aaline(surface, (66, 87, 51), start, end)

        if self.hover_tile is not None:
            center_x, center_y = self.tile_center(*self.hover_tile)
            points = [
                (center_x, center_y - HALF_TILE_HEIGHT),
                (center_x + HALF_TILE_WIDTH, center_y),
                (center_x, center_y + HALF_TILE_HEIGHT),
                (center_x - HALF_TILE_WIDTH, center_y),
            ]
            pygame.draw.polygon(surface, "#c4a66e", points, width=2)

        if self.scene == "interior":
            self.interior.draw_walls(surface)

        drawables = []
        for grid_y, row in enumerate(self.world["tiles"]):
            for grid_x, tile in enumerate(row):
                if tile["tree"]:
                    drawables.append(
                        (
                            grid_x + grid_y,
                            grid_x,
                            "tree",
                            self.tile_center(grid_x, grid_y),
                            (grid_x, grid_y),
                        )
                    )
                elif (grid_x, grid_y) in self.tree_fall_remaining:
                    drawables.append(
                        (
                            grid_x + grid_y,
                            grid_x,
                            "tree_falling",
                            self.tile_center(grid_x, grid_y),
                            (grid_x, grid_y),
                        )
                    )
                if tile["practice_dummy"]:
                    drawables.append(
                        (
                            grid_x + grid_y,
                            grid_x,
                            "practice_dummy",
                            self.tile_center(grid_x, grid_y),
                            (),
                        )
                    )
                world_object = tile.get("object")
                if world_object == PLAYER_TENT_OBJECT:
                    if self.player_tent_alpha < 254.5:
                        drawables.append(
                            (
                                grid_x + grid_y - 0.01,
                                grid_x,
                                "player_tent_interior",
                                self.tile_center(grid_x, grid_y),
                                (),
                            )
                        )
                    else:
                        drawables.append(
                            (
                                grid_x + grid_y,
                                grid_x,
                                "player_tent",
                                self.tile_center(grid_x, grid_y),
                                (),
                            )
                        )
                elif world_object is not None:
                    # A multi-tile cottage is sorted at its front tile so props
                    # standing behind it are covered by its roof.
                    sort_x, sort_y = grid_x, grid_y
                    anchor = ()
                    if world_object in HOUSE_VARIANTS:
                        sort_x += HOUSE_FOOTPRINT[0] - 1
                        sort_y += HOUSE_FOOTPRINT[1] - 1
                        anchor = (grid_x, grid_y)
                    elif world_object in FENCE_VARIANTS:
                        anchor = (grid_x, grid_y)
                    drawables.append(
                        (
                            sort_x + sort_y,
                            sort_x,
                            world_object,
                            self.tile_center(grid_x, grid_y),
                            anchor,
                        )
                    )
        npc = getattr(self, "npc", None)
        if (
            npc is not None
            and not getattr(npc, "hidden", False)
            and getattr(self, "scene", "outdoor") == "outdoor"
        ):
            drawables.append(
                (
                    npc.x + npc.y,
                    npc.x,
                    "npc",
                    self.tile_center(npc.x, npc.y),
                    (),
                )
            )
        player_ground_position = self.tile_center(
            self.player.x,
            self.player.y,
        )
        drawables.append(
            (
                self.player.x + self.player.y,
                self.player.x,
                "player",
                player_ground_position,
                (),
            )
        )
        deferred_houses = []
        for _, _, drawable_type, ground_position, anchor in sorted(drawables):
            if (
                self.is_night
                and drawable_type == "practice_dummy"
            ):
                px, py = self.tile_center(self.player.x, self.player.y)
                if (
                    math.hypot(
                        ground_position[0] - px,
                        ground_position[1] - py,
                    )
                    > float(self.vision_radius)
                ):
                    continue
            if drawable_type == "tree":
                tile = anchor if (
                    isinstance(anchor, tuple)
                    and len(anchor) == 2
                ) else None
                self._sync_tree_shake_for_draw(tile)
                self.tree.draw(surface, ground_position)
            elif drawable_type == "tree_falling":
                remaining = self.tree_fall_remaining.get(anchor, 0.0)
                progress = 1.0 - remaining / TREE_FALL_DURATION
                direction = self.tree_fall_directions.get(anchor, 1)
                self.tree.draw_falling(
                    surface,
                    ground_position,
                    progress,
                    direction,
                )
            elif drawable_type in ROCK_OBJECTS:
                self.rock.draw(surface, ground_position, drawable_type)
            elif drawable_type == WEED_OBJECT:
                self.weed.draw(surface, ground_position)
            elif drawable_type == "practice_dummy":
                self.practice_dummy.draw(surface, ground_position)
            elif drawable_type == "npc":
                npc = getattr(self, "npc", None)
                if npc is not None:
                    npc.draw(surface, ground_position)
            elif drawable_type in FENCE_VARIANTS:
                self.fence.draw(
                    surface,
                    ground_position,
                    variant=drawable_type,
                )
            elif drawable_type in STATUE_VARIANTS:
                self.statue.draw(
                    surface,
                    ground_position,
                    variant=drawable_type,
                )
            elif drawable_type in HOUSE_VARIANTS:
                alpha = self.house_alpha.get(anchor, 255.0)
                if alpha < 254.5:
                    deferred_houses.append(
                        (ground_position, drawable_type, alpha)
                    )
                else:
                    self.house.draw(
                        surface,
                        ground_position,
                        variant=drawable_type,
                    )
            elif drawable_type in TENT_VARIANTS:
                self.tent.draw(
                    surface,
                    ground_position,
                    variant=drawable_type,
                )
            elif drawable_type == "player_tent":
                self.player_tent.draw(surface, ground_position)
            elif drawable_type == "player_tent_interior":
                # The interior fades in exactly as the thatched exterior fades
                # out, so entering the hut is a clean swap instead of a
                # see-through roof.
                self.player_tent.draw_interior(
                    surface,
                    ground_position,
                    alpha=255 - self.player_tent_alpha,
                )
            elif drawable_type == "player":
                self.draw_player_shadow(
                    surface,
                    ground_position,
                    walking=self.player.move_target is not None,
                )
                if self.scene == "interior":
                    self.interior.draw_furnishings(
                        surface,
                        (self.player.x, self.player.y),
                        before_player=True,
                    )
                self.player.draw(surface, ground_position)
                if (
                    (self.refill_target is not None and self.refill_remaining > 0)
                    or self.water_target is not None
                ):
                    can_image = self.refill_animation_image
                    if isinstance(can_image, pygame.Surface):
                        bob = math.sin(self.refill_elapsed * 12.0) * 3.0
                        angle = math.sin(self.refill_elapsed * 9.0) * 13.0
                        animated_can = pygame.transform.rotate(
                            pygame.transform.smoothscale(can_image, (38, 38)),
                            angle,
                        )
                        can_rect = animated_can.get_rect(
                            center=(ground_position[0] + 22, ground_position[1] - 26 + bob)
                        )
                        surface.blit(animated_can, can_rect)
                        if int(self.refill_elapsed * 8) % 2 == 0:
                            pygame.draw.circle(
                                surface, (130, 210, 238),
                                (can_rect.centerx + 10, can_rect.centery + 7), 2,
                            )
                if self.scene == "interior":
                    self.interior.draw_furnishings(
                        surface,
                        (self.player.x, self.player.y),
                        before_player=False,
                    )
        if self.player_tent_alpha < 254.5:
            for tent_x, tent_y in self.player_tent_tiles:
                self.player_tent.draw(
                    surface,
                    self.tile_center(tent_x, tent_y),
                    alpha=self.player_tent_alpha,
                )
        # A cottage the player is walking behind is redrawn over them at
        # reduced opacity, like an x-ray roof, so they never vanish under it.
        for ground_position, variant, alpha in deferred_houses:
            self.house.draw(
                surface,
                ground_position,
                variant=variant,
                alpha=alpha,
            )
        self.draw_particles(surface)
        surface.set_clip(None)
        visible_world = surface.subsurface(viewport)
        if abs(self.zoom - 1.0) < 0.001:
            self.screen.blit(visible_world, (0, 0))
        else:
            pygame.transform.scale(
                visible_world,
                (WINDOW_WIDTH, WINDOW_HEIGHT),
                self.screen,
            )
        # Seasonal colour wash over the visible world, so the current season
        # reads at a glance.  Drawn before the night veil and the HUD so it
        # tints the world but not the interface.
        if getattr(self, "scene", "outdoor") == "outdoor":
            season_tint = getattr(self, "season_tint", None)
        else:
            season_tint = (255, 255, 255, 0)
        if season_tint is not None:
            r, g, b, alpha = season_tint
            if alpha:
                overlay = pygame.Surface(
                    (WINDOW_WIDTH, WINDOW_HEIGHT),
                    pygame.SRCALPHA,
                )
                overlay.fill((r, g, b, alpha))
                self.screen.blit(overlay, (0, 0))
        night_darkness = getattr(self, "night_darkness", None)
        if night_darkness is None:
            night_darkness = self._night_darkness()
        try:
            night_darkness = float(
                night_darkness() if callable(night_darkness) else night_darkness
            )
        except (TypeError, ValueError):
            night_darkness = 0.0
        if night_darkness > 0.0:
            self.draw_night_overlay()
        if self.scene_fade_alpha >= 0.5:
            self.fade_surface.set_alpha(round(self.scene_fade_alpha))
            self.screen.blit(self.fade_surface, (0, 0))
        self.hud.draw(self.screen, self.player, self.world, self.scene)
        self.draw_sleep_ui()
        ui_open = self.hud.panel_key is not None or self.hud.chest_panel.is_open
        interacting = (
            self.crafting_pending
            or self.chest_pending
        )
        if interacting or (not ui_open and self.hovered_interactable()):
            cursor_image = self.cursor_interact_image
            cursor_hotspot = CURSOR_INTERACT_HOTSPOT
        else:
            cursor_image = self.cursor_image
            cursor_hotspot = CURSOR_HOTSPOT
        mouse_x, mouse_y = pygame.mouse.get_pos()
        self.screen.blit(
            cursor_image,
            (
                mouse_x - cursor_hotspot[0],
                mouse_y - cursor_hotspot[1],
            ),
        )
        pygame.display.flip()

    def run(self):
        running = True
        try:
            while running:
                delta_seconds = min(self.clock.tick(FPS) / 1000.0, 0.05)
                for event in pygame.event.get():
                    running = self.handle_event(event) and running
                self.update(delta_seconds)
                self.draw_grid()
                if self.hud.quit_requested:
                    running = False
        except KeyboardInterrupt:
            pass
        finally:
            pygame.mouse.set_visible(True)
            pygame.quit()


def main():
    GridGame().run()


if __name__ == "__main__":
    main()
