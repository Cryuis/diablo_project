"""Timber walls, cutaway sills, and the doorway that enclose the cottage room.

assets/village_obj/interrior.png has a "WALLS & DOOR" row: isometric wall panels
(plaster infill, plain planks, and a window) plus a single plank door. To avoid
repeating post-to-post seams and sawtooth top rails:

* the plank interior strip is column-aligned to a flat top edge at source
  resolution and mirrored into a seamless horizontal tile before scaling;
* each sloped wall steps cleanly at the floor's 2:1 isometric slope (x // 2);
* timber corner posts finish the back corner and both outer wall ends;
* a low cutaway stone-and-timber sill frames the front edges up to the door.
"""

from pathlib import Path
import math

import pygame


SHEET_ASSET = "assets/village_obj/interrior.png"
SHEET_PATH = Path(__file__).resolve().parents[2] / SHEET_ASSET

# Tight sprite bounds inside the sheet.
WALL_RECTS = {
    "plaster": (32, 100, 166, 247),
    "plank": (243, 99, 165, 248),
    "window": (455, 100, 165, 247),
}
DOOR_RECT = (691, 105, 120, 226)

# The floor's isometric edges fall HALF_TILE_HEIGHT (12) per HALF_TILE_WIDTH (25).
EDGE_SLOPE = 12 / 25

# Taller than the 84-pixel warrior so the back walls read as full room walls.
WALL_HEIGHT = 132
# Height of the low cutaway front walls (stone foundation + lower timber sill).
CUTAWAY_HEIGHT = 36
# Interior plank span of WALL_RECTS["plank"] past the left bevel and before the right end.
PLANK_SOURCE_SPAN = (22, 138)
# Corner post slice on the left edge of WALL_RECTS["plaster"].
POST_SOURCE_SPAN = (3, 21)

# Tight crop of the window bay from the aligned window panel, plus edge feathering.
WINDOW_CROP = (0.31, 0.29, 0.47, 0.34)
DEFAULT_WINDOW_POSITION = 0.62

DOOR_HEIGHT = 108

_SHEET = None
_STRIP = None
_CUTAWAY_STRIP = None
_POST = None
_CUTAWAY_POST = None
_WINDOW = None
_DOOR = None
_RUNS = {}
_CUTAWAY_RUNS = {}


def _load_sheet():
    global _SHEET
    if _SHEET is None:
        sheet = pygame.image.load(str(SHEET_PATH))
        if pygame.display.get_surface() is not None:
            sheet = sheet.convert_alpha()
        _SHEET = sheet
    return _SHEET


def _scaled_crop(rect, height):
    source = _load_sheet().subsurface(pygame.Rect(rect)).copy()
    source_width, source_height = source.get_size()
    size = (
        max(1, round(source_width * height / source_height)),
        max(1, height),
    )
    return pygame.transform.smoothscale(source, size)


def door_image(height=DOOR_HEIGHT):
    """Return the plank door scaled to the requested height, cached."""
    global _DOOR
    if _DOOR is None or _DOOR.get_height() != height:
        _DOOR = _scaled_crop(DOOR_RECT, height)
    return _DOOR


def _column_top_y(mask, x, height):
    for y in range(height):
        if mask.get_at((x, y)):
            return y
    return 0


def _column_bottom_y(mask, x, height):
    for y in range(height - 1, -1, -1):
        if mask.get_at((x, y)):
            return y
    return height - 1


def _align_panel_top(panel, x_start, x_end):
    """Align every column in [x_start, x_end) so its top edge sits at y = 0."""
    _, height = panel.get_size()
    mask = pygame.mask.from_surface(panel)
    tops = [_column_top_y(mask, x, height) for x in range(x_start, x_end)]
    bottoms = [_column_bottom_y(mask, x, height) for x in range(x_start, x_end)]
    span_heights = [b - t + 1 for t, b in zip(tops, bottoms)]
    target_height = max(span_heights)
    width = x_end - x_start

    aligned = pygame.Surface((width, target_height), pygame.SRCALPHA)
    for idx, x in enumerate(range(x_start, x_end)):
        col_h = span_heights[idx]
        col = panel.subsurface((x, tops[idx], 1, col_h))
        aligned.blit(col, (idx, 0))
    return aligned


def _make_seamless_tile(strip):
    """Mirror-join a strip so horizontal repetition has no brightness seam."""
    width, height = strip.get_size()
    flipped = pygame.transform.flip(strip, True, False)
    tiled = pygame.Surface((width * 2, height), pygame.SRCALPHA)
    tiled.blit(strip, (0, 0))
    tiled.blit(flipped, (width, 0))
    return tiled


