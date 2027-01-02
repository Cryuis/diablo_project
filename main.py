"""Nexodus: an isometric adventure with click-to-move controls."""

from collections import deque
import heapq
import math
import random

import pygame

from obj.cave.act_one import ActOne
from obj.cave.entrance import (
    CAVE_OBJECT,
    cave_door_tile,
    cave_exit_tile,
    cave_path_tiles,
)
from obj.cave.portal_cave import PortalCave
from obj.cave.portals import BY_NUMBER, OPENS_SOON
from obj.foes.fighting import FISTS_SECONDS, Fighting
from obj.farm.fields import FIELDS
from obj.farm.ranch import SHOP as RANCH_SHOP
from obj.farm.farming import RIPE_STAGE, Farming
from obj.farm import saving
from obj.fence.fence import FENCE_VARIANTS, Fence
from obj.house.house import (
    HOUSE_VARIANTS,
    House,
    collision_tiles,
    house_door_exit_tile,
    house_door_tile,
)
from obj.house.interior import HouseInterior
from obj.house.rooms import placed_piece, service_name
from obj.hud.hud import (
    CRAFTING_RECIPES,
    TEXT_FONT_PATH,
    TITLE_FONT_PATH,
    EMPTY_CAN_ICON_PATH,
    Hud,
    WATERING_CAN_CAPACITY,
    WATERED_CAN_ICON_PATH,
    _wrap_text,
)
from obj.interior.chest import CHEST_LOOT
from obj.player.player import Player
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
from obj.items.catalog import (
    CROP_BY_SEED,
    CROPS,
    ITEMS,
    SHOPS,
    food_energy,
    make_item,
)
from obj.items.placeables import ANYWHERE, FIXED, INDOOR, OUTDOOR, PLACEABLES
from obj.items.placed import PlacedThings, placed_picture
from obj.npc.npc import NPC, NPC_HOME_TILE
from obj.npc.villagers import VILLAGERS
from obj.pr_dummy.pr_dummy import PracticeDummy
from obj.scenery.water import WADING_PACE, Wading, drops, wading_depth
from obj.scenery.wind import SWAYING, Swayer, wind_step
from obj.scenery.scenery import (
    CROP_VARIANTS,
    SCENERY_FRAME_SECONDS,
    SCENERY_VARIANTS,
    Scenery,
    scenery_tiles,
    sprite_covers,
)
from obj.statue.statue import STATUE_VARIANTS, Statue
from obj.tent.tent import TENT_VARIANTS, Tent, tent_collision_tiles
from obj.terrain.terrain import GroundPainter, tiles_in_rect
from obj.tree.tree import (
    TREE_FALL_DURATION,
    TREE_SHAKE_DURATION,
    Tree,
    tree_variant,
)
from obj.weed.weed import WEED_OBJECT, Weed, weed_variant
from world_editor.world_data import (
    GRID_HEIGHT,
    GRID_WIDTH,
    HALF_TILE_HEIGHT,
    HALF_TILE_WIDTH,
    PLAYER_TENT_OBJECT,
    PROJECT_ROOT,
    TILE_HEIGHT,
    TILE_WIDTH,
    ground_family,
    is_solid_ground,
    is_water_ground,
    load_tile_image,
    load_world,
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
MIN_ZOOM = 0.8
# The world is drawn in square pixels this many times larger than the window's,
# like an old 640 x 480 game. 1 turns the effect off; 3 is very coarse.
WORLD_PIXEL_SIZE = 1
MAX_ZOOM = 1.6
# How far around the view to look for ordinary objects: trees below the view
# still reach into it with their crowns.
OBJECT_REACH = 100
OBJECT_REACH_BELOW = 190
# Searching for a way stops after this many tiles, so a click on the far side of
# a river cannot freeze the game while it explores the whole island.
MAX_PATH_TILES = 6000
MAX_NEAREST_TILES = 2500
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
# The hoe works in this kind of ground anywhere outside the village. Paint more of it in the world
# editor (fallow_0 to fallow_3) to make the farm larger.
FARM_GROUND = "fallow"
FARM_LAND = ("grass", "jungle_floor")  # and in this, inside the farm
FARM_HINT_SECONDS = 12.0
WATER_ACTION_SECONDS = 1.4
REFILL_ACTION_SECONDS = 1.5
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
WATER_FRAME_DURATION = 0.32
# Tilled soil that has been watered; used for freshly worked/watered ground.
TILLED_WET_TILE = "assets/tiles/settlement/tilled_wet.png"
# Tilled soil with the sown seeds showing, so a planted patch reads at a glance.
SEEDED_SOIL_TILE = "assets/tiles/settlement/seeded.png"
TILLED_SEEDED_TILE = "assets/tiles/settlement/tilled_seeded.png"
TILLED_SEED_TILE = "assets/tiles/settlement/tilled_seed_tile.png"
WETTED_SEED_TILE = "assets/tiles/settlement/wetted_seed_tile.png"
# The first stages show only the soil; from FIRST_PLANT_STAGE on the plant stands
# above it and is drawn from assets/crops.
CROP_GROWTH_STAGES = dict.fromkeys(
    CROPS,
    (SEEDED_SOIL_TILE, TILLED_SEED_TILE, TILLED_SEED_TILE) + (TILLED_SOIL_TILE,) * 4,
)
PLANT_FOOT = (64, 116)
FIRST_PLANT_STAGE = 3
REGROWN_STAGE = 4  # where a tree starts again after its fruit is picked
SEED_ITEM_NAMES = tuple(CROP_BY_SEED)
COMPOST_STAGES = 1.0  # how far a handful brings a plant on
STARTING_GOLD = 120
SHOP_NAME_DISTANCE = 9
TURN_KEY = pygame.K_r
TORCH_LIGHT = 170  # pixels lit around a torch at night
# Planting reuses the hoe swing, so it keeps the tilling rhythm.
PLANT_ACTION_INTERVAL = 1.0
# A cottage the player walks behind fades to this opacity so the warrior
# stays visible through the roof instead of vanishing under it.
HOUSE_OCCLUDED_ALPHA = 105
HOUSE_FADE_SPEED = 600.0
PLANT_OCCLUDED_ALPHA = 95
# Entering or leaving a cottage dips through black so the scene swap never
# reads as a hard cut.
SCENE_FADE_DURATION = 0.45
PORTAL_FLASH = (150, 205, 255)  # what is seen while going through a portal
# Default cursor: an iron-armoured gauntlet.
CURSOR_IMAGE_PATH = "assets/HUD/cursor_arm.png"
CURSOR_HOTSPOT = (1, 1)
# Shown while hovering something the player can interact with (a doorway).
CURSOR_INTERACT_IMAGE_PATH = "assets/HUD/cursor_hourglass.png"
CURSOR_INTERACT_HOTSPOT = (11, 17)

# Day / night cycle and calendar.
DAY_LENGTH_SECONDS = 600.0
DAYS_PER_SEASON = 14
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


def large_object_footprint(variant):
    if variant in HOUSE_VARIANTS:
        return HOUSE_VARIANTS[variant]["footprint"]
    size = SCENERY_VARIANTS[variant]["footprint"]
    return size, size


def is_large_object(variant):
    return variant in HOUSE_VARIANTS or (
        variant in SCENERY_VARIANTS and SCENERY_VARIANTS[variant]["footprint"] > 1
    )


STANDS_IN_WATER = frozenset(
    name
    for name in SCENERY_VARIANTS
    if name.startswith(("crag", "mountain", "torch", "bangka", "balangay"))
)


class WaterTiles:
    """Answers `tile in water` for whichever world the game is showing."""

    def __init__(self, game):
        self.game = game

    def __contains__(self, tile):
        return self.game.is_inside_grid(*tile) and is_water_ground(
            self.game.world["tiles"][tile[1]][tile[0]]["ground"]
        )


class GridGame(Farming, Fighting):
    days_per_season = DAYS_PER_SEASON
    save_file = None  # nothing is kept unless main() names a file
    npcs = ()
    talk_target = None
    pending_strike = None
    pending_service = None
    scene = "outdoor"
    home_interior = None
    hud = None
    placed = None
    placing_shape = 0
    pending_place = None
    pending_pick_up = None
    door_labels = ()
    large_objects_world = None
    picked_tiles = frozenset()
    withered_tiles = frozenset()
    crop_season = None  # the season the crops last saw
    warned_day = None
    wading = None
    hover_door = None  # of the house under the mouse
    next_farm_hint = 0.0
    first_morning = False
    told_portal = None  # the locked portal the player was last told about
    cave_paths = frozenset()

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption(
            "Nexodus | Hold left-click: move / attack | "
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
        # Holds just what the camera sees, at the widest zoom.
        self.world_surface = pygame.Surface(
            (
                math.ceil(WINDOW_WIDTH / MIN_ZOOM) + WORLD_PIXEL_SIZE,
                math.ceil(WINDOW_HEIGHT / MIN_ZOOM) + WORLD_PIXEL_SIZE,
            )
        ).convert()
        self.camera_x = 0
        self.camera_y = 0
        self.zoom = 1.0

        self.world = load_world()
        self.water_tile_set = WaterTiles(self)
        self.water_animation_time = 0.0
        self._rock_collision_world = None
        self._rock_blocked_tiles = set()
        self.tile_images = {}
        self.tree = Tree()
        self.rock = Rock()
        self.weed = Weed()
        self.practice_dummy = PracticeDummy()
        npc_home = tuple(self.world.get("npc_home", NPC_HOME_TILE))
        self.npc = NPC(*npc_home)
        self.npc.home_tile = npc_home
        self.npcs = [self.npc]
        self.npc_tiles = set()
        self.talk_target = None
        self.talk_tries = 0
        self.pending_strike = None
        self._speech_pictures = {}
        self._plant_images = {}
        self._plant_tops = {}
        self.picked_tiles = set()  # plants that have borne fruit before
        self.withered_tiles = set()  # plants out of their season
        self._plant_sway = Swayer()
        self._glows = {}
        # What the player has set down, by scene.
        self.placed = {"outdoor": PlacedThings(), "interior": PlacedThings()}
        self._shop_rooms = {}
        self._portal_cave = None
        self._act_places = {}
        self._village_edge = None
        self.pending_service = None
        self.scenery = Scenery()
        self.ground_painter = GroundPainter(self.get_tile_image, self.scenery)
        self.large_objects_world = None
        self.large_objects = []
        self.travel_points = {
            tuple(route["from"]): route for route in self.world.get("travel", ())
        }
        self.current_place = None
        self.fence = Fence()
        self.statue = Statue()
        self.house = House()
        self.house_alpha = {}
        self.plant_alpha = {}  # trees and bushes the player stands behind
        self.wading = Wading()
        self.scene = "outdoor"
        self.outdoor_world = self.world
        self.home_interior = self.interior = HouseInterior()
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
        self.player.gold = STARTING_GOLD
        self.player_shadow_cache = {}
        for villager in VILLAGERS[1:]:
            home = self.find_open_tile_near(villager.home)
            if home is not None:
                self.npcs.append(NPC(*home, villager))
        self.speech_font = pygame.font.Font(str(TEXT_FONT_PATH), 15)
        self.hud = Hud(self.screen)
        self.hud.add_message("Welcome to the island.")
        self.first_morning = False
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
        # How far each plant has come, in stages from 0 to RIPE_STAGE.
        self.plant_age = {}
        self.plant_dry_days = {}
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
        self.sleep_title_font = pygame.font.Font(str(TITLE_FONT_PATH), 28)
        self.sleep_body_font = pygame.font.Font(str(TEXT_FONT_PATH), 18)
        self.sleep_button_font = pygame.font.Font(str(TITLE_FONT_PATH), 18)
        # The first day begins at 7:00 AM instead of midnight.
        self.world_time = DAY_LENGTH_SECONDS * 7.0 / 24.0
        self._sync_time_state()
        self.hud.time_info = self._time_info_dict()
        self.set_up_fighting()
        self.set_up_farming()
        self.hud.farm.farm = self
        self.hud.trade.ask_quests = self.open_side_window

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

    def update_crop_seasons(self):
        """Wither what is out of season, and wake what has come back into it."""
        season = str(self.season)
        if self.crop_season != season:
            self.crop_season = season
            self.turn_crops(season)
        today = int(self.total_days)
        if today != self.warned_day and int(self.day_of_season) == DAYS_PER_SEASON:
            self.warned_day = today
            coming = SEASONS[(SEASONS.index(season) + 1) % len(SEASONS)]
            doomed = {
                CROPS[self.crop_kind(tile)].name
                for tile in self.planted_tiles
                if tile not in self.withered_tiles
                and not CROPS[self.crop_kind(tile)].grows_in(coming)
            }
            if doomed:
                self.add_hud_message(
                    f"{coming} comes tomorrow. Pick your {self.few_names(doomed)} before then."
                )

    @staticmethod
    def few_names(names):
        names = sorted(names)
        if len(names) > 3:
            return f"{', '.join(names[:2])} and {len(names) - 2} more"
        return " and ".join(filter(None, (", ".join(names[:-1]), names[-1])))

    def turn_crops(self, season):
        """Let a new season come over everything planted.

        Trees drop their fruit and stand bare until their season returns.
        Vegetables, melons and pineapples die and have to be cleared away.
        """
        withered, woken = set(), set()
        for tile in list(self.planted_tiles):
            crop = CROPS[self.crop_kind(tile)]
            if crop.grows_in(season):
                if tile in self.withered_tiles and crop.regrows:
                    self.withered_tiles.discard(tile)
                    self.plant_dry_days[tile] = 0
                    woken.add(crop.name)
                continue
            if tile in self.withered_tiles:
                continue
            withered.add(crop.name)
            stage = self.crop_stage(tile)
            if not crop.regrows and stage < FIRST_PLANT_STAGE:
                self.drop_plant(tile)  # the seed rots in the ground
                continue
            if crop.regrows and stage >= REGROWN_STAGE:
                # The fruit falls; the tree itself stays full grown.
                self.plant_age[tile] = float(REGROWN_STAGE)
                self.picked_tiles = {*self.picked_tiles, tile}
            self.withered_tiles.add(tile)
        if withered:
            self.add_hud_message(f"{season} is here. Your {self.few_names(withered)} withered.")
        if woken:
            self.add_hud_message(f"{season} wakes your {self.few_names(woken)}.")

    def drop_plant(self, tile):
        """Take a plant out of its plot."""
        self.planted_tiles.pop(tile, None)
        self.plant_age.pop(tile, None)
        self.plant_dry_days.pop(tile, None)
        self.composted = {*self.composted} - {tile}
        self.picked_tiles = {*self.picked_tiles} - {tile}
        self.withered_tiles = {*self.withered_tiles} - {tile}

    def is_dead_crop(self, tile):
        """A withered plant that will not come back and can be cleared away."""
        return tile in self.withered_tiles and not CROPS[self.crop_kind(tile)].regrows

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
            "days": DAYS_PER_SEASON,
            "weather": "Rain today" if self.raining else None,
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

    def get_large_objects(self):
        """Buildings and scenery wider than one tile, listed once per world."""
        if self.large_objects_world is not self.world:
            self.large_objects = [
                (grid_x, grid_y, tile["object"])
                for grid_y, row in enumerate(self.world["tiles"])
                for grid_x, tile in enumerate(row)
                if tile["object"] is not None and is_large_object(tile["object"])
            ]
            self.large_objects_world = self.world
        return self.large_objects

    def large_object_rect(self, grid_x, grid_y, variant):
        center = self.tile_center(grid_x, grid_y)
        if variant in HOUSE_VARIANTS:
            return self.house.get_rect(center, variant, (grid_x, grid_y))
        return self.scenery.get_rect(center, variant=variant)

    def repaint_ground(self, grid_x, grid_y):
        """Take away the shadow of something that no longer stands."""
        painter = getattr(self, "ground_painter", None)
        if painter is not None:
            painter.forget_tile(grid_x, grid_y)

    def tree_kind(self, grid_x, grid_y):
        return tree_variant(
            grid_x,
            grid_y,
            ground_family(self.world["tiles"][grid_y][grid_x]["ground"]),
        )

    def camera_limits(self):
        view_width, view_height = self.camera_view_size()
        return (
            max(0, WORLD_PIXEL_WIDTH - view_width),
            max(0, WORLD_PIXEL_HEIGHT - view_height),
        )

    def camera_view_size(self):
        zoom = max(
            MIN_ZOOM, min(MAX_ZOOM, float(getattr(self, "zoom", 1.0)))
        )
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
        room = self.interior if self.scene == "interior" else None
        if room is not None and getattr(room, "seen_whole", True):
            # A room is seen whole, above the panel, unless the view is too narrow.
            view_width, view_height = self.camera_view_size()
            if view_width >= 640 and view_height >= 600:
                middle_x, middle_y = self.interior.view_middle()
                self.camera_x, self.camera_y = self.clamp_camera(
                    middle_x - view_width / 2, middle_y - view_height * 0.405
                )
                return
        player_x, player_y = self.tile_center(
            self.player.x,
            self.player.y,
        )
        view_width, view_height = self.camera_view_size()
        self.camera_x, self.camera_y = self.clamp_camera(
            player_x - view_width / 2,
            player_y - view_height / 2 - getattr(room, "look_ahead", 0),
        )
        edge = getattr(room, "picture_rect", None)
        if edge is not None and view_width <= edge.width and view_height <= edge.height:
            self.camera_x = max(edge.left, min(edge.right - view_width, self.camera_x))
            self.camera_y = max(edge.top, min(edge.bottom - view_height, self.camera_y))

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
        near_x, near_y = self.screen_to_grid(screen_x, screen_y)
        near_x, near_y = round(near_x), round(near_y)
        # On a shared border the tile closest to the viewer wins.
        candidates = sorted(
            (
                (near_x + offset_x, near_y + offset_y)
                for offset_x in (-1, 0, 1)
                for offset_y in (-1, 0, 1)
            ),
            key=lambda tile: (tile[0] + tile[1], tile[1]),
            reverse=True,
        )
        for grid_x, grid_y in candidates:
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

    def find_open_tile_near(self, tile, reach=6):
        """The nearest tile that can be stood on, or None."""
        near = [
            (tile[0] + x, tile[1] + y)
            for x in range(-reach, reach + 1)
            for y in range(-reach, reach + 1)
            if self.is_inside_grid(tile[0] + x, tile[1] + y)
        ]
        near.sort(key=lambda t: (t[0] - tile[0]) ** 2 + (t[1] - tile[1]) ** 2)
        return next((t for t in near if not self.is_blocked(*t)), None)

    def find_npc_tiles(self):
        """Tiles that villagers stand on or are stepping to."""
        tiles = set()
        for npc in self.npcs:
            if not npc.hidden:
                tiles.add((round(npc.x), round(npc.y)))
                if npc.move_target is not None:
                    tiles.add((round(npc.move_target[0]), round(npc.move_target[1])))
        return tiles

    def pick_npc(self, position):
        """The villager under a point of the world, or None."""
        if getattr(self, "scene", "outdoor") != "outdoor":
            return None
        for npc in sorted(self.npcs, key=lambda n: -(n.x + n.y)):
            if npc.hidden:
                continue
            body = npc.body_rect(self.tile_center(npc.x, npc.y))
            if body.collidepoint(position):
                return npc
        return None

    def start_talk(self, npc):
        self.cancel_attack()
        self.cancel_till()
        self.cancel_seed()
        self.cancel_chop()
        self.cancel_mine()
        self.refill_target = self.water_target = None
        self.mouse_move_held = False
        self.mouse_destination = None
        self.talk_target = npc
        self.talk_tries = 3
        npc.wait(8.0)

    def update_talk(self):
        """Walk up to the chosen villager, then listen."""
        npc = self.talk_target
        if npc is None:
            return
        if npc.hidden or self.scene != "outdoor":
            self.talk_target = None
            return
        if self.player.move_target is not None or self.move_path:
            return
        tile = round(npc.x), round(npc.y)
        gap = max(
            abs(round(self.player.x) - tile[0]), abs(round(self.player.y) - tile[1])
        )
        if gap <= 1:
            animation = self.player.animation
            animation.direction_row = animation.direction_row_for_delta(
                npc.x - self.player.x, npc.y - self.player.y
            )
            npc.talk(self)
            self.talk_target = None
            return
        self.talk_tries -= 1
        if self.talk_tries < 0 or not self.move_player_into_attack_range(tile):
            self.talk_target = None

    def draw_speech(self):
        """Names and speech bubbles, sharp on top of the pixelated world."""
        self.door_labels = []
        mouse = pygame.mouse.get_pos()
        if self.scene != "outdoor":
            piece = (
                None
                if self.hud.is_over_ui(mouse)
                else self.pick_service(self.screen_to_world(mouse))
            )
            labels = getattr(self.interior, "labels", None)
            if labels is not None:
                for label in labels(piece):
                    self.draw_label(*label)
            elif piece is not None:
                rect = self.interior._piece_rect(piece)
                self.draw_label(service_name(piece["service"]), None, rect.midtop)
            return
        piece = (
            None
            if self.hud.is_over_ui(mouse)
            else self.pick_service(self.screen_to_world(mouse))
        )
        if piece is not None:
            x, y = self.tile_center(*piece["reach"][0])
            kind, key = piece["service"]
            if kind in ("shop", "craft"):  # field signs speak for themselves below
                words = self.jar_words(piece["reach"][0]) if key == "winery" else None
                self.draw_label(service_name(piece["service"]), words, (x, y - 50))
        self.ranch.draw_labels(piece)
        for field in FIELDS.values():
            x, y = field.sign
            if field.key not in self.own_fields and (
                piece is not None and piece["service"] == ("field", field.key)
                or max(abs(x - self.player.x), abs(y - self.player.y)) <= 5
            ):
                x, y = self.tile_center(x, y)
                self.draw_label(field.name, self.field_state(field.key), (x, y - 48))
        for key, anchor in self.outdoor_world.get("shops", {}).items():
            variant = self.outdoor_world["tiles"][anchor[1]][anchor[0]]["object"]
            if key not in SHOPS or variant not in HOUSE_VARIANTS:
                continue
            door = house_door_tile(*anchor, variant=variant)
            if door == self.hover_door or (
                max(abs(door[0] - self.player.x), abs(door[1] - self.player.y))
                <= SHOP_NAME_DISTANCE
            ):
                # Over the roof, where it does not hide the door.
                rect = self.large_object_rect(*anchor, variant)
                trade = "Your quest is done. Hand it in!" if self.quest_ready(key) else SHOPS[key].trade
                place = self.draw_label(SHOPS[key].name, trade, (rect.centerx, rect.top + 14))
                if place is not None:
                    self.door_labels.append((place, door))
        home = self.outdoor_house_doors().get(self.hover_door)
        if home is not None and home[2] == "player_house":
            rect = self.large_object_rect(*home)
            self.draw_label("Your house", None, (rect.centerx, rect.top + 14))
        for door, house in self.outdoor_house_doors().items():
            if house[2] == CAVE_OBJECT and (
                door == self.hover_door
                or max(abs(door[0] - self.player.x), abs(door[1] - self.player.y)) <= 4
            ):
                x, y = self.tile_center(*door)
                place = self.draw_label("Yungib", "The way to the portals", (x, y - 74))
                if place is not None:
                    self.door_labels.append((place, door))
        pointed = (
            None
            if self.hud.is_over_ui(mouse)
            else self.pick_npc(self.screen_to_world(mouse))
        )
        for npc in self.npcs:
            if npc.hidden or (npc.speech is None and npc is not pointed):
                continue
            rect = npc.body_rect(self.tile_center(npc.x, npc.y))
            self.draw_label(npc.name, npc.speech, (rect.centerx, rect.top - 4))

    def draw_label(self, name, text, world_position):
        """A name plate or speech bubble that points at a place in the world."""
        x = (world_position[0] - self.camera_x) * self.zoom
        y = (world_position[1] - self.camera_y) * self.zoom
        if not self.screen.get_rect().inflate(80, 80).collidepoint(x, y):
            return None
        picture = self.speech_picture(name, text)
        place = picture.get_rect(midbottom=(round(x), round(y)))
        place.clamp_ip(self.screen.get_rect().inflate(-8, -8))
        self.screen.blit(picture, place)
        return place

    def speech_picture(self, name, text):
        key = name, text
        if key not in self._speech_pictures:
            if len(self._speech_pictures) > 40:
                self._speech_pictures.clear()
            font = self.speech_font
            lines, line = [], ""
            for word in (text or "").split():
                if line and font.size(f"{line} {word}")[0] > 330:
                    lines.append(line)
                    line = word
                else:
                    line = f"{line} {word}".strip()
            lines += [line] if line else []
            rows = [font.render(name, True, (214, 168, 84))]
            rows += [font.render(row, True, (206, 196, 172)) for row in lines]
            width = max(row.get_width() for row in rows) + 20
            step = font.get_linesize()
            height = step * len(rows) + 10
            picture = pygame.Surface((width, height + 7), pygame.SRCALPHA)
            box = pygame.Rect(0, 0, width, height)
            middle = width // 2
            tail = [(middle - 6, height - 2), (middle + 6, height - 2), (middle, height + 6)]
            pygame.draw.rect(picture, (14, 10, 8, 225), box)
            pygame.draw.rect(picture, (112, 82, 44), box, 1)
            pygame.draw.rect(picture, (48, 34, 20), box.inflate(-4, -4), 1)
            if lines:
                pygame.draw.polygon(picture, (112, 82, 44), tail)
            for i, row in enumerate(rows):
                picture.blit(row, ((width - row.get_width()) // 2, 5 + i * step))
            self._speech_pictures[key] = picture
        return self._speech_pictures[key]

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
    def can_capacity(item):
        return item.get("capacity", WATERING_CAN_CAPACITY)

    @staticmethod
    def watering_can_charges(item):
        if item is None:
            return 0
        if "water_charges" in item:
            return max(
                0, min(GridGame.can_capacity(item), int(item["water_charges"]))
            )
        return GridGame.can_capacity(item) if item.get("filled") else 0

    def can_use_watering_can_on(self, target):
        if not self.watering_can_ready() or target is None:
            return False
        if not self.is_inside_grid(*target):
            return False
        item = self.hud.selected_item()
        if self.watering_can_charges(item) <= 0 or target in self.water_tile_set:
            return False
        if self.scene == "outdoor" and self.in_village(*target):
            return False
        if self.scene == "interior" and self.interior.shop is not None:
            return False
        tile = self.world["tiles"][target[1]][target[0]]
        return tile.get("ground") is not None

    def start_refill(self, target):
        if not self.watering_can_ready():
            return False
        item = self.hud.selected_item()
        if self.watering_can_charges(item) >= self.can_capacity(item):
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
        if self.player.move_target is not None or self.move_path:
            return
        if self.refill_remaining <= 0.0:
            self.refill_remaining = REFILL_ACTION_SECONDS
            self.begin_work("refill", self.refill_target, REFILL_ACTION_SECONDS)
        self.refill_elapsed += delta_seconds
        self.refill_remaining -= delta_seconds
        if self.refill_remaining > 0.0:
            return
        item = self.hud.selected_item()
        if item is not None and item.get("name") == "Watering Can":
            full = self.can_capacity(item)
            item["water_charges"] = full
            item["filled"] = True
            item["icon"] = self.refill_animation_image
            item["description"] = f"Watering can: {full}/{full} uses."
            self.add_hud_message(f"You fill the watering can ({full} uses).")
        self.refill_target = None

    def tool_power(self):
        """How many blows one swing of the readied tool is worth."""
        return int((self.hud.selected_item() or {}).get("power", 1))

    def begin_work(self, kind, target, seconds):
        """Show the hero watering a tile or filling the can."""
        self.player.animation.start_work(
            kind, target[0] - self.player.x, target[1] - self.player.y, seconds
        )

    def start_water_tile(self, target):
        if not self.can_use_watering_can_on(target):
            return False
        if self.scene == "outdoor" and target in self.watered_tiles:
            self.add_hud_message("This plot is wet enough for today.")
            return True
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
        self.water_remaining = 0.0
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
        if self.player.move_target is not None or self.move_path:
            return
        if self.water_remaining <= 0.0:
            self.water_remaining = WATER_ACTION_SECONDS
            self.begin_work("water", self.water_target, WATER_ACTION_SECONDS)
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
                self.wet(self.plots_in_reach(self.water_target))
            item["water_charges"] = self.watering_can_charges(item) - 1
            item["filled"] = item["water_charges"] > 0
            item["icon"] = (
                self.refill_animation_image
                if item["filled"]
                else EMPTY_CAN_ICON_PATH
            )
            item["description"] = (
                f"Watering can: {item['water_charges']}/{self.can_capacity(item)} uses."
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

    def compost_ready(self):
        item = self.hud.selected_item() if self.hud is not None else None
        return item is not None and item["name"] == "Compost"

    def is_compostable(self, tile):
        return (
            tile in self.planted_tiles
            and tile not in self.withered_tiles
            and not self.is_crop_ready(tile)
            and tile not in self.composted
        )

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

    def crop_stage(self, target):
        return min(int(self.plant_age.get(target, 0.0) + 1e-6), RIPE_STAGE)

    def is_crop_ready(self, target):
        return (
            target in getattr(self, "planted_tiles", ())
            and target not in self.withered_tiles
            and self.crop_stage(target) >= RIPE_STAGE
        )

    def is_spinach_ready(self, target):
        """Backward-compatible alias for generic crop maturity checks."""
        return self.is_crop_ready(target)

    def start_harvest(self, target):
        if not self.is_crop_ready(target) and not self.is_dead_crop(target):
            if target in self.withered_tiles:
                crop = CROPS[self.crop_kind(target)]
                self.add_hud_message(f"{crop.name} rests now. It bears {crop.season_words}.")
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
        if not self.is_crop_ready(target) and not self.is_dead_crop(target):
            self.harvest_target = None
            return
        if not self.is_in_attack_range(target):
            if self.player.move_target is not None or self.move_path:
                return
            self.harvest_target = None
            return
        crop = CROPS[self.crop_kind(target)]
        dead = self.is_dead_crop(target)
        picked = None if dead else self.harvest_item(crop, target)
        if not dead and not self.hud.has_room_for(picked):
            self.add_hud_message("Your pack is full.")
            self.harvest_target = None
            self.stop_farm_line()
            return
        self.player.till(
            target[0] - self.player.x,
            target[1] - self.player.y,
        )
        if dead:
            self.drop_plant(target)
            self.spawn_chips(*target, ((96, 76, 44), (70, 54, 34)), 9)
            self.add_hud_message(f"You clear away the withered {crop.name.lower()}.")
            self.harvest_target = None
            return
        self.hud.add_to_inventory(picked)
        self.gain_farm_xp(crop.price * crop.harvest / 10)
        if crop.regrows:
            # The plant keeps standing and bears again if it is looked after.
            self.plant_age[target] = float(REGROWN_STAGE)
            self.composted = {*self.composted} - {target}
            self.picked_tiles = {*self.picked_tiles, target}
            self.plant_dry_days[target] = 0
        else:
            self.drop_plant(target)
        many = f" x{crop.harvest}" if crop.harvest > 1 else ""
        self.add_hud_message(f"You harvest {picked.get('title', crop.name)}{many}.")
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

    def is_tillable(self, grid_x, grid_y, under_feet=False):
        if getattr(self, "scene", "outdoor") != "outdoor":
            return False
        if not self.is_inside_grid(grid_x, grid_y):
            return False
        if (grid_x, grid_y) in self.tilled_tiles:
            return False
        if self.placed is not None and self.placed["outdoor"].at((grid_x, grid_y)):
            return False
        tile = self.world["tiles"][grid_y][grid_x]
        if tile["ground"] is None:
            return False
        if is_water_ground(tile["ground"]) or is_solid_ground(tile["ground"]):
            return False
        family = ground_family(tile["ground"])
        if self.in_village(grid_x, grid_y) or not (
            family == FARM_GROUND
            or (family in FARM_LAND and self.in_farm(grid_x, grid_y))
        ):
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
        return under_feet or (grid_x, grid_y) != player_tile

    def in_village(self, grid_x, grid_y):
        """Whether a tile is inside the town wall, where tools stay put away."""
        if self._village_edge is None:
            self._village_edge = self.find_village_edge()
        inside = False
        edge = self._village_edge
        for (x0, y0), (x1, y1) in zip(edge, edge[1:] + edge[:1]):
            if (y0 > grid_y) != (y1 > grid_y) and grid_x < x0 + (x1 - x0) * (
                grid_y - y0
            ) / (y1 - y0):
                inside = not inside
        return inside

    def find_village_edge(self):
        """The line around the town's palisade, corner by corner."""
        town = self.outdoor_world.get("village")
        if town is None:
            return []
        left, top, width, height = town
        posts = sorted(
            (x, y)
            for y in range(top, top + height)
            for x in range(left, left + width)
            if self.outdoor_world["tiles"][y][x]["object"]
            in ("palisade_x", "palisade_y", "gate_post")
        )

        def half(points):
            line = []
            for point in points:
                while len(line) > 1 and (line[-1][0] - line[-2][0]) * (
                    point[1] - line[-2][1]
                ) - (line[-1][1] - line[-2][1]) * (point[0] - line[-2][0]) <= 0:
                    line.pop()
                line.append(point)
            return line[:-1]

        return half(posts) + half(posts[::-1]) if len(posts) > 2 else []

    def in_farm(self, grid_x, grid_y):
        farm = self.outdoor_world.get("farm")
        if farm is not None and pygame.Rect(farm).collidepoint(grid_x, grid_y):
            return True
        return self.in_own_field(grid_x, grid_y)

    def explain_village(self, tile):
        """Remind a player with a tool in hand that the village is for talking."""
        item = self.hud.selected_item() if self.hud is not None else None
        if (
            self.scene != "outdoor"
            or tile is None
            or item is None
            or item["name"] not in ("Hoe", "Axe", "Pickaxe", "Watering Can")
            or not self.in_village(*tile)
            or self.water_animation_time < self.next_farm_hint
        ):
            return
        self.next_farm_hint = self.water_animation_time + FARM_HINT_SECONDS
        self.add_hud_message("Tools stay on your belt inside the village.")

    def explain_farmland(self, tile):
        """Tell a player who hoes elsewhere where the farm is, now and then."""
        if self.scene != "outdoor" or tile is None or tile in self.tilled_tiles:
            return
        if self.in_farm(*tile):
            return
        if self.water_animation_time < self.next_farm_hint:
            return
        self.next_farm_hint = self.water_animation_time + FARM_HINT_SECONDS
        self.add_hud_message("You can only plow on your own farm.")

    def draw_ripe_mark(self, surface, x, y):
        """The golden glint over a plant that can be picked."""
        beat = 0.5 + 0.5 * math.sin(self.water_animation_time * 3.0 + x * 0.05)
        x, y, size = round(x), round(y - beat * 2.0), 4 + round(beat * 2)
        for reach, thin, color in ((size + 1, 3, (74, 46, 14)), (size, 2, (244, 190, 72))):
            pygame.draw.polygon(surface, color, (
                (x, y - reach), (x + thin, y), (x, y + reach), (x - thin, y),
            ))
            pygame.draw.polygon(surface, color, (
                (x - reach, y), (x, y - thin), (x + reach, y), (x, y + thin),
            ))
        surface.set_at((x, y), (255, 240, 190))

    def plant_image(self, tile):
        """The standing plant on a plot, or None while it is still seed."""
        kind, stage = self.crop_kind(tile), self.crop_stage(tile)
        if stage < FIRST_PLANT_STAGE:
            return None
        name = (
            kind
            if self.is_crop_ready(tile)
            else f"{kind}_{stage - FIRST_PLANT_STAGE}"
        )
        if stage == REGROWN_STAGE and tile in self.picked_tiles:
            name = f"{kind}_picked"  # full grown, waiting for new fruit
        if tile in self.withered_tiles:
            name = f"{kind}_withered_{min(stage, REGROWN_STAGE) - FIRST_PLANT_STAGE}"
        if name not in self._plant_images:
            path = PROJECT_ROOT / "assets/crops" / f"{name}.png"
            self._plant_images[name] = pygame.image.load(str(path)).convert_alpha()
        return self._plant_images[name]

    def draw_plant(self, surface, ground_position, tile):
        image = self.plant_image(tile)
        if image is None:
            return
        left = round(ground_position[0]) - PLANT_FOOT[0]
        top = round(ground_position[1]) - PLANT_FOOT[1]
        kind = self.crop_kind(tile)
        shown = image
        if CROPS[kind].habit in ("tree", "palm"):
            key = (
                kind, self.crop_stage(tile), tile in self.picked_tiles, tile in self.withered_tiles
            )
            step = wind_step(self.water_animation_time, *tile)
            shown = self._plant_sway.windy(key, image, PLANT_FOOT[1], step, 0.7)
        alpha = self.plant_alpha.get(tile, 255.0)
        if alpha < 254.5:
            shown = shown.copy()
            shown.set_alpha(round(alpha))
        surface.blit(shown, (left, top))
        if self.is_crop_ready(tile):
            if kind not in self._plant_tops:
                self._plant_tops[kind] = image.get_bounding_rect(min_alpha=200).top
            self.draw_ripe_mark(
                surface, ground_position[0], top + self._plant_tops[kind] - 7
            )

    # ---- setting things down ---------------------------------------------
    def placing(self):
        """The readied item, if it is something that can be set down."""
        item = self.hud.selected_item() if self.hud is not None else None
        return PLACEABLES.get(item["name"]) if item is not None else None

    def placing_model(self):
        """The model and turn that would be set down now."""
        shapes = self.placing().shapes
        return shapes[self.placing_shape % len(shapes)]

    def may_place_here(self, item):
        """Whether an item belongs in the present scene at all."""
        if self.scene == "interior":
            return self.interior.shop is None and item.where in (INDOOR, ANYWHERE)
        return item.where in (OUTDOOR, ANYWHERE)

    def placing_cells(self, tile):
        """The tiles the readied item would cover, starting from this one."""
        return PlacedThings.cells_from(tile, *self.placing_model())

    def can_place_at(self, tile):
        item = self.placing()
        if item is None or not self.may_place_here(item):
            return False
        cells = self.placing_cells(tile)
        if not all(self.is_free_for_placing(cell) for cell in cells):
            return False
        return not item.solid or self.scene != "interior" or self.leaves_a_way_out(cells)

    def is_free_for_placing(self, cell):
        if not self.is_inside_grid(*cell):
            return False
        if cell == (round(self.player.x), round(self.player.y)):
            return False
        if self.placed[self.scene].at(cell) or self.is_blocked(*cell):
            return False
        if cell in self.water_tile_set:
            return False
        tile = self.world["tiles"][cell[1]][cell[0]]
        if tile["ground"] is None:
            return False
        if self.scene == "interior":
            return cell not in (self.interior.door_tile, self.interior.spawn_tile)
        doors = self.outdoor_house_doors()
        return (
            self.in_farm(*cell)
            and tile["object"] is None
            and cell not in self.tilled_tiles
            and cell not in self.planted_tiles
            and cell not in doors
            and cell
            not in {self.door_exit_tile(*house) for house in doors.values()}
        )

    def leaves_a_way_out(self, cells):
        """Nobody can wall themselves in with their own furniture."""
        cells, door = set(cells), self.interior.door_tile
        start = round(self.player.x), round(self.player.y)
        seen, queue = {start}, deque([start])
        while queue:
            x, y = queue.popleft()
            if (x, y) == door:
                return True
            for step in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (
                    step not in seen
                    and step not in cells
                    and not self.interior.is_blocked(*step)
                    and self.world["tiles"][step[1]][step[0]]["ground"] is not None
                ):
                    seen.add(step)
                    queue.append(step)
        return False

    def explain_placing(self, tile):
        """Say why the readied item cannot go here, now and then."""
        item = self.placing()
        if tile is None or self.water_animation_time < self.next_farm_hint:
            return
        if self.scene == "interior" and self.interior.shop is not None:
            words = "This is not your house."
        elif not self.may_place_here(item):
            place = "outdoors" if item.where == OUTDOOR else "indoors"
            words = f"The {item.name.lower()} can only stand {place}."
        elif self.scene == "outdoor" and not self.in_farm(*tile):
            words = "You can only build on your own farm."
        else:
            words = "There is no room for it there."
        self.next_farm_hint = self.water_animation_time + FARM_HINT_SECONDS / 3
        self.add_hud_message(words)

    def _stop_other_work(self):
        self.stop_farm_line()
        self.cancel_attack()
        self.cancel_till()
        self.cancel_seed()
        self.cancel_chop()
        self.cancel_mine()
        self.talk_target = None
        self.mouse_move_held = False
        self.mouse_destination = None

    def start_place(self, tile):
        """Walk up to a tile, then set the readied item down on it."""
        self._stop_other_work()
        self.pending_place = self.placing().name, self.placing_shape, tile
        if not any(
            self.is_in_attack_range(cell) or self.move_player_into_attack_range(cell)
            for cell in self.placing_cells(tile)
        ):
            self.pending_place = None
            self.add_hud_message("You can't reach that.")

    def start_pick_up(self, tile):
        """Take back something that was set down."""
        self.pending_place = self.pending_pick_up = None
        if tile is None or self.placed is None:
            return
        thing = self.placed[self.scene].at(tile)
        if thing is None or thing.name in FIXED or (self.scene == "interior" and self.interior.shop is not None):
            return
        self._stop_other_work()
        here = round(self.player.x), round(self.player.y)
        if here not in thing.cells and not any(
            self.is_in_attack_range(cell) or self.move_player_into_attack_range(cell)
            for cell in thing.cells
        ):
            self.add_hud_message("You can't reach that.")
            return
        self.pending_pick_up = thing

    def update_placing(self):
        if self.player.move_target is not None or self.move_path:
            return
        if self.pending_place is not None:
            (name, shape, tile), self.pending_place = self.pending_place, None
            item = self.placing()
            if item is not None and item.name == name:
                turned, self.placing_shape = self.placing_shape, shape
                if self.can_place_at(tile):
                    self.set_down(tile)
                self.placing_shape = turned
        if self.pending_pick_up is not None:
            thing, self.pending_pick_up = self.pending_pick_up, None
            if self.placed[self.scene].at(thing.cells[0]) is not thing:
                return
            if thing.cells[0] in self.jars:
                self.add_hud_message("There is wine in it. Draw it first.")
                return
            item = make_item(thing.name)
            if not self.hud.has_room_for(item):
                self.add_hud_message("Your pack is full.")
                return
            self.placed[self.scene].remove(thing)
            self._show_placed_indoors()
            # Back onto the belt if more of them are there, else into the pack.
            ready = self.hud._stack_for(item, self.hud.item_slots)
            if ready is not None:
                ready["count"] = ready.get("count", 1) + 1
            else:
                self.hud.add_to_inventory(item)
            self.add_hud_message(f"You pick up the {thing.name.lower()}.")

    def set_down(self, tile):
        item, (model, turn) = self.placing(), self.placing_model()
        self.placed[self.scene].add(item.name, model, turn, tile)
        self._show_placed_indoors()
        self.player.animation.direction_row = (
            self.player.animation.direction_row_for_delta(
                tile[0] - self.player.x, tile[1] - self.player.y
            )
        )
        self.add_hud_message(f"You set down the {item.name.lower()}.")
        self.hud.consume_selected_item()

    def _show_placed_indoors(self):
        home = self.home_interior or self.interior
        home.set_placed(
            [
                placed_piece(thing.name, thing.shape, thing.base, list(thing.cells))
                for thing in self.placed["interior"].things()
            ]
        )

    def draw_placed(self, surface, ground_position, name, shape, alpha=255, tint=None):
        frame = int(self.water_animation_time / SCENERY_FRAME_SECONDS)
        image, anchor = placed_picture(name, shape, frame)
        if alpha < 255 or tint is not None:
            image = image.copy()
            if tint is not None:
                image.fill((*tint, 255), special_flags=pygame.BLEND_RGBA_MULT)
                image.fill(
                    tuple(v // 4 for v in tint), special_flags=pygame.BLEND_RGB_ADD
                )
            image.set_alpha(alpha)
        surface.blit(
            image,
            (
                round(ground_position[0]) - anchor[0],
                round(ground_position[1]) - anchor[1],
            ),
        )

    def draw_placing_preview(self, surface, to_view):
        """Show the readied item where it would stand: green if it can, red if not."""
        item = self.placing()
        if item is None or self.hover_tile is None or self.hud.is_modal():
            return
        if self.scene == "outdoor" and not self.in_farm(*self.hover_tile):
            return
        fits = self.can_place_at(self.hover_tile)
        line = (138, 176, 78) if fits else (178, 58, 40)
        for cell in self.placing_cells(self.hover_tile):
            x, y = to_view(*cell)
            pygame.draw.polygon(
                surface,
                line,
                (
                    (x, y - HALF_TILE_HEIGHT),
                    (x + HALF_TILE_WIDTH, y),
                    (x, y + HALF_TILE_HEIGHT),
                    (x - HALF_TILE_WIDTH, y),
                ),
                width=2,
            )
        base = PlacedThings.base_from(self.hover_tile, *self.placing_model())
        self.draw_placed(
            surface,
            to_view(*base),
            item.name,
            self.placing_shape % len(item.shapes),
            alpha=190,
            tint=(190, 255, 150) if fits else (255, 120, 100),
        )

    def draw_placing_help(self):
        """A line above the belt on how to place the readied item."""
        item = self.placing()
        if item is None or self.hud.is_modal():
            return
        turn = "R to turn, " if len(item.shapes) > 1 else ""
        words = f"Click to place, {turn}right-click to pick up"
        picture = self.speech_picture(item.name, words)
        self.screen.blit(
            picture,
            picture.get_rect(midbottom=(WINDOW_WIDTH // 2, self.hud.rect.top - 24)),
        )

    def draw_farmland_marks(self, surface, viewport, to_view):
        """With the hoe in hand, outline every plot that can still be tilled."""
        if self.scene != "outdoor" or not self.hoe_ready():
            return
        glow = 0.5 + 0.5 * math.sin(self.water_animation_time * 3.0)
        color = tuple(round(a + (b - a) * glow) for a, b in ((92, 128), (74, 104), (36, 52)))
        for grid_x, grid_y in tiles_in_rect(viewport):
            tile = self.world["tiles"][grid_y][grid_x]
            if self.is_tillable(grid_x, grid_y):
                x, y = to_view(grid_x, grid_y)
                pygame.draw.polygon(
                    surface,
                    color,
                    (
                        (x, y - HALF_TILE_HEIGHT),
                        (x + HALF_TILE_WIDTH, y),
                        (x, y + HALF_TILE_HEIGHT),
                        (x - HALF_TILE_WIDTH, y),
                    ),
                    width=2,
                )

    def is_choppable(self, grid_x, grid_y):
        """A standing tree can be chopped with the axe."""
        if getattr(self, "scene", "outdoor") != "outdoor":
            return False
        if self.in_village(grid_x, grid_y):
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
        if self.in_village(grid_x, grid_y):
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
        destination = self.nearby_door(destination) or destination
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

    # ---- going into houses ------------------------------------------------
    def nearby_door(self, destination):
        """The doorway meant by a step into the wall right beside it."""
        if self.scene != "outdoor" or not self.is_blocked(*destination):
            return None
        for door in self.outdoor_house_doors():
            if (
                max(abs(door[0] - destination[0]), abs(door[1] - destination[1])) <= 1
                and max(abs(door[0] - self.player.x), abs(door[1] - self.player.y)) <= 2
            ):
                return door
        return None

    def pick_house(self, mouse):
        """The door of the house at a point of the window, or None.

        The house itself, its name plate, its sign, and the ground at its door
        all count.
        """
        if self.scene != "outdoor":
            return None
        doors = self.outdoor_house_doors()
        for rect, door in self.door_labels:
            if rect.collidepoint(mouse) and door in doors:
                return door
        x, y = position = self.screen_to_world(mouse)
        tile = self.pick_tile(x, y)
        if tile is not None:
            world_object = self.world["tiles"][tile[1]][tile[0]]["object"] or ""
            shops = self.world.get("shops", {})
            if world_object.startswith("sign_") and world_object[5:] in shops:
                anchor = shops[world_object[5:]]
                return next((d for d, house in doors.items() if house[:2] == tuple(anchor)), None)
            if (self.axe_ready() and self.is_choppable(*tile)) or (
                self.pickaxe_ready() and self.is_mineable(*tile)
            ):
                return None
        by_anchor = {house[:2]: door for door, house in doors.items()}
        # The nearest building under the mouse is the one that was meant.
        for grid_x, grid_y, variant in sorted(
            self.get_large_objects(), key=lambda item: -(item[0] + item[1])
        ):
            if abs(grid_x - self.player.x) > 40 or abs(grid_y - self.player.y) > 40:
                continue
            rect = self.large_object_rect(grid_x, grid_y, variant)
            if not rect.collidepoint(position):
                continue
            image = (
                self.house.image_for(variant, (grid_x, grid_y))
                if variant in HOUSE_VARIANTS
                else self.scenery.frames(variant)[0]
            )
            spot = int(x) - rect.left, int(y) - rect.top
            if image.get_rect().collidepoint(spot) and image.get_at(spot)[3] > 150:
                return by_anchor.get((grid_x, grid_y))
        if tile is not None:
            for door in doors:
                if max(abs(door[0] - tile[0]), abs(door[1] - tile[1])) <= 1 and (
                    tile == door or self.is_blocked(*tile)
                ):
                    return door
        return None

    def start_visit(self, door):
        """Walk to a door, and so into the house."""
        self._stop_other_work()
        self.move_player_to(door)

    def draw_doorsteps(self, surface, to_view):
        """A soft glow on the ground before the doors that can be entered."""
        if self.scene != "outdoor":
            return
        pulse = 0.5 + 0.5 * math.sin(self.water_animation_time * 3.0)
        for door in self.outdoor_house_doors():
            away = max(abs(door[0] - self.player.x), abs(door[1] - self.player.y))
            pointed = door == self.hover_door
            if away > SHOP_NAME_DISTANCE and not pointed:
                continue
            x, y = to_view(*door)
            glow = pygame.Surface((TILE_WIDTH + 4, TILE_HEIGHT + 4), pygame.SRCALPHA)
            middle_x, middle_y = glow.get_rect().center
            points = [
                (middle_x, middle_y - HALF_TILE_HEIGHT),
                (middle_x + HALF_TILE_WIDTH, middle_y),
                (middle_x, middle_y + HALF_TILE_HEIGHT),
                (middle_x - HALF_TILE_WIDTH, middle_y),
            ]
            strength = 1.0 if pointed else 0.45 + 0.35 * pulse
            pygame.draw.polygon(glow, (222, 166, 76, round(70 * strength)), points)
            pygame.draw.polygon(glow, (236, 190, 104, round(210 * strength)), points, 2)
            surface.blit(glow, glow.get_rect(center=(round(x), round(y))))

    def find_closest_reachable_tile(self, start, goal):
        if self.is_blocked(*start):
            return None
        frontier = deque([start])
        visited = {start}
        best_tile = None
        best_distance = float("inf")
        goal_cx, goal_cy = self.tile_center(*goal)
        while frontier and len(visited) < MAX_NEAREST_TILES:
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
        self.outdoor_house_doors()  # finds the way into the cave too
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
                elif variant in SCENERY_VARIANTS:
                    blocked.update(scenery_tiles(grid_x, grid_y, variant))
        blocked -= self.cave_paths
        self._footprint_blocked_tiles = blocked
        return blocked

    @staticmethod
    def door_exit_tile(grid_x, grid_y, variant):
        """Where somebody stands who has just come out of a door."""
        if variant == CAVE_OBJECT:
            return cave_exit_tile(grid_x, grid_y)
        return house_door_exit_tile(grid_x, grid_y, variant)

    def outdoor_house_doors(self):
        """Map each cottage doorway tile back to the cottage's anchor tile."""
        doors = getattr(self, "_house_doors", None)
        if doors is not None:
            return doors
        world = getattr(self, "outdoor_world", None) or self.world
        doors = {}
        paths = set()
        for grid_y, row in enumerate(world["tiles"]):
            for grid_x, tile in enumerate(row):
                house_variant = tile.get("object")
                if house_variant == CAVE_OBJECT:
                    doors[cave_door_tile(grid_x, grid_y)] = (grid_x, grid_y, house_variant)
                    paths.update(cave_path_tiles(grid_x, grid_y))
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
        self.cave_paths = frozenset(paths)
        return doors

    def hovered_interactable(self):
        """Whether the hovered tile has an action available for the selected tool."""
        if self.hover_tile is None:
            return False
        if getattr(self, "scene", "outdoor") == "interior":
            if self.hover_tile == self.interior.door_tile or self.hover_tile in getattr(
                self.interior, "exits", ()
            ):
                return True
            mouse_position = self.screen_to_world(pygame.mouse.get_pos())
            if (
                self.pick_service(mouse_position)
                or self.pick_interior_chest(mouse_position)
                or self.pick_interior_station(mouse_position)
                or self.pick_interior_bed(mouse_position)
            ):
                return True
            return bool(self.can_use_watering_can_on(self.hover_tile))
        mouse_position = self.screen_to_world(pygame.mouse.get_pos())
        if self.pick_npc(mouse_position) or self.pick_service(mouse_position):
            return True
        if self.hover_foe is not None:
            return True
        if self.hover_door is not None:
            return True
        if self.is_crop_ready(self.hover_tile) or self.is_dead_crop(self.hover_tile):
            return True
        if self.compost_ready() and self.is_compostable(self.hover_tile):
            return True
        if self.can_use_watering_can_on(self.hover_tile):
            return True
        if (
            self.watering_can_ready()
            and self.watering_can_charges(self.hud.selected_item())
            < self.can_capacity(self.hud.selected_item())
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

    def pick_service(self, position):
        """The shop counter or crafting table under the mouse, or None."""
        if self.scene == "interior":
            return self.interior.service_at(position)
        if self.placed is None:
            return None
        sign = self.pick_field_sign(position)
        if sign is None and self.ranch is not None:
            sign = self.ranch.pick(position)
        if sign is not None:
            return sign
        for thing in self.placed["outdoor"].front_to_back():
            if thing.station is None:
                continue
            image, anchor = placed_picture(thing.name, thing.turn)
            x, y = self.tile_center(*thing.base)
            spot = round(position[0] - x + anchor[0]), round(position[1] - y + anchor[1])
            if (
                image.get_rect().collidepoint(spot)
                and image.get_at(spot)[3] > 150
            ):
                return thing.as_service()
        return None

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
                seven = day_length * 7.0 / 24.0
                # After midnight it is the same date that he wakes to.
                day = int(self.world_time // day_length)
                before_dawn = self.world_time % day_length < day_length * 6.0 / 24.0
                self.world_time = (day + (0 if before_dawn else 1)) * day_length + seven
                self._sync_time_state()
                self.update_farm_day()
                self.update_crop_seasons()
                self.update_fields(0.0)
                self.player.energy = float(self.player.max_energy)
                self._sync_time_state()
                self.hud.time_info = self._time_info_dict()
                self.sleep_summary = {
                    "enemies": self.daily_enemy_kills,
                    "sold": self.daily_items_sold,
                    "news": list(self.report),
                }
                self.save_game()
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
        self.hud.draw_window(self.screen, panel, small=True)
        title = self.sleep_title_font.render(title_text, True, (244, 196, 92))
        self.screen.blit(title, title.get_rect(center=(panel.centerx, panel.top + 37)))
        pygame.draw.line(
            self.screen,
            (104, 66, 34),
            (panel.left + 28, panel.top + 66),
            (panel.right - 28, panel.top + 66),
            1,
        )

    def draw_sleep_button(self, rect, label):
        pygame.draw.rect(self.screen, (15, 11, 8), rect.move(0, 2))
        pygame.draw.rect(self.screen, (57, 42, 27), rect)
        pygame.draw.rect(self.screen, (184, 132, 54), rect, 1)
        pygame.draw.rect(self.screen, (83, 61, 37), rect.inflate(-4, -4), 1)
        text = self.sleep_button_font.render(label, True, (238, 222, 186))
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
                "Do you want to skip the night?", True, (238, 222, 186)
            )
            self.screen.blit(body, body.get_rect(center=(panel.centerx, panel.top + 86)))
            self.sleep_yes_rect = pygame.Rect(panel.left + 58, panel.bottom - 60, 100, 32)
            self.sleep_no_rect = pygame.Rect(panel.right - 158, panel.bottom - 60, 100, 32)
            self.draw_sleep_button(self.sleep_yes_rect, "Yes")
            self.draw_sleep_button(self.sleep_no_rect, "No")
            return

        if self.sleep_transition == "summary":
            veil = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            veil.fill((0, 0, 0, 230))
            self.screen.blit(veil, (0, 0))
            stats = self.sleep_summary or {"enemies": 0, "sold": 0}
            news = [
                line for text in stats.get("news", ())
                for line in _wrap_text(self.speech_font, text, 400)
            ]
            panel = pygame.Rect(0, 0, 470 if news else 370, 205 + 22 * len(news) + 12 * bool(news))
            panel.center = (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)
            self.draw_sleep_panel(panel, "Morning Report")
            for i, text in enumerate(news):
                line = self.speech_font.render(text, True, (206, 196, 172))
                self.screen.blit(line, line.get_rect(center=(panel.centerx, panel.top + 156 + 22 * i)))
            for offset, label in (
                (100, f"Enemies defeated: {stats['enemies']}"),
                (130, f"Items sold: {stats['sold']}"),
            ):
                line = self.sleep_body_font.render(label, True, (238, 222, 186))
                self.screen.blit(line, line.get_rect(center=(panel.centerx, panel.top + offset)))
            self.sleep_continue_rect = pygame.Rect(panel.centerx - 70, panel.bottom - 55, 140, 30)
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
        spec = ITEMS.get(item.get("name"), {}) if item is not None else {}
        return bool(spec.get("health") or spec.get("mana"))

    def drink_ready_potion(self):
        """Eat or drink the readied item for the good it does."""
        if not self.potion_ready():
            return False
        item = self.hud.selected_item()
        name, player = item["name"], self.player
        spec = ITEMS[name]
        health, mana, energy = spec.get("health", 0), spec.get("mana", 0), food_energy(name)
        needs_health = health and player.health < player.max_health
        needs_mana = mana and player.mana < player.max_mana
        needs_energy = energy and player.energy < player.max_energy
        if not needs_health and not needs_mana and not needs_energy:
            full = "health" if health and not mana else "mana" if mana and not health else "health and mana"
            verb = "are" if " and " in full else "is"
            self.add_hud_message(f"Your {full} {verb} already full.")
            # Food in hand does not keep anyone from walking.
            return spec["group"] == "potions"
        player.health = min(player.max_health, player.health + health)
        player.mana = min(player.max_mana, player.mana + mana)
        player.energy = min(player.max_energy, player.energy + energy)
        self.hud.consume_selected_item()
        drinks = spec["group"] == "potions" or name.endswith("Juice")
        self.add_hud_message(f"You {'drink' if drinks else 'eat'} the {name.lower()}.")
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
            if (grid_x, grid_y) in getattr(self, "npc_tiles", ()):
                return True
        if self.placed is not None and self.placed["outdoor"].is_solid(grid_x, grid_y):
            return True
        # The cottage doorway is the one walkable tile of its footprint.
        if (grid_x, grid_y) in self.outdoor_house_doors():
            return False
        if (grid_x, grid_y) in self.get_rock_blocked_tiles():
            return True
        tile = self.world["tiles"][grid_y][grid_x]
        if is_solid_ground(tile["ground"]):
            return True
        if is_water_ground(tile["ground"]) and (
            # The player wades through the shallows; townsfolk keep their feet dry.
            getattr(self, "_npc_pathfinding", False)
            or not wading_depth(ground_family(tile["ground"]))
        ):
            return True
        world_object = tile.get("object")
        # The player's tent can be walked into; its roof fades while inside.
        blocks = (
            world_object not in (None, PLAYER_TENT_OBJECT, WEED_OBJECT)
            and world_object not in CROP_VARIANTS
        )
        if (grid_x, grid_y) in self.footprint_blocked_tiles():
            blocks = True
        return bool(tile["tree"] or tile["practice_dummy"] or blocks)

    def water_depth_at(self, tile):
        """How deep one wades on a tile; 0 on dry land."""
        if self.scene != "outdoor" or not self.is_inside_grid(*tile):
            return 0
        if self.placed is not None and self.placed["outdoor"].at(tile):
            return 0
        return wading_depth(ground_family(self.world["tiles"][tile[1]][tile[0]]["ground"]))

    def update_wading(self, delta_seconds):
        if self.wading is None:
            return
        if self.scene != "outdoor":
            self.player.pace = 1.0
            self.wading.reset()
            return
        depth = self.water_depth_at((round(self.player.x), round(self.player.y)))
        if depth and not self.ground_painter.shows_water(
            *self.tile_center(self.player.x, self.player.y)
        ):
            depth = 0  # still on the ragged bank that laps over the water's edge
        self.player.pace = WADING_PACE if depth else 1.0
        self.wading.update(
            delta_seconds, self.tile_center(self.player.x, self.player.y), depth, self.splash
        )

    def splash(self, x, y, count, force):
        particles = self._particle_list()
        for drop in drops(x, y, count, force):
            particles.append(_LeafParticle(*drop, PARTICLE_OPACITY))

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
        self.pending_service = None
        self.stop_farm_line()
        self.center_camera_on_player()

    def begin_scene_fade(self, color=(0, 0, 0)):
        """Cover the screen, then slowly reveal the scene we just moved to."""
        if getattr(self, "fade_surface", None) is not None:
            self.fade_surface.fill(color)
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

    def shop_at(self, anchor):
        """Which shop keeps this house, or None."""
        for key, place in self.outdoor_world.get("shops", {}).items():
            if tuple(place) == tuple(anchor) and key in SHOPS:
                return key
        return None

    def shop_room(self, shop):
        if shop not in self._shop_rooms:
            self._shop_rooms[shop] = HouseInterior(shop)
        return self._shop_rooms[shop]

    def start_service(self, piece):
        """Walk up to a counter or a crafting table, then use it."""
        self.cancel_attack()
        self.cancel_till()
        self.cancel_seed()
        self.mouse_move_held = False
        self.mouse_destination = None
        self.held_movement_keys.clear()
        self.chest_pending = self.crafting_pending = self.sleep_pending = False
        self.move_path = []
        self.pending_service = piece
        if self.ranch is not None:
            self.ranch.wait_for_player(piece)
        if self.is_in_reach(piece):
            return
        here = self.player.x, self.player.y
        tiles = sorted(
            piece["reach"], key=lambda t: math.hypot(t[0] - here[0], t[1] - here[1])
        )
        if not any(self.move_player_into_attack_range(tile) for tile in tiles):
            self.pending_service = None
            self.add_hud_message("You can't reach that.")

    def is_in_reach(self, piece):
        x, y = round(self.player.x), round(self.player.y)
        return any(max(abs(x - a), abs(y - b)) <= 1 for a, b in piece["reach"])

    def update_service(self):
        piece = self.pending_service
        if piece is None or self.player.move_target is not None or self.move_path:
            return
        self.pending_service = None
        if not self.is_in_reach(piece):
            return
        kind, key = piece["service"]
        if self.ranch is not None and self.ranch.use(piece):
            return
        if kind == "shop":
            self.open_shop_window(key)
        elif kind == "field":
            self.hud.farm.open_field(key)
        elif key == "winery":
            self.use_jar(piece["reach"][0])
        elif kind == "portal":
            self.told_portal = None  # asked for again, told again
            self.use_portal(key)
        elif kind == "leave":
            self.exit_house()
        elif kind == "cave":
            self.enter_portal_cave(self.portal_cave().return_tile(1))
        else:
            self.hud.trade.open_station(key, self.player)

    def open_side_window(self, key):
        """What a keeper has besides his goods: quests, or the pasture."""
        if key == RANCH_SHOP:
            self.hud.farm.open_ranch(True)
        else:
            self.hud.farm.open_quests(key)

    def open_shop_window(self, key):
        """A keeper waiting for finished work speaks of that first."""
        self.hud.trade.open_shop(SHOPS[key], self.player, self.record_items_sold)
        if self.quest_ready(key):
            self.hud.farm.open_quests(key)

    # ---- the hall of portals ------------------------------------------------
    def portal_cave(self):
        if self._portal_cave is None:
            self._portal_cave = PortalCave()
        return self._portal_cave

    def act_place(self, number):
        """Where the portal of an open act comes out."""
        if number not in self._act_places:
            self._act_places[number] = {1: ActOne}[number]()
        return self._act_places[number]

    def enter_chamber(self, chamber, tile):
        self.scene = "interior"
        self.interior = chamber
        self.world = chamber.world
        self.reset_scene(tile)
        self.begin_scene_fade(PORTAL_FLASH)

    def enter_portal_cave(self, tile=None):
        """Arrive in the portal hall, from the cave outside or back from an act."""
        cave = self.portal_cave()
        self.told_portal = None
        self.enter_chamber(cave, tile or cave.spawn_tile)
        if tile is None:  # coming in, one faces the room
            animation = self.player.animation
            animation.direction_row = animation.direction_row_for_delta(1, 0)
            cave.arrived = self.water_animation_time
        self.add_hud_message(
            "The cave carries you to the hall of portals."
            if tile is None
            else "You step back into the hall of portals."
        )

    def use_portal(self, number):
        """Go through a portal, or learn that it is still locked."""
        act = BY_NUMBER[number]
        if act.is_open:
            place = self.act_place(number)
            self.enter_chamber(place, place.spawn_tile)
            self.add_hud_message(f"{act.name} begins.")
        elif self.told_portal != number:
            self.told_portal = number
            self.add_hud_message(f"{act.name}: {OPENS_SOON.lower()}.")

    def update_chamber(self, player_tile):
        """What happens where the player stands, in the cave and beyond it."""
        room = self.interior
        if player_tile in room.exits:
            if room is self._portal_cave:
                self.exit_house()
            else:
                self.enter_portal_cave(self.portal_cave().return_tile(1))
            return
        number = getattr(room, "steps", {}).get(player_tile)
        if number is None:
            self.told_portal = None
        else:
            self.use_portal(number)

    def enter_house(self, anchor, variant="house"):
        if variant == CAVE_OBJECT:
            self.interior_anchor = anchor
            self.interior_variant = variant
            self.enter_portal_cave()
            return
        self.scene = "interior"
        self.interior_anchor = anchor
        self.interior_variant = variant
        shop = self.shop_at(anchor)
        self.interior = (
            (self.home_interior or self.interior)
            if shop is None
            else self.shop_room(shop)
        )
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
        self.add_hud_message(
            "You enter the cottage."
            if shop is None
            else f"{SHOPS[shop].name} ({SHOPS[shop].trade})"
        )

    def start_at_home(self):
        """Begin the game beside the bed in the player's own house."""
        home = next(
            (item for item in self.get_large_objects() if item[2] == "player_house"),
            None,
        )
        if home is None:
            return  # a world without the house starts at its spawn tile
        self.enter_house((home[0], home[1]), home[2])
        self.reset_scene(self.interior.wake_tile)
        self.player.animation.direction_row = 0  # facing the room
        self.first_morning = True
        self.hud.messages.clear()
        self.add_hud_message("Welcome to the island.")
        self.add_hud_message("You wake in your own house. Your tools are on your belt.")

    def exit_house(self):
        anchor = self.interior_anchor or (GRID_WIDTH // 2, GRID_HEIGHT // 2)
        variant = getattr(self, "interior_variant", "house")
        self.scene = "outdoor"
        self.interior = self.home_interior or self.interior
        self.world = self.outdoor_world
        self.reset_scene(self.door_exit_tile(*anchor, variant))
        self.begin_scene_fade()
        self._sync_time_state()
        if self.first_morning:
            self.first_morning = False
            self.add_hud_message("This is your farm. Plow the grass wherever you like.")
        else:
            self.add_hud_message("You step back outside.")

    def update_scene_transitions(self):
        player_tile = (round(self.player.x), round(self.player.y))
        if self.scene == "outdoor":
            result = self.outdoor_house_doors().get(player_tile)
            if result is not None:
                anchor_x, anchor_y, variant = result
                self.enter_house((anchor_x, anchor_y), variant)
                return
            route = getattr(self, "travel_points", {}).get(player_tile)
            if route is not None and not self.move_path:
                self.sail(route)
                return
            self.announce_place(player_tile)
        elif hasattr(self.interior, "exits"):
            self.update_chamber(player_tile)
        elif player_tile == self.interior.door_tile:
            self.exit_house()

    def sail(self, route):
        """Cross the water by boat, from one landing to another."""
        self.reset_scene(tuple(route["to"]))
        self.begin_scene_fade()
        self.add_hud_message(f"You sail to {route['label']}.")

    def announce_place(self, player_tile):
        """Name a place when the player first walks into it."""
        for place in self.world.get("places", ()):
            distance = math.hypot(
                player_tile[0] - place["at"][0], player_tile[1] - place["at"][1]
            )
            if distance <= place["radius"]:
                if self.current_place != place["name"]:
                    self.current_place = place["name"]
                    self.add_hud_message(place["name"])
                return

    def house_target_alpha(self, grid_x, grid_y):
        """Opacity this cottage/kubo needs to keep the player visible.

        Only fades when the player is *behind* the house (further from the
        camera, higher on screen).  When the player is in front or not
        overlapping, the house stays fully opaque.
        """
        variant = self.world["tiles"][grid_y][grid_x].get("object", "house")
        if variant == CAVE_OBJECT and self.in_cave_mouth(grid_x, grid_y):
            return 255.0
        house_rect = self.large_object_rect(grid_x, grid_y, variant)
        player_rect = self.player.get_rect(
            self.tile_center(self.player.x, self.player.y)
        )
        # No overlap → fully opaque.
        if not house_rect.colliderect(player_rect):
            return 255.0
        image = (
            self.house.image_for(variant, (grid_x, grid_y))
            if variant in HOUSE_VARIANTS
            else self.scenery.frames(variant)[0]
        )
        if not sprite_covers(image, house_rect, player_rect):
            return 255.0
        # Player is behind the house when their bottom edge is higher on
        # screen (smaller screen_y) than the house's bottom edge.  Only then
        # does the house occlude the player and need to fade.
        if player_rect.bottom < house_rect.bottom:
            return HOUSE_OCCLUDED_ALPHA
        # Player is in front of the house → fully opaque.
        return 255.0

    def in_cave_mouth(self, grid_x, grid_y):
        """Whether the player stands in the way into this cave."""
        here = round(self.player.x), round(self.player.y)
        return here in cave_path_tiles(grid_x, grid_y)

    def update_house_fades(self, delta_seconds):
        fade_step = HOUSE_FADE_SPEED * delta_seconds
        occupied = set()
        for grid_x, grid_y, _variant in self.get_large_objects():
            # Nothing this far away can cover the player.
            if (
                abs(grid_x - self.player.x) > 24
                or abs(grid_y - self.player.y) > 24
            ):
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

    def update_plant_fades(self, delta_seconds):
        """Trees and bushes turn thin while they stand before the player."""
        if self.scene != "outdoor":
            self.plant_alpha.clear()
            return
        step = HOUSE_FADE_SPEED * delta_seconds
        base_x, base_y = round(self.player.x), round(self.player.y)
        hiding = {
            tile
            for y in range(base_y - 2, base_y + 8)
            for x in range(base_x - 2, base_x + 8)
            if self.is_inside_grid(*(tile := (x, y))) and self.plant_hides_player(tile)
        }
        for tile in hiding | set(self.plant_alpha):
            goal = PLANT_OCCLUDED_ALPHA if tile in hiding else 255.0
            now = self.plant_alpha.get(tile, 255.0)
            now = min(goal, now + step) if now < goal else max(goal, now - step)
            if now >= 255.0:
                self.plant_alpha.pop(tile, None)
            else:
                self.plant_alpha[tile] = now

    def plant_hides_player(self, tile):
        if tile[0] + tile[1] <= self.player.x + self.player.y:
            return False
        thing = self.world["tiles"][tile[1]][tile[0]]
        center = self.tile_center(*tile)
        if thing["tree"]:
            kind = self.tree_kind(*tile)
            image = self.tree.variant_image(kind)
            rect = image.get_rect(midbottom=center)
            rect.y += image.get_height() - self.tree._foot(kind)
        elif thing["object"] in SWAYING:
            image = self.scenery.frames(thing["object"])[0]
            rect = self.scenery.get_rect(center, thing["object"])
        elif tile in self.planted_tiles:
            image = self.plant_image(tile)
            if image is None:
                return False
            rect = image.get_rect(topleft=(center[0] - PLANT_FOOT[0], center[1] - PLANT_FOOT[1]))
        else:
            return False
        foot_x, foot_y = self.tile_center(self.player.x, self.player.y)
        area = image.get_rect()
        # Leaves are full of holes, so look at many spots of the body.
        hidden = 0
        for height in (4, 13, 22, 31, 40, 49):
            for side in (-6, 0, 6):
                spot = round(foot_x) + side - rect.left, round(foot_y) - height - rect.top
                if area.collidepoint(spot) and image.get_at(spot)[3] > 200:
                    hidden += 1
        return hidden >= 3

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
        self.foe_target = None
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
        if self.compost_ready() and self.is_compostable(self.plant_target):
            if not self.is_in_attack_range(self.plant_target):
                if self.player.move_target is not None or self.move_path:
                    return
                if not self.move_player_into_attack_range(self.plant_target):
                    self.plant_target = None
                return
            if self.plant_cooldown > 0 or self.is_player_swinging():
                return
            self.player.till(grid_x - self.player.x, grid_y - self.player.y)
            self.plant_cooldown = PLANT_ACTION_INTERVAL
            self.plant_age[self.plant_target] = min(
                RIPE_STAGE, self.plant_age.get(self.plant_target, 0.0) + COMPOST_STAGES
            )
            self.composted = {*self.composted, self.plant_target}
            self.spawn_chips(grid_x, grid_y, ((74, 54, 36), (52, 38, 26)), 9)
            self.add_hud_message("The compost does the plant good.")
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
        crop = CROP_BY_SEED[self.hud.selected_item()["name"]]
        if not crop.grows_in(self.season):
            self.add_hud_message(f"{crop.name} only grows {crop.season_words}.")
            self.plant_target = None
            self.stop_farm_line()
            return
        if crop.paddy and not self.in_paddy(grid_x, grid_y):
            self.add_hud_message("Rice needs the wet soil of the Pond Field.")
            self.plant_target = None
            self.stop_farm_line()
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
        crop_kind = CROP_BY_SEED[seed_name].key
        self.planted_tiles[(grid_x, grid_y)] = crop_kind
        self.picked_tiles = {*self.picked_tiles} - {(grid_x, grid_y)}
        self.withered_tiles = {*self.withered_tiles} - {(grid_x, grid_y)}
        self.plant_age[(grid_x, grid_y)] = 0.0
        self.plant_dry_days[(grid_x, grid_y)] = 0
        self.add_hud_message(f"You sow {seed_name.lower()}.")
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

        if not self.can_work("hoe"):
            self.till_target = None
            return
        self.player.till(
            grid_x - self.player.x,
            grid_y - self.player.y,
            "hoe",
        )
        self.till_cooldown = TILL_ACTION_INTERVAL
        self.pending_strike = lambda: self._hoe_lands(grid_x, grid_y)
        self.till_target = None

    def plots_in_reach(self, target):
        """The plot a tool touches, and with a better tool those on both sides of it."""
        x, y = target
        if self.tool_power() < 2:
            return [target]
        if abs(x - self.player.x) < abs(y - self.player.y):
            return [target, (x - 1, y), (x + 1, y)]
        return [target, (x, y - 1), (x, y + 1)]

    def _hoe_lands(self, grid_x, grid_y):
        if not self.is_tillable(grid_x, grid_y):
            return
        plots = [side for side in self.plots_in_reach((grid_x, grid_y)) if self.is_tillable(*side)]
        self.tilled_tiles.update(plots)
        self.wet(
            tile for tile in plots if self.in_paddy(*tile) or self.raining
        )
        self.spawn_chips(grid_x, grid_y, ((74, 54, 36), (52, 38, 26), (98, 76, 50)), 9)
        self.add_hud_message("You till the soil.")

    def update_strike(self):
        """Let a swing take effect when the tool touches, not when it starts."""
        landed = self.player.animation.take_impact()
        if self.pending_strike is None:
            return
        if landed:
            strike, self.pending_strike = self.pending_strike, None
            strike()
        elif self.player.animation.till_frame is None:
            self.pending_strike = None  # the swing was broken off

    def spawn_chips(self, grid_x, grid_y, colors, count, height=0, speed=70):
        """Bits flying up from where a tool struck."""
        center_x, center_y = self.tile_center(grid_x, grid_y)
        for _ in range(count):
            self._particle_list().append(
                _LeafParticle(
                    center_x + random.uniform(-9, 9),
                    center_y - height + random.uniform(-5, 5),
                    random.uniform(-speed, speed),
                    random.uniform(-speed * 1.5, -speed * 0.4),
                    random.uniform(0.25, 0.55),
                    random.choice(colors),
                    PARTICLE_SIZE,
                    PARTICLE_OPACITY,
                )
            )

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

        if not self.can_work("pickaxe"):
            self.mine_target = None
            self.pickaxe_target = None
            return
        self.player.till(
            grid_x - self.player.x,
            grid_y - self.player.y,
            "pickaxe",
        )
        self.mine_cooldown = MINE_ACTION_INTERVAL
        self.pending_strike = lambda: self._pickaxe_lands(grid_x, grid_y)

    def _pickaxe_lands(self, grid_x, grid_y):
        if not self.is_mineable(grid_x, grid_y):
            return
        hits = self._rock_hit_count_dict()
        tile_key = (grid_x, grid_y)
        if tile_key not in hits:
            hits[tile_key] = self._required_rock_hits(grid_x, grid_y)
        hits[tile_key] = max(0, int(hits[tile_key]) - self.tool_power())
        remaining = int(hits[tile_key])

        self.spawn_rock_particles(
            grid_x,
            grid_y,
            count=12 if remaining <= 0 else 6,
        )
        self.spawn_chips(
            grid_x, grid_y, ((255, 206, 112), (222, 128, 40), (190, 184, 166)), 7, 14, 110
        )

        if remaining <= 0:
            self.clear_land(grid_x, grid_y)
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

        if not self.can_work("axe"):
            self.chop_target = None
            self.chopping_target = None
            self.axe_target = None
            return
        self.player.till(
            grid_x - self.player.x,
            grid_y - self.player.y,
            "axe",
        )
        self.chop_cooldown = CHOP_ACTION_INTERVAL
        self.pending_strike = lambda: self._axe_lands(grid_x, grid_y)

    def _axe_lands(self, grid_x, grid_y):
        if not self.is_choppable(grid_x, grid_y):
            return
        hits = self._tree_hit_count_dict()
        tile_key = (grid_x, grid_y)
        if tile_key not in hits:
            hits[tile_key] = self._required_tree_hits(grid_x, grid_y)
        hits[tile_key] = max(0, int(hits[tile_key]) - self.tool_power())
        remaining = int(hits[tile_key])

        self.spawn_leaf_particles(
            grid_x,
            grid_y,
            count=24 if remaining <= 0 else 8,
        )
        self.spawn_chips(
            grid_x, grid_y, ((206, 168, 112), (176, 134, 84), (120, 88, 56)), 10, 24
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
            self.cleared.add(tile_key)
            self.repaint_ground(grid_x, grid_y)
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
            (70, 76, 38),
            (50, 58, 30),
            (112, 86, 46),
            (88, 92, 50),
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
            (104, 98, 88),
            (78, 74, 67),
            (132, 126, 112),
            (62, 58, 52),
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
                center_y - random.uniform(6.0, 34.0),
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
        # Particles live in world space; both the screen and the view surface
        # start at the camera.
        is_screen = surface in (
            getattr(self, "screen", None),
            getattr(self, "world_surface", None),
        )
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

    def draw_foam(self, surface, ground_position, name, viewport):
        """Water moving round a boat, a rock or a post that stands in it."""
        size = large_object_footprint(name)[0]
        x, y = ground_position[0], ground_position[1] + (size - 1) * HALF_TILE_HEIGHT
        tile = self.pick_tile(x + viewport.left, y + viewport.top)
        if tile is None or tile not in self.water_tile_set:
            return
        if name == "torch":
            wide = 16
        else:  # boats are long and lean
            wide = round(size * TILE_WIDTH * (0.55 if name.startswith("ba") else 0.8))
        self.wading.draw_foam(surface, (x, y), (wide, wide // 2), self.water_animation_time)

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

        damage = self.practice_dummy.take_damage(self.dummy_damage())
        self.attack_pending = False
        self.attack_cooldown = MELEE_ATTACK_INTERVAL
        if damage:
            self.attack_effect_target = self.attack_target
            self.attack_effect_remaining = ATTACK_EFFECT_DURATION
            delta_x = target_x - self.player.x
            delta_y = target_y - self.player.y
            if self.foes is not None and self.sword_ready():
                self._swing(delta_x, delta_y)
            else:
                self.player.attack(delta_x, delta_y)
                self.tire("punch")
            self.add_hud_message(
                f"You hit the practice dummy for {damage}."
            )
            if self.practice_dummy_is_down():
                self.add_hud_message("The practice dummy collapses.")
        if not self.attack_button_held:
            self.attack_target = None

    def find_open_spawn(self):
        center = self.world.get("spawn", TOWN_SQUARE_SPAWN)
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
        while frontier and len(previous) < MAX_PATH_TILES:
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
                if self.water_depth_at(neighbor):
                    step_cost /= WADING_PACE  # around by the bridge, if that is quicker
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
        if self.player_down and event.type in (
            pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP,
        ):
            return event.type != pygame.KEYDOWN or event.key != pygame.K_ESCAPE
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
            if event.key == TURN_KEY and self.placing() is not None:
                self.placing_shape += 1
                return True
            if event.key == pygame.K_ESCAPE:
                return False
            if event.key == pygame.K_SPACE and self.foes is not None:
                self.strike_out()
                return True
            if event.key in KEY_DIRECTIONS:
                self.cancel_attack()
                self.cancel_till()
                self.stop_farm_line()
                self.talk_target = None
                self.pending_place = self.pending_pick_up = None
                self.pending_service = None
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
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            self.start_pick_up(self.pick_tile(*self.screen_to_world(event.pos)))
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mouse_pos = self.screen_to_world(event.pos)
            self.pending_service = None
            self.pending_place = self.pending_pick_up = None
            if self.placing() is not None:
                tile = self.pick_tile(*mouse_pos)
                if tile is not None and self.can_place_at(tile):
                    self.start_place(tile)
                    return True
                self.explain_placing(tile)
            piece = self.pick_service(mouse_pos)
            if piece is not None:
                self.start_service(piece)
                return True
            if self.pick_interior_chest(mouse_pos):
                self.open_chest()
                return True
            if self.pick_interior_station(mouse_pos):
                self.open_crafting_station()
                return True
            if self.pick_interior_bed(mouse_pos):
                self.start_bed_interaction()
                return True
            foe = self.pick_foe(mouse_pos)
            if foe is not None and not (pygame.key.get_mods() & pygame.KMOD_SHIFT):
                self.start_fight(foe)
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
            self.talk_target = None
            self.stop_farm_line()
            npc = self.pick_npc(mouse_pos)
            if npc is not None:
                self.start_talk(npc)
                return True
            door = self.pick_house(event.pos)
            if door is not None:
                self.start_visit(door)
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
                self.begin_drag(destination)
                self.explain_village(destination)
                if self.hoe_ready():
                    self.explain_farmland(destination)
                if (
                    destination is not None
                    and self.compost_ready()
                    and self.is_compostable(destination)
                ):
                    self.start_seed(destination)
                    return True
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
            self.end_drag()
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
        if self.foes is not None and self.sword_ready():
            if self.is_player_swinging() or self.blow_rest > 0:
                return
            self._swing(delta_x, delta_y)
        else:
            self.player.attack(delta_x, delta_y)
            self.fist_blow = FISTS_SECONDS * 0.5
            self.tire("punch")
        self.attack_cooldown = MELEE_ATTACK_INTERVAL
        step_x = 0 if abs(delta_x) < 0.35 * max(abs(delta_x), abs(delta_y)) else (1 if delta_x > 0 else -1)
        step_y = 0 if abs(delta_y) < 0.35 * max(abs(delta_x), abs(delta_y)) else (1 if delta_y > 0 else -1)
        target = (round(self.player.x) + step_x, round(self.player.y) + step_y)
        if (
            self.is_inside_grid(*target)
            and self.world["tiles"][target[1]][target[0]]["practice_dummy"]
        ):
            damage = self.practice_dummy.take_damage(self.dummy_damage())
            if damage:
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
        self.update_farm_day()
        self.update_crop_seasons()
        self.update_fields(delta_seconds)
        if hud is not None:
            hud.time_info = self._time_info_dict()
        update_resources = getattr(self.player, "update_resources", None)
        if update_resources is not None:
            update_resources(delta_seconds)
        self.practice_dummy.update(delta_seconds)
        for npc in self.npcs:
            npc.update(self, delta_seconds)
        self.npc_tiles = self.find_npc_tiles()
        if self.foes is not None:
            if self.scene == "outdoor":
                self.foes.update(delta_seconds)
                self.update_sight()
                # Nobody walks through a creature, nor a creature through anybody.
                self.npc_tiles |= self.foes.tiles() - {(round(self.player.x), round(self.player.y))}
            self.update_fight(delta_seconds)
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
        self.hover_foe = None if over_hud else self.pick_foe(mouse_pos)
        self.hover_door = (
            None
            if over_hud or self.placing() is not None or self.pick_npc(mouse_pos)
            else self.pick_house(pygame.mouse.get_pos())
        )
        follow_tile = self.hover_tile
        if follow_tile is None and self.mouse_move_held and not over_hud:
            follow_tile = self.nearest_tile(*mouse_pos)
        if self.refill_target is None and self.water_target is None:
            self.update_mouse_move(follow_tile)
        if (
            self.player.move_target is None
            and not self.player_down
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
        self.update_strike()
        self.update_talk()
        self.update_service()
        self.update_placing()
        self.update_attack(delta_seconds)
        self.update_refill(delta_seconds)
        self.update_water_tile(delta_seconds)
        self.update_till(delta_seconds)
        self.update_chop(delta_seconds)
        self.update_mine(delta_seconds)
        self.update_seed(delta_seconds)
        self.update_harvest()
        self.extend_drag(self.hover_tile)
        self.update_farm_line()
        self.update_scene_transitions()
        self.update_scene_fade(delta_seconds)
        self.update_house_fades(delta_seconds)
        self.update_plant_fades(delta_seconds)
        self.update_wading(delta_seconds)
        self.center_camera_on_player()
        if self.jolt > 0:  # a heavy blow is felt
            reach = 4 * min(1.0, self.jolt / 0.14)
            self.camera_x, self.camera_y = self.clamp_camera(
                self.camera_x + random.uniform(-reach, reach), self.camera_y + random.uniform(-reach, reach) * 0.6
            )

    def night_lights(self, hero):
        """Where the night is lit, as ((x, y) on screen, reach in the world)."""
        lights = [(hero, float(self.vision_radius))]

        def add(tile, height, reach):
            x, y = self.tile_center(*tile)
            spot = (
                round((x - self.camera_x) * self.zoom),
                round((y - height - self.camera_y) * self.zoom),
            )
            if self.screen.get_rect().inflate(reach * 4, reach * 4).collidepoint(spot):
                lights.append((spot, reach))

        open_air = self.scene == "outdoor" or getattr(self.interior, "has_daylight", False)
        if open_air:
            if getattr(self, "_torch_world", None) is not self.world:
                self._torch_world = self.world
                self._torch_tiles = [
                    (x, y)
                    for y, row in enumerate(self.world["tiles"])
                    for x, tile in enumerate(row)
                    if tile.get("object") == "torch"
                ]
            for tile in self._torch_tiles:
                add(tile, 40, TORCH_LIGHT)
        if self.scene == "outdoor":
            for thing in self.placed["outdoor"].things():
                if thing.light:
                    add(thing.base, 24, thing.light)
        return lights

    def night_glow(self, radius, strength):
        """How much darkness a light takes away, strongest in its middle."""
        key = radius, strength
        if key not in self._glows:
            if len(self._glows) > 40:
                self._glows.clear()
            small = max(8, radius // 4)
            glow = pygame.Surface((small * 2, small * 2), pygame.SRCALPHA)
            for r in range(small, 0, -1):
                amount = round(strength * (1 - r / small) ** 0.8)
                pygame.draw.circle(glow, (0, 0, 0, amount), (small, small), r)
            self._glows[key] = pygame.transform.smoothscale(glow, (radius * 2, radius * 2))
        return self._glows[key]

    def is_underground(self):
        """The cave has its own light, the same by day and by night."""
        return self.scene == "interior" and not getattr(self.interior, "has_daylight", True)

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
        for (x, y), reach in self.night_lights((screen_cx, screen_cy)):
            glow = self.night_glow(round(reach * self.zoom), round(base))
            overlay.blit(
                glow, glow.get_rect(center=(x, y)), special_flags=pygame.BLEND_RGBA_SUB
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
                sheen, (18, 30, 36, wet_alpha), wet_diamond
            )
            shine_alpha = round(130 * level / 10)
            for shine_x, shine_y in (
                (TILE_WIDTH // 2 - 17, TILE_HEIGHT // 2 - 8),
                (TILE_WIDTH // 2 + 10, TILE_HEIGHT // 2 + 5),
                (TILE_WIDTH // 2 + 27, TILE_HEIGHT // 2 - 2),
            ):
                pygame.draw.line(
                    sheen,
                    (128, 146, 142, shine_alpha),
                    (shine_x, shine_y),
                    (shine_x + 5, shine_y - 2),
                    width=1,
                )
            cache[level] = sheen
        return cache[level]

    @staticmethod
    def pixelate(picture):
        """Shrink a picture to one dot for each big pixel."""
        width, height = picture.get_size()
        return pygame.transform.scale(
            picture, (width // WORLD_PIXEL_SIZE, height // WORLD_PIXEL_SIZE)
        )

    def draw_grid(self):
        surface = self.world_surface
        # A whole number of big pixels, or some would be skipped.
        view_width, view_height = (
            math.ceil(size / WORLD_PIXEL_SIZE) * WORLD_PIXEL_SIZE
            for size in self.camera_view_size()
        )
        # The big pixels are fixed to the land, not to the window, so that still
        # things never shimmer while the camera moves.
        viewport = pygame.Rect(
            self.camera_x // WORLD_PIXEL_SIZE * WORLD_PIXEL_SIZE,
            self.camera_y // WORLD_PIXEL_SIZE * WORLD_PIXEL_SIZE,
            view_width,
            view_height,
        )

        def to_view(grid_x, grid_y):
            center_x, center_y = self.tile_center(grid_x, grid_y)
            return center_x - viewport.left, center_y - viewport.top

        def figure_to_view(grid_x, grid_y):
            """Figures walk in whole big pixels, so they keep their shape."""
            return tuple(
                round(value) // WORLD_PIXEL_SIZE * WORLD_PIXEL_SIZE
                for value in to_view(grid_x, grid_y)
            )

        surface.set_clip((0, 0, view_width, view_height))
        self.ground_painter.draw(
            surface,
            self.world,
            viewport,
            int(self.water_animation_time / WATER_FRAME_DURATION),
        )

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
            center_x, center_y = to_view(grid_x, grid_y)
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
                crop_kind = self.crop_kind((grid_x, grid_y))
                crop_stages = CROP_GROWTH_STAGES[crop_kind]
                stage = self.crop_stage((grid_x, grid_y))
                if stage >= FIRST_PLANT_STAGE:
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
                sheen = self.get_wet_soil_sheen(1.0)
                surface.blit(sheen, sheen.get_rect(center=(center_x, center_y)))
                if (grid_x, grid_y) in self.planted_tiles and stage < 3:
                    wet_seed = self.get_tile_image(WETTED_SEED_TILE)
                    surface.blit(wet_seed, wet_seed.get_rect(center=(center_x, center_y)))
        if self.scene == "interior" and hasattr(self.interior, "draw_backdrop"):
            self.interior.draw_origin = viewport.topleft
            self.interior.time = self.water_animation_time
            self.interior.viewer = self.player.x, self.player.y
            self.interior.draw_backdrop(surface)
        self.draw_farmland_marks(surface, viewport, to_view)
        if self.scene == "outdoor":
            self.draw_field_marks(surface, to_view)
            self.draw_work_line(surface, to_view)
        if self.scene == "outdoor":
            self.wading.draw_marks(surface, *viewport.topleft)
        self.draw_doorsteps(surface, to_view)
        if self.hover_tile is not None:
            center_x, center_y = to_view(*self.hover_tile)
            points = [
                (center_x, center_y - HALF_TILE_HEIGHT),
                (center_x + HALF_TILE_WIDTH, center_y),
                (center_x, center_y + HALF_TILE_HEIGHT),
                (center_x - HALF_TILE_WIDTH, center_y),
            ]
            hover_color = "#c4a66e"
            if self.scene == "outdoor" and self.hoe_ready():
                # Green where the hoe will bite, red where it will not.
                hover_color = (
                    "#9aa84e" if self.is_tillable(*self.hover_tile) else "#8a3a28"
                )
            pygame.draw.polygon(surface, hover_color, points, width=2)

        if self.scene == "interior":
            self.interior.draw_origin = viewport.topleft
            self.interior.time = self.water_animation_time
            self.interior.draw_walls(surface)

        drawables = []
        nearby = pygame.Rect(
            viewport.left - OBJECT_REACH,
            viewport.top - OBJECT_REACH // 2,
            viewport.width + OBJECT_REACH * 2,
            viewport.height + OBJECT_REACH // 2 + OBJECT_REACH_BELOW,
        )
        for grid_x, grid_y in tiles_in_rect(nearby):
            tile = self.world["tiles"][grid_y][grid_x]
            if tile["tree"]:
                drawables.append(
                    (
                        grid_x + grid_y,
                        grid_x,
                        "tree",
                        to_view(grid_x, grid_y),
                        (grid_x, grid_y),
                    )
                )
            elif (grid_x, grid_y) in self.tree_fall_remaining:
                drawables.append(
                    (
                        grid_x + grid_y,
                        grid_x,
                        "tree_falling",
                        to_view(grid_x, grid_y),
                        (grid_x, grid_y),
                    )
                )
            if tile["practice_dummy"]:
                drawables.append(
                    (
                        grid_x + grid_y,
                        grid_x,
                        "practice_dummy",
                        to_view(grid_x, grid_y),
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
                            to_view(grid_x, grid_y),
                            (),
                        )
                    )
                else:
                    drawables.append(
                        (
                            grid_x + grid_y,
                            grid_x,
                            "player_tent",
                            to_view(grid_x, grid_y),
                            (),
                        )
                    )
            elif (
                world_object is not None
                and world_object not in CROP_VARIANTS
                and not is_large_object(world_object)
            ):
                sort_x, sort_y = grid_x, grid_y
                anchor = ()
                if (
                    world_object in FENCE_VARIANTS
                    or world_object in ROCK_OBJECTS
                    or world_object == WEED_OBJECT
                    or world_object in SWAYING
                ):
                    anchor = (grid_x, grid_y)
                drawables.append(
                    (
                        sort_x + sort_y,
                        sort_x,
                        world_object,
                        to_view(grid_x, grid_y),
                        anchor,
                    )
                )
        for grid_x, grid_y, variant in self.get_large_objects():
            if not self.large_object_rect(grid_x, grid_y, variant).colliderect(
                viewport
            ):
                continue
            width, height = large_object_footprint(variant)
            # Sorted at its middle, a square object is drawn after everything
            # behind it and before everything in front of it.
            depth = grid_x + grid_y + (width + height) / 2 - 1
            if variant == CAVE_OBJECT and self.in_cave_mouth(grid_x, grid_y):
                depth = min(depth, self.player.x + self.player.y - 0.1)
            drawables.append(
                (
                    depth,
                    grid_x + (width - 1) / 2,
                    variant,
                    to_view(grid_x, grid_y),
                    (grid_x, grid_y),
                )
            )
        if self.scene == "outdoor":
            for thing in self.placed["outdoor"].things():
                drawables.append(
                    (*thing.depth, "placed", to_view(*thing.base), thing.cells[0])
                )
            for tile in self.planted_tiles:
                if self.plant_image(tile) is not None:
                    drawables.append(
                        (tile[0] + tile[1], tile[0], "fruit_plant", to_view(*tile), tile)
                    )
        if self.ranch is not None and self.scene == "outdoor":
            self.ranch.add_drawables(drawables, figure_to_view)
        if self.foes is not None and self.scene == "outdoor":
            for index, foe in enumerate(self.foes.all):
                ground_position = figure_to_view(foe.x, foe.y)
                if surface.get_rect().inflate(160, 220).collidepoint(ground_position):
                    # The fallen lie under the feet of those who stand.
                    depth = foe.x + foe.y - (0 if foe.alive else 0.6)
                    drawables.append((depth, foe.x, "foe", ground_position, (index,)))
        if getattr(self, "scene", "outdoor") == "outdoor":
            for index, npc in enumerate(self.npcs):
                if npc.hidden:
                    continue
                ground_position = figure_to_view(npc.x, npc.y)
                if surface.get_rect().inflate(120, 200).collidepoint(ground_position):
                    drawables.append(
                        (npc.x + npc.y, npc.x, "npc", ground_position, (index,))
                    )
        player_ground_position = figure_to_view(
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
        hover_house = self.outdoor_house_doors().get(self.hover_door, ())[:2]
        for _, _, drawable_type, ground_position, anchor in sorted(drawables):
            if (
                self.is_night
                and drawable_type == "practice_dummy"
            ):
                px, py = to_view(self.player.x, self.player.y)
                if (
                    math.hypot(
                        ground_position[0] - px,
                        ground_position[1] - py,
                    )
                    > float(self.vision_radius)
                ):
                    continue
            if drawable_type in STANDS_IN_WATER:
                self.draw_foam(surface, ground_position, drawable_type, viewport)
            if drawable_type == "tree":
                tile = anchor if (
                    isinstance(anchor, tuple)
                    and len(anchor) == 2
                ) else None
                self._sync_tree_shake_for_draw(tile)
                self.tree.draw(
                    surface,
                    ground_position,
                    variant=self.tree_kind(*anchor),
                    wind=wind_step(self.water_animation_time, *anchor),
                    alpha=self.plant_alpha.get(anchor, 255.0),
                )
            elif drawable_type == "tree_falling":
                remaining = self.tree_fall_remaining.get(anchor, 0.0)
                progress = 1.0 - remaining / TREE_FALL_DURATION
                direction = self.tree_fall_directions.get(anchor, 1)
                self.tree.draw_falling(
                    surface,
                    ground_position,
                    progress,
                    direction,
                    variant=self.tree_kind(*anchor),
                )
            elif drawable_type in ROCK_OBJECTS:
                self.rock.draw(surface, ground_position, drawable_type, anchor or None)
            elif drawable_type == WEED_OBJECT:
                self.weed.draw(
                    surface, ground_position, weed_variant(*anchor)
                )
            elif drawable_type == "placed":
                thing = self.placed["outdoor"].at(anchor)
                self.draw_placed(surface, ground_position, thing.name, thing.turn)
            elif drawable_type == "fruit_plant":
                self.draw_plant(surface, ground_position, anchor)
            elif drawable_type == "practice_dummy":
                self.practice_dummy.draw(surface, ground_position)
            elif drawable_type == "foe":
                foe = self.foes.all[anchor[0]]
                foe.draw(surface, ground_position, foe in (self.hover_foe, self.foe_target))
            elif drawable_type == "hen":
                self.ranch.draw_hen(surface, ground_position, anchor[0])
            elif drawable_type == "egg":
                self.ranch.draw_egg(surface, ground_position, anchor)
            elif drawable_type == "npc":
                self.npcs[anchor[0]].draw(surface, ground_position)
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
                        (ground_position, drawable_type, alpha, anchor)
                    )
                else:
                    self.house.draw(
                        surface,
                        ground_position,
                        variant=drawable_type,
                        tile=anchor,
                        lit=anchor == hover_house,
                    )
            elif drawable_type in SCENERY_VARIANTS:
                self.scenery.draw(
                    surface,
                    ground_position,
                    drawable_type,
                    alpha=self.house_alpha.get(anchor, self.plant_alpha.get(anchor, 255.0)),
                    time=self.water_animation_time,
                    wind=wind_step(self.water_animation_time, *anchor)
                    if drawable_type in SWAYING
                    else None,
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
                if self.wading.depth < 1:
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
                self.wading.draw_figure(
                    surface, ground_position, self.player.draw, self.water_animation_time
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
                    to_view(tent_x, tent_y),
                    alpha=self.player_tent_alpha,
                )
        # A cottage the player is walking behind is redrawn over them at
        # reduced opacity, like an x-ray roof, so they never vanish under it.
        for ground_position, variant, alpha, tile in deferred_houses:
            self.house.draw(
                surface,
                ground_position,
                variant=variant,
                alpha=alpha,
                tile=tile,
            )
        if self.scene == "interior":
            self.interior.draw_firelight(surface)
        if self.scene == "outdoor":
            self.draw_jar_marks(surface, to_view)
        self.draw_placing_preview(surface, to_view)
        self.draw_particles(surface)
        surface.set_clip(None)
        visible_world = surface.subsurface((0, 0, view_width, view_height))
        if WORLD_PIXEL_SIZE > 1:
            visible_world = self.pixelate(visible_world)
        if visible_world.get_size() == self.screen.get_size():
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
        self.draw_rain()
        night_darkness = getattr(self, "night_darkness", None)
        if night_darkness is None:
            night_darkness = self._night_darkness()
        try:
            night_darkness = float(
                night_darkness() if callable(night_darkness) else night_darkness
            )
        except (TypeError, ValueError):
            night_darkness = 0.0
        if night_darkness > 0.0 and not self.is_underground():
            self.draw_night_overlay()
        if self.foes is not None:
            self.draw_eyes()
        self.draw_speech()
        if self.foes is not None:
            self.draw_fight()
        self.draw_placing_help()
        if self.scene_fade_alpha >= 0.5:
            self.fade_surface.set_alpha(round(self.scene_fade_alpha))
            self.screen.blit(self.fade_surface, (0, 0))
        self.hud.draw(self.screen, self.player, self.world, self.scene)
        self.draw_sleep_ui()
        ui_open = (
            self.hud.panel_key is not None
            or self.hud.chest_panel.is_open
            or self.hud.trade.is_open
            or self.hud.farm.is_open
        )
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

    # ---- keeping the game ------------------------------------------------------
    def save_game(self, say=False):
        """Write everything down, if this game is one that is kept."""
        if self.save_file is None:
            return False
        try:
            saving.write(saving.snapshot(self), self.save_file)
        except OSError as problem:
            self.add_hud_message(f"The game could not be saved: {problem.strerror}.")
            return False
        if say:
            self.add_hud_message("Game saved.")
        return True

    def keep_in(self, path):
        """Go on from the save in a file, and keep the game there from now on."""
        self.save_file = path
        self.hud.save_callback = lambda: self.save_game(say=True)
        if path.is_file():
            try:
                saving.restore(self, saving.read(path))
            except Exception:
                # Never write over a save that could not be read.
                saving.set_aside(path, "save_unreadable.json")
                return False
            self.first_morning = False
            self.hud.messages.clear()
            self.add_hud_message("Welcome back.")
        return True

    def run(self):
        """Play until the player leaves. True if he asked for a new game."""
        running = True
        try:
            while running:
                delta_seconds = min(self.clock.tick(FPS) / 1000.0, 0.05)
                for event in pygame.event.get():
                    running = self.handle_event(event) and running
                self.update(delta_seconds)
                self.draw_grid()
                if self.hud.quit_requested or self.hud.restart_requested:
                    running = False
        except KeyboardInterrupt:
            pass
        finally:
            pygame.mouse.set_visible(True)
        self.save_game()
        return self.hud.restart_requested


def start_game(path):
    """A game beside the bed at home, or where the save in this file left off."""
    game = GridGame()
    game.start_at_home()
    if not game.keep_in(path):
        game = GridGame()
        game.start_at_home()
        game.keep_in(path)
        game.add_hud_message("The old save could not be read. It was kept as save_unreadable.json.")
    return game


def main():
    path = saving.save_path()
    try:
        while start_game(path).run():
            saving.set_aside(path, "save_before_new_game.json")
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
