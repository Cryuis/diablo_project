"""The furnished room behind the cottage door.

The cottage exterior stays in the outdoor world; stepping onto its doorway tile
swaps the active world for this small room. The room's own doorway leads back
outside. Its proportions and doorway side match the exterior cottage: a short
back-right / front-left gable span (9 tiles) and a long back-left / front-right
eave span (13 tiles) with the door centered on the front-right cutaway wall.
"""

import pygame

from obj.interior.barrel import Barrel
from obj.interior.bed import Bed
from obj.interior.chest import Chest
from obj.interior.firewood import Firewood
from obj.interior.hearth import Hearth
from obj.interior.pots import Pots
from obj.interior.stool import Stool
from obj.interior.table import Table
from obj.interior.walls import (
    door_image,
    draw_corner_post,
    draw_cutaway_wall,
    draw_wall,
)
from world_editor.world_data import (
    GRID_HEIGHT,
    GRID_WIDTH,
    HALF_TILE_HEIGHT,
    HALF_TILE_WIDTH,
    new_world,
)


# Clean plank diamonds cropped from the interior sheet by tools/make_interior_tiles.py.
FLOOR_ASSETS = (
    "assets/tiles/settlement/interior_floor_0.png",
    "assets/tiles/settlement/interior_floor_1.png",
)

