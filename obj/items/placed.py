"""What the player has set down, and how it looks."""

from dataclasses import dataclass
import json
from pathlib import Path

import pygame

from obj.items.placeables import EVERYTHING, turned_cells

ART = Path(__file__).resolve().parents[2] / "assets/placeables"
ANCHORS = json.loads((ART / "anchors.json").read_text(encoding="utf-8"))
_pictures = {}


def placed_picture(name, shape, frame=0):
    """The picture of an item in one of its shapes, and its anchor."""
    item = EVERYTHING[name]
    model, turn = item.shapes[shape]
    file = f"{model}_{turn}" + (f"_{frame % item.frames}" if item.frames > 1 else "")
    if file not in _pictures:
        image = pygame.image.load(str(ART / f"{file}.png"))
        if pygame.display.get_surface() is not None:
            image = image.convert_alpha()
        _pictures[file] = image
    return _pictures[file], tuple(ANCHORS[f"{model}_{turn}"])


@dataclass(frozen=True)
class Placed:
    name: str
    shape: int  # which of the item's shapes
    base: tuple  # the tile its picture is anchored to
    cells: tuple

    @property
    def item(self):
        return EVERYTHING[self.name]

    turn = property(lambda self: self.shape)
    station = property(lambda self: self.item.station)
    light = property(lambda self: self.item.light)

    @property
    def depth(self):
        """Where it comes in the order of drawing, by its middle."""
        count = len(self.cells)
        return (
            sum(x + y for x, y in self.cells) / count,
            sum(x for x, _ in self.cells) / count,
        )

    def as_service(self):
        return {"service": ("craft", self.station), "reach": list(self.cells)}


class PlacedThings:
    """Everything set down in one place."""

    def __init__(self):
        self._things = {}
        self._cells = {}

    @staticmethod
    def base_from(tile, model, turn):
        """The anchor tile of a model whose first cell is on a tile."""
        first = min(turned_cells(model, turn), key=lambda c: (c[0] + c[1], c))
        return tile[0] - first[0], tile[1] - first[1]

    @classmethod
    def cells_from(cls, tile, model, turn):
        base = cls.base_from(tile, model, turn)
        return tuple((base[0] + x, base[1] + y) for x, y in turned_cells(model, turn))

    def add(self, name, model, turn, tile):
        shape = EVERYTHING[name].shapes.index((model, turn))
        thing = Placed(
            name, shape, self.base_from(tile, model, turn), self.cells_from(tile, model, turn)
        )
        self._things[thing.cells[0]] = thing
        self._cells.update(dict.fromkeys(thing.cells, thing))
        return thing

    def remove(self, thing):
        del self._things[thing.cells[0]]
        for cell in thing.cells:
            del self._cells[cell]

    def things(self):
        return list(self._things.values())

    def front_to_back(self):
        return sorted(self._things.values(), key=lambda thing: thing.depth, reverse=True)

    def at(self, tile):
        return self._cells.get(tuple(tile))

    def is_solid(self, x, y):
        thing = self._cells.get((x, y))
        return thing is not None and thing.item.solid
