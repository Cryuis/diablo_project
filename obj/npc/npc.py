"""Town NPC that wanders the square and goes home at night.

Town NPC using the 8-direction ``npc_diagonal.png`` sprite sheet.

The sheet is 8 columns x 8 rows: eight animation frames for each of the
eight visual directions.  Rows were checked against the supplied artwork:
    0 = front, 1 = front-right, 2 = right profile, 3 = back-right,
    4 = back, 5 = back-left, 6 = left profile, 7 = front-left.

The image is 1344 x 756, so row boundaries are calculated proportionally
(94 or 95 pixels high) rather than assuming an integer cell height.
"""

import math
import random
from pathlib import Path

import pygame


NPC_IMAGE_PATH = Path(__file__).resolve().parents[2] / "assets/char/npc/npc_diagonal.png"
# The sprite sheet is an 8 x 8 grid (8 frames, 8 direction rows).  Cell size is
# derived from the loaded sheet in ``__init__`` so the subsurface rects always
# line up with the artwork (npc_diagonal.png is 1344 x 756).
NPC_FRAME_COUNT = 8
NPC_FRAME_DURATION = 1.0 / 8.0
# Target sprite height so the NPC stands the same height as the player.  The
# player's walk sprite cell is 96 x 96 but its figure is only ~65 px tall
# (the rest is padding); the NPC's source figure is ~86 px tall in a ~94 px
# cell.  Scaling the NPC cell so its figure height equals the player's figure
# height (~65) makes them stand at the same height on the ground.
#   npc cell height = 94 * (65 / 86) ≈ 71 px, width scales proportionally (~127 px)
NPC_TARGET_HEIGHT = 71
NPC_DIRECTION_COUNT = 8
NPC_DIRECTIONS = ("east", "northeast", "north", "northwest",
                  "west", "southwest", "south", "southeast")
