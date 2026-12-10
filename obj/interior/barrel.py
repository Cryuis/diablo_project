"""The wooden storage barrel."""

from obj.interior.prop import InteriorProp


class Barrel(InteriorProp):
    """A hooped barrel standing against the wall."""

    sprite = "barrel"
    height = 54
    footprint = (1, 1)
    blocks = True
