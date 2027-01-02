"""Everything that can be grown, made, bought and sold.

To add a fruit, add a line to FRUITS, a small picture for it in
tools/gothic/fruits.py, and the plant it grows on in tools/gothic/crops.py. Prices are in gold.
"""

from dataclasses import dataclass

from obj.items.placeables import PLACE_WORDS, PLACEABLES


SEASON_NAMES = ("Spring", "Summer", "Fall", "Winter")
SEASON_LETTERS = "SUFW"  # sUmmer, since Spring has the S
ALL_YEAR = SEASON_LETTERS


@dataclass(frozen=True)
class Crop:
    key: str
    name: str  # the item you pick
    english: str
    habit: str  # tree, palm, bush, vine or ground: the kind of plant
    pace: float  # how long it takes to ripen; 1.0 is spinach
    seed_price: int
    price: int
    harvest: int = 1  # how many are picked at once
    regrows: bool = False  # keeps standing and bears again
    seasons: str = ALL_YEAR  # first letters of the seasons it grows in
    paddy: bool = False  # only grows in the wet soil of the pond field

    @property
    def seed_name(self):
        return f"{self.name} Seeds"

    @property
    def days(self):
        """Watered days from seed to the first harvest."""
        per_pace = {"tree": 6, "palm": 6, "bush": 6, "vine": 5, "ground": 5}.get(self.habit, 4)
        return max(3, round(per_pace * self.pace))

    @property
    def is_tree(self):
        return self.habit in ("tree", "palm")

    @property
    def days_again(self):
        """Days from one harvest to the next, for what bears again and again."""
        return max(2, round(self.days / 2))

    def grows_in(self, season):
        """Whether it lives and bears in a season; out of season it withers."""
        return SEASON_LETTERS[SEASON_NAMES.index(str(season))] in self.seasons

    @property
    def season_words(self):
        if self.seasons == ALL_YEAR:
            return "all year"
        names = [name for name in SEASON_NAMES if self.grows_in(name)]
        return "in " + (" and ".join(names) if len(names) < 3 else f"{', '.join(names[:-1])} and {names[-1]}")


# When each crop grows and bears, close to its real season in the Philippines.
# Those not listed grow all year.
SEASONS = {
    "spinach": "SFW", "cabbage": "SFW",
    "atis": "UF", "abukado": "UF", "balimbing": "FW", "batwan": "UF", "caimito": "WS",
    "chico": "WS", "dalandan": "FW", "dalanghita": "FW", "dayap": "UF", "duhat": "SU",
    "durian": "UF", "guyabano": "UF", "kamias": "SU", "kasoy": "WS", "langka": "SU",
    "lanzones": "F", "mabolo": "UF", "makopa": "SU", "mangga": "SU", "mangosteen": "UF",
    "melon": "SU", "pakwan": "WS", "pili": "UF", "pinya": "SU", "rambutan": "UF",
    "palay": "UF", "sitaw": "SU", "kalabasa": "UF", "gabi": "UF", "bawang": "WS",
    "sampalok": "WS", "santol": "UF", "suha": "FW", "tiesa": "FW", "ubas": "WS",
}


TREE_PRICE = 2  # a tree bears for years, so its seed costs this many times the listed price


def _tree(key, name, english, pace, seed, price, harvest=2, habit="tree"):
    return Crop(key, name, english, habit, pace, seed * TREE_PRICE, price, harvest, True,
                SEASONS.get(key, ALL_YEAR))


