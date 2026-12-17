"""Paint and export isometric worlds using the project's individual tile assets."""

import sys
from pathlib import Path

import pygame


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from obj.fence.fence import FENCE_VARIANTS, Fence
from obj.house.house import (
    HOUSE_FOOTPRINT,
    HOUSE_VARIANTS,
    House,
    collision_tiles,
)
from obj.player_tent.player_tent import PlayerTent
from obj.pr_dummy.pr_dummy import (
    PRACTICE_DUMMY_ASSET,
    PracticeDummy,
)
from obj.rock.rock import (
    ROCK_ASSET,
    ROCK_OBJECT,
    ROCK_OBJECTS,
    SMALL_ROCK_OBJECT,
    Rock,
    rock_collision_tiles,
)
from obj.statue.statue import STATUE_VARIANTS, Statue
from obj.tent.tent import TENT_VARIANTS, Tent
from obj.tree.tree import TREE_ASSET, Tree
from obj.weed.weed import WEED_OBJECT, Weed
from world_editor.world_data import (
    GRID_HEIGHT,
    GRID_WIDTH,
    HALF_TILE_HEIGHT,
    HALF_TILE_WIDTH,
    OUTDOOR_2_ATLAS_ASSET,
    OUTDOOR_2_ATLAS_HEIGHT,
    OUTDOOR_2_ATLAS_WIDTH,
    OUTDOOR_ATLAS_ASSET,
    OUTDOOR_ATLAS_HEIGHT,
    OUTDOOR_ATLAS_WIDTH,
    OUTDOOR_TILE_HEIGHT,
    OUTDOOR_TILE_WIDTH,
    PLAYER_TENT_OBJECT,
    PROJECT_ROOT as DATA_ROOT,
    WORLD_PATH,
    load_tile_image,
    load_world,
    new_world,
    save_world,
    tile_reference_key,
)


MAP_WIDTH = (GRID_WIDTH + GRID_HEIGHT) * HALF_TILE_WIDTH
MAP_HEIGHT = (GRID_WIDTH + GRID_HEIGHT) * HALF_TILE_HEIGHT
SIDEBAR_WIDTH = 320
MAP_VIEW_WIDTH = 960
WINDOW_HEIGHT = 720
WINDOW_WIDTH = MAP_VIEW_WIDTH + SIDEBAR_WIDTH
MAP_VIEW_RECT = pygame.Rect(0, 0, MAP_VIEW_WIDTH, WINDOW_HEIGHT)
PAN_STEP = 40
PAN_KEYS = {
    pygame.K_LEFT: (-1, 0),
    pygame.K_RIGHT: (1, 0),
    pygame.K_UP: (0, -1),
    pygame.K_DOWN: (0, 1),
}
PALETTE_COLUMNS = 3
PALETTE_CELL_HEIGHT = 68
PALETTE_GAP = 6


