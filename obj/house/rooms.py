"""What stands in each room: the player's house and the shops in town.

Every piece is (kind, tile, service). A tile is counted inside the room, which
is 9 wide and 13 deep with the door at (8, 6). A service is what happens when
the piece is clicked: ("craft", station) or ("shop", shop).
"""

import json
from pathlib import Path

import pygame

from obj.interior.barrel import Barrel
from obj.interior.firewood import Firewood
from obj.interior.pots import Pots
from obj.items.catalog import SHOPS, STATIONS
from obj.items.placeables import PLACEABLES

ROOT = Path(__file__).resolve().parents[2]
ROOM_ART = ROOT / "assets/interior"
ANCHORS = json.loads((ROOM_ART / "anchors.json").read_text(encoding="utf-8"))
# How many tiles each piece covers, across and deep.
FOOTPRINTS = {
    "workbench": (1, 2), "anvil": (1, 1), "forge": (2, 2), "counter": (1, 5),
    "shelf": (1, 2), "potion_table": (1, 2), "saw_bench": (1, 2),
    "fruit_crate": (1, 1), "cooking_pot": (1, 1), "keeper": (1, 1),
}
OLD_PIECES = {"barrel": Barrel, "firewood": Firewood, "pots": Pots}
KEEPER_ANCHOR = (44, 102)

COUNTER = (3, 4)
KEEPER = (2, 6)

HOME_EXTRAS = (("workbench", (3, 10), ("craft", "workbench")),)
SHOP_ROOMS = {
    "seeds": (
        ("shelf", (0, 1), None), ("shelf", (0, 9), None),
        ("fruit_crate", (2, 0), None), ("fruit_crate", (3, 0), None),
        ("fruit_crate", (5, 0), None), ("fruit_crate", (6, 0), None),
        ("fruit_crate", (2, 11), None),
        ("cooking_pot", (5, 10), ("craft", "kitchen")),
    ),
    "vegetables": (
        ("shelf", (0, 1), None), ("shelf", (0, 9), None),
        ("fruit_crate", (2, 0), None), ("fruit_crate", (4, 0), None),
        ("barrel", (6, 0), None), ("pots", (2, 11), None),
        ("cooking_pot", (5, 10), ("craft", "kitchen")),
    ),
    "animals": (
        ("shelf", (0, 1), None), ("firewood", (0, 9), None),
        ("barrel", (2, 0), None), ("barrel", (4, 0), None),
        ("fruit_crate", (6, 0), None),
        ("saw_bench", (5, 9), ("craft", "sawbench")),
    ),
    "general": (
        ("shelf", (0, 1), None), ("shelf", (0, 3), None),
        ("shelf", (0, 8), None), ("shelf", (0, 10), None),
        ("barrel", (2, 0), None), ("fruit_crate", (4, 0), None),
        ("barrel", (6, 0), None), ("pots", (3, 11), None),
        ("workbench", (5, 9), ("craft", "workbench")),
    ),
    "smith": (
        ("forge", (3, 1), ("craft", "forge")),
        ("anvil", (5, 9), ("craft", "anvil")),
        ("shelf", (0, 9), None), ("firewood", (0, 2), None), ("barrel", (6, 0), None),
    ),
    "healer": (
        ("shelf", (0, 1), None), ("shelf", (0, 3), None), ("shelf", (0, 8), None),
        ("pots", (2, 11), None), ("pots", (5, 1), None),
        ("potion_table", (5, 9), ("craft", "potions")),
    ),
    "carpenter": (
        ("shelf", (0, 9), None), ("firewood", (0, 2), None),
        ("firewood", (3, 1), None), ("barrel", (6, 0), None),
        ("saw_bench", (5, 9), ("craft", "sawbench")),
    ),
}


def service_name(service):
    kind, key = service
    return STATIONS[key][0] if kind == "craft" else SHOPS[key].name


def _art(kind):
    image = pygame.image.load(str(ROOM_ART / f"{kind}.png"))
    return image.convert_alpha() if pygame.display.get_surface() is not None else image


def _keeper(look):
    image = pygame.image.load(str(ROOT / f"assets/char/npc/keeper_{look}.png"))
    return image.convert_alpha() if pygame.display.get_surface() is not None else image


def placed_piece(name, turn, base, tiles):
    """A room piece for something the player has set down indoors."""
    from obj.items.placed import placed_picture

    item = PLACEABLES[name]
    image, anchor = placed_picture(name, turn)
    return {
        "name": name, "tiles": tiles, "blocks": item.solid, "offset": (0, 0), "station": None,
        "service": ("craft", item.station) if item.station else None,
        "reach": tiles, "image": image, "anchor": anchor, "base": base, "placed": True,
    }


def room_pieces(shop, to_world_tile):
    """The furniture of a shop, or the player's own additions for no shop."""
    plan = HOME_EXTRAS if shop is None else SHOP_ROOMS[shop]
    if shop is not None:
        plan = plan + (("counter", COUNTER, ("shop", shop)), ("keeper", KEEPER, ("shop", shop)))
    counter = [to_world_tile((COUNTER[0], COUNTER[1] + i)) for i in range(5)]
    pieces = []
    for kind, (x, y), service in plan:
        piece = OLD_PIECES[kind]() if kind in OLD_PIECES else None
        width, depth = piece.footprint if piece else FOOTPRINTS[kind]
        tiles = [to_world_tile((x + i, y + j)) for j in range(depth) for i in range(width)]
        entry = {
            "name": kind, "tiles": tiles, "blocks": True, "offset": (0, 0),
            "station": None, "service": service, "reach": tiles,
        }
        if piece:
            entry.update(image=piece.image, blocks=piece.blocks, offset=piece.draw_offset)
        elif kind == "keeper":
            entry.update(image=_keeper(SHOPS[shop].look), anchor=KEEPER_ANCHOR, reach=counter)
        else:
            entry.update(image=_art(kind), anchor=tuple(ANCHORS[kind]))
        pieces.append(entry)
    return pieces
