"""The player's farm: days, rain, quests, new fields, wine, and work on many plots at once.

GridGame takes this in. A farm day begins at six in the morning, not at midnight.
Crops grow overnight if their soil was wet that day.
"""

import random

import pygame

from obj.farm.fields import FIELDS, holds, hours_words
from obj.farm.ranch import Ranch
from obj.farm.quests import GIVERS, UNLOCKS, Season, level_for, morning_offers
from obj.items.catalog import CROPS, ITEMS, QUALITY_NAMES, SEASON_NAMES, make_item
from obj.npc.npc import NPC
from obj.npc.villagers import Villager

RIPE_STAGE = 6  # a plant goes through stages 0 to 6
GROWN_TREE = 4  # from this stage on a tree finds its own water
DRY_NIGHTS = 3  # this many without water kill a crop
MORNING_HOUR = 6.0
# How likely it is to rain on a day of each season. Habagat, the wet wind of
# summer and fall, brings most of it; amihan is cool and dry.
RAIN = {"Spring": 0.12, "Summer": 0.40, "Fall": 0.34, "Winter": 0.10}
WINDS = {"Spring": "Amihan", "Summer": "Habagat", "Fall": "Habagat", "Winter": "Amihan"}
RAIN_STREAKS = 150
# Creatures of the night get into a farm that nothing protects.
SAFE_DAYS = 4
TRAMPLED = 0.35
SCARECROW_REACH, GARLIC_REACH, LIGHT_REACH = 6, 2, 4
WORKER_LOOKS = (("Worker Dado", "woodcutter"), ("Worker Pilo", "farmer"), ("Worker Ina", "planter"))
SIGN = "farm_sign"