def _board_strip():
    """Return a seamless flat-topped board strip scaled to WALL_HEIGHT plus base_row."""
    global _STRIP
    if _STRIP is not None:
        return _STRIP

    panel = _load_sheet().subsurface(pygame.Rect(WALL_RECTS["plank"])).copy()
    aligned = _align_panel_top(panel, *PLANK_SOURCE_SPAN)
    seamless = _make_seamless_tile(aligned)

    src_w, src_h = seamless.get_size()
    scaled_w = max(1, round(src_w * WALL_HEIGHT / src_h))
    scaled = pygame.transform.smoothscale(seamless, (scaled_w, WALL_HEIGHT))

    # Median stone base row across the tile so the base meets the floor cleanly.
    mask = pygame.mask.from_surface(scaled)
    bottoms = sorted(
        _column_bottom_y(mask, x, WALL_HEIGHT) for x in range(scaled_w)
    )
    base_row = bottoms[len(bottoms) // 2]
    _STRIP = (scaled, base_row)
    return _STRIP


def _cutaway_strip():
    """Return a low stone-foundation + timber-cap strip for cutaway front walls."""
    global _CUTAWAY_STRIP
    if _CUTAWAY_STRIP is not None:
        return _CUTAWAY_STRIP

    strip, base_row = _board_strip()
    strip_w, strip_h = strip.get_size()
    cap_h = 8
    stone_h = CUTAWAY_HEIGHT - cap_h
    stone_top = max(0, base_row + 1 - stone_h)

    cutaway = pygame.Surface((strip_w, CUTAWAY_HEIGHT + 2), pygame.SRCALPHA)
    cutaway.blit(
        strip.subsurface((0, stone_top, strip_w, min(stone_h + 2, strip_h - stone_top))),
        (0, cap_h),
    )
    # Top timber cap copied from the wall's own top beam so grain and palette match.
    cutaway.blit(strip.subsurface((0, 0, strip_w, cap_h)), (0, 0))
    # Subtle dark bevel line separating cap from stone.
    pygame.draw.line(cutaway, (26, 20, 16, 180), (0, cap_h), (strip_w - 1, cap_h))

    _CUTAWAY_STRIP = (cutaway, CUTAWAY_HEIGHT - 1)
    return _CUTAWAY_STRIP


def _post_image():
    """Return a clean vertical timber corner post scaled to WALL_HEIGHT."""
    global _POST
    if _POST is not None:
        return _POST

    panel = _load_sheet().subsurface(pygame.Rect(WALL_RECTS["plaster"])).copy()
    # Extract the clean vertical timber shaft (no sloped top bevel or corner wedge).
    shaft_src = panel.subsurface(pygame.Rect(9, 76, 10, 120)).copy()
    stone_src = panel.subsurface(pygame.Rect(9, 198, 10, 42)).copy()

    post_w = 10
    cap_h = 8
    stone_h = 26
    wood_h = WALL_HEIGHT - cap_h - stone_h

    post = pygame.Surface((post_w, WALL_HEIGHT), pygame.SRCALPHA)
    post.blit(pygame.transform.smoothscale(shaft_src, (post_w, wood_h)), (0, cap_h))
    post.blit(
        pygame.transform.smoothscale(stone_src, (post_w, stone_h)),
        (0, cap_h + wood_h),
    )

    # Crisp symmetric isometric cap matching the wall's top timber beam.
    cap_pts = [
        (post_w // 2, 0),
        (post_w - 1, 2),
        (post_w - 1, cap_h - 1),
        (post_w // 2, cap_h + 1),
        (0, cap_h - 1),
        (0, 2),
    ]
    pygame.draw.polygon(post, (120, 90, 58, 255), cap_pts)
    pygame.draw.polygon(
        post,
        (148, 114, 76, 255),
        [(post_w // 2, 0), (post_w - 1, 2), (post_w // 2, 4), (0, 2)],
    )
    pygame.draw.polygon(post, (36, 26, 18, 220), cap_pts, 1)

    # Vertical post shading and outer edge outline.
    pygame.draw.line(post, (36, 26, 18, 200), (0, 2), (0, WALL_HEIGHT - 2))
    pygame.draw.line(
        post, (36, 26, 18, 200), (post_w - 1, 2), (post_w - 1, WALL_HEIGHT - 2)
    )

    _POST = post
    return _POST


def _cutaway_post_image():
    """Return a clean short timber corner post matching CUTAWAY_HEIGHT."""
    global _CUTAWAY_POST
    if _CUTAWAY_POST is not None:
        return _CUTAWAY_POST

    post = _post_image()
    pw, ph = post.get_size()
    cap_h = 8
    stone_h = CUTAWAY_HEIGHT - cap_h
    short = pygame.Surface((pw, CUTAWAY_HEIGHT), pygame.SRCALPHA)
    short.blit(post.subsurface((0, ph - stone_h, pw, stone_h)), (0, cap_h))
    short.blit(post.subsurface((0, 0, pw, cap_h)), (0, 0))
    _CUTAWAY_POST = short
    return _CUTAWAY_POST


def _window_bay():
    """Return the window frame & panes, flat-aligned and edge-feathered."""
    global _WINDOW
    if _WINDOW is not None:
        return _WINDOW

    panel = _load_sheet().subsurface(pygame.Rect(WALL_RECTS["window"])).copy()
    aligned = _align_panel_top(panel, 20, 145)
    src_w, src_h = aligned.get_size()
    scaled_w = max(1, round(src_w * WALL_HEIGHT / src_h))
    scaled = pygame.transform.smoothscale(aligned, (scaled_w, WALL_HEIGHT))

    left = round(scaled_w * WINDOW_CROP[0])
    top = round(WALL_HEIGHT * WINDOW_CROP[1])
    bay_w = round(scaled_w * WINDOW_CROP[2])
    bay_h = round(WALL_HEIGHT * WINDOW_CROP[3])
    bay = scaled.subsurface(pygame.Rect(left, top, bay_w, bay_h)).copy()

    # Feather the outer 3px of plank border around the window frame so it blends cleanly.
    feather = 3
    for x in range(bay_w):
        for y in range(bay_h):
            edge_dist = min(x, bay_w - 1 - x, y, bay_h - 1 - y)
            if edge_dist < feather:
                r, g, b, a = bay.get_at((x, y))
                factor = (edge_dist + 1) / (feather + 1)
                bay.set_at((x, y), (r, g, b, round(a * factor)))

    _WINDOW = (bay, top)
    return _WINDOW


def _sloped_strip(strip, base_row, length, descending="right"):
    """Replay a flat-topped strip down the floor's 12:25 isometric edge."""
    strip_w, strip_h = strip.get_size()
    drop = round(length * EDGE_SLOPE)
    image = pygame.Surface(
        (length, base_row + drop + 4),
        pygame.SRCALPHA,
    )
    for x in range(length):
        src_x = x % strip_w
        y_step = (
            round(x * EDGE_SLOPE)
            if descending == "right"
            else round((length - 1 - x) * EDGE_SLOPE)
        )
        col = strip.subsurface((src_x, 0, 1, strip_h))
        image.blit(col, (x, y_step))
    return image


def wall_image(length, descending="right", window_position=DEFAULT_WINDOW_POSITION):
    """Return one continuous wall run of this length, cached."""
    length = max(1, length)
    key = (length, descending, window_position)
    image = _RUNS.get(key)
    if image is not None:
        return image

    strip, base_row = _board_strip()
    image = _sloped_strip(strip, base_row, length, descending=descending)

    if window_position is not None:
        bay, bay_top = _window_bay()
        if descending == "left":
            bay = pygame.transform.flip(bay, True, False)
        bay_w, bay_h = bay.get_size()
        bay_start = min(
            max(8, round(length * window_position) - bay_w // 2),
            max(8, length - bay_w - 8),
        )
        for offset in range(bay_w):
            bay_x = bay_start + offset
            if not (0 <= bay_x < length):
                continue
            y_step = (
                round(bay_x * EDGE_SLOPE)
                if descending == "right"
                else round((length - 1 - bay_x) * EDGE_SLOPE)
            )
            col = bay.subsurface((offset, 0, 1, bay_h))
            image.blit(col, (bay_x, y_step + bay_top))

    _RUNS[key] = image
    return image


def cutaway_wall_image(length, descending="right"):
    """Return a low cutaway stone-and-timber sill wall of this length, cached."""
    length = max(1, length)
    key = (length, descending)
    image = _CUTAWAY_RUNS.get(key)
    if image is not None:
        return image

    strip, base_row = _cutaway_strip()
    image = _sloped_strip(strip, base_row, length, descending=descending)
    _CUTAWAY_RUNS[key] = image
    return image


def draw_wall(
    surface,
    length,
    high_point,
    descending="right",
    window_position=DEFAULT_WINDOW_POSITION,
):
    """Draw a full-height wall from its upper corner, falling along the floor edge."""
    image = wall_image(
        length,
        descending=descending,
        window_position=window_position,
    )
    _, base_row = _board_strip()
    if descending == "left":
        rect = image.get_rect(
            topright=(high_point[0], high_point[1] - base_row),
        )
    else:
        rect = image.get_rect(
            topleft=(high_point[0], high_point[1] - base_row),
        )
    surface.blit(image, rect)


def draw_cutaway_wall(surface, length, high_point, descending="right"):
    """Draw a low cutaway wall from its upper corner, falling along the floor edge."""
    image = cutaway_wall_image(length, descending=descending)
    _, base_row = _cutaway_strip()
    if descending == "left":
        rect = image.get_rect(
            topright=(high_point[0], high_point[1] - base_row),
        )
    else:
        rect = image.get_rect(
            topleft=(high_point[0], high_point[1] - base_row),
        )
    surface.blit(image, rect)


def draw_corner_post(surface, base_point, cutaway=False):
    """Draw a vertical timber corner post anchored at its bottom-center."""
    post = _cutaway_post_image() if cutaway else _post_image()
    surface.blit(post, post.get_rect(midbottom=base_point))