class WorldEditor:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption(
            "World Editor | Left-click: paint/select | Right-click: erase | Ctrl+S: export"
        )
        self.clock = pygame.time.Clock()
        self.map_surface = pygame.Surface((MAP_WIDTH, MAP_HEIGHT))
        self.camera_x = 0
        self.camera_y = 0
        self.panning = False
        self.title_font = pygame.font.SysFont("arial", 22, bold=True)
        self.font = pygame.font.SysFont("arial", 15)
        self.small_font = pygame.font.SysFont("arial", 12)

        self.sidebar_x = MAP_VIEW_WIDTH
        self.palette_search_rect = pygame.Rect(
            self.sidebar_x + 16,
            104,
            288,
            24,
        )
        self.palette_search = ""
        self.search_focused = False
        self.palette_area = pygame.Rect(self.sidebar_x + 16, 134, 288, 264)
        self.export_button = pygame.Rect(self.sidebar_x + 16, 456, 288, 36)
        self.load_button = pygame.Rect(self.sidebar_x + 16, 500, 288, 36)
        self.clear_button = pygame.Rect(self.sidebar_x + 16, 544, 288, 36)
        self.palette_scroll = 0
        self.tile_images = {}
        self.tree = Tree()
        self.rock = Rock()
        self.weed = Weed()
        self.practice_dummy = PracticeDummy()
        self.fence = Fence()
        self.statue = Statue()
        self.house = House()
        self.tent = Tent(sheet=self.fence.sheet)
        self.player_tent = PlayerTent(self.tent.images["tent"])
        self.palette = self.load_palette()
        self.selected_index = next(
            (
                index
                for index, item in enumerate(self.palette)
                if item["layer"] == "ground"
            ),
            None,
        )
        self.world = load_world()
        self.center_camera()
        self.hover_tile = None
        self.status = f"Export writes {WORLD_PATH.name}; main.py loads it on startup."

    def load_palette(self):
        tile_directory = DATA_ROOT / "assets" / "tiles"
        palette = [
            {
                "asset": TREE_ASSET,
                "name": "Tree (blocks)",
                "layer": "tree",
                "image": self.tree.preview_image,
            },
            {
                "asset": ROCK_OBJECT,
                "name": "Rock (blocks)",
                "layer": "object",
                "image": self.rock.preview_image,
            },
            {
                "asset": SMALL_ROCK_OBJECT,
                "name": "Small rock (blocks)",
                "layer": "object",
                "image": self.rock.small_preview_image,
            },
            {
                "asset": WEED_OBJECT,
                "name": "Weeds (decorative)",
                "layer": "object",
                "image": self.weed.preview_image,
            },
            {
                "asset": PRACTICE_DUMMY_ASSET,
                "name": "Practice dummy",
                "layer": "practice_dummy",
                "image": self.practice_dummy.preview_image,
            },
        ]
        for variant_name, spec in FENCE_VARIANTS.items():
            palette.append(
                {
                    "asset": variant_name,
                    "name": spec["label"],
                    "layer": "object",
                    "image": self.fence.preview_images[variant_name],
                }
            )
        for variant_name, spec in STATUE_VARIANTS.items():
            palette.append(
                {
                    "asset": variant_name,
                    "name": spec["label"],
                    "layer": "object",
                    "image": self.statue.preview_images[variant_name],
                }
            )
        for variant_name, spec in TENT_VARIANTS.items():
            palette.append(
                {
                    "asset": variant_name,
                    "name": spec["label"],
                    "layer": "object",
                    "image": self.tent.preview_images[variant_name],
                }
            )
        for variant_name, spec in HOUSE_VARIANTS.items():
            palette.append(
                {
                    "asset": variant_name,
                    "name": spec["label"],
                    "layer": "object",
                    "image": self.house.preview_images[variant_name],
                }
            )
        palette.append(
            {
                "asset": PLAYER_TENT_OBJECT,
                "name": "Player tent (enterable)",
                "layer": "object",
                "image": self.player_tent.preview_image,
            }
        )
        for asset_path in sorted(tile_directory.rglob("*.png")):
            if asset_path == DATA_ROOT / ROCK_ASSET:
                continue
            if asset_path.stat().st_size > 2_000_000:
                continue
            image = pygame.image.load(str(asset_path)).convert_alpha()
            if image.get_width() > 256 or image.get_height() > 256:
                continue

            relative_path = asset_path.relative_to(DATA_ROOT).as_posix()
            name = asset_path.stem
            layer = (
                "overlay"
                if name.lower().startswith(("wall_", "object_", "prop_"))
                else "ground"
            )
            palette.append(
                {
                    "asset": relative_path,
                    "name": name,
                    "layer": layer,
                    "image": self.get_tile_image(relative_path),
                }
            )

        atlases = (
            (
                OUTDOOR_ATLAS_ASSET,
                OUTDOOR_ATLAS_WIDTH,
                OUTDOOR_ATLAS_HEIGHT,
                "outdoor",
            ),
            (
                OUTDOOR_2_ATLAS_ASSET,
                OUTDOOR_2_ATLAS_WIDTH,
                OUTDOOR_2_ATLAS_HEIGHT,
                "outdoor 2",
            ),
        )
        for atlas_asset, atlas_width, atlas_height, label in atlases:
            for row in range(atlas_height // OUTDOOR_TILE_HEIGHT):
                for column in range(atlas_width // OUTDOOR_TILE_WIDTH):
                    asset = {
                        "asset": atlas_asset,
                        "rect": [
                            column * OUTDOOR_TILE_WIDTH,
                            row * OUTDOOR_TILE_HEIGHT,
                            OUTDOOR_TILE_WIDTH,
                            OUTDOOR_TILE_HEIGHT,
                        ],
                    }
                    image = self.get_tile_image(asset)
                    if pygame.mask.from_surface(image).count() < 12:
                        continue
                    palette.append(
                        {
                            "asset": asset,
                            "name": f"{label} {column + 1},{row + 1}",
                            "layer": "ground",
                            "image": image,
                        }
                    )
        return palette

    def get_tile_image(self, asset_path):
        cache_key = tile_reference_key(asset_path)
        if cache_key not in self.tile_images:
            self.tile_images[cache_key] = load_tile_image(asset_path)
        return self.tile_images[cache_key]

    def camera_limits(self):
        return (
            max(0, MAP_WIDTH - MAP_VIEW_WIDTH),
            max(0, MAP_HEIGHT - WINDOW_HEIGHT),
        )

    def clamp_camera(self, camera_x, camera_y):
        limit_x, limit_y = self.camera_limits()
        return (
            max(0, min(limit_x, round(camera_x))),
            max(0, min(limit_y, round(camera_y))),
        )

    def center_camera(self):
        self.camera_x, self.camera_y = self.clamp_camera(
            (MAP_WIDTH - MAP_VIEW_WIDTH) / 2,
            (MAP_HEIGHT - WINDOW_HEIGHT) / 2,
        )

    def pan_camera(self, delta_x, delta_y):
        self.camera_x, self.camera_y = self.clamp_camera(
            self.camera_x + delta_x,
            self.camera_y + delta_y,
        )

    def tile_center(self, grid_x, grid_y):
        return (
            (grid_x - grid_y) * HALF_TILE_WIDTH
            + GRID_HEIGHT * HALF_TILE_WIDTH,
            (grid_x + grid_y + 1) * HALF_TILE_HEIGHT,
        )

    @staticmethod
    def is_inside_grid(grid_x, grid_y):
        return 0 <= grid_x < GRID_WIDTH and 0 <= grid_y < GRID_HEIGHT

    def pick_tile(self, screen_x, screen_y):
        if not MAP_VIEW_RECT.collidepoint(screen_x, screen_y):
            return None
        screen_x += self.camera_x
        screen_y += self.camera_y
        for depth in range(GRID_WIDTH + GRID_HEIGHT - 2, -1, -1):
            for grid_y in range(GRID_HEIGHT - 1, -1, -1):
                grid_x = depth - grid_y
                if not self.is_inside_grid(grid_x, grid_y):
                    continue
                center_x = (
                    (grid_x - grid_y) * HALF_TILE_WIDTH
                    + GRID_HEIGHT * HALF_TILE_WIDTH
                )
                center_y = (grid_x + grid_y + 1) * HALF_TILE_HEIGHT
                if (
                    abs(screen_x - center_x) / HALF_TILE_WIDTH
                    + abs(screen_y - center_y) / HALF_TILE_HEIGHT
                    <= 1
                ):
                    return grid_x, grid_y
        return None

    def palette_rect(self, index):
        cell_width = (
            self.palette_area.width
            - PALETTE_GAP * (PALETTE_COLUMNS - 1)
        ) // PALETTE_COLUMNS
        row, column = divmod(index, PALETTE_COLUMNS)
        return pygame.Rect(
            self.palette_area.x + column * (cell_width + PALETTE_GAP),
            self.palette_area.y
            + row * (PALETTE_CELL_HEIGHT + PALETTE_GAP)
            - self.palette_scroll,
            cell_width,
            PALETTE_CELL_HEIGHT,
        )

    def max_palette_scroll(self):
        palette_indices = self.filtered_palette_indices()
        rows = (len(palette_indices) + PALETTE_COLUMNS - 1) // PALETTE_COLUMNS
        content_height = rows * (PALETTE_CELL_HEIGHT + PALETTE_GAP)
        return max(0, content_height - self.palette_area.height)

    def filtered_palette_indices(self):
        query = self.palette_search.strip().casefold()
        if not query:
            return list(range(len(self.palette)))
        matches = []
        for index, item in enumerate(self.palette):
            searchable_text = (
                f"{item['name']} {item['layer']} {item['asset']}".casefold()
            )
            if query in searchable_text:
                matches.append(index)
        return matches

    def palette_index_at(self, position):
        for display_index, palette_index in enumerate(
            self.filtered_palette_indices()
        ):
            if self.palette_rect(display_index).collidepoint(position):
                return palette_index
        return None

    def clear_footprint_objects_at(self, grid_x, grid_y):
        """Remove buildings whose footprint covers the tile being repainted."""
        for anchor_y, row in enumerate(self.world["tiles"]):
            for anchor_x, tile in enumerate(row):
                if tile.get("object") not in HOUSE_VARIANTS:
                    continue
                if (grid_x, grid_y) in collision_tiles(
                    anchor_x, anchor_y, tile.get("object")
                ):
                    tile["object"] = None

    def house_placement_is_clear(self, grid_x, grid_y, variant="house"):
        """Return whether a cottage can fit without covering another object."""
        footprint = set(collision_tiles(grid_x, grid_y, variant))
        for anchor_y, row in enumerate(self.world["tiles"]):
            for anchor_x, tile in enumerate(row):
                world_object = tile.get("object")
                if world_object is None or (anchor_x, anchor_y) == (grid_x, grid_y):
                    continue
                if world_object in HOUSE_VARIANTS:
                    if footprint.intersection(
                        collision_tiles(anchor_x, anchor_y, world_object)
                    ):
                        return False
                elif world_object in ROCK_OBJECTS:
                    if footprint.intersection(
                        rock_collision_tiles(anchor_x, anchor_y, world_object)
                    ):
                        return False
                elif (anchor_x, anchor_y) in footprint:
                    return False

        return all(
            (tile_x, tile_y) == (grid_x, grid_y)
            or not (
                self.world["tiles"][tile_y][tile_x]["tree"]
                or self.world["tiles"][tile_y][tile_x]["practice_dummy"]
            )
            for tile_x, tile_y in footprint
        )

    def rock_placement_is_clear(self, grid_x, grid_y, rock_object):
        footprint = set(rock_collision_tiles(grid_x, grid_y, rock_object))
        for tile_x, tile_y in footprint:
            if not (0 <= tile_x < GRID_WIDTH and 0 <= tile_y < GRID_HEIGHT):
                return False
            tile = self.world["tiles"][tile_y][tile_x]
            if (tile_x, tile_y) != (grid_x, grid_y) and (
                tile["tree"]
                or tile["practice_dummy"]
                or tile.get("object") is not None
            ):
                return False

        for anchor_y, row in enumerate(self.world["tiles"]):
            for anchor_x, tile in enumerate(row):
                world_object = tile.get("object")
                if (anchor_x, anchor_y) == (grid_x, grid_y):
                    continue
                if world_object in HOUSE_VARIANTS:
                    other_footprint = set(
                        collision_tiles(anchor_x, anchor_y, world_object)
                    )
                elif world_object in ROCK_OBJECTS:
                    other_footprint = set(
                        rock_collision_tiles(anchor_x, anchor_y, world_object)
                    )
                else:
                    continue
                if footprint.intersection(other_footprint):
                    return False
        return True

    def paint_tile(self, location):
        if location is None or self.selected_index is None:
            return
        grid_x, grid_y = location
        selected = self.palette[self.selected_index]
        selected_rock = (
            selected["layer"] == "object"
            and selected["asset"] in ROCK_OBJECTS
        )
        if selected_rock and not self.rock_placement_is_clear(
            grid_x,
            grid_y,
            selected["asset"],
        ):
            self.status = "Clear the rock footprint before placing it."
            return
        if selected["layer"] in ("tree", "practice_dummy", "object") and not selected_rock:
            for anchor_y, row in enumerate(self.world["tiles"]):
                for anchor_x, tile in enumerate(row):
                    world_object = tile.get("object")
                    if world_object not in ROCK_OBJECTS:
                        continue
                    if (
                        (grid_x, grid_y) != (anchor_x, anchor_y)
                        and (grid_x, grid_y)
                        in rock_collision_tiles(anchor_x, anchor_y, world_object)
                    ):
                        self.status = "That tile is inside a rock's solid base."
                        return
        if selected["layer"] == "object" and selected["asset"] in HOUSE_VARIANTS:
            for tile_x, tile_y in collision_tiles(
                grid_x, grid_y, selected["asset"]
            ):
                if not (0 <= tile_x < GRID_WIDTH and 0 <= tile_y < GRID_HEIGHT):
                    self.status = "House does not fit inside the map."
                    return
            if not self.house_placement_is_clear(
                grid_x, grid_y, selected["asset"]
            ):
                self.status = "Clear the house footprint before placing it."
                return
        if selected["layer"] in ("tree", "practice_dummy", "object"):
            self.clear_footprint_objects_at(grid_x, grid_y)
        tile = self.world["tiles"][grid_y][grid_x]
        if selected["layer"] in ("tree", "practice_dummy"):
            tile["tree"] = selected["layer"] == "tree"
            tile["practice_dummy"] = selected["layer"] == "practice_dummy"
            tile["object"] = None
        elif selected["layer"] == "object":
            tile["object"] = selected["asset"]
            tile["tree"] = False
            tile["practice_dummy"] = False
        else:
            tile[selected["layer"]] = selected["asset"]

    def erase_tile(self, location):
        if location is None:
            return
        grid_x, grid_y = location
        self.clear_footprint_objects_at(grid_x, grid_y)
        self.world["tiles"][grid_y][grid_x] = {
            "ground": None,
            "overlay": None,
            "tree": False,
            "practice_dummy": False,
            "object": None,
        }

    def export_world(self):
        try:
            save_world(self.world)
        except (OSError, ValueError) as error:
            self.status = f"Export failed: {error}"
        else:
            self.status = f"Exported {WORLD_PATH.name}."

    def load_exported_world(self):
        try:
            self.world = load_world()
        except (OSError, ValueError) as error:
            self.status = f"Load failed: {error}"
        else:
            self.status = f"Loaded {WORLD_PATH.name}."

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.search_focused:
                    self.search_focused = False
                else:
                    return False
            elif event.key == pygame.K_s and event.mod & pygame.KMOD_CTRL:
                self.export_world()
            elif self.search_focused:
                if event.key == pygame.K_BACKSPACE:
                    self.palette_search = self.palette_search[:-1]
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.search_focused = False
                elif event.unicode and event.unicode.isprintable():
                    self.palette_search += event.unicode
                self.palette_scroll = 0
            elif event.key == pygame.K_l:
                self.load_exported_world()
            elif event.key == pygame.K_n:
                self.world = new_world()
                self.status = "Started a new empty world."
            elif event.key in PAN_KEYS:
                delta_x, delta_y = PAN_KEYS[event.key]
                self.pan_camera(delta_x * PAN_STEP, delta_y * PAN_STEP)
        elif event.type == pygame.MOUSEWHEEL:
            if self.palette_area.collidepoint(pygame.mouse.get_pos()):
                self.palette_scroll = max(
                    0,
                    min(
                        self.max_palette_scroll(),
                        self.palette_scroll
                        - event.y * (PALETTE_CELL_HEIGHT + PALETTE_GAP),
                    ),
                )
            elif MAP_VIEW_RECT.collidepoint(pygame.mouse.get_pos()):
                shift_held = bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
                if shift_held:
                    self.pan_camera(-event.y * PAN_STEP, 0)
                else:
                    self.pan_camera(0, -event.y * PAN_STEP)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 2:
                self.panning = True
            elif event.button == 1:
                if self.palette_search_rect.collidepoint(event.pos):
                    self.search_focused = True
                elif self.export_button.collidepoint(event.pos):
                    self.search_focused = False
                    self.export_world()
                elif self.load_button.collidepoint(event.pos):
                    self.search_focused = False
                    self.load_exported_world()
                elif self.clear_button.collidepoint(event.pos):
                    self.search_focused = False
                    self.world = new_world()
                    self.status = "Started a new empty world."
                elif self.palette_area.collidepoint(event.pos):
                    self.search_focused = False
                    index = self.palette_index_at(event.pos)
                    if index is not None:
                        self.selected_index = index
                else:
                    self.search_focused = False
                    self.paint_tile(self.pick_tile(*event.pos))
            elif event.button == 3:
                self.search_focused = False
                self.erase_tile(self.pick_tile(*event.pos))
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 2:
            self.panning = False
        elif event.type == pygame.MOUSEMOTION:
            if self.panning:
                self.pan_camera(-event.rel[0], -event.rel[1])
            self.hover_tile = self.pick_tile(*event.pos)
        return True

    def draw_map(self):
        surface = self.map_surface
        surface.fill("#111012")
        for depth in range(GRID_WIDTH + GRID_HEIGHT - 1):
            for grid_y in range(GRID_HEIGHT):
                grid_x = depth - grid_y
                if not self.is_inside_grid(grid_x, grid_y):
                    continue

                center = self.tile_center(grid_x, grid_y)
                points = [
                    (center[0], center[1] - HALF_TILE_HEIGHT),
                    (center[0] + HALF_TILE_WIDTH, center[1]),
                    (center[0], center[1] + HALF_TILE_HEIGHT),
                    (center[0] - HALF_TILE_WIDTH, center[1]),
                ]
                pygame.draw.polygon(surface, "#171618", points)
                tile = self.world["tiles"][grid_y][grid_x]
                for layer in ("ground", "overlay"):
                    asset = tile[layer]
                    if asset is None:
                        continue
                    image = self.get_tile_image(asset)
                    surface.blit(image, image.get_rect(center=center))
                pygame.draw.polygon(surface, "#514b45", points, width=1)

        if self.hover_tile is not None:
            center = self.tile_center(*self.hover_tile)
            points = [
                (center[0], center[1] - HALF_TILE_HEIGHT),
                (center[0] + HALF_TILE_WIDTH, center[1]),
                (center[0], center[1] + HALF_TILE_HEIGHT),
                (center[0] - HALF_TILE_WIDTH, center[1]),
            ]
            pygame.draw.polygon(surface, "#c4a66e", points, width=2)

        drawables = []
        for grid_y, row in enumerate(self.world["tiles"]):
            for grid_x, tile in enumerate(row):
                ground_position = self.tile_center(grid_x, grid_y)
                if tile["tree"]:
                    drawables.append(
                        (grid_x + grid_y, grid_x, "tree", ground_position)
                    )
                if tile["practice_dummy"]:
                    drawables.append(
                        (
                            grid_x + grid_y,
                            grid_x,
                            "practice_dummy",
                            ground_position,
                        )
                    )
                world_object = tile.get("object")
                if world_object is not None:
                    sort_x, sort_y = grid_x, grid_y
                    if world_object in HOUSE_VARIANTS:
                        sort_x += HOUSE_FOOTPRINT[0] - 1
                        sort_y += HOUSE_FOOTPRINT[1] - 1
                    drawables.append(
                        (
                            sort_x + sort_y,
                            sort_x,
                            world_object,
                            ground_position,
                        )
                    )

        for _, _, drawable_type, ground_position in sorted(drawables):
            if drawable_type == "tree":
                self.tree.draw(surface, ground_position)
            elif drawable_type in ROCK_OBJECTS:
                self.rock.draw(surface, ground_position, drawable_type)
            elif drawable_type == WEED_OBJECT:
                self.weed.draw(surface, ground_position)
            elif drawable_type == "practice_dummy":
                self.practice_dummy.draw(surface, ground_position)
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
            elif drawable_type in TENT_VARIANTS:
                self.tent.draw(
                    surface,
                    ground_position,
                    variant=drawable_type,
                )
            elif drawable_type in HOUSE_VARIANTS:
                self.house.draw(
                    surface,
                    ground_position,
                    variant=drawable_type,
                )
            elif drawable_type == PLAYER_TENT_OBJECT:
                # Draw the hut solid so the palette preview matches the game;
                # the interior only appears in play while the player is in it.
                self.player_tent.draw(surface, ground_position)

        self.screen.blit(
            surface,
            MAP_VIEW_RECT.topleft,
            pygame.Rect(
                self.camera_x,
                self.camera_y,
                MAP_VIEW_WIDTH,
                WINDOW_HEIGHT,
            ),
        )

    def draw_palette(self):
        self.screen.fill("#211f20", (self.sidebar_x, 0, SIDEBAR_WIDTH, WINDOW_HEIGHT))
        pygame.draw.line(
            self.screen,
            "#514b45",
            (self.sidebar_x, 0),
            (self.sidebar_x, WINDOW_HEIGHT),
            2,
        )
        self.screen.blit(
            self.title_font.render("WORLD EDITOR", True, "#e5d2a3"),
            (self.sidebar_x + 16, 16),
        )
        self.screen.blit(
            self.small_font.render("Left-click: select / paint", True, "#d0c8b7"),
            (self.sidebar_x + 16, 52),
        )
        self.screen.blit(
            self.small_font.render(
                "Right-click: erase | Ctrl+S: export",
                True,
                "#d0c8b7",
            ),
            (self.sidebar_x + 16, 70),
        )
        self.screen.blit(
            self.small_font.render(
                "Search items or scroll to browse the palette",
                True,
                "#a9a092",
            ),
            (self.sidebar_x + 16, 88),
        )

        pygame.draw.rect(self.screen, "#111012", self.palette_search_rect)
        pygame.draw.rect(
            self.screen,
            "#c4a66e" if self.search_focused else "#514b45",
            self.palette_search_rect,
            width=1,
        )
        search_text = (
            self.palette_search
            if self.palette_search
            else "Search tiles and objects..."
        )
        search_color = "#eee5d2" if self.palette_search else "#8c8579"
        search_surface = self.small_font.render(search_text, True, search_color)
        old_clip = self.screen.get_clip()
        self.screen.set_clip(self.palette_search_rect.inflate(-12, -2))
        self.screen.blit(
            search_surface,
            (self.palette_search_rect.x + 7, self.palette_search_rect.y + 6),
        )
        self.screen.set_clip(old_clip)

        pygame.draw.rect(self.screen, "#111012", self.palette_area)
        visible_indices = self.filtered_palette_indices()
        old_clip = self.screen.get_clip()
        self.screen.set_clip(self.palette_area)
        for display_index, palette_index in enumerate(visible_indices):
            tile = self.palette[palette_index]
            rectangle = self.palette_rect(display_index)
            if (
                rectangle.bottom < self.palette_area.top
                or rectangle.top > self.palette_area.bottom
            ):
                continue
            selected = palette_index == self.selected_index
            pygame.draw.rect(
                self.screen,
                "#393531" if selected else "#292726",
                rectangle,
            )
            pygame.draw.rect(
                self.screen,
                "#c4a66e" if selected else "#514b45",
                rectangle,
                width=2 if selected else 1,
            )
            self.screen.blit(
                tile["image"],
                tile["image"].get_rect(
                    center=(rectangle.centerx, rectangle.y + 27)
                ),
            )
            label = self.small_font.render(tile["name"], True, "#ddd5c5")
            self.screen.blit(
                label,
                label.get_rect(
                    center=(rectangle.centerx, rectangle.bottom - 11)
                ),
            )
        if not visible_indices:
            no_matches = self.small_font.render(
                "No matching items",
                True,
                "#a9a092",
            )
            self.screen.blit(
                no_matches,
                no_matches.get_rect(center=self.palette_area.center),
            )
        self.screen.set_clip(old_clip)

        if self.selected_index is not None:
            selected = self.palette[self.selected_index]
            selected_text = (
                f"Selected: {selected['name']} "
                f"({selected['layer'].replace('_', ' ')})"
            )
        else:
            selected_text = "No tile images found."
        self.screen.blit(
            self.small_font.render(selected_text, True, "#e5d2a3"),
            (self.sidebar_x + 16, 408),
        )
        self.screen.blit(
            self.small_font.render(self.status, True, "#d0c8b7"),
            (self.sidebar_x + 16, 428),
        )

        self.draw_button(self.export_button, "EXPORT WORLD (Ctrl+S)")
        self.draw_button(self.load_button, "LOAD EXPORTED WORLD (L)")
        self.draw_button(self.clear_button, "NEW EMPTY WORLD (N)")

    def draw_button(self, rectangle, label):
        pygame.draw.rect(self.screen, "#393531", rectangle)
        pygame.draw.rect(self.screen, "#8f7955", rectangle, width=1)
        text = self.font.render(label, True, "#eee5d2")
        self.screen.blit(text, text.get_rect(center=rectangle.center))

    def draw(self):
        self.draw_map()
        self.draw_palette()
        pygame.display.flip()

    def run(self):
        running = True
        try:
            while running:
                delta_seconds = min(self.clock.tick(60) / 1000.0, 0.05)
                self.practice_dummy.update(delta_seconds)
                tree = getattr(self, "tree", None)
                if tree is not None:
                    updater = getattr(tree, "update", None)
                    if callable(updater):
                        updater(delta_seconds)
                for event in pygame.event.get():
                    running = self.handle_event(event) and running
                self.draw()
        except KeyboardInterrupt:
            pass
        finally:
            pygame.quit()


def main():
    WorldEditor().run()


if __name__ == "__main__":
    main()
