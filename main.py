"""A small isometric grid prototype with Diablo-style click-to-move controls."""

from collections import deque
import heapq
import math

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
from obj.hud.hud import Hud
from obj.interior.chest import CHEST_LOOT
from obj.player.player import ATTACK_MANA_COST, Player
from obj.player_tent.player_tent import (
    PLAYER_TENT_FADE_SPEED,
    PLAYER_TENT_INSIDE_ALPHA,
    PlayerTent,
)
from obj.pr_dummy.pr_dummy import PracticeDummy
from obj.tent.tent import TENT_VARIANTS, Tent
from obj.tree.tree import Tree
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
TILLED_SOIL_TILE = "assets/tiles/settlement/tilled_0.png"
# Tilled soil with the sown seeds showing, so a planted patch reads at a glance.
SEEDED_SOIL_TILE = "assets/tiles/settlement/seeded_0.png"
SEED_ITEM_NAME = "Spinach Seeds"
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
DAY_LENGTH_SECONDS = 120.0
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
        self.camera_x = 0
        self.camera_y = 0

        self.world = load_world()
        self.tile_images = {}
        self.tree = Tree()
        self.practice_dummy = PracticeDummy()
        self.fence = Fence()
        self.house = House()
        self.house_alpha = {}
        self.scene = "outdoor"
        self.outdoor_world = self.world
        self.interior = HouseInterior()
        self.interior_anchor = None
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
        self.plant_target = None
        self.plant_cooldown = 0.0
        self.chest_pending = False
        # Tilled tiles are runtime state only; world.json is never rewritten.
        self.tilled_tiles = set()
        # Tilled tiles that have spinach seeds sown in them.
        self.seeded_tiles = set()
        # Full-screen black veil used to smooth the outdoor/interior swap.
        self.scene_fade_alpha = 0.0
        self.scene_fade_elapsed = 0.0
        self.fade_surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.fade_surface.fill((0, 0, 0))

        # Day / night cycle and calendar state.
        self.day_length = DAY_LENGTH_SECONDS
        # The first day begins at 7:00 AM instead of midnight.
        self.world_time = DAY_LENGTH_SECONDS * 7.0 / 24.0
        self._sync_time_state()
        self.hud.time_info = self._time_info_dict()

    def add_hud_message(self, text):
        hud = getattr(self, "hud", None)
        if hud is not None:
            hud.add_message(text)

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

    def camera_limits(self):
        return (
            max(0, WORLD_PIXEL_WIDTH - WINDOW_WIDTH),
            max(0, WORLD_PIXEL_HEIGHT - WINDOW_HEIGHT),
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
        self.camera_x, self.camera_y = self.clamp_camera(
            player_x - WINDOW_WIDTH / 2,
            player_y - WINDOW_HEIGHT / 2,
        )

    def screen_to_world(self, position):
        """Convert window coordinates into world-surface coordinates."""
        return (
            position[0] + getattr(self, "camera_x", 0),
            position[1] + getattr(self, "camera_y", 0),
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

    def seeds_ready(self):
        hud = getattr(self, "hud", None)
        if hud is None:
            return False
        item = hud.selected_item()
        return item is not None and item.get("name") == SEED_ITEM_NAME

    def is_seedable(self, grid_x, grid_y):
        """Only already-tilled soil that has no seeds yet can be sown."""
        if getattr(self, "scene", "outdoor") != "outdoor":
            return False
        if not self.is_inside_grid(grid_x, grid_y):
            return False
        if (grid_x, grid_y) not in self.tilled_tiles:
            return False
        return (grid_x, grid_y) not in self.seeded_tiles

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
            or self.attack_target is not None
            or destination is None
            or destination == self.mouse_destination
        ):
            return
        self.mouse_destination = destination
        self.move_player_to(destination)

    def footprint_blocked_tiles(self):
        """Tiles covered by multi-tile objects such as the cottage."""
        blocked = getattr(self, "_footprint_blocked_tiles", None)
        if blocked is not None:
            return blocked
        blocked = set()
        for grid_y, row in enumerate(self.world["tiles"]):
            for grid_x, tile in enumerate(row):
                if tile.get("object") in HOUSE_VARIANTS:
                    blocked.update(collision_tiles(grid_x, grid_y))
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
                if tile.get("object") in HOUSE_VARIANTS:
                    doors[house_door_tile(grid_x, grid_y)] = (grid_x, grid_y)
        self._house_doors = doors
        return doors

    def hovered_interactable(self):
        """True while the mouse points at a doorway or chest the player can use."""
        if self.hover_tile is None:
            return False
        if getattr(self, "scene", "outdoor") == "interior":
            if self.hover_tile == self.interior.door_tile:
                return True
            return self.pick_interior_chest(
                self.screen_to_world(pygame.mouse.get_pos())
            )
        return self.hover_tile in self.outdoor_house_doors()

    def pick_interior_chest(self, position):
        """True while the mouse rests on the cottage chest's sprite."""
        if getattr(self, "scene", "outdoor") != "interior":
            return False
        rect = self.interior.chest_rect()
        return rect is not None and rect.collidepoint(position)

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

    def is_blocked(self, grid_x, grid_y):
        if getattr(self, "scene", "outdoor") == "interior":
            return self.interior.is_blocked(grid_x, grid_y)
        # The cottage doorway is the one walkable tile of its footprint.
        if (grid_x, grid_y) in self.outdoor_house_doors():
            return False
        tile = self.world["tiles"][grid_y][grid_x]
        world_object = tile.get("object")
        # The player's tent can be walked into; its roof fades while inside.
        blocks = world_object is not None and world_object != PLAYER_TENT_OBJECT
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
        self.hover_tile = None
        self._footprint_blocked_tiles = None
        self.house_alpha.clear()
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

    def enter_house(self, anchor):
        self.scene = "interior"
        self.interior_anchor = anchor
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
        self.scene = "outdoor"
        self.world = self.outdoor_world
        self.reset_scene(house_door_exit_tile(*anchor))
        self.begin_scene_fade()
        self._sync_time_state()
        self.add_hud_message("You step back outside.")

    def update_scene_transitions(self):
        player_tile = (round(self.player.x), round(self.player.y))
        if self.scene == "outdoor":
            anchor = self.outdoor_house_doors().get(player_tile)
            if anchor is not None:
                self.enter_house(anchor)
        elif player_tile == self.interior.door_tile:
            self.exit_house()

    def house_target_alpha(self, grid_x, grid_y):
        """Opacity this cottage needs to keep the player visible."""
        house_rect = self.house.get_rect(self.tile_center(grid_x, grid_y))
        player_rect = self.player.get_rect(
            self.tile_center(self.player.x, self.player.y)
        )
        if not house_rect.colliderect(player_rect):
            return 255.0
        # Only fade when the player stands behind the cottage's front corner;
        # in front of it they already draw over the walls.
        front_depth = (
            grid_x
            + HOUSE_FOOTPRINT[0]
            - 1
            + grid_y
            + HOUSE_FOOTPRINT[1]
            - 1
        )
        if self.player.x + self.player.y >= front_depth:
            return 255.0
        return HOUSE_OCCLUDED_ALPHA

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

    def update_seed(self, delta_seconds):
        self.plant_cooldown = max(0.0, self.plant_cooldown - delta_seconds)
        if self.plant_target is None:
            return
        grid_x, grid_y = self.plant_target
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
        self.seeded_tiles.add((grid_x, grid_y))
        self.add_hud_message("You sow spinach seeds.")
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
        center = (GRID_WIDTH // 2, GRID_HEIGHT // 2)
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
                    and self.hoe_ready()
                    and self.is_tillable(*destination)
                ):
                    self.start_till(destination)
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
        hud = getattr(self, "hud", None)
        if hud is not None:
            hud.update(delta_seconds)
            if hud.is_modal():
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
        self.update_mouse_move(follow_tile)
        if (
            self.player.move_target is None
            and not self.move_path
            and self.held_movement_keys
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
        self.update_attack(delta_seconds)
        self.update_till(delta_seconds)
        self.update_seed(delta_seconds)
        self.update_scene_transitions()
        self.update_scene_fade(delta_seconds)
        self.update_house_fades(delta_seconds)
        self.center_camera_on_player()

    def draw_night_overlay(self):
        """Darken the screen at night, leaving a lit circle around the player."""
        center_x, center_y = self.tile_center(self.player.x, self.player.y)
        screen_cx = int(center_x - self.camera_x)
        screen_cy = int(center_y - self.camera_y)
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
        radius = int(float(self.vision_radius))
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

    def draw_grid(self):
        surface = self.world_surface
        surface.fill("#111012")
        for depth in range(GRID_WIDTH + GRID_HEIGHT - 1):
            for grid_y in range(GRID_HEIGHT):
                grid_x = depth - grid_y
                if not self.is_inside_grid(grid_x, grid_y):
                    continue
                center_x, center_y = self.tile_center(grid_x, grid_y)
                points = [
                    (center_x, center_y - HALF_TILE_HEIGHT),
                    (center_x + HALF_TILE_WIDTH, center_y),
                    (center_x, center_y + HALF_TILE_HEIGHT),
                    (center_x - HALF_TILE_WIDTH, center_y),
                ]
                tile = self.world["tiles"][grid_y][grid_x]
                tilled = (grid_x, grid_y) in self.tilled_tiles
                if tile["ground"] is None:
                    pygame.draw.polygon(surface, "#171618", points)
                else:
                    if (grid_x, grid_y) in self.seeded_tiles:
                        ground_reference = SEEDED_SOIL_TILE
                    elif tilled:
                        ground_reference = TILLED_SOIL_TILE
                    else:
                        ground_reference = tile["ground"]
                    ground = self.get_tile_image(ground_reference)
                    surface.blit(
                        ground,
                        ground.get_rect(center=(center_x, center_y)),
                    )
                if tile["overlay"] is not None and not tilled:
                    overlay = self.get_tile_image(tile["overlay"])
                    surface.blit(
                        overlay,
                        overlay.get_rect(center=(center_x, center_y)),
                    )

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
                            (),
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
        deferred_houses = []
        deferred_fences = []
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
                self.tree.draw(surface, ground_position)
            elif drawable_type == "practice_dummy":
                self.practice_dummy.draw(surface, ground_position)
            elif drawable_type in FENCE_VARIANTS:
                self.fence.draw(
                    surface,
                    ground_position,
                    variant=drawable_type,
                )
                if self.fence_occludes_player(anchor, ground_position):
                    deferred_fences.append(
                        (ground_position, drawable_type)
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
        if self.scene == "interior":
            self.interior.draw_furnishings(
                surface,
                (self.player.x, self.player.y),
                before_player=True,
            )
        self.player.draw(
            surface,
            self.tile_center(self.player.x, self.player.y),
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
        for ground_position, variant in deferred_fences:
            self.fence.draw(
                surface,
                ground_position,
                variant=variant,
            )
        self.screen.blit(
            surface,
            (0, 0),
            pygame.Rect(
                self.camera_x,
                self.camera_y,
                WINDOW_WIDTH,
                WINDOW_HEIGHT,
            ),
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
        if self.hovered_interactable():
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
