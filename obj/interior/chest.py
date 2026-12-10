"""The banded storage chest."""

from obj.interior.prop import InteriorProp


# What the cottage chest holds. The spinach cards under assets/HUD are used as
# the item art when the loot window lists it.
CHEST_LOOT = (
    {
        "name": "Spinach Seeds",
        "count": 1,
        "description": "Seed for a spinach patch.",
        "icon": "assets/HUD/spinach_seed.png",
    },
    {
        "name": "Spinach",
        "count": 2,
        "description": "A bundle of leafy spinach.",
        "icon": "assets/HUD/spinach.png",
    },
)


class Chest(InteriorProp):
    """An iron-bound chest tucked into a corner."""

    sprite = "chest"
    height = 58
    footprint = (1, 1)
    blocks = True
