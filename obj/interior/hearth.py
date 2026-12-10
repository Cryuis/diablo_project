"""The stone hearth with its extended chimney and open fire."""

import pygame

from obj.interior.prop import InteriorProp, SPRITE_RECTS, _load_sheet


# Vertical stone shaft rows inside the source hearth crop (y0..y1) and how many
# source pixels to add so the chimney rises cleanly past the 132 px wall top.
_SHAFT_SLICE = (24, 40)
_CROWN_END = 24
_CHIMNEY_EXTENSION_SRC = 84
_BODY_HEIGHT = 104


def _build_hearth_image():
    source = _load_sheet().subsurface(pygame.Rect(SPRITE_RECTS["hearth"])).copy()
    src_w, src_h = source.get_size()
    extended_h = src_h + _CHIMNEY_EXTENSION_SRC
    extended = pygame.Surface((src_w, extended_h), pygame.SRCALPHA)

    # Top chimney crown.
    crown = source.subsurface((0, 0, src_w, _CROWN_END))
    extended.blit(crown, (0, 0))

    # Repeat the stone shaft band to raise the chimney above the wall rail.
    band_y0, band_y1 = _SHAFT_SLICE
    band_h = band_y1 - band_y0
    band = source.subsurface((0, band_y0, src_w, band_h))
    y = _CROWN_END
    step = 0
    while y < _CROWN_END + _CHIMNEY_EXTENSION_SRC:
        remaining = _CROWN_END + _CHIMNEY_EXTENSION_SRC - y
        chunk_h = min(band_h, remaining)
        chunk = band.subsurface((0, 0, src_w, chunk_h))
        # Subtle alternation avoids flat vertical stripes on the stone masonry.
        if step % 2 == 1:
            chunk = chunk.copy()
            chunk.fill((242, 238, 234, 255), special_flags=pygame.BLEND_RGBA_MULT)
        extended.blit(chunk, (0, y))
        y += chunk_h
        step += 1

    # Lower chimney breast, mantle, firebox, and stone apron.
    body = source.subsurface((0, _CROWN_END, src_w, src_h - _CROWN_END)).copy()

    # Soft warm fire glow tucked inside the dark firebox arch around the logs.
    glow = pygame.Surface(body.get_size(), pygame.SRCALPHA)
    fire_center = (96, 128)
    pygame.draw.ellipse(
        glow,
        (220, 85, 18, 45),
        (fire_center[0] - 18, fire_center[1] - 16, 36, 28),
    )
    pygame.draw.ellipse(
        glow,
        (255, 145, 40, 65),
        (fire_center[0] - 11, fire_center[1] - 10, 22, 18),
    )
    pygame.draw.polygon(
        glow,
        (255, 205, 85, 110),
        [(92, 132), (97, 116), (102, 132)],
    )
    pygame.draw.polygon(
        glow,
        (255, 125, 35, 95),
        [(87, 133), (92, 122), (96, 133)],
    )
    body.blit(glow, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
    extended.blit(body, (0, _CROWN_END + _CHIMNEY_EXTENSION_SRC))

    scale = _BODY_HEIGHT / src_h
    target_size = (
        max(1, round(src_w * scale)),
        max(1, round(extended_h * scale)),
    )
    return pygame.transform.smoothscale(extended, target_size)


class Hearth(InteriorProp):
    """A stone fireplace with a tall chimney rising up the back-left wall."""

    sprite = "hearth"
    height = round((216 + _CHIMNEY_EXTENSION_SRC) * _BODY_HEIGHT / 216)
    footprint = (1, 2)
    blocks = True

    def __init__(self):
        self.image = _build_hearth_image()
