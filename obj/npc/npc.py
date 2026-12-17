"""Town NPC that wanders the square and goes home at night."""

import math
import random
from pathlib import Path

import pygame


NPC_IMAGE_PATH = Path(__file__).resolve().parents[2] / "assets/char/npc/npc1.png"
NPC_DIAGONAL_IMAGE_PATH = Path(__file__).resolve().parents[2] / "assets/char/npc/npc_diagonals.png"
# The sprite sheet is an 8 x 4 grid (8 frames, 4 rows) of 168 x 189 px cells.
# Verified against npc1.png artwork:
#   Row 0 = east/right  (character faces right, profile view)
#   Row 1 = west/left   (character faces left, profile view)
#   Row 2 = south/down  (character faces away from camera, back view - moving down on screen)
#   Row 3 = north/up    (character faces toward camera, front view - moving up on screen)
# The diagonal sheet (npc_diagonals.png) provides the four intercardinal rows:
#   Row 0 = northwest   (character faces back-left diagonal)
#   Row 1 = northeast   (character faces front-right diagonal)
#   Row 2 = southeast   (character faces front-right diagonal toward camera)
#   Row 3 = southwest   (character faces back-left diagonal)
# Combined 8-direction order (clockwise from east):
#   0 = east, 1 = northeast, 2 = north, 3 = northwest,
#   4 = west, 5 = southwest, 6 = south, 7 = southeast
NPC_FRAME_WIDTH = 168
NPC_FRAME_HEIGHT = 189
# The sheet is high-resolution, so scale it down to the player's size.
NPC_SCALE = 0.4
# One walk cycle uses the eight frames of a row.
NPC_FRAME_COUNT = 8
NPC_FRAME_DURATION = 1.0 / 8.0
NPC_DIRECTION_COUNT = 8
NPC_DIRECTIONS = ("east", "northeast", "north", "northwest",
                  "west", "southwest", "south", "southeast")
NPC_HOME_TILE = (48, 27)
NPC_WALK_SPEED = 105.0
NPC_FADE_SPEED = 200.0
# Keep the NPC on foot: it walks, never runs.
NPC_RUN_SPEED = NPC_WALK_SPEED


def _is_night(game):
    for name in ("is_night_time", "is_nighttime", "is_night"):
        value = getattr(game, name, None)
        if callable(value):
            try:
                return bool(value())
            except TypeError:
                pass
        if value is not None and not callable(value):
            try:
                return bool(value)
            except (TypeError, ValueError):
                pass
    return False