class Farming:
    farm_seed = 0
    quests = None  # the work he has taken on, by shop
    offers = None
    own_fields = frozenset()
    field_work = None  # field: the time the workers began
    jars = None  # wine jar: (what is in it, when it is ready)
    composted = frozenset()
    farm_today = 0
    raining = False
    drag_work = None
    drag_last = None
    work_line = ()
    workers = ()
    ranch = None  # the old pasture and its animals
    report = ()

    def set_up_farming(self):
        self.farm_seed = random.randrange(1 << 30)
        self.quests, self.offers, self.own_fields = {}, {}, set()
        self.field_work, self.jars, self.composted = {}, {}, set()
        self.cleared = set()  # where a tree or a rock has gone
        self.drag_work, self.drag_last, self.work_line = None, None, []
        self.workers, self.chips_in, self.report = [], 1.0, []
        self._field_waste = {}
        self.farm_today = self.farm_day()
        self.raining = self.rains_on(self.farm_today)
        self._rain = [(random.random(), random.random(), random.uniform(0.8, 1.3)) for _ in range(RAIN_STREAKS)]
        self.put_up_signs()
        self.ranch = Ranch(self)
        self.ask_for_work()

    # ---- days and weather --------------------------------------------------------
    def farm_day(self):
        return int((self.world_time - self.day_length * MORNING_HOUR / 24) // self.day_length)

    def season_on(self, day):
        return SEASON_NAMES[(day // self.days_per_season) % 4]

    def rains_on(self, day):
        """Whether it rains that day; the same answer however often it is asked."""
        if day < 2:
            return False
        return random.Random(f"{self.farm_seed}:{day}").random() < RAIN[self.season_on(day)]

    def update_farm_day(self):
        """Begin a new day on the farm once six in the morning has passed."""
        today = self.farm_day()
        if today == self.farm_today:
            return
        nights = today - self.farm_today
        self.farm_today = today
        self.report = []
        if nights < 1:
            return
        self.grow_overnight()
        if nights == 1 and today >= SAFE_DAYS:
            self.trample_crops()
        self.end_late_quests()
        self.ask_for_work()
        self.raining = self.rains_on(today)
        if self.raining:
            self.wet(self.tilled_tiles)
            self.tell(f"{WINDS[self.season_on(today)]} rain waters your farm today.")
        self.wet(tile for tile in self.tilled_tiles if self.in_paddy(*tile))
        self.run_irrigators()
        self.ranch.morning()
        ripe = sum(self.is_crop_ready(tile) for tile in self.planted_tiles)
        if ripe:
            self.tell(f"{ripe} {'crop is' if ripe == 1 else 'crops are'} ready to harvest.")

    def tell(self, text):
        """Say it now, and again in the morning report."""
        self.report.append(text)
        self.add_hud_message(text)

    # ---- growing -------------------------------------------------------------------
    def grow_overnight(self):
        """One night: wet plots grow, dry ones wait, and the soil dries out."""
        dead = set()
        for tile in list(self.planted_tiles):
            if tile in self.withered_tiles:
                continue  # asleep, or already gone
            crop = CROPS[self.crop_kind(tile)]
            own_water = crop.is_tree and self.crop_stage(tile) >= GROWN_TREE
            if tile in self.watered_tiles or own_water:
                self.plant_dry_days[tile] = 0
                a_night = 2 / crop.days_again if tile in self.picked_tiles else RIPE_STAGE / crop.days
                self.plant_age[tile] = min(RIPE_STAGE, self.plant_age.get(tile, 0.0) + a_night)
                continue
            self.plant_dry_days[tile] = self.plant_dry_days.get(tile, 0) + 1
            if self.plant_dry_days[tile] >= DRY_NIGHTS:
                dead.add(crop.name)
                self.drop_plant(tile)
        if dead:
            self.tell(f"Your {self.few_names(dead)} died without water.")
        self.watered_tiles.clear()

    def wet(self, tiles):
        for tile in list(tiles):
            if tile in self.tilled_tiles:
                self.watered_tiles.add(tile)

    def run_irrigators(self):
        for thing in self.placed["outdoor"].things():
            if thing.name == "Bamboo Irrigator":
                self.wet(self.around(thing.cells[0], 2))

    @staticmethod
    def around(tile, reach):
        x, y = tile
        return [(x + i, y + j) for i in range(-reach, reach + 1) for j in range(-reach, reach + 1)]

    def is_guarded(self, tile):
        """Whether a scarecrow, a light or growing garlic keeps the night away."""
        def near(other, reach):
            return max(abs(tile[0] - other[0]), abs(tile[1] - other[1])) <= reach

        return any(
            near(thing.cells[0], SCARECROW_REACH if thing.name == "Scarecrow" else LIGHT_REACH)
            for thing in self.placed["outdoor"].things()
            if thing.name == "Scarecrow" or thing.light
        ) or any(self.planted_tiles.get(other) == "bawang" for other in self.around(tile, GARLIC_REACH))

    def trample_crops(self):
        if random.random() > TRAMPLED:
            return
        open_crops = [
            tile for tile, kind in self.planted_tiles.items()
            if not CROPS[kind].is_tree and tile not in self.withered_tiles and not self.is_guarded(tile)
        ]
        # A handful of plots is not worth their way.
        lost = random.sample(open_crops, min(len(open_crops) // 6, random.randint(1, 3)))
        if not lost:
            return
        for tile in lost:
            self.drop_plant(tile)
        self.tell(f"Night creatures trampled {len(lost)} of your crops. Set up a scarecrow, or plant garlic.")

    def pick_quality(self, tile):
        """0, 1 for silver or 2 for golden: better with skill and compost."""
        level, fed = self.player.farm_level, tile in self.composted
        golden = 0.02 + 0.012 * level + (0.14 if fed else 0)
        silver = 0.10 + 0.022 * level + (0.24 if fed else 0)
        luck = random.random()
        return 2 if luck < golden else 1 if luck < golden + silver else 0

    def harvest_item(self, crop, tile):
        item = make_item(crop.name, crop.harvest)
        quality = self.pick_quality(tile)
        if quality:
            item.update(quality=quality, title=f"{QUALITY_NAMES[quality]} {crop.name}")
        return item

    def gain_farm_xp(self, amount):
        before = self.player.farm_level
        self.player.farm_xp += max(1, round(amount))
        now = self.player.farm_level = level_for(self.player.farm_xp)
        for level in range(before + 1, now + 1):
            self.add_hud_message(f"Farming level {level}! {UNLOCKS.get(level, 'Your crops come out better.')}")

    # ---- quests ----------------------------------------------------------------------
    def ask_for_work(self):
        day = self.farm_today
        left = self.days_per_season - day % self.days_per_season - 1
        season = Season(self.season_on(day), left, self.season_on(day + self.days_per_season), "pond" in self.own_fields)
        for giver in GIVERS:
            rng = random.Random(f"{self.farm_seed}:{day}:{giver}")
            self.offers[giver] = morning_offers(rng, giver, season, self.player.farm_level)

    def take_quest(self, quest):
        if quest.giver in self.quests or quest not in self.offers[quest.giver]:
            return False
        self.offers[quest.giver].remove(quest)
        quest.due = self.farm_today + quest.days
        self.quests[quest.giver] = quest
        self.add_hud_message(f"{GIVERS[quest.giver]}: \"{quest.title}. You have {quest.days} days.\"")
        return True

    def quest_ready(self, giver):
        quest = self.quests.get(giver)
        return quest is not None and self.hud.has_items(quest.wants.items())

    def hand_in_quest(self, giver):
        if not self.quest_ready(giver):
            return False
        quest = self.quests[giver]
        seeds = make_item(*quest.gift)
        self.hud.consume_items(list(quest.wants.items()))
        del self.quests[giver]
        self.player.gold += quest.gold
        if self.hud.has_room_for(seeds):
            self.hud.add_to_inventory(seeds)
        else:
            self.player.gold += ITEMS[quest.gift[0]]["sell"] * quest.gift[1]
        self.add_hud_message(f"Quest done: {quest.gold} gold and {quest.xp} farming experience.")
        self.gain_farm_xp(quest.xp)
        return True

    def drop_quest(self, giver):
        quest = self.quests.pop(giver, None)
        if quest is not None:
            self.add_hud_message(f"You give up: {quest.title.lower()}.")

    def days_left(self, quest):
        return quest.due - self.farm_today

    def end_late_quests(self):
        for giver, quest in list(self.quests.items()):
            if self.days_left(quest) < 0:
                del self.quests[giver]
                self.tell(f"Too late for {GIVERS[giver]}: {quest.title.lower()}.")

    # ---- fields -----------------------------------------------------------------------
    def in_own_field(self, x, y):
        return any(holds(FIELDS[key], x, y) for key in self.own_fields)

    def in_paddy(self, x, y):
        return any(FIELDS[key].paddy and holds(FIELDS[key], x, y) for key in self.own_fields)

    def put_up_signs(self):
        for field in FIELDS.values():
            x, y = field.sign
            if not self.is_inside_grid(x, y):
                continue
            tile = self.outdoor_world["tiles"][y][x]
            if field.key in self.own_fields:
                if tile["object"] == SIGN:
                    tile["object"] = None
            else:
                tile.update(object=SIGN, tree=False)
            self.repaint_ground(x, y)

    def field_sign_at(self, tile):
        for field in FIELDS.values():
            if field.sign == tile and field.key not in self.own_fields:
                return field
        return None

    def pick_field_sign(self, position):
        for field in FIELDS.values():
            if field.key in self.own_fields:
                continue
            rect = self.scenery.get_rect(self.tile_center(*field.sign), variant=SIGN)
            if rect.collidepoint(position):
                return {"service": ("field", field.key), "reach": [field.sign]}
        return None

    def hours_left(self, key):
        gone = (self.world_time - self.field_work[key]) / self.day_length * 24
        return max(0.0, FIELDS[key].hours - gone)

    def field_state(self, key):
        """A few words for its sign and for the quest panel."""
        field = FIELDS[key]
        if key in self.own_fields:
            return "Yours"
        if key in self.field_work:
            return f"Ready in {hours_words(self.hours_left(key))}"
        if self.player.farm_level < field.level:
            return f"Needs farming level {field.level}"
        return f"{field.gold:,} gold and {field.planks} planks"

    def field_trouble(self, key):
        """Why work on a field cannot begin, or None."""
        field = FIELDS[key]
        if self.field_work or self.ranch.work is not None:
            return "The workers are busy on other land."
        if self.player.farm_level < field.level:
            return f"You need farming level {field.level}."
        if self.player.gold < field.gold:
            return "You do not have enough gold."
        if self.hud.item_count("Planks") < field.planks:
            return "You do not have enough planks."
        return None

    def start_field(self, key):
        trouble = self.field_trouble(key)
        if key in self.own_fields or key in self.field_work:
            return False
        if trouble:
            self.add_hud_message(trouble)
            return False
        field = FIELDS[key]
        self.player.gold -= field.gold
        self.hud.consume_items([("Planks", field.planks)])
        self.field_work[key] = self.world_time
        self.add_hud_message(f"Workers begin on the {field.name}. It takes {field.hours} hours.")
        self.call_workers(field.rect)
        return True

    def call_workers(self, land):
        left, top, width, height = land
        for i, (name, look) in enumerate(WORKER_LOOKS):
            at = self.find_open_tile_near((left + width * (i + 1) // 4, top + height // 2), 5)
            if at is None:
                continue
            worker = NPC(*at, Villager(
                f"worker_{i}", name, look, at, roam=4, stays_up=False,
                lines=("Every root has to come out first.", "Give us time. Good land is made slowly.",
                       "Watch your toes. Stones everywhere!"),
            ))
            self.workers.append(worker)
            self.npcs.append(worker)

    def dismiss_workers(self):
        self.npcs = [npc for npc in self.npcs if npc not in self.workers]
        if self.talk_target in self.workers:
            self.talk_target = None
        self.workers = []

    def waste_of(self, key):
        """The trees and stones that stood in a field when work began."""
        if key not in self._field_waste:
            left, top, width, height = FIELDS[key].rect
            tiles = self.outdoor_world["tiles"]
            self._field_waste[key] = [
                (x, y) for x in range(left, left + width) for y in range(top, top + height)
                if tiles[y][x]["tree"] or tiles[y][x]["object"] not in (None, SIGN)
            ]
        return self._field_waste[key]

    def clear_land(self, x, y):
        """Take away the tree or stone on a tile for good."""
        tile = self.outdoor_world["tiles"][y][x]
        tile.update(tree=False, object=None)
        self.cleared.add((x, y))
        self.repaint_ground(x, y)
        self._rock_collision_world = None
        if self.foes is not None:
            self.foes._walls.clear()

    def update_fields(self, delta):
        for key in list(self.field_work):
            field, waste = FIELDS[key], self.waste_of(key)
            done = 1 - self.hours_left(key) / field.hours
            tiles = self.outdoor_world["tiles"]
            for x, y in waste[: round(done * len(waste))]:
                if tiles[y][x]["tree"] or tiles[y][x]["object"] not in (None, SIGN):
                    self.clear_land(x, y)
                    if self.scene == "outdoor":
                        self.spawn_chips(x, y, ((120, 88, 56), (84, 104, 46), (74, 54, 36)), 14, 10)
            if done >= 1:
                del self.field_work[key]
                self.own_fields.add(key)
                self.put_up_signs()
                self.dismiss_workers()
                self._field_waste.pop(key, None)
                self.tell(f"The {field.name} is ready. Plow it whenever you like!")
        self.ranch.update(delta)
        self.chips_in -= delta
        if self.workers and self.chips_in <= 0 and self.scene == "outdoor":
            self.chips_in = 0.7
            worker = random.choice(self.workers)
            if not worker.hidden and worker.move_target is None:
                self.spawn_chips(round(worker.x), round(worker.y) + 1, ((74, 54, 36), (52, 38, 26), (98, 76, 50)), 6)

    # ---- wine ---------------------------------------------------------------------------
    def use_jar(self, cell):
        """Fill an empty jar, ask after a full one, or take out what is ready."""
        if cell not in self.jars:
            self.hud.trade.open_station("winery", self.player)
            self.hud.trade.on_brew = lambda recipe: self.fill_jar(cell, recipe)
            return
        name, ready = self.jars[cell]
        if self.world_time < ready:
            self.add_hud_message(f"{name}: {self.jar_words(cell)}.")
            return
        wine = make_item(name)
        if not self.hud.has_room_for(wine):
            self.add_hud_message("Your pack is full.")
            return
        del self.jars[cell]
        self.hud.add_to_inventory(wine)
        self.add_hud_message(f"You draw the {name.lower()}.")
        self.gain_farm_xp(ITEMS[name]["sell"] / 12)

    def fill_jar(self, cell, recipe):
        self.jars[cell] = recipe["name"], self.world_time + recipe["hours"] * self.day_length / 24
        self.add_hud_message(f"The {recipe['name'].lower()} will be ready in {recipe['hours']} hours.")

    def jar_words(self, cell):
        if cell not in self.jars:
            return "Empty"
        name, ready = self.jars[cell]
        hours = (ready - self.world_time) / self.day_length * 24
        return f"{name}, ready!" if hours <= 0 else f"Ready in {hours_words(hours)}"

    # ---- many plots at once ---------------------------------------------------------------
    def farm_work_at(self, tile):
        """What the readied tool would do to a plot: the word for the work, or None."""
        if tile is None or self.scene != "outdoor":
            return None
        if self.compost_ready() and self.is_compostable(tile) and tile not in self.composted:
            return "compost"
        if self.is_crop_ready(tile) or self.is_dead_crop(tile):
            return "harvest"
        if self.watering_can_ready():
            dry = tile in self.tilled_tiles and tile not in self.watered_tiles
            return "water" if dry and self.can_use_watering_can_on(tile) else None
        if self.seeds_ready() and self.is_seedable(*tile):
            return "seed"
        if self.hoe_ready() and self.is_tillable(*tile, under_feet=True):
            return "till"
        return None

    def begin_drag(self, tile):
        """From a press on a plot until the button is let go, plots the mouse crosses join in."""
        self.work_line = []
        self.drag_work = self.farm_work_at(tile)
        self.drag_last = tile

    def end_drag(self):
        self.drag_work = None

    def stop_farm_line(self):
        self.drag_work, self.work_line = None, []

    def extend_drag(self, tile):
        if self.drag_work is None or tile is None or tile == self.drag_last:
            return
        (x0, y0), (x1, y1) = self.drag_last, tile
        steps = max(abs(x1 - x0), abs(y1 - y0))
        for i in range(1, steps + 1):  # a quick hand skips no plot
            plot = round(x0 + (x1 - x0) * i / steps), round(y0 + (y1 - y0) * i / steps)
            if plot not in self.work_line and self.farm_work_at(plot) == self.drag_work:
                self.work_line.append(plot)
        self.drag_last = tile
        if self.work_line:
            self.line_work = self.drag_work

    def is_farm_busy(self):
        return bool(
            self.till_target or self.plant_target or self.harvest_target or self.water_target
            or self.refill_target or self.pending_strike or self.is_player_swinging()
        )

    def update_farm_line(self):
        """Go on to the next plot of the line once the last one is done."""
        if not self.work_line or self.is_farm_busy() or self.player.move_target is not None or self.move_path:
            return
        tile = self.work_line.pop(0)
        if self.line_work == "till" and tile == (round(self.player.x), round(self.player.y)):
            # Nobody plows the ground he stands on: leave it for last, then step aside.
            if not self.work_line:
                aside = [t for t in self.around(tile, 1) if t != tile and not self.is_blocked(*t)]
                if not aside:
                    return
                self.move_player_to(aside[0])
            self.work_line.append(tile)
            return
        if self.farm_work_at(tile) != self.line_work:
            return  # done already, or out of seeds or water
        start = {"till": self.start_till, "seed": self.start_seed, "compost": self.start_seed,
                 "water": self.start_water_tile, "harvest": self.start_harvest}[self.line_work]
        start(tile)

    # ---- pictures ---------------------------------------------------------------------------
    def draw_work_line(self, surface, to_view):
        for tile in self.work_line:
            x, y = to_view(*tile)
            pygame.draw.polygon(surface, (214, 178, 92), ((x, y - 9), (x + 19, y), (x, y + 9), (x - 19, y)), 1)

    def draw_field_marks(self, surface, to_view):
        """The line round a field the workers are clearing."""
        for key in self.field_work:
            left, top, width, height = FIELDS[key].rect
            corners = ((left, top), (left + width, top), (left + width, top + height), (left, top + height))
            points = []
            for x, y in corners:
                px, py = to_view(x, y)
                points.append((px, py - 12))
            pygame.draw.polygon(surface, (176, 140, 74), points, 2)

    def draw_jar_marks(self, surface, to_view):
        for cell, (_, ready) in self.jars.items():
            if self.world_time >= ready:
                x, y = to_view(*cell)
                self.draw_ripe_mark(surface, x, y - 44)

    def draw_rain(self):
        if not self.raining or self.scene != "outdoor":
            return
        width, height = self.screen.get_size()
        veil = pygame.Surface((width, height), pygame.SRCALPHA)
        veil.fill((34, 46, 62, 46))
        now = self.water_animation_time
        for x, y, speed in self._rain:
            fall = (y + now * 1.5 * speed) % 1.1
            px = ((x - fall * 0.16) % 1.0) * width
            py = fall * height - 30
            pygame.draw.line(veil, (172, 190, 208, 92), (px, py), (px - 4 * speed, py + 19 * speed))
        self.screen.blit(veil, (0, 0))
