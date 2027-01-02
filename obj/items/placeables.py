"""Things that can be set down on the farm or in the house.

A model is drawn facing four ways by tools/gothic/placeables.py. An item turns
through its shapes, each a model and a number of quarter turns.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Model:
    number: int  # its shape in tools/big_map/scenery_render.c
    size: int  # it stands within size x size tiles
    height: float
    margin: int
    cells: tuple = ((0, 0),)  # the tiles it covers, unturned


MODELS = {
    "fence": Model(25, 1, 1.4, 10),
    "fence_corner": Model(27, 1, 1.4, 10),
    "gate": Model(39, 1, 1.8, 16),
    "wall": Model(40, 1, 1.2, 10),
    "wall_corner": Model(41, 1, 1.2, 10),
    "torch": Model(23, 1, 2.7, 10),
    "scarecrow": Model(28, 1, 2.9, 16),
    "sign": Model(29, 1, 1.8, 12),
    "crate": Model(37, 1, 1.0, 12),
    "flower_pot": Model(42, 1, 1.2, 12),
    "anito": Model(22, 1, 2.2, 12),
    "lamp": Model(44, 1, 2.0, 12),
    "stool": Model(45, 1, 0.9, 10),
    "table": Model(43, 2, 1.4, 12, ((0, 0), (0, 1))),
    "shelf": Model(34, 2, 2.5, 12, ((0, 0), (0, 1))),
    "workbench": Model(30, 2, 1.5, 14, ((0, 0), (0, 1))),
    "potion_table": Model(35, 2, 1.6, 14, ((0, 0), (0, 1))),
    "saw_bench": Model(36, 2, 1.5, 22, ((0, 0), (0, 1))),
    "anvil": Model(31, 1, 1.4, 14),
    "cooking_pot": Model(38, 1, 1.8, 16),
    "tapayan": Model(46, 1, 1.5, 12),
    "irrigator": Model(47, 1, 1.9, 12),
    "broken_fence": Model(54, 1, 1.1, 12),
    "fence_stump": Model(55, 1, .7, 12),
    "fallen_coop": Model(56, 3, 2.2, 26, tuple((x, y) for x in range(3) for y in range(3))),
    "coop": Model(57, 3, 4.2, 34, tuple((x, y) for x in range(3) for y in range(3))),
    "big_coop": Model(58, 4, 5.6, 40, tuple((x, y) for x in range(4) for y in range(4))),
    "trough": Model(59, 2, .9, 14, ((0, 0), (0, 1))),
    "full_trough": Model(67, 2, .9, 14, ((0, 0), (0, 1))),
    "shut_gate": Model(68, 1, 1.8, 12),
    "forge": Model(32, 2, 3.3, 16, ((0, 0), (1, 0), (0, 1), (1, 1))),
}


def turned_cells(model, turn):
    """The tiles a model covers after some quarter turns."""
    size, cells = MODELS[model].size, MODELS[model].cells
    for _ in range(turn % 4):
        cells = tuple((size - 1 - y, x) for x, y in cells)
    return cells


def _turns(model, count=4):
    return tuple((model, turn) for turn in range(count))


OUTDOOR, INDOOR, ANYWHERE = "outdoor", "indoor", "anywhere"
PLACE_WORDS = {
    OUTDOOR: "Outdoors only.",
    INDOOR: "Indoors only.",
    ANYWHERE: "Indoors or outdoors.",
}


@dataclass(frozen=True)
class Placeable:
    name: str
    where: str
    shapes: tuple
    station: str | None = None  # the crafting table it is
    solid: bool = True
    light: int = 0  # how far it lights the night, in pixels
    frames: int = 1


PLACEABLES = {
    item.name: item
    for item in (
        Placeable("Wooden Fence", OUTDOOR, _turns("fence", 2) + _turns("fence_corner")),
        Placeable("Fence Gate", OUTDOOR, _turns("gate"), solid=False),
        Placeable("Stone Wall", OUTDOOR, _turns("wall", 2) + _turns("wall_corner")),
        Placeable("Torch", OUTDOOR, _turns("torch", 1), light=170, frames=4),
        Placeable("Scarecrow", OUTDOOR, _turns("scarecrow")),
        Placeable("Farm Sign", OUTDOOR, _turns("sign")),
        Placeable("Tapayan", OUTDOOR, _turns("tapayan", 1), "winery"),
        Placeable("Bamboo Irrigator", OUTDOOR, _turns("irrigator")),
        Placeable("Saw Bench", OUTDOOR, _turns("saw_bench"), "sawbench"),
        Placeable("Forge", OUTDOOR, _turns("forge"), "forge", light=150),
        Placeable("Stool", INDOOR, _turns("stool", 2)),
        Placeable("Table", INDOOR, _turns("table")),
        Placeable("Shelf", INDOOR, _turns("shelf")),
        Placeable("Potion Table", INDOOR, _turns("potion_table"), "potions"),
        Placeable("Wooden Crate", ANYWHERE, _turns("crate", 1)),
        Placeable("Flower Pot", ANYWHERE, _turns("flower_pot")),
        Placeable("Carved Anito", ANYWHERE, _turns("anito")),
        Placeable("Iron Lamp", ANYWHERE, _turns("lamp"), light=150),
        Placeable("Workbench", ANYWHERE, _turns("workbench"), "workbench"),
        Placeable("Cooking Pot", ANYWHERE, _turns("cooking_pot"), "kitchen", light=110),
        Placeable("Anvil", ANYWHERE, _turns("anvil"), "anvil"),
    )
}

# What belongs to the old pasture. Nobody carries these: obj/farm/ranch.py sets them up.
FIXED = {
    item.name: item
    for item in (
        Placeable("Broken Fence", OUTDOOR, _turns("broken_fence")),
        Placeable("Fence Stump", OUTDOOR, _turns("fence_stump", 2), solid=False),
        Placeable("Fallen Coop", OUTDOOR, _turns("fallen_coop", 1)),
        Placeable("Pasture Fence", OUTDOOR, _turns("fence", 2) + _turns("fence_corner")),
        Placeable("Shut Gate", OUTDOOR, (("shut_gate", 0),)),
        Placeable("Open Gate", OUTDOOR, (("gate", 2),), solid=False),
        Placeable("Kulungan", OUTDOOR, _turns("coop", 1)),
        Placeable("Big Kulungan", OUTDOOR, _turns("big_coop", 1)),
        Placeable("Trough", OUTDOOR, _turns("trough", 1)),
        Placeable("Full Trough", OUTDOOR, _turns("full_trough", 1)),
    )
}
EVERYTHING = {**PLACEABLES, **FIXED}