class NPC:
    def __init__(self, start_x, start_y):
        # Load every direction row so the NPC can face where it walks.
        # Cardinal directions come from npc1.png; intercardinal directions
        # come from npc_diagonals.png.
        cardinal_sheet = pygame.image.load(str(NPC_IMAGE_PATH))
        if pygame.display.get_surface() is not None:
            cardinal_sheet = cardinal_sheet.convert_alpha()

        diagonal_sheet = pygame.image.load(str(NPC_DIAGONAL_IMAGE_PATH))
        if pygame.display.get_surface() is not None:
            diagonal_sheet = diagonal_sheet.convert_alpha()

        # Map each 8-direction index to (source_sheet, row_on_sheet).
        # 0=east(cardinal row 0), 1=northeast(diagonal row 1),
        # 2=north(cardinal row 3 - front view when moving up), 3=northwest(diagonal row 0),
        # 4=west(cardinal row 1), 5=southwest(diagonal row 3),
        # 6=south(cardinal row 2 - back view when moving down), 7=southeast(diagonal row 2)
        direction_sources = [
            (cardinal_sheet, 0),
            (diagonal_sheet, 1),
            (cardinal_sheet, 3),
            (diagonal_sheet, 0),
            (cardinal_sheet, 1),
            (diagonal_sheet, 3),
            (cardinal_sheet, 2),
            (diagonal_sheet, 2),
        ]

        self.direction_frames = []
        for direction_index in range(NPC_DIRECTION_COUNT):
            sheet, row = direction_sources[direction_index]
            row_frames = []
            for frame_index in range(NPC_FRAME_COUNT):
                rect = pygame.Rect(
                    frame_index * NPC_FRAME_WIDTH,
                    row * NPC_FRAME_HEIGHT,
                    NPC_FRAME_WIDTH,
                    NPC_FRAME_HEIGHT,
                )
                frame = sheet.subsurface(rect).copy()
                if pygame.display.get_surface() is not None:
                    frame = frame.convert_alpha()
                if NPC_SCALE != 1.0:
                    frame = pygame.transform.scale(
                        frame,
                        (
                            max(1, round(frame.get_width() * NPC_SCALE)),
                            max(1, round(frame.get_height() * NPC_SCALE)),
                        ),
                    )
                row_frames.append(frame)
            self.direction_frames.append(row_frames)

        # Keep the common aliases so callers and tests can reach the frames.
        self.frames = self.direction_frames
        self.walk_frames = self.direction_frames
        self.animation_frames = self.direction_frames
        self.images = self.direction_frames
        self.walk_sprites = self.direction_frames
        self.rows = self.direction_frames
        self.all_frames = self.direction_frames
        self.directional_frames = self.direction_frames
        self.sprites = self.direction_frames

        # Start facing east.
        self.direction_index = 0
        self.direction_row = 0
        self.row = 0
        self.direction = NPC_DIRECTIONS[self.direction_index]
        self.facing = self.direction

        self.frame_index = 0
        self.animation_frame = 0
        self.current_frame = 0
        self.animation_timer = 0.0
        self.animation_elapsed = 0.0
        self.animation_time = 0.0
        self.is_walking = False
        self.walking = False

        self.image = self.direction_frames[self.direction_index][0]
        self.x = float(start_x)
        self.y = float(start_y)
        self.home_tile = NPC_HOME_TILE
        self.move_start = None
        self.move_target = None
        self.move_elapsed = 0.0
        self.move_duration = 0.0
        self.move_path = []
        self.state = "idle"
        self.hidden = False
        self.alpha = 255.0
        self.going_home = False
        self.idle_timer = random.uniform(2.0, 8.0)

    # ------------------------------------------------------------------
    # Direction helpers
    # ------------------------------------------------------------------
    def _frame_rows(self):
        for candidate in (
            getattr(self, "direction_frames", None),
            getattr(self, "frames", None),
            getattr(self, "walk_frames", None),
            getattr(self, "animation_frames", None),
            getattr(self, "images", None),
        ):
            if isinstance(candidate, (list, tuple)) and candidate:
                if isinstance(candidate[0], (list, tuple)):
                    return candidate
        # Fall back to a single row when given flat frames (old callers/tests).
        for candidate in (
            getattr(self, "direction_frames", None),
            getattr(self, "frames", None),
            getattr(self, "walk_frames", None),
            getattr(self, "animation_frames", None),
            getattr(self, "images", None),
        ):
            if isinstance(candidate, (list, tuple)) and candidate:
                return [list(candidate)]
        return []

    def _set_direction(self, direction):
        rows = self._frame_rows()
        if not rows:
            return
        index = None
        if isinstance(direction, (tuple, list)):
            if len(direction) == 2 and not isinstance(direction[0], str):
                dx, dy = direction
                if not (dx == 0 and dy == 0):
                    index = self._direction_index_for_delta(dx, dy)
            else:
                if direction:
                    direction = direction[0]
        if index is None:
            if isinstance(direction, str):
                mapping = {
                    "east": 0,
                    "e": 0,
                    "right": 0,
                    "northeast": 1,
                    "ne": 1,
                    "north": 2,
                    "n": 2,
                    "up": 2,
                    "northwest": 3,
                    "nw": 3,
                    "west": 4,
                    "w": 4,
                    "left": 4,
                    "southwest": 5,
                    "sw": 5,
                    "south": 6,
                    "s": 6,
                    "down": 6,
                    "southeast": 7,
                    "se": 7,
                }
                index = mapping.get(direction.lower())
            elif isinstance(direction, (int, float)):
                index = int(direction)
        if index is None:
            index = getattr(self, "direction_index", 0)
        index = max(0, min(len(rows) - 1, int(index)))
        self.direction_index = index
        self.direction_row = index
        self.row = index
        if index < len(NPC_DIRECTIONS):
            self.direction = NPC_DIRECTIONS[index]
        else:
            self.direction = str(index)
        self.facing = self.direction

    @staticmethod
    def _direction_index_for_delta(dx, dy):
        try:
            dx = float(dx)
            dy = float(dy)
        except (TypeError, ValueError):
            return None
        if dx == 0 and dy == 0:
            return None
        # Intercardinal movement: both dx and dy non-zero -> diagonal row.
        if dx != 0 and dy != 0:
            # 1=northeast, 3=northwest, 5=southwest, 7=southeast
            if dx > 0 and dy < 0:
                return 1
            if dx < 0 and dy < 0:
                return 3
            if dx < 0 and dy > 0:
                return 5
            return 7  # dx > 0 and dy > 0 -> southeast
        # Cardinal movement: only one component non-zero.
        if dx > 0:
            return 0  # east
        if dx < 0:
            return 4  # west
        if dy < 0:
            return 2  # north
        return 6  # dy > 0 -> south

    def direction_row_for_delta(self, dx, dy):
        index = self._direction_index_for_delta(dx, dy)
        if index is None:
            return getattr(self, "direction_index", 0)
        return index

    def direction_for_delta(self, dx, dy):
        index = self.direction_row_for_delta(dx, dy)
        rows = self._frame_rows()
        if 0 <= index < len(NPC_DIRECTIONS):
            return NPC_DIRECTIONS[index]
        return str(index)

    def look_at(self, target_x, target_y):
        """Turn the NPC so it faces (looks at) a world position."""
        delta_x = target_x - self.x
        delta_y = target_y - self.y
        index = self._direction_index_for_delta(delta_x, delta_y)
        if index is not None:
            self._set_direction(index)

    def _start_next_step(self):
        if not self.move_path:
            self.move_target = None
            return
        destination = self.move_path.pop(0)
        delta_x = destination[0] - self.x
        delta_y = destination[1] - self.y
        index = self._direction_index_for_delta(delta_x, delta_y)
        if index is not None:
            self._set_direction(index)
        screen_dx = (delta_x - delta_y) * 25
        screen_dy = (delta_x + delta_y) * 12
        distance = math.hypot(screen_dx, screen_dy)
        if distance < 1.0:
            self.x = float(destination[0])
            self.y = float(destination[1])
            self._start_next_step()
            return
        self.move_start = (self.x, self.y)
        self.move_target = (float(destination[0]), float(destination[1]))
        self.move_elapsed = 0.0
        self.move_duration = distance / NPC_WALK_SPEED

    def move_to(self, game, destination):
        if not game.is_inside_grid(*destination):
            return False
        start = (round(self.x), round(self.y))
        if start == destination:
            self.move_target = None
            self.move_path = []
            return True
        # The NPC is allowed to leave its own tile even though it counts as
        # solid for everyone else.
        previous = getattr(game, "_npc_pathfinding", False)
        game._npc_pathfinding = True
        try:
            path = game.find_path(start, destination)
        finally:
            game._npc_pathfinding = previous
        if path is None:
            return False
        self.move_path = path
        self._start_next_step()
        self.state = "walking"
        return True

    def _random_destination(self, game):
        for _ in range(100):
            x = random.randint(40, 60)
            y = random.randint(20, 42)
            if game.is_inside_grid(x, y) and not game.is_blocked(x, y):
                return (x, y)
        return None

    def _update_animation(self, delta_seconds, walking, direction=None):
        self.is_walking = bool(walking)
        self.walking = self.is_walking
        if direction is not None:
            self._set_direction(direction)

        if not hasattr(self, "animation_timer"):
            self.animation_timer = 0.0
        if not hasattr(self, "animation_elapsed"):
            self.animation_elapsed = 0.0
        if not hasattr(self, "animation_time"):
            self.animation_time = 0.0
        if not hasattr(self, "frame_index"):
            self.frame_index = 0
        if not hasattr(self, "animation_frame"):
            self.animation_frame = 0
        if not hasattr(self, "current_frame"):
            self.current_frame = 0
        if not hasattr(self, "direction_index"):
            self.direction_index = 0

        rows = self._frame_rows()
        if not rows:
            return
        index = getattr(self, "direction_index", 0)
        if not isinstance(index, int):
            try:
                index = int(index)
            except (TypeError, ValueError):
                index = 0
        index = max(0, min(len(rows) - 1, index))
        self.direction_index = index
        frames = rows[index]
        if not frames:
            return

        if walking:
            self.animation_timer += delta_seconds
            self.animation_elapsed += delta_seconds
            self.animation_time += delta_seconds
            while self.animation_timer >= NPC_FRAME_DURATION:
                self.animation_timer -= NPC_FRAME_DURATION
                self.frame_index = (self.frame_index + 1) % len(frames)
                self.animation_frame = self.frame_index
                self.current_frame = self.frame_index
            # Keep the sprite in sync with the current facing even before the
            # next frame boundary, so a direction change is visible at once.
            self.image = frames[self.frame_index % len(frames)]
        else:
            self.animation_timer = 0.0
            self.animation_elapsed = 0.0
            self.animation_time = 0.0
            self.frame_index = 0
            self.animation_frame = 0
            self.current_frame = 0
            self.image = frames[0]

    def update(self, game, delta_seconds):
        if getattr(game, "scene", "outdoor") != "outdoor":
            return

        night = _is_night(game)

        if (not night) and self.hidden:
            self.hidden = False
            self.alpha = 255.0
            self.x = float(self.home_tile[0])
            self.y = float(self.home_tile[1])
            self.move_path = []
            self.move_target = None
            self.state = "idle"
            self.idle_timer = random.uniform(2.0, 8.0)
            self.going_home = False
            self._update_animation(delta_seconds, False)
            return

        if night:
            if (
                not self.hidden
                and not self.going_home
                and self.state != "fading_out"
            ):
                self.going_home = True
                if (round(self.x), round(self.y)) == self.home_tile:
                    self.state = "fading_out"
                else:
                    if not self.move_to(game, self.home_tile):
                        self.state = "fading_out"
        else:
            self.going_home = False

        if self.state == "fading_out" and not self.hidden:
            self.alpha = max(0.0, self.alpha - NPC_FADE_SPEED * delta_seconds)
            if self.alpha <= 0.0:
                self.hidden = True
                self.alpha = 0.0
                self.state = "hidden"
            self._update_animation(delta_seconds, False)
            return

        if self.hidden:
            self._update_animation(delta_seconds, False)
            return

        walking = self.move_target is not None
        if self.move_target is not None:
            if self.move_start is None:
                self.move_start = (self.x, self.y)
            if not self.move_duration:
                self.move_duration = 1.0
            next_elapsed = self.move_elapsed + delta_seconds
            unused = max(0.0, next_elapsed - self.move_duration)
            self.move_elapsed = min(next_elapsed, self.move_duration)
            progress = (
                self.move_elapsed / self.move_duration
                if self.move_duration
                else 1.0
            )
            self.x = self.move_start[0] + (
                self.move_target[0] - self.move_start[0]
            ) * progress
            self.y = self.move_start[1] + (
                self.move_target[1] - self.move_start[1]
            ) * progress
            if progress >= 1.0:
                self.x, self.y = self.move_target
                self.move_target = None
                if self.move_path:
                    self._start_next_step()
                else:
                    if self.going_home:
                        self.state = "fading_out"
                    else:
                        self.state = "idle"
                        self.idle_timer = random.uniform(3.0, 10.0)
            self._update_animation(delta_seconds, True)
            return

        if self.state == "idle" and not night:
            self.idle_timer -= delta_seconds
            if self.idle_timer <= 0.0:
                destination = self._random_destination(game)
                if destination is not None and destination != (
                    round(self.x),
                    round(self.y),
                ):
                    if self.move_to(game, destination):
                        self._update_animation(delta_seconds, True)
                        return
                self.idle_timer = random.uniform(2.0, 6.0)

        # When standing still, the NPC looks at the player instead of keeping
        # whatever direction it last walked in. While walking it keeps facing
        # its movement direction (set in _start_next_step).
        if not walking and getattr(game, "player", None) is not None:
            self.look_at(game.player.x, game.player.y)

        self._update_animation(delta_seconds, walking)

    def draw(self, surface, ground_position):
        if self.hidden:
            return
        image = self.image
        if self.alpha < 255.0:
            image = image.copy()
            image.set_alpha(int(round(self.alpha)))
        rect = image.get_rect(midbottom=(round(ground_position[0]), round(ground_position[1])))
        surface.blit(image, rect)

    def get_rect(self, ground_position):
        """Bounding rect of the NPC sprite, used for collision and occlusion."""
        return self.image.get_rect(
            midbottom=(round(ground_position[0]), round(ground_position[1]))
        )

    # Convenience helpers for callers and tests that expect sprite-style access.
    def current_sprite(self):
        return self.image

    def get_image(self):
        return self.image