"""The old pasture (Pastulan) across the road from the hero's house, and the animals in it.

It begins as a wreck. From farming level 10 Mang Tano, who sells animals in town, can
rebuild it, and later make it bigger. Change the numbers in STAGES to change the game.
"""

from dataclasses import dataclass
import json
import math
from pathlib import Path
import random

import pygame

from obj.farm.fields import hours_words
from obj.foes.foe import facing
from obj.items.catalog import ITEMS, QUALITY_NAMES, make_item
from obj.items.placeables import EVERYTHING
from obj.items.placed import placed_picture

ART = Path(__file__).resolve().parents[2] / "assets/char/animals"
LAND = (35, 131, 16, 7)  # left, top, width, height, with its fence
GATE = (41, 137)  # it looks towards his house
SIGN_TILE = (43, 138)
COOP = (46, 132)  # the corner of the coop, small or big
TROUGH = (39, 133)
SHOP = "animals"  # the shop where it is all paid for
KEEPER = "Mang Tano"
PRICE = 150  # of one hen
FEED = "Patuka"
FEED_DAYS = 3  # the trough holds food for this many days
BED_HOUR, WAKE_HOUR = 18.3, 6.0
WALK = 26.0  # pixels a second
WOLF_IN = 0.35  # how likely a wolf comes through an open gate in a night
HURT_DAYS = 2
HEARTS = 100  # five hearts
NAMES = ("Tala", "Mutya", "Bituin", "Perlas", "Luningning", "Ligaya", "Hiyas", "Amihan", "Sampaguita", "Dalisay")
LOOKS = ("red_hen", "white_hen", "black_hen")


@dataclass(frozen=True)
class Stage:
    name: str
    words: str
    birds: int
    level: int = 1
    gold: int = 0
    planks: int = 0
    hours: int = 0


STAGES = (
    Stage("Old Pasture", "A wreck. Nobody has kept animals here for years.", 0),
    Stage("Pastulan", "A new fence, a gate, and a Kulungan for 4 hens.", 4, 10, 5000, 40, 24),
    Stage("Big Pastulan", "A big wooden Kulungan for 8 hens. They lay better eggs.", 8, 10, 12000, 80, 48),
)

_sheets = {}


def _sheet(look):
    """Its pictures by move, facing and frame, and where its feet are."""
    if look not in _sheets:
        about = json.loads((ART / f"{look}.json").read_text(encoding="utf-8"))
        sheet = pygame.image.load(str(ART / f"{look}.png"))
        if pygame.display.get_surface() is not None:
            sheet = sheet.convert_alpha()
        wide, high = about["cell"]
        frames, first = {}, 0
        for move, count in about["moves"].items():
            frames[move] = [
                [sheet.subsurface(((first + i) * wide, row * high, wide, high)) for i in range(count)]
                for row in range(8)
            ]
            first += count
        _sheets[look] = frames, about["foot"]
    return _sheets[look]


