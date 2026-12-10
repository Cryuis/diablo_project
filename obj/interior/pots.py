"""The cluster of clay pots in the room's corner."""

from obj.interior.prop import InteriorProp


class Pots(InteriorProp):
    """Three clay pots grouped on the floor."""

    sprite = "pots"
    height = 44
    footprint = (1, 1)
    blocks = True
