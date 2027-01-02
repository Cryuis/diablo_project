"""What the fruit seller and the vegetable seller ask for.

Each morning both offer three pieces of work: an easy, a medium and a hard one.
Nobody is asked for a crop that cannot be grown in time.
"""

from dataclasses import asdict, dataclass

from obj.items.catalog import CROPS, FRUIT_KEYS, ITEMS, STATIONS

GIVERS = {"seeds": "Aling Sinta", "vegetables": "Mang Berto"}  # by shop
SIZES = ("Easy", "Medium", "Hard")
XP = {"Easy": 30, "Medium": 60, "Hard": 110}
PAY = 1.25  # times what the goods would sell for
# What they ask to be made: (recipe place, recipe, how many).
CRAFTS = {
    "seeds": (
        ("kitchen", "kalamansi_juice", 3), ("kitchen", "buko_juice", 3), ("kitchen", "banana_cue", 4),
        ("kitchen", "jam", 2), ("kitchen", "dried_mango", 2), ("workbench", "crate", 4),
        ("winery", "ubas_wine", 2), ("winery", "duhat_wine", 2), ("winery", "mango_wine", 2),
        ("winery", "lambanog", 2),
    ),
    "vegetables": (
        ("workbench", "scarecrow", 2), ("workbench", "torch", 8),
        ("workbench", "crate", 3), ("kitchen", "pinakbet", 2), ("kitchen", "sinangag", 2),
        ("winery", "tapuy", 2),
    ),
}
# Farming experience needed for each level from 2 on, in all.
LEVELS = (60, 160, 300, 480, 700, 980, 1320, 1740, 2250)
MAX_LEVEL = len(LEVELS) + 1
UNLOCKS = {
    2: "You can make a Tapayan, a jar for wine.",
    3: "The West Field can be cleared. Look for its sign.",
    5: "The Pond Field can be cleared. Rice grows there.",
    7: "You can make the Bamboo Irrigator.",
    10: "The Forest Field can be cleared, and Mang Tano can rebuild the old pasture.",
}


def level_for(xp):
    return 1 + sum(xp >= need for need in LEVELS)


def level_span(level):
    """The experience at which a level begins and ends."""
    return (0, *LEVELS)[level - 1], LEVELS[min(level, len(LEVELS)) - 1]


@dataclass
class Quest:
    giver: str  # the shop
    size: str
    title: str
    wants: dict  # item name: how many
    gold: int
    xp: int
    gift: tuple  # (seeds, how many)
    days: int  # how long he has
    due: int | None = None  # the farm day after which it is too late

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        return cls(**{**data, "gift": tuple(data["gift"])})


def worth(name):
    spec = ITEMS[name]
    return max(spec["sell"], spec["buy"] * 0.8)


class Season:
    """What can still be grown: the season, its days left, and the one after it."""

    def __init__(self, now, days_left, coming, paddy=False):
        self.now, self.days_left, self.coming, self.paddy = now, days_left, coming, paddy

    def days_for(self, crop):
        """Days from a seed in the ground today to a harvest, or None if it cannot be."""
        if not crop.grows_in(self.now) or crop.paddy and not self.paddy:
            return None
        if crop.grows_in(self.coming) or crop.days + 1 <= self.days_left:
            return crop.days
        return None

    def last_day(self, crop, days):
        """How long an order for it may run before the season takes the crop."""
        return days if crop.grows_in(self.coming) else min(days, self.days_left)


def _crops(giver, season):
    return [
        crop for crop in CROPS.values()
        if (crop.key in FRUIT_KEYS) == (giver == "seeds") and season.days_for(crop) is not None
    ]


def _gold(wants):
    return 5 * round((15 + PAY * sum(worth(name) * count for name, count in wants.items())) / 5)


def _harvest_quest(rng, giver, size, crop, season):
    easy = size == "Easy"
    if crop.regrows:
        picks = rng.choice((1, 2) if easy else (3, 4))
    else:
        picks = rng.randint(4, 6) if easy else rng.randint(8, 12)
    wants = {crop.name: picks * crop.harvest}
    spare = 3 if easy else 4
    days = season.last_day(crop, crop.days + spare + (crop.days_again if crop.regrows and not easy else 0))
    gift = crop.seed_name, 1 if crop.regrows else 3 if easy else 5
    return Quest(giver, size, f"Bring {picks * crop.harvest} {crop.name}", wants,
                 _gold(wants), XP[size], gift, days)


MANY = {"Torch": "Torches", "Scarecrow": "Scarecrows", "Wooden Crate": "Wooden Crates"}


def _craft_quest(rng, giver, season, level, crops):
    able = []
    by_name = {crop.name: crop for crop in CROPS.values()}
    for place, key, count in CRAFTS[giver]:
        recipe = STATIONS[place][1][key]
        grown = [by_name[name] for name, _ in recipe["ingredients"] if name in by_name]
        if recipe["level"] <= level and all(season.days_for(crop) is not None for crop in grown):
            able.append((recipe, count, grown))
    recipe, count, grown = rng.choice(able)
    days = max([season.last_day(crop, crop.days * 3 // 2 + 4) for crop in grown], default=6)
    wants = {recipe["name"]: count}
    crop = rng.choice(crops)
    gift = crop.seed_name, 1 if crop.regrows else 6
    return Quest(giver, "Hard", f"Make {count} {MANY.get(recipe['name'], recipe['name'])}", wants, _gold(wants), XP["Hard"], gift, days)


def morning_offers(rng, giver, season, level):
    """An easy, a medium and a hard piece of work."""
    crops = sorted(_crops(giver, season), key=lambda crop: crop.seed_price)
    if not crops:
        return []
    half = crops[: max(1, (len(crops) + 1) // 2)]
    easy = rng.choice(half)
    medium = rng.choice([crop for crop in crops if crop is not easy] or crops)
    return [
        _harvest_quest(rng, giver, "Easy", easy, season),
        _harvest_quest(rng, giver, "Medium", medium, season),
        _craft_quest(rng, giver, season, level, crops),
    ]