# Direction index order is E, NE, N, NW, W, SW, S, SE.
# The supplied sprite rows run front, front-right, right, back-right,
# back, back-left, left, front-left.  Convert direction index to sprite row.
NPC_ROW_FOR_DIRECTION = (2, 3, 4, 5, 6, 7, 0, 1)
NPC_HOME_TILE = (48, 27)
NPC_WALK_SPEED = 50.0
# Distance-based walk cycle, mirroring the player's animation: the walk frame
# advances by how far the NPC has actually moved on screen (not by a timer), so
# the feet stay in sync with the ground. One full 8-frame step cycle covers this
# many screen pixels. Lower = quicker steps; raise it to lengthen the stride.
# Match the player's walk-cycle timing (0.52s per cycle) so the legs don't
# spin faster than the body moves forward (which looks like moonwalking).
# 0.52s * 50 speed ≈ 26px per cycle.
NPC_WALK_CYCLE_DISTANCE = 26.0
NPC_FRAME_DISTANCE = NPC_WALK_CYCLE_DISTANCE / NPC_FRAME_COUNT
# Screen projection for one grid tile (HALF_TILE_WIDTH, HALF_TILE_HEIGHT), the
# same isometric projection the player uses to measure movement distance.
NPC_SCREEN_TILE_WIDTH = 25
NPC_SCREEN_TILE_HEIGHT = 12
NPC_FADE_SPEED = 200.0
# Keep the NPC on foot: it walks, never runs.
NPC_RUN_SPEED = NPC_WALK_SPEED
# Minimum grid distance the NPC keeps from the player so it never walks into or
# gets stuck on the player.
NPC_PLAYER_MIN_DIST = 2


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
        sheet = pygame.image.load(str(NPC_IMAGE_PATH))
        if pygame.display.get_surface() is not None:
            sheet = sheet.convert_alpha()

        # The supplied diagonal sheet has 8 frames across and 8 direction rows.
        # Use proportional boundaries because 756 / 8 = 94.5 pixels; this
        # safely alternates 94- and 95-pixel rows without dropping pixels.
        sheet_w, sheet_h = sheet.get_width(), sheet.get_height()
        # Scale each frame so the NPC stands the same height as the player.
        # Width scales proportionally to keep the natural aspect ratio.
        target_h = NPC_TARGET_HEIGHT
        self.direction_frames = []
        for row in range(NPC_DIRECTION_COUNT):
            row_frames = []
            top = round(row * sheet_h / NPC_DIRECTION_COUNT)
            bottom = round((row + 1) * sheet_h / NPC_DIRECTION_COUNT)
            for frame_index in range(NPC_FRAME_COUNT):
                left = round(frame_index * sheet_w / NPC_FRAME_COUNT)
                right = round((frame_index + 1) * sheet_w / NPC_FRAME_COUNT)
                rect = pygame.Rect(left, top, right - left, bottom - top)
                frame = sheet.subsurface(rect).copy()
                if pygame.display.get_surface() is not None:
                    frame = frame.convert_alpha()
                if frame.get_height() != target_h:
                    new_w = max(1, round(frame.get_width() * target_h / frame.get_height()))
                    frame = pygame.transform.scale(frame, (new_w, target_h))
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
        self.direction_row = NPC_ROW_FOR_DIRECTION[self.direction_index]
        self.row = self.direction_row
        self.direction = NPC_DIRECTIONS[self.direction_index]
        self.facing = self.direction

        self.frame_index = 0
        self.animation_frame = 0
        self.current_frame = 0
        self.animation_timer = 0.0
        self.animation_elapsed = 0.0
        self.animation_time = 0.0
        # Distance-based walk cycle (like the player): total screen pixels the
        # NPC has moved, wrapped into one walk cycle to pick the walk frame.
        self.animation_distance = 0.0
        self.is_walking = False
        self.walking = False
        # Idle holds the first frame of the current facing row, with a gentle
        # breathing bob so the NPC does not look frozen while standing.
        self.idle_frame = 0
        self.idle_timer = 0.0
        self.idle_time = 0.0
        self._last_direction_index = self.direction_index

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
        # direction_index identifies a screen-facing direction; direction_row
        # is the corresponding visual row in the eight-row sprite sheet.
        index = max(0, min(NPC_DIRECTION_COUNT - 1, int(index)))
        # Restart the walk cycle whenever the facing direction changes so the
        # NPC never appears frozen mid-stride in its new pose.  Reset both the
        # frame index and the accumulated walk distance (distance-based cycle)
        # so the new direction starts cleanly from frame 0.
        if index != getattr(self, "direction_index", None):
            self.frame_index = 0
            self.animation_timer = 0.0
            self.animation_distance = 0.0
        self.direction_index = index
        self.direction_row = NPC_ROW_FOR_DIRECTION[index]
        self.row = self.direction_row
        if index < len(NPC_DIRECTIONS):
            self.direction = NPC_DIRECTIONS[index]
        else:
            self.direction = str(index)
        self.facing = self.direction

    @staticmethod
    def _direction_index_for_delta(dx, dy):
        """Return the closest of eight directions after isometric projection.

        NPC path coordinates are grid coordinates. Convert their delta to
        screen-space first, then select the nearest 45-degree facing. This
        makes diagonal sprite rows match the direction the NPC visibly travels.
        """
        try:
            dx = float(dx)
            dy = float(dy)
        except (TypeError, ValueError):
            return None

        if dx == 0 and dy == 0:
            return None

        screen_dx = (dx - dy) * NPC_SCREEN_TILE_WIDTH
        screen_dy = (dx + dy) * NPC_SCREEN_TILE_HEIGHT

        # atan2 uses positive Y downward on screen; negate Y so the index order
        # remains E, NE, N, NW, W, SW, S, SE.
        angle = math.atan2(-screen_dy, screen_dx)
        return int(round(angle / (math.pi / 4.0))) % NPC_DIRECTION_COUNT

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

    def _start_next_step(self, game=None):
        if not self.move_path:
            self.move_target = None
            return
        destination = self.move_path.pop(0)
        # Don't walk into the player: if the player is on (or right next to)
        # the next tile, stop here and pick a new destination later instead of
        # getting stuck.
        if game is not None and self._is_too_close_to_player(game, *destination):
            self.move_target = None
            self.move_path = []
            self.state = "idle"
            self.idle_timer = random.uniform(2.0, 6.0)
            return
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
        # Never walk onto the player's tile or right next to the player.
        if self._is_too_close_to_player(game, *destination):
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
        self._start_next_step(game)
        self.idle_frame = 0
        self.idle_timer = 0.0
        self.state = "walking"
        return True

    def _random_destination(self, game):
        for _ in range(100):
            x = random.randint(40, 60)
            y = random.randint(20, 42)
            if (
                game.is_inside_grid(x, y)
                and not game.is_blocked(x, y)
                and not self._is_too_close_to_player(game, x, y)
            ):
                return (x, y)
        return None

    def _is_too_close_to_player(self, game, x, y):
        """True if grid tile (x, y) is the player's tile or within
        NPC_PLAYER_MIN_DIST of the player."""
        player = getattr(game, "player", None)
        if player is None:
            return False
        px, py = round(player.x), round(player.y)
        if (x, y) == (px, py):
            return True
        return abs(x - px) + abs(y - py) <= NPC_PLAYER_MIN_DIST

    def _advance_walk(self, distance):
        """Advance the walk cycle by screen distance moved.

        This mirrors the player's ``PlayerAnimation.advance``: instead of a
        timer, the walk frame is a function of how far the NPC has physically
        travelled, so the feet stay planted on the ground.
        """
        if not hasattr(self, "animation_distance"):
            self.animation_distance = 0.0
        self.animation_distance = (
            self.animation_distance + distance
        ) % NPC_WALK_CYCLE_DISTANCE
        self.frame_index = (
            int(self.animation_distance / NPC_FRAME_DISTANCE) % NPC_FRAME_COUNT
        )
        self.animation_frame = self.frame_index
        self.current_frame = self.frame_index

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
        # Clamp the facing index, then resolve its visual sprite row.
        index = max(0, min(NPC_DIRECTION_COUNT - 1, index))
        self.direction_index = index
        row = NPC_ROW_FOR_DIRECTION[index]
        frames = rows[row]
        if not frames:
            return

        if walking:
            # The walk frame is driven by distance traveled (set by
            # _advance_walk in the movement update), exactly like the player's
            # animation, so the feet stay in sync with the ground. Here we just
            # display the current frame for the current facing.
            self.image = frames[self.frame_index % len(frames)]
        else:
            # Standing still: hold the first frame of the facing row (clean
            # idle stand) instead of freezing mid-walk-cycle. idle_time keeps
            # ticking so draw() can add a subtle breathing bob. Reset the walk
            # distance so the next walk starts fresh from frame 0 (the player
            # does the same in its stop()).
            self.animation_timer = 0.0
            self.animation_elapsed = 0.0
            self.animation_time = 0.0
            self.animation_distance = 0.0
            self.frame_index = 0
            self.animation_frame = 0
            self.current_frame = 0
            self.idle_frame = 0
            self.idle_time += delta_seconds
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
            # Measure how far the NPC moves on screen this frame (the same
            # isometric projection the player uses) and feed it to the
            # distance-based walk cycle so the animation tracks the movement.
            prev_screen_x = (self.x - self.y) * NPC_SCREEN_TILE_WIDTH
            prev_screen_y = (self.x + self.y) * NPC_SCREEN_TILE_HEIGHT
            self.x = self.move_start[0] + (
                self.move_target[0] - self.move_start[0]
            ) * progress
            self.y = self.move_start[1] + (
                self.move_target[1] - self.move_start[1]
            ) * progress
            curr_screen_x = (self.x - self.y) * NPC_SCREEN_TILE_WIDTH
            curr_screen_y = (self.x + self.y) * NPC_SCREEN_TILE_HEIGHT
            self._advance_walk(
                math.hypot(
                    curr_screen_x - prev_screen_x,
                    curr_screen_y - prev_screen_y,
                )
            )
            if progress >= 1.0:
                self.x, self.y = self.move_target
                self.move_target = None
                if self.move_path:
                    self._start_next_step(game)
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
        # Gentle breathing bob while standing still so the NPC does not look
        # frozen; no offset while walking (the walk cycle already moves it).
        offset_y = 0
        if not self.is_walking and not self.walking:
            offset_y = round(math.sin(self.idle_time * 2.2) * 1.4)
        rect = image.get_rect(
            midbottom=(
                round(ground_position[0]),
                round(ground_position[1]) + offset_y,
            )
        )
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