ROOM_WIDTH = 9
ROOM_HEIGHT = 13
ROOM_ORIGIN = (
    (GRID_WIDTH - ROOM_WIDTH) // 2,
    (GRID_HEIGHT - ROOM_HEIGHT) // 2,
)
# Door centered on the long front-right wall, matching the exterior cottage.
DOOR_LOCAL = (ROOM_WIDTH - 1, ROOM_HEIGHT // 2)
# Two tiles inside the doorway, so arriving lands the player cleanly in the room.
SPAWN_LOCAL = (ROOM_WIDTH - 3, ROOM_HEIGHT // 2)

# Furnishings and the room-local tile their footprint starts on.
# - Back-left wall: Hearth (with chimney reaching the wall top), low Firewood on the floor, and Pots.
# - Back-right wall: Barrel, Chest, and Bed with its headboard against the wall.
# - Center-left: an alchemy table and stool, leaving the doorway path open.
FURNISHING_PLACEMENTS = (
    (Hearth, (0, 3)),
    (Firewood, (0, 5)),
    (Pots, (1, 9)),
    (Barrel, (2, 0)),
    (Chest, (4, 0)),
    (Bed, (6, 0)),
    (Table, (3, 5)),
    (Stool, (4, 6)),
)


def _tile_center(grid_x, grid_y):
    return (
        (grid_x - grid_y) * HALF_TILE_WIDTH + GRID_HEIGHT * HALF_TILE_WIDTH,
        (grid_x + grid_y + 1) * HALF_TILE_HEIGHT,
    )


class HouseInterior:
    """Builds and draws the walk-in room inside the village cottage."""

    def __init__(self):
        self.world = new_world()
        self.border_tiles = set()
        self.blocked_tiles = set()
        self.furnishings = []
        self.wall_panels = []
        self.corner_posts = []
        self.cutaway_walls = []
        self.cutaway_posts = []
        self.door_tile = self.to_world_tile(DOOR_LOCAL)
        self.spawn_tile = self.to_world_tile(SPAWN_LOCAL)
        self._build()
        self.chest_piece = next(
            (piece for piece in self.furnishings if piece["name"] == "chest"),
            None,
        )
        self.station_piece = next(
            (piece for piece in self.furnishings if piece.get("station") == "alchemy"),
            None,
        )
        self.bed_piece = next(
            (piece for piece in self.furnishings if piece["name"] == "bed"),
            None,
        )

    @staticmethod
    def to_world_tile(local_tile):
        return (
            ROOM_ORIGIN[0] + local_tile[0],
            ROOM_ORIGIN[1] + local_tile[1],
        )

    def _build(self):
        for local_y in range(ROOM_HEIGHT):
            for local_x in range(ROOM_WIDTH):
                grid_x, grid_y = self.to_world_tile((local_x, local_y))
                tile = self.world["tiles"][grid_y][grid_x]
                is_weathered = ((local_x * 13 + local_y * 7) % 11) in (2, 7)
                tile["ground"] = FLOOR_ASSETS[1 if is_weathered else 0]
                if (
                    local_x in (0, ROOM_WIDTH - 1)
                    or local_y in (0, ROOM_HEIGHT - 1)
                ):
                    self.border_tiles.add((grid_x, grid_y))
                    self.blocked_tiles.add((grid_x, grid_y))

        for furnishing_class, local_tile in FURNISHING_PLACEMENTS:
            piece = furnishing_class()
            local_x, local_y = local_tile
            width, depth = piece.footprint
            tiles = [
                self.to_world_tile((local_x + offset_x, local_y + offset_y))
                for offset_y in range(depth)
                for offset_x in range(width)
            ]
            self.furnishings.append(
                {
                    "name": piece.sprite,
                    "image": piece.image,
                    "tiles": tiles,
                    "blocks": piece.blocks,
                    "offset": piece.draw_offset,
                    "station": "alchemy" if furnishing_class is Table else None,
                }
            )
            if piece.blocks:
                self.blocked_tiles.update(tiles)

        self._build_walls()

        # The doorway itself stays walkable so the player can step out.
        self.blocked_tiles.discard(self.door_tile)
        self.blocked_tiles.discard(self.spawn_tile)

    def _build_walls(self):
        """Build the far full-height walls, front cutaway sills, and doorway."""
        corner_x, corner_y = _tile_center(*self.to_world_tile((0, 0)))
        top_corner = (corner_x, corner_y - HALF_TILE_HEIGHT)

        right_len = ROOM_WIDTH * HALF_TILE_WIDTH
        left_len = ROOM_HEIGHT * HALF_TILE_WIDTH

        right_corner = (
            top_corner[0] + right_len,
            top_corner[1] + ROOM_WIDTH * HALF_TILE_HEIGHT,
        )
        left_corner = (
            top_corner[0] - left_len,
            top_corner[1] + ROOM_HEIGHT * HALF_TILE_HEIGHT,
        )
        bottom_corner = (
            left_corner[0] + right_len,
            left_corner[1] + ROOM_WIDTH * HALF_TILE_HEIGHT,
        )

        # Back-right (short) and back-left (long) full-height walls.
        self.wall_panels.append(
            {
                "length": right_len,
                "high": top_corner,
                "descending": "right",
                "window_position": 0.44,
            }
        )
        self.wall_panels.append(
            {
                "length": left_len,
                "high": top_corner,
                "descending": "left",
                "window_position": 0.30,
            }
        )
        self.corner_posts = [top_corner, left_corner, right_corner]

        # Door flipped to follow the front-right cutaway wall (descending left),
        # anchored so its jamb bases sit flush on the stone foundation line.
        door_center = _tile_center(*self.door_tile)
        self.door_image = pygame.transform.flip(door_image(), True, False)
        self.door_position = (
            door_center[0] + HALF_TILE_WIDTH // 2,
            door_center[1] + HALF_TILE_HEIGHT + 11,
        )

        # Split the front-right cutaway sill cleanly into the doorway jambs.
        door_gap = self.door_image.get_width() - 18
        door_offset_x = round((DOOR_LOCAL[1] + 0.5) * HALF_TILE_WIDTH)
        upper_seg_len = max(1, door_offset_x - door_gap // 2)
        lower_seg_start_x = door_offset_x + door_gap // 2
        lower_seg_len = max(1, left_len - lower_seg_start_x)

        self.cutaway_walls = [
            {
                "length": right_len,
                "high": left_corner,
                "descending": "right",
            },
            {
                "length": upper_seg_len,
                "high": right_corner,
                "descending": "left",
            },
            {
                "length": lower_seg_len,
                "high": (
                    right_corner[0] - lower_seg_start_x,
                    right_corner[1]
                    + round(
                        lower_seg_start_x
                        * HALF_TILE_HEIGHT
                        / HALF_TILE_WIDTH
                    ),
                ),
                "descending": "left",
            },
        ]
        self.cutaway_posts = [bottom_corner]

    def is_blocked(self, grid_x, grid_y):
        return (grid_x, grid_y) in self.blocked_tiles

    def draw_walls(self, surface):
        """Draw the two far walls and their corner posts."""
        for panel in self.wall_panels:
            draw_wall(
                surface,
                panel["length"],
                panel["high"],
                descending=panel["descending"],
                window_position=panel["window_position"],
            )
        for post_pos in self.corner_posts:
            draw_corner_post(surface, post_pos, cutaway=False)

    def _draw_front_closure(self, surface):
        """Draw the low front cutaway walls and doorway in front of the room."""
        for seg in self.cutaway_walls:
            draw_cutaway_wall(
                surface,
                seg["length"],
                seg["high"],
                descending=seg["descending"],
            )
        for post_pos in self.cutaway_posts:
            draw_corner_post(surface, post_pos, cutaway=True)
        surface.blit(
            self.door_image,
            self.door_image.get_rect(midbottom=self.door_position),
        )

    def _furnishing_depth(self, piece):
        front_x, front_y = max(piece["tiles"], key=lambda t: (t[0] + t[1], t[0]))
        return (front_x + front_y, front_x)

    def _piece_rect(self, piece):
        centers = [_tile_center(tx, ty) for tx, ty in piece["tiles"]]
        avg_x = sum(cx for cx, _ in centers) / len(centers)
        max_y = max(cy for _, cy in centers)
        offset_x, offset_y = piece.get("offset", (0, 0))
        image = piece["image"]
        return image.get_rect(
            midbottom=(
                round(avg_x + offset_x),
                round(max_y + HALF_TILE_HEIGHT * 0.5 + offset_y),
            )
        )

    def chest_rect(self):
        """World rect covered by the chest sprite, for click picking."""
        if self.chest_piece is None:
            return None
        return self._piece_rect(self.chest_piece)

    def station_rect(self):
        """Clickable bounds of the alchemy table."""
        if self.station_piece is None:
            return None
        return self._piece_rect(self.station_piece)

    def bed_rect(self):
        """Clickable bounds of the bed sprite."""
        if self.bed_piece is None:
            return None
        return self._piece_rect(self.bed_piece)

    def bed_tile(self):
        if self.bed_piece is None or not self.bed_piece["tiles"]:
            return None
        return self.bed_piece["tiles"][0]

    def station_tile(self):
        if self.station_piece is None or not self.station_piece["tiles"]:
            return None
        return self.station_piece["tiles"][0]

    def _draw_piece(self, surface, piece):
        rect = self._piece_rect(piece)
        surface.blit(piece["image"], rect)

    def draw_furnishings(self, surface, player_position, before_player):
        """Draw furnishings (and front closure) on the correct side of the player."""
        player_key = (player_position[0] + player_position[1], player_position[0])
        for piece in sorted(self.furnishings, key=self._furnishing_depth):
            if (self._furnishing_depth(piece) <= player_key) == before_player:
                self._draw_piece(surface, piece)
        if not before_player:
            self._draw_front_closure(surface)