FRUITS = (
    _tree("atis", "Atis", "Sugar apple", 1.3, 60, 22),
    _tree("abukado", "Abukado", "Avocado", 1.6, 80, 30),
    _tree("balimbing", "Balimbing", "Starfruit", 1.2, 50, 18),
    _tree("batwan", "Batwan", "Native souring fruit", 1.2, 45, 11, 3),
    _tree("bayabas", "Bayabas", "Guava", 1.0, 40, 14),
    _tree("buko", "Buko", "Young coconut", 1.8, 90, 34, 2, "palm"),
    _tree("caimito", "Caimito", "Star apple", 1.5, 70, 26),
    _tree("chico", "Chico", "Sapodilla", 1.4, 60, 22),
    _tree("dalandan", "Dalandan", "Native orange", 1.2, 50, 17),
    _tree("dalanghita", "Dalanghita", "Tangerine", 1.2, 50, 17),
    _tree("dayap", "Dayap", "Lime", 1.0, 40, 12),
    _tree("duhat", "Duhat", "Java plum", 1.3, 55, 13, 3),
    _tree("durian", "Durian", "Durian", 2.4, 160, 95, 1),
    _tree("guyabano", "Guyabano", "Soursop", 1.7, 85, 48, 1),
    _tree("kalamansi", "Kalamansi", "Philippine lime", 0.9, 35, 7, 4, "bush"),
    _tree("kamias", "Kamias", "Bilimbi", 1.0, 35, 8, 3),
    _tree("kasoy", "Kasoy", "Cashew", 1.6, 75, 28),
    _tree("langka", "Langka", "Jackfruit", 2.2, 140, 85, 1),
    _tree("lanzones", "Lanzones", "Lanzones", 1.8, 95, 24, 3),
    _tree("mabolo", "Mabolo", "Velvet apple", 1.6, 75, 28),
    _tree("makopa", "Makopa", "Wax apple", 1.1, 45, 11, 3),
    _tree("mangga", "Mangga", "Mango", 1.7, 100, 38),
    _tree("mangosteen", "Mangosteen", "Mangosteen", 2.0, 120, 48),
    Crop("melon", "Melon", "Cantaloupe", "vine", 1.2, 25, 52, seasons=SEASONS["melon"]),
    Crop("pakwan", "Pakwan", "Watermelon", "vine", 1.4, 30, 68, seasons=SEASONS["pakwan"]),
    _tree("papaya", "Papaya", "Papaya", 1.3, 55, 22, 2, "palm"),
    _tree("pili", "Pili", "Pili nut", 1.7, 80, 21, 3),
    Crop("pinya", "Pinya", "Pineapple", "ground", 1.5, 35, 74, seasons=SEASONS["pinya"]),
    _tree("rambutan", "Rambutan", "Rambutan", 1.7, 90, 23, 3),
    _tree("saging", "Saging", "Banana", 1.2, 55, 10, 5, "palm"),
    _tree("sampalok", "Sampalok", "Tamarind", 1.4, 55, 13, 3),
    _tree("santol", "Santol", "Cotton fruit", 1.4, 60, 22),
    _tree("suha", "Suha", "Pomelo", 1.8, 95, 36),
    _tree("tiesa", "Tiesa", "Eggfruit", 1.4, 60, 22),
    _tree("ubas", "Ubas", "Grapes", 1.2, 65, 13, 4, "vine"),
)
VEGETABLES = (
    Crop("spinach", "Spinach", "Spinach", "leaf", 1.0, 8, 18, seasons=SEASONS["spinach"]),
    Crop("cabbage", "Cabbage", "Cabbage", "leaf", 1.0, 10, 24, seasons=SEASONS["cabbage"]),
    Crop("talong", "Talong", "Eggplant", "leaf", 1.5, 30, 8, 2, True),
    Crop("sitaw", "Sitaw", "String beans", "leaf", 1.5, 35, 9, 2, True, SEASONS["sitaw"]),
    Crop("kalabasa", "Kalabasa", "Squash", "vine", 1.6, 25, 72, seasons=SEASONS["kalabasa"]),
    Crop("gabi", "Gabi", "Taro", "leaf", 1.5, 14, 38, seasons=SEASONS["gabi"]),
    Crop("bawang", "Bawang", "Garlic", "leaf", 1.25, 12, 30, seasons=SEASONS["bawang"]),
    Crop("palay", "Palay", "Rice", "leaf", 1.5, 12, 15, 3, seasons=SEASONS["palay"], paddy=True),
)
CROPS = {crop.key: crop for crop in VEGETABLES + FRUITS}
FRUIT_KEYS = frozenset(crop.key for crop in FRUITS)
CROP_BY_SEED = {crop.seed_name: crop for crop in CROPS.values()}

ICONS = "assets/items"
ITEMS = {}


def _item(name, description, buy=0, sell=0, icon=None, group="goods", **extra):
    file = icon or f"{ICONS}/{name.lower().replace(' ', '_').replace('-', '_')}.png"
    ITEMS[name] = dict(
        name=name, description=description, buy=buy, sell=sell, icon=file, group=group, **extra
    )


