"""The dining table with its plate and mug."""

from obj.interior.prop import InteriorProp


class Table(InteriorProp):
    """A plank table with a bowl and a mug, aligned along the room's y axis."""

    sprite = "table"
    height = 62
    footprint = (1, 2)
    blocks = True
