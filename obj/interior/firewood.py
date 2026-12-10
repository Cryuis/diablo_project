"""The firewood stack beside the hearth."""

from obj.interior.prop import InteriorProp


class Firewood(InteriorProp):
    """A low pile of logs beside the hearth."""

    sprite = "firewood"
    height = 30
    footprint = (1, 1)
    blocks = False
    draw_offset = (0, 8)