for _crop in FRUITS:
    _again = f" Ripe in {_crop.days} days." + (" Bears again and again." if _crop.regrows else "")
    _item(_crop.name, f"{_crop.english}. Eat it, sell it, or cook with it.", 0, _crop.price,
          f"{ICONS}/{_crop.key}.png", "produce", health=8, mana=4)
    _item(_crop.seed_name, f"{_crop.english}. Grows {_crop.season_words}.{_again}",
          _crop.seed_price, _crop.seed_price // 3, f"{ICONS}/{_crop.key}_seeds.png", "seeds")
for _crop in VEGETABLES:
    _words = (f"Fresh {_crop.key} from your garden." if _crop.name == _crop.english
              else f"{_crop.english}, fresh from your garden.")
    _item(_crop.name, _words, 0, _crop.price, f"{ICONS}/{_crop.key}.png", "produce")
    _words = "" if _crop.name == _crop.english else f"{_crop.english}. "
    _words += "Grows only in the Pond Field" if _crop.paddy else "Plant in tilled soil. Grows"
    _words += f", {_crop.season_words}." if _crop.paddy else f" {_crop.season_words}."
    _words += f" Ripe in {_crop.days} days." + (" Bears again and again." if _crop.regrows else "")
    _words += " Keeps night creatures off the crops around it." if _crop.key == "bawang" else ""
    _item(_crop.seed_name, _words, _crop.seed_price, max(2, _crop.seed_price // 3),
          f"{ICONS}/{_crop.key}_seeds.png", "seeds")

# Materials
_item("Logs", "Rough logs from a felled tree.", 30, 5, "assets/HUD/logs.png", "materials")
_item("Sapling", "A young tree, ready to plant.", 12, 4, "assets/HUD/sapling.png", "materials")
_item("Stone", "A chunk of broken stone.", 18, 4, "assets/tiles/rock.png", "materials")
_item("Planks", "Sawn boards. Used at the workbench and by the carpenter.", 10, 3, group="materials")
_item("Stone Block", "A squared block of stone.", 0, 13, group="materials")
_item("Iron Ingot", "Smelted iron. The anvil needs it.", 60, 24, group="materials")
_item("Compost", "Use it on a planted plot to make the crop grow faster.", 18, 5, group="materials")
# Woodwork
_item("Wooden Crate", "A sturdy crate. Traders pay well for it.", 0, 28)
_item("Stool", "A plain wooden stool.", 0, 20)
_item("Carved Anito", "A small guardian figure, carved with care.", 0, 62)
_item("Toy Bangka", "A little outrigger boat for children.", 0, 34)
# Made at the workbench to be set down on the farm or in the house
_item("Wooden Fence", "Keeps the farm tidy.", 0, 2)
_item("Fence Gate", "An open gate to walk through.", 0, 7)
_item("Stone Wall", "A low wall of squared stone.", 0, 6)
_item("Torch", "Burns all night and lights the dark.", 0, 4)
_item("Scarecrow", "Keeps night creatures off the crops within 6 steps.", 0, 12)
_item("Tapayan", "A clay jar for making wine. Click it when it stands.", 0, 20)
_item("Bamboo Irrigator", "Waters the 24 plots around it every morning.", 0, 30)
_item("Farm Sign", "Shows everyone whose land this is.", 0, 5)
_item("Saw Bench", "Cuts more planks from every log.", 0, 32)
_item("Forge", "Smelts stone into iron.", 0, 70)
_item("Table", "A table laid for one.", 0, 14)
_item("Shelf", "Full of jars and boxes.", 0, 20)
_item("Potion Table", "For brewing potions at home.", 0, 48)
_item("Flower Pot", "Red and yellow blooms in clay.", 0, 9)
_item("Workbench", "A second place to work.", 0, 22)
_item("Cooking Pot", "Cook what you grow.", 0, 44)
_item("Anvil", "Work iron at home.", 0, 100)
# Ironwork
_item("Nails", "A pouch of iron nails.", 0, 11, group="materials")
_item("Iron Lamp", "A lamp of beaten iron.", 0, 80)
_item("Bolo Knife", "A broad field knife.", 0, 98)
# From the kitchen
_item("Kalamansi Juice", "Sour and cold.", 0, 38, group="produce", health=15, mana=25)
_item("Buko Juice", "Straight from the shell.", 0, 48, group="produce", health=30, mana=15)
_item("Mango Jam", "Sweet and thick.", 0, 104, group="produce", health=35)
_item("Sinigang", "A sour, hot soup.", 0, 76, group="produce", health=60, mana=10)
_item("Fruit Salad", "A bowl of everything ripe.", 0, 118, group="produce", health=45, mana=45)
_item("Banana Cue", "Fried bananas in burnt sugar.", 0, 46, group="produce", health=30, mana=10)
_item("Patuka", "Grain for hens. Pour it into the trough of the pasture.", 6, 2, group="seeds")
_item("Egg", "Still warm. Hens lay one a day when they have eaten.", 0, 45, group="produce", health=10)
_item("Torta", "Eggs fried with talong.", 0, 128, group="produce", health=60, mana=15)
_item("Dried Mango", "Sweet strips, dried in the sun.", 0, 98, group="produce", health=25, mana=10)
_item("Pinakbet", "Vegetables cooked down in their own juice.", 0, 142, group="produce", health=70, mana=20)
_item("Sinangag", "Rice fried with garlic.", 0, 84, group="produce", health=50, mana=10)
# From the wine jar
_item("Ubas Wine", "Dark and sweet. Festive tables want it.", 0, 130, group="produce", health=20, mana=40)
_item("Duhat Wine", "Purple as the night.", 0, 110, group="produce", health=20, mana=40)
_item("Mango Wine", "Golden and strong.", 0, 190, group="produce", health=25, mana=45)
_item("Lambanog", "Clear coconut spirit. Sip it.", 0, 165, group="produce", health=10, mana=60)
_item("Tapuy", "Rice wine for guests and spirits.", 0, 135, group="produce", health=30, mana=50)
# Potions
_item("Healing Potion", "Restores 35 health", 45, 18, group="potions", health=35)
_item("Mana Potion", "Restores 35 mana", 45, 18, group="potions", mana=35)
_item("Greater Healing Potion", "Restores 80 health", 110, 62, group="potions", health=80)
_item("Greater Mana Potion", "Restores 80 mana", 110, 62, group="potions", mana=80)
_item("Elixir", "Restores all health and mana", 0, 240, group="potions", health=999, mana=999)
# Tools
_item("Hoe", "An iron hoe. Good for working the soil.", 40, 0, "assets/HUD/hoe.png", "tools")
_item("Axe", "A hand axe. Good for chopping trees.", 40, 0, "assets/HUD/axe.png", "tools")
_item("Pickaxe", "A miner's pickaxe. Good for breaking stone.", 40, 0, "assets/HUD/pickaxe.png", "tools")
_item("Kampilan", "A long sword of the old chiefs. Ready it, then click an enemy, or press Space.", 180, 60,
      "assets/items/kampilan.png", "tools")
_item("Watering Can", "An empty watering can. Refill it at any water.", 40, 0,
      "assets/HUD/watering can.png", "tools", filled=False, water_charges=0)

for _name, _placeable in PLACEABLES.items():
    ITEMS[_name]["description"] += f" {PLACE_WORDS[_placeable.where]}"

# What the anvil does to a tool the player carries: (tool, new title, words, changes).
UPGRADES = {
    "steel_axe": ("Axe", "Steel Axe", "Fells trees in half the blows.", {"power": 2}),
    "steel_pickaxe": ("Pickaxe", "Steel Pickaxe", "Breaks stone in half the blows.", {"power": 2}),
    "steel_hoe": ("Hoe", "Steel Hoe", "Tills three plots with one swing.", {"power": 2}),
    "steel_kampilan": ("Kampilan", "Royal Kampilan", "Cuts half again as deep.", {"power": 2}),
    "large_can": ("Watering Can", "Large Watering Can", "Holds water for 12 plots and waters three at once.", {"capacity": 12, "power": 2}),
}


def _recipe(key, name, *ingredients, makes=1, effect=None, upgrade=None, tab=None,
            level=1, hours=0):
    """One thing to make. Some need a farming level, and wine needs hours in the jar."""
    words = effect or (UPGRADES[upgrade][2] if upgrade else ITEMS[name]["description"])
    return key, dict(name=name, ingredients=ingredients, makes=makes, effect=words, upgrade=upgrade, tab=tab,
                     level=level, hours=hours)


STATIONS = {
    "workbench": ("Workbench", dict((
        _recipe("planks", "Planks", ("Logs", 1), makes=2, tab="Materials"),
        _recipe("stone_block", "Stone Block", ("Stone", 2), tab="Materials"),
        _recipe("compost", "Compost", ("Logs", 1), ("Sapling", 1), makes=3, tab="Materials"),
        _recipe("fence", "Wooden Fence", ("Planks", 1), makes=2, tab="Outdoor"),
        _recipe("gate", "Fence Gate", ("Planks", 2), tab="Outdoor"),
        _recipe("wall", "Stone Wall", ("Stone Block", 1), makes=2, tab="Outdoor"),
        _recipe("torch", "Torch", ("Logs", 1), makes=2, tab="Outdoor"),
        _recipe("scarecrow", "Scarecrow", ("Logs", 1), ("Planks", 1), tab="Farm"),
        _recipe("patuka", "Patuka", ("Palay", 1), makes=4, tab="Materials"),
        _recipe("sign", "Farm Sign", ("Planks", 1), tab="Outdoor"),
        _recipe("tapayan", "Tapayan", ("Stone", 4), ("Logs", 1), tab="Farm", level=2),
        _recipe("irrigator", "Bamboo Irrigator", ("Logs", 2), ("Nails", 2), tab="Farm", level=7),
        _recipe("saw_bench", "Saw Bench", ("Logs", 2), ("Iron Ingot", 1), tab="Outdoor"),
        _recipe("forge", "Forge", ("Stone Block", 6), ("Logs", 2), tab="Outdoor"),
        _recipe("stool", "Stool", ("Planks", 3), tab="Indoor"),
        _recipe("table", "Table", ("Planks", 4), tab="Indoor"),
        _recipe("shelf", "Shelf", ("Planks", 6), tab="Indoor"),
        _recipe("potion_table", "Potion Table", ("Planks", 6), ("Stone Block", 2), ("Healing Potion", 1), tab="Indoor"),
        _recipe("crate", "Wooden Crate", ("Planks", 4), tab="Anywhere"),
        _recipe("flower_pot", "Flower Pot", ("Stone", 1), ("Sapling", 1), tab="Anywhere"),
        _recipe("workbench", "Workbench", ("Planks", 6), ("Stone Block", 1), tab="Anywhere"),
        _recipe("cooking_pot", "Cooking Pot", ("Iron Ingot", 2), ("Stone", 3), tab="Anywhere"),
        _recipe("anvil", "Anvil", ("Iron Ingot", 5), ("Logs", 1), tab="Anywhere"),
    ))),
    "potions": ("Potion Table", dict((
        _recipe("healing", "Healing Potion", ("Spinach", 1), ("Logs", 1)),
        _recipe("mana", "Mana Potion", ("Spinach Seeds", 1), ("Sapling", 1)),
        _recipe("greater_healing", "Greater Healing Potion", ("Guyabano", 1), ("Kalamansi", 2)),
        _recipe("greater_mana", "Greater Mana Potion", ("Duhat", 3), ("Makopa", 1)),
        _recipe("elixir", "Elixir", ("Durian", 1), ("Mangosteen", 1), ("Lanzones", 2)),
    ))),
    "anvil": ("Anvil", dict((
        _recipe("nails", "Nails", ("Iron Ingot", 1), makes=5),
        _recipe("bolo", "Bolo Knife", ("Iron Ingot", 2), ("Planks", 1)),
        _recipe("lamp", "Iron Lamp", ("Iron Ingot", 1), ("Nails", 2)),
        _recipe("steel_axe", "Steel Axe", ("Iron Ingot", 3), ("Planks", 2), upgrade="steel_axe"),
        _recipe("steel_pickaxe", "Steel Pickaxe", ("Iron Ingot", 3), ("Planks", 2), upgrade="steel_pickaxe"),
        _recipe("steel_hoe", "Steel Hoe", ("Iron Ingot", 3), ("Planks", 2), upgrade="steel_hoe"),
        _recipe("steel_kampilan", "Royal Kampilan", ("Iron Ingot", 5), ("Planks", 1), upgrade="steel_kampilan"),
        _recipe("large_can", "Large Watering Can", ("Iron Ingot", 4), upgrade="large_can"),
    ))),
    "forge": ("Forge", dict((
        _recipe("ingot", "Iron Ingot", ("Stone", 4), ("Logs", 1)),
    ))),
    "sawbench": ("Saw Bench", dict((
        _recipe("planks", "Planks", ("Logs", 1), makes=4),
        _recipe("stool", "Stool", ("Planks", 3)),
        _recipe("toy", "Toy Bangka", ("Planks", 3), ("Nails", 1)),
        _recipe("anito", "Carved Anito", ("Logs", 2), ("Nails", 1)),
    ))),
    "kitchen": ("Cooking Pot", dict((
        _recipe("kalamansi_juice", "Kalamansi Juice", ("Kalamansi", 3)),
        _recipe("buko_juice", "Buko Juice", ("Buko", 1)),
        _recipe("banana_cue", "Banana Cue", ("Saging", 3)),
        _recipe("sinigang", "Sinigang", ("Sampalok", 2), ("Kamias", 1), ("Spinach", 1)),
        _recipe("jam", "Mango Jam", ("Mangga", 2)),
        _recipe("salad", "Fruit Salad", ("Papaya", 1), ("Pinya", 1)),
        _recipe("dried_mango", "Dried Mango", ("Mangga", 2)),
        _recipe("pinakbet", "Pinakbet", ("Talong", 2), ("Kalabasa", 1), ("Bawang", 1)),
        _recipe("torta", "Torta", ("Egg", 2), ("Talong", 2)),
        _recipe("sinangag", "Sinangag", ("Palay", 2), ("Bawang", 1)),
    ))),
    "winery": ("Tapayan", dict((
        _recipe("ubas_wine", "Ubas Wine", ("Ubas", 6), level=2, hours=24),
        _recipe("duhat_wine", "Duhat Wine", ("Duhat", 5), level=2, hours=24),
        _recipe("mango_wine", "Mango Wine", ("Mangga", 3), level=2, hours=30),
        _recipe("lambanog", "Lambanog", ("Buko", 3), level=2, hours=30),
        _recipe("tapuy", "Tapuy", ("Palay", 6), level=2, hours=24),
    ))),
}


@dataclass(frozen=True)
class Shop:
    key: str
    name: str
    trade: str
    keeper: str
    look: str  # assets/char/npc/keeper_<look>.png
    welcome: str
    stock: tuple
    buys: tuple  # groups of goods the keeper takes


SHOPS = {
    shop.key: shop
    for shop in (
        Shop("seeds", "Binhi", "Fruit & Tree Seeds", "Aling Sinta", "sinta",
             "Every fruit tree on the island, and work for a good farmer.",
             tuple(crop.seed_name for crop in FRUITS), ("produce", "seeds")),
        Shop("vegetables", "Gulayan", "Vegetables & Rice", "Mang Berto", "berto",
             "Greens feed the village. Plant some, and bring me what I ask for.",
             tuple(crop.seed_name for crop in VEGETABLES) + ("Compost",), ("produce", "seeds")),
        Shop("animals", "Alagaan", "Animals & Builder", "Mang Tano", "tano",
             "I know that old pasture. With gold and good planks, my men can raise it again.",
             ("Patuka",), ("produce",)),
        Shop("general", "Tindahan", "General Store", "Mang Ador", "ador",
             "Buying, selling, anything at all.",
             ("Hoe", "Axe", "Pickaxe", "Watering Can", "Logs", "Stone", "Sapling", "Planks",
              "Compost", "Healing Potion", "Mana Potion"),
             ("produce", "seeds", "materials", "goods", "potions")),
        Shop("smith", "Panday", "Blacksmith", "Panday Bakal", "bakal",
             "Bring me stone and I will show you iron.",
             ("Kampilan", "Iron Ingot", "Stone", "Axe", "Pickaxe", "Hoe"), ("materials", "goods")),
        Shop("healer", "Albularyo", "Potions & Herbs", "Apo Ilaya", "ilaya",
             "Something for the body, or for the spirit?",
             ("Healing Potion", "Mana Potion", "Greater Healing Potion", "Greater Mana Potion",
              "Spinach Seeds", "Sapling"),
             ("potions", "produce")),
        Shop("carpenter", "Karpintero", "Woodwork", "Mang Isko", "isko",
             "Good wood, straight cuts. The saw bench is yours to use.",
             ("Logs", "Planks", "Sapling"), ("materials", "goods")),
    )
}


def make_item(name, count=1):
    """A new item for the pack or the belt."""
    spec = ITEMS[name]
    item = {"name": name, "description": spec["description"], "icon": spec["icon"], "count": count}
    for key in ("filled", "water_charges"):
        if key in spec:
            item[key] = spec[key]
    return item


def food_energy(name):
    """How much energy an item gives back: food and juice do, and the elixir."""
    spec = ITEMS[name]
    if name == "Elixir":
        return 999
    if spec["group"] != "produce" or not spec.get("health"):
        return 0
    return 12 + round(spec["health"] * 0.8)


QUALITY_NAMES = ("", "Silver", "Golden")
QUALITY_WORTH = (1.0, 1.25, 1.5)


def sell_price(item):
    """What one of an item is worth to a trader; 0 if it is not for sale."""
    price = ITEMS.get(item["name"], {}).get("sell", 0)
    return round(price * QUALITY_WORTH[item.get("quality", 0)])
