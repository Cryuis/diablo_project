"""The low stool beside the table."""

from obj.interior.prop import InteriorProp


class Stool(InteriorProp):
    """A round stool the player can walk past."""

    sprite = "stool"
    height = 38
    footprint = (1, 1)
    blocks = False