class Hen:
    def __init__(self, name, look, tile, hearts=20, hurt=0, petted=None):
        self.name, self.look = name, look
        self.x, self.y = map(float, tile)
        self.hearts, self.hurt, self.petted = hearts, hurt, petted  # petted: the farm day of the last time
        self.row = random.randrange(8)
        self.step_to = None
        self.goal = None
        self.clock = random.uniform(0, 3)
        self.walked = 0.0
        self.rest = random.uniform(0.5, 3)
        self.pecking = False
        self.inside = False
        self.lost = 0.0  # how long it has looked for its bed

    @property
    def tile(self):
        return round(self.x), round(self.y)

    def update(self, ranch, delta, bed_time):
        self.clock += delta
        if self.inside:
            if bed_time:
                return
            self.inside = False
            self.x, self.y = map(float, ranch.door)
            self.step_to, self.goal, self.rest = None, None, random.uniform(0, 1.5)
        if bed_time:
            self.lost += delta
            if self.tile == ranch.door and self.step_to is None or self.lost > 45:
                self.inside, self.lost, self.step_to, self.goal = True, 0.0, None, None
                return
            self.goal = ranch.door
        else:
            self.lost = 0.0
        if self.step_to is not None:
            self._walk(delta)
            return
        if self.goal is None or self.goal == self.tile:
            self.goal = None
            self.rest -= delta
            if self.rest <= 0:
                if random.random() < 0.55:
                    self.pecking, self.rest = not self.pecking, random.uniform(1.4, 3.2)
                else:
                    self.pecking, self.rest = False, random.uniform(0.6, 2.4)
                    self.goal = ranch.somewhere(self.tile)
            return
        self.pecking = False
        self.step_to = ranch.step_towards(self.tile, self.goal)
        if self.step_to is None:
            self.goal = None
        else:
            self.row = facing(self.step_to[0] - self.x, self.step_to[1] - self.y, self.row)

    def _walk(self, delta):
        dx, dy = self.step_to[0] - self.x, self.step_to[1] - self.y
        far = math.hypot((dx - dy) * 25, (dx + dy) * 12)
        go = WALK * (0.5 if self.hurt else 1) * delta
        self.walked += go
        if far <= go:
            self.x, self.y = map(float, self.step_to)
            self.step_to = None
        else:
            self.x += dx * go / far
            self.y += dy * go / far

    def picture(self):
        frames, foot = _sheet(self.look)
        if self.step_to is not None:
            row = frames["walk"][self.row]
            return row[int(self.walked / 2.6) % len(row)], foot
        if self.pecking:
            row = frames["peck"][self.row]
            return row[int(self.clock * 7) % len(row)], foot
        row = frames["idle"][self.row]
        return row[int(self.clock * 2) % len(row)], foot

    def body(self, ground):
        box = pygame.Rect(0, 0, 30, 32)
        box.midbottom = round(ground[0]), round(ground[1]) + 4
        return box


class Ranch:
    def __init__(self, game):
        self.game = game
        self.stage = 0
        self.work = None  # when the workers began
        self.hens = []
        self.eggs = {}  # tile: quality
        self.feed = 0
        self.gate_open = False
        self.things = []
        self._grow_weeds()
        self.set_up()

    # ---- what stands there ---------------------------------------------------------
    @property
    def door(self):
        """Where the ramp of the coop comes down."""
        return COOP[0] + (2 if self.stage > 1 else 1), COOP[1] + (4 if self.stage > 1 else 3)

    @staticmethod
    def border():
        left, top, wide, high = LAND
        right, low = left + wide - 1, top + high - 1
        shapes = {(x, y): 0 for x in range(left + 1, right) for y in (top, low)}
        shapes.update({(x, y): 1 for x in (left, right) for y in range(top + 1, low)})
        shapes.update({(left, top): 2, (right, top): 3, (right, low): 4, (left, low): 5})
        return shapes

    def holds(self, x, y):
        """Whether a tile lies inside the fence."""
        left, top, wide, high = LAND
        return left < x < left + wide - 1 and top < y < top + high - 1

    def _grow_weeds(self):
        """A place that nobody has kept is overgrown."""
        rng, tiles = random.Random(11), self.game.outdoor_world["tiles"]
        left, top, wide, high = LAND
        for y in range(top, top + high + 5):  # an open view from the house
            for x in range(left + 2, left + wide + 5):
                tiles[y][x]["tree"] = False
                if tiles[y][x]["object"] in ("bamboo", "banana"):
                    tiles[y][x]["object"] = None
        for _ in range(26):
            x, y = rng.randrange(left + 1, left + wide - 1), rng.randrange(top + 1, top + high - 1)
            if not tiles[y][x]["object"] and not tiles[y][x]["tree"]:
                tiles[y][x]["object"] = "weed"

    def _put(self, name, shape, tile):
        placed = self.game.placed["outdoor"]
        x, y = tile
        thing = placed.add(name, *EVERYTHING[name].shapes[shape], tile)
        for x, y in thing.cells:  # nothing grows through it
            self.game.outdoor_world["tiles"][y][x].update(object=None, tree=False)
        self.things.append(thing)

    def set_up(self):
        """Put up what belongs to this stage, in place of what stood there."""
        placed = self.game.placed["outdoor"]
        for thing in self.things:
            placed.remove(thing)
        self.things = []
        if self.stage == 0:
            rng = random.Random(4)
            for tile in self.border():
                luck = rng.random()
                if abs(tile[0] - GATE[0]) + abs(tile[1] - GATE[1]) <= 1 or luck > 0.68:
                    continue  # gone
                if luck < 0.42:
                    self._put("Broken Fence", rng.randrange(4), tile)
                else:
                    self._put("Fence Stump", rng.randrange(2), tile)
            self._put("Fallen Coop", 0, COOP)
            self._put("Trough", 0, TROUGH)
        else:
            left, top, wide, high = LAND
            tiles = self.game.outdoor_world["tiles"]
            for y in range(top, top + high):
                for x in range(left, left + wide):
                    if tiles[y][x]["object"] or tiles[y][x]["tree"]:
                        self.game.clear_land(x, y)
            for tile, shape in self.border().items():
                if tile != GATE:
                    self._put("Pasture Fence", shape, tile)
            self._put("Open Gate" if self.gate_open else "Shut Gate", 0, GATE)
            self._put("Big Kulungan" if self.stage > 1 else "Kulungan", 0, COOP)
            self._put("Full Trough" if self.feed else "Trough", 0, TROUGH)
        x, y = SIGN_TILE
        self.game.outdoor_world["tiles"][y][x].update(object="farm_sign", tree=False)
        self.game._rock_collision_world = None
        if self.game.foes is not None:
            self.game.foes._walls.clear()

    # ---- rebuilding ------------------------------------------------------------------
    @property
    def now(self):
        return STAGES[self.stage]

    @property
    def coming(self):
        return STAGES[self.stage + 1] if self.stage + 1 < len(STAGES) else None

    def hours_left(self):
        gone = (self.game.world_time - self.work) / self.game.day_length * 24
        return max(0.0, self.coming.hours - gone)

    def words(self):
        """A few words for its sign and the quest panel."""
        if self.work is not None:
            return f"Ready in {hours_words(self.hours_left())}"
        if self.stage == 0:
            if self.game.player.farm_level < self.coming.level:
                return f"Needs farming level {self.coming.level}"
            return f"See {KEEPER} in town"
        return f"{len(self.hens)} of {self.now.birds} hens"

    def trouble(self):
        """Why it cannot be built up now, or None."""
        game, stage = self.game, self.coming
        if stage is None:
            return "There is nothing more to build."
        if self.work is not None or game.field_work:
            return "The workers are busy."
        if game.player.farm_level < stage.level:
            return f"You need farming level {stage.level}."
        if game.player.gold < stage.gold:
            return "You do not have enough gold."
        if game.hud.item_count("Planks") < stage.planks:
            return "You do not have enough planks."
        return None

    def build(self):
        trouble = self.trouble()
        if trouble:
            self.game.add_hud_message(trouble)
            return False
        stage, game = self.coming, self.game
        game.player.gold -= stage.gold
        game.hud.consume_items([("Planks", stage.planks)])
        self.work = game.world_time
        game.add_hud_message(f"{KEEPER}'s workers begin on the pasture. It takes {stage.hours} hours.")
        game.call_workers(LAND)
        return True

    def update(self, delta):
        if self.work is not None and self.hours_left() <= 0:
            self.stage += 1
            self.work = None
            self.game.dismiss_workers()
            self.set_up()
            for hen in self.hens:  # nobody is left standing inside a wall
                if not self.is_free(hen.tile):
                    hen.x, hen.y = map(float, self.door)
                    hen.step_to = hen.goal = None
            self._move_away()
            self.game.tell(f"The pasture is ready. {KEEPER} has hens for sale.")
        if self.game.scene != "outdoor":
            return
        bed_time = self.is_bed_time()
        for hen in self.hens:
            hen.update(self, delta, bed_time)

    def _move_away(self):
        """The player and the eggs make room for new walls."""
        game = self.game
        for tile in list(self.eggs):
            if not self.is_free(tile):
                quality = self.eggs.pop(tile)
                self.lay(quality)
        here = round(game.player.x), round(game.player.y)
        if game.scene == "outdoor" and game.placed["outdoor"].is_solid(*here):
            spot = game.find_open_tile_near(here)
            if spot is not None:
                game.reset_scene(spot)

    def is_bed_time(self):
        hour = self.game.world_time / self.game.day_length % 1 * 24
        return not WAKE_HOUR <= hour < BED_HOUR

    # ---- hens ---------------------------------------------------------------------------
    def is_free(self, tile):
        return self.holds(*tile) and not self.game.placed["outdoor"].is_solid(*tile)

    def somewhere(self, tile):
        """A place a few steps away."""
        for _ in range(12):
            spot = tile[0] + random.randint(-4, 4), tile[1] + random.randint(-3, 3)
            if spot != tile and self.is_free(spot):
                return spot
        return None

    def step_towards(self, tile, goal):
        """The next tile on the shortest way, or None."""
        came, edge = {goal: None}, [goal]
        while edge and tile not in came:
            following = []
            for x, y in edge:
                for near in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if near not in came and (self.is_free(near) or near == tile):
                        came[near] = x, y
                        following.append(near)
            edge = following
        return came.get(tile)

    def buy_hen(self):
        game = self.game
        if self.stage == 0 or len(self.hens) >= self.now.birds:
            game.add_hud_message("There is no room for another hen.")
            return False
        if game.player.gold < PRICE:
            game.add_hud_message("You do not have enough gold.")
            return False
        game.player.gold -= PRICE
        taken = {hen.name for hen in self.hens}
        name = next(name for name in NAMES if name not in taken)
        look = LOOKS[len(self.hens) % len(LOOKS)]
        spot = self.somewhere((GATE[0], GATE[1] - 3)) or self.door
        self.hens.append(Hen(name, look, spot))
        game.add_hud_message(f"{name} is yours. She waits in the pasture.")
        return True

    @property
    def feed_room(self):
        return self.now.birds * FEED_DAYS - self.feed

    def fill_trough(self):
        game = self.game
        count = min(self.feed_room, game.hud.item_count(FEED))
        if self.stage == 0:
            game.add_hud_message("An old trough, dry for years.")
        elif self.feed_room <= 0:
            game.add_hud_message("The trough is full.")
        elif count <= 0:
            game.add_hud_message(f"You need {FEED}. {KEEPER} sells it, or make it from palay.")
        else:
            game.hud.consume_items([(FEED, count)])
            self.feed += count
            self.set_up()
            game.add_hud_message(f"You fill the trough: food for {self.feed} hens.")

    def pet(self, hen):
        game = self.game
        today = game.farm_day()
        hen.step_to = hen.goal = None
        hen.x, hen.y = map(float, hen.tile)
        hen.rest, hen.pecking = 3.0, False
        hen.row = facing(game.player.x - hen.x, game.player.y - hen.y, hen.row)
        if hen.petted == today:
            game.add_hud_message(f"{hen.name} is happy to see you.")
            return
        hen.petted = today
        hen.hearts = min(HEARTS, hen.hearts + 8)
        game.spawn_chips(*hen.tile, ((226, 64, 72), (250, 132, 140), (190, 36, 52)), 9, 18, 38)
        game.add_hud_message(f"You stroke {hen.name}. She likes you more.")

    def turn_gate(self):
        here = round(self.game.player.x), round(self.game.player.y)
        if self.gate_open and here == GATE:
            self.game.add_hud_message("You stand in the way of the gate.")
            return
        self.gate_open = not self.gate_open
        self.set_up()

    def lay(self, quality):
        """Put an egg down near the coop."""
        near = sorted(
            ((x, y) for x in range(LAND[0] + 1, LAND[0] + LAND[2] - 1) for y in range(LAND[1] + 1, LAND[1] + LAND[3] - 1)
             if self.is_free((x, y)) and (x, y) not in self.eggs and (x, y) != self.door),
            key=lambda t: math.dist(t, self.door) + random.random() * 2.5,
        )
        if near:
            self.eggs[near[0]] = quality

    def take_egg(self, tile):
        if tile not in self.eggs:
            return
        quality = self.eggs[tile]
        egg = make_item("Egg")
        if quality:
            egg.update(quality=quality, title=f"{QUALITY_NAMES[quality]} Egg")
        if not self.game.hud.has_room_for(egg):
            self.game.add_hud_message("Your pack is full.")
            return
        del self.eggs[tile]
        self.game.hud.add_to_inventory(egg)
        self.game.gain_farm_xp(ITEMS["Egg"]["sell"] / 10)
        self.game.add_hud_message(f"You pick up {'an' if not quality else 'a'} {egg.get('title', 'Egg').lower()}.")

    def morning(self):
        """What a night brings: food eaten, eggs laid, wounds healed, and a wolf perhaps."""
        if not self.hens:
            return
        laid = hungry = 0
        for hen in self.hens:
            if self.feed > 0:
                self.feed -= 1
                hen.hearts = min(HEARTS, hen.hearts + 2)
                if hen.hurt == 0:
                    love = hen.hearts / HEARTS
                    golden = 0.22 * love + (0.10 if self.stage > 1 else 0)
                    luck = random.random()
                    self.lay(2 if luck < golden else 1 if luck < golden + 0.40 * love else 0)
                    laid += 1
            else:
                hungry += 1
                hen.hearts = max(0, hen.hearts - 10)
            hen.hurt = max(0, hen.hurt - 1)
        if self.gate_open and random.random() < WOLF_IN:
            hen = random.choice(self.hens)
            hen.hurt, hen.hearts = HURT_DAYS, max(0, hen.hearts - 20)
            self.game.tell(f"The gate was open! A wolf hurt {hen.name}. She needs {HURT_DAYS} days to heal.")
        if laid:
            self.game.tell(f"Your hens laid {laid} {'egg' if laid == 1 else 'eggs'}.")
        if hungry:
            self.game.tell(f"{hungry} of your hens had nothing to eat. Fill the trough.")
        self.set_up()

    # ---- the mouse -------------------------------------------------------------------------
    def pick(self, position):
        """What lies under a point of the world: a hen, an egg, or something that stands there."""
        game = self.game
        left, top, wide, high = LAND
        near = game.tile_center(left + wide / 2, top + high / 2)
        if abs(position[0] - near[0]) > 460 or abs(position[1] - near[1]) > 320:
            return None
        for hen in sorted(self.hens, key=lambda h: -(h.x + h.y)):
            if not hen.inside and hen.body(game.tile_center(hen.x, hen.y)).collidepoint(position):
                return {"service": ("hen", hen.name), "reach": [hen.tile]}
        for tile in self.eggs:
            x, y = game.tile_center(*tile)
            if abs(position[0] - x) < 11 and -14 < position[1] - y < 8:
                return {"service": ("egg", tile), "reach": [tile]}
        rect = game.scenery.get_rect(game.tile_center(*SIGN_TILE), variant="farm_sign")
        if rect.collidepoint(position):
            return {"service": ("ranch", "sign"), "reach": [SIGN_TILE]}
        for thing in self.things:
            what = {"Trough": "trough", "Full Trough": "trough", "Shut Gate": "gate", "Open Gate": "gate"}.get(thing.name)
            if what is None:
                continue
            image, anchor = placed_picture(thing.name, thing.turn)
            x, y = game.tile_center(*thing.base)
            spot = round(position[0] - x + anchor[0]), round(position[1] - y + anchor[1])
            if image.get_bounding_rect(min_alpha=150).collidepoint(spot):
                return {"service": ("ranch", what), "reach": list(thing.cells)}
        return None

    def hen_called(self, name):
        return next((hen for hen in self.hens if hen.name == name), None)

    def wait_for_player(self, piece):
        """A hen that is called stands still until he is there."""
        if piece["service"][0] == "hen":
            hen = self.hen_called(piece["service"][1])
            if hen is not None:
                if hen.step_to is not None:
                    hen.x, hen.y = map(float, hen.tile)
                hen.step_to = hen.goal = None
                hen.rest = 9.0

    def use(self, piece):
        """True if the thing belonged to the pasture."""
        kind, key = piece["service"]
        if kind == "hen":
            hen = self.hen_called(key)
            if hen is not None and not hen.inside:
                self.pet(hen)
        elif kind == "egg":
            self.take_egg(key)
        elif kind == "ranch":
            {"trough": self.fill_trough, "gate": self.turn_gate,
             "sign": lambda: self.game.hud.farm.open_ranch(False)}[key]()
        else:
            return False
        return True

    def label(self, piece):
        """Name, words and place for what the mouse rests on."""
        kind, key = piece["service"]
        x, y = self.game.tile_center(*piece["reach"][0])
        if kind == "hen":
            hen = self.hen_called(key)
            x, y = self.game.tile_center(hen.x, hen.y)
            words = f"Hurt, {hen.hurt} days to heal" if hen.hurt else "Click to stroke her"
            return hen.name, words, (x, y - 34)
        if kind == "egg":
            return "Egg", None, (x, y - 16)
        if key == "trough":
            full = f"{self.feed} of {self.now.birds * FEED_DAYS}" if self.stage else None
            return "Trough", full, (x, y - 26)
        if key == "gate":
            return "Gate", "Click to shut" if self.gate_open else "Click to open", (x, y - 46)
        return None  # the sign speaks for itself

    def draw_labels(self, piece):
        game = self.game
        if piece is not None and piece["service"][0] in ("hen", "egg", "ranch"):
            words = self.label(piece)
            if words is not None:
                game.draw_label(*words)
        x, y = SIGN_TILE
        if max(abs(x - game.player.x), abs(y - game.player.y)) <= 5 or piece and piece["service"] == ("ranch", "sign"):
            x, y = game.tile_center(x, y)
            game.draw_label(self.now.name, self.words(), (x, y - 48))

    # ---- pictures ----------------------------------------------------------------------------
    def add_drawables(self, drawables, to_view):
        for index, hen in enumerate(self.hens):
            if not hen.inside:
                drawables.append((hen.x + hen.y, hen.x, "hen", to_view(hen.x, hen.y), (index,)))
        for tile in self.eggs:
            drawables.append((tile[0] + tile[1] - 0.3, tile[0], "egg", to_view(*tile), tile))

    def draw_hen(self, surface, ground, index):
        image, foot = self.hens[index].picture()
        surface.blit(image, (round(ground[0]) - foot[0], round(ground[1]) - foot[1]))

    def draw_egg(self, surface, ground, tile):
        x, y = round(ground[0]), round(ground[1])
        color = ((236, 214, 184), (206, 214, 222), (246, 200, 82))[self.eggs[tile]]
        pygame.draw.ellipse(surface, (26, 30, 18), (x - 6, y - 1, 13, 6))
        pygame.draw.ellipse(surface, (70, 50, 34), (x - 5, y - 11, 10, 14))
        pygame.draw.ellipse(surface, color, (x - 4, y - 10, 8, 12))
        pygame.draw.ellipse(surface, (255, 250, 238), (x - 2, y - 8, 3, 4))

    # ---- keeping -------------------------------------------------------------------------------
    def to_dict(self):
        return {
            "stage": self.stage, "work": self.work, "feed": self.feed, "gate": self.gate_open,
            "hens": [[hen.name, hen.look, list(hen.tile), hen.hearts, hen.hurt, hen.petted] for hen in self.hens],
            "eggs": [[*tile, quality] for tile, quality in self.eggs.items()],
        }

    def restore(self, data):
        self.stage = min(data["stage"], len(STAGES) - 1)
        self.work = data["work"] if self.coming else None
        self.feed, self.gate_open = data["feed"], data["gate"]
        self.hens = [Hen(name, look, tile, hearts, hurt, petted) for name, look, tile, hearts, hurt, petted in data["hens"]]
        self.eggs = {(x, y): quality for x, y, quality in data["eggs"]}
        self.set_up()
        # The pasture once lay elsewhere: bring in whoever a save left outside it.
        for hen in self.hens:
            if not self.is_free(hen.tile):
                hen.x, hen.y = map(float, self.somewhere(self.door) or self.door)
        for tile in [tile for tile in self.eggs if not self.is_free(tile)]:
            self.lay(self.eggs.pop(tile))
        if self.work is not None:
            self.game.call_workers(LAND)
