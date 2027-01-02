"""Tests for the farm: days, rain, quests, fields, wine, work in a row, and saving."""

import json
import os
from pathlib import Path
import random
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from main import DAY_LENGTH_SECONDS, GridGame, start_game
from obj.farm.fields import FIELDS, hours_words
from obj.farm.quests import GIVERS, LEVELS, Season, level_for, morning_offers
from obj.items.catalog import CROPS, ITEMS, SEASON_NAMES, SHOPS, make_item, sell_price

PLOT = (60, 150)
STEP = 1 / 60
HOUR = DAY_LENGTH_SECONDS / 24


class FarmTest(unittest.TestCase):
    def setUp(self):
        self.game = GridGame()
        self.game.rains_on = lambda day: False
        self.game.player.x, self.game.player.y = 60.0, 152.0

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def run_for(self, seconds, until=lambda: False):
        for _ in range(round(seconds / STEP)):
            self.game.update(STEP)
            if until():
                return True
        return until()

    def night(self, nights=1):
        for _ in range(nights):
            self.game.world_time += DAY_LENGTH_SECONDS
            self.game.update(STEP)

    def plant(self, kind, stage=0.0, tile=PLOT):
        game = self.game
        game.tilled_tiles.add(tile)
        game.planted_tiles[tile] = kind
        game.plant_age[tile] = float(stage)
        game.plant_dry_days[tile] = 0

    def ready(self, item):
        hud = self.game.hud
        hud.item_slots[7] = hud._belt_item(item)
        hud.selected_slot = 7
        return hud.item_slots[7]


class GrowingTests(FarmTest):
    def test_one_watering_a_day_ripens_spinach_in_its_days(self):
        self.plant("spinach")
        for day in range(CROPS["spinach"].days):
            self.assertFalse(self.game.is_crop_ready(PLOT), day)
            self.game.watered_tiles.add(PLOT)
            self.night()
            self.assertNotIn(PLOT, self.game.watered_tiles)
        self.assertTrue(self.game.is_crop_ready(PLOT))

    def test_every_crop_keeps_its_promise(self):
        game = self.game
        for kind, crop in CROPS.items():
            game.picked_tiles = set()
            self.plant(kind)
            nights = 0
            while not game.is_crop_ready(PLOT):
                game.watered_tiles.add(PLOT)
                game.grow_overnight()
                nights += 1
                self.assertLess(nights, 20, kind)
            self.assertEqual(crop.days, nights, kind)
            if crop.regrows:
                game.plant_age[PLOT], game.picked_tiles, nights = 4.0, {PLOT}, 0
                while not game.is_crop_ready(PLOT):
                    game.watered_tiles.add(PLOT)
                    game.grow_overnight()
                    nights += 1
                self.assertEqual(crop.days_again, nights, kind)

    def test_time_alone_grows_nothing(self):
        self.plant("spinach")
        self.game.watered_tiles.add(PLOT)
        self.run_for(20)
        self.assertEqual(0, self.game.plant_age[PLOT])
        self.assertIn(PLOT, self.game.watered_tiles)

    def test_dry_crops_wait_then_die_but_grown_trees_do_not(self):
        self.plant("cabbage", 2)
        self.plant("mangga", 4, (61, 150))
        self.night(2)
        self.assertEqual(2, self.game.plant_age[PLOT])
        self.night()
        self.assertNotIn(PLOT, self.game.planted_tiles)
        self.assertIn((61, 150), self.game.planted_tiles)
        self.assertGreater(self.game.plant_age[(61, 150)], 4)

    def test_rain_and_irrigators_water(self):
        game = self.game
        near, far = (62, 150), (66, 150)
        game.tilled_tiles.update((PLOT, near, far))
        game.placed["outdoor"].add("Bamboo Irrigator", "irrigator", 0, (61, 151))
        self.night()
        self.assertEqual({PLOT, near}, game.watered_tiles)
        game.rains_on = lambda day: True
        self.night()
        self.assertEqual({PLOT, near, far}, game.watered_tiles)
        game.draw_grid()

    def test_rain_comes_mostly_with_habagat(self):
        game = GridGame()
        wet = {name: 0 for name in SEASON_NAMES}
        for day in range(56 * 20):
            wet[game.season_on(day)] += game.rains_on(day)
        self.assertGreater(wet["Summer"], 2 * wet["Winter"])
        self.assertFalse(game.rains_on(0) or game.rains_on(1))

    def test_sleeping_after_midnight_does_not_skip_a_day(self):
        game = self.game
        for hour, days in ((22, 1), (26, 1)):  # ten in the evening, two at night
            start = game.farm_day()
            game.world_time = DAY_LENGTH_SECONDS * (start + hour / 24)
            game.update(STEP)
            self.assertEqual(start, game.farm_today)
            self.plant("spinach")
            game.watered_tiles.add(PLOT)
            game.choose_sleep(True)
            self.run_for(5, lambda: game.sleep_transition == "summary")
            self.assertEqual(start + days, game.farm_today)
            self.assertEqual(7, round(float(game.time_of_day)))
            self.assertAlmostEqual(1.5, game.plant_age[PLOT])
            game.draw_grid()
            game.sleep_transition = None

    def test_scarecrows_light_and_garlic_guard(self):
        game = self.game
        self.assertFalse(game.is_guarded(PLOT))
        scarecrow = game.placed["outdoor"].add("Scarecrow", "scarecrow", 0, (65, 150))
        self.assertTrue(game.is_guarded(PLOT))
        game.placed["outdoor"].remove(scarecrow)
        self.plant("bawang", tile=(61, 151))
        self.assertTrue(game.is_guarded(PLOT))

    def test_quality_sells_for_more_and_stacks_apart(self):
        hud = self.game.hud
        hud.inventory.clear()
        golden = dict(make_item("Mangga", 2), quality=2, title="Golden Mangga")
        hud.add_to_inventory(golden)
        hud.add_to_inventory(make_item("Mangga", 3))
        hud.add_to_inventory(dict(golden))
        self.assertEqual([4, 3], [item["count"] for item in hud.inventory])
        self.assertEqual(round(ITEMS["Mangga"]["sell"] * 1.5), sell_price(hud.inventory[0]))
        hud.consume_items([("Mangga", 4)])  # the plain ones go first
        self.assertEqual([(2, 3)], [(i["quality"], i["count"]) for i in hud.inventory])


class DragTests(FarmTest):
    def drag(self, *tiles):
        game = self.game
        game.begin_drag(tiles[0])
        start = {"till": game.start_till, "seed": game.start_seed, "water": game.start_water_tile,
                 "harvest": game.start_harvest}[game.drag_work]
        start(tiles[0])
        for tile in tiles[1:]:
            game.extend_drag(tile)
        game.end_drag()

    def test_a_whole_row_is_plowed_sown_watered_and_picked(self):
        game = self.game
        row = [(x, 150) for x in range(57, 62)]
        self.ready(make_item("Hoe"))
        self.drag(row[0], row[-1])  # a quick hand crosses them all
        self.assertTrue(self.run_for(30, lambda: set(row) <= game.tilled_tiles))
        self.ready(make_item("Spinach Seeds", 9))
        self.drag(row[0], row[-1])
        self.assertTrue(self.run_for(30, lambda: set(row) <= set(game.planted_tiles)))
        self.ready(dict(make_item("Watering Can"), filled=True, water_charges=12, capacity=12))
        self.drag(row[0], row[-1])
        self.assertTrue(self.run_for(40, lambda: set(row) <= game.watered_tiles))
        self.assertEqual(7, game.hud.selected_item()["water_charges"])
        for tile in row:
            game.plant_age[tile] = 6.0
        self.drag(row[0], row[-1])
        self.assertTrue(self.run_for(30, lambda: not game.planted_tiles))
        self.assertEqual(5, game.hud.item_count("Spinach"))
        self.assertGreater(game.player.farm_xp, 0)

    def test_a_large_can_waters_three(self):
        game = self.game
        game.tilled_tiles.update((x, 150) for x in range(57, 62))
        self.ready(dict(make_item("Watering Can"), filled=True, water_charges=12, capacity=12, power=2))
        game.player.x, game.player.y = 59.0, 151.0
        game.start_water_tile((59, 150))
        self.run_for(3)
        self.assertEqual({(58, 150), (59, 150), (60, 150)}, game.watered_tiles)

    def test_walking_away_drops_the_line(self):
        self.ready(make_item("Hoe"))
        self.drag((57, 150), (61, 150))
        self.game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_s))
        self.assertFalse(self.game.work_line)


class QuestTests(FarmTest):
    def test_offers_can_always_be_done_in_time(self):
        made = {name for name in ITEMS}
        for season in range(4):
            for left in range(14):
                now, coming = SEASON_NAMES[season], SEASON_NAMES[(season + 1) % 4]
                for giver in GIVERS:
                    for level in (1, 5):
                        about = Season(now, left, coming, level > 4)
                        offers = morning_offers(random.Random(left), giver, about, level)
                        self.assertEqual(["Easy", "Medium", "Hard"], [q.size for q in offers])
                        for quest in offers:
                            self.assertLessEqual(set(quest.wants), made)
                            self.assertGreater(quest.gold, 0)
                            for crop in CROPS.values():
                                if crop.name in quest.wants:
                                    self.assertGreaterEqual(quest.days, crop.days, (crop.key, now, left))
                                    self.assertTrue(level > 4 or not crop.paddy)

    def test_take_hand_in_and_level_up(self):
        game = self.game
        quest = game.offers["vegetables"][0]
        self.assertTrue(game.take_quest(quest))
        self.assertFalse(game.take_quest(game.offers["vegetables"][0]))  # one at a time
        self.assertFalse(game.hand_in_quest("vegetables"))
        for name, count in quest.wants.items():
            game.hud.add_to_inventory(make_item(name, count))
        game.player.farm_xp = LEVELS[0] - 10
        gold = game.player.gold
        self.assertTrue(game.hand_in_quest("vegetables"))
        self.assertEqual(gold + quest.gold, game.player.gold)
        self.assertEqual(2, game.player.farm_level)
        self.assertEqual(0, game.hud.item_count(next(iter(quest.wants))))

    def test_late_work_is_lost(self):
        game = self.game
        quest = game.offers["seeds"][0]
        game.take_quest(quest)
        self.night(quest.days)
        self.assertIn("seeds", game.quests)
        self.night()
        self.assertNotIn("seeds", game.quests)

    def test_the_windows_work_by_mouse(self):
        game = self.game
        farm = game.hud.farm
        game.enter_house(tuple(game.outdoor_world["shops"]["vegetables"]), "kubo")
        game.open_shop_window("vegetables")
        game.draw_grid()
        self.click(game.hud.trade._quest_button().center)
        self.assertTrue(farm.is_open and not game.hud.trade.is_open)
        game.draw_grid()
        self.click(dict(farm._buttons)[1].center)
        self.assertEqual("Medium", game.quests["vegetables"].size)
        game.draw_grid()
        self.click(dict(farm._buttons)["trade"].center)
        self.assertEqual(SHOPS["vegetables"], game.hud.trade.shop)
        game.hud.trade.close()
        game.hud.toggle_panel("quests")
        game.draw_grid()

    def click(self, spot):
        self.game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=spot))


class FieldTests(FarmTest):
    def rich(self, key):
        game, field = self.game, FIELDS[key]
        game.player.farm_xp = LEVELS[field.level - 2]
        game.player.farm_level = level_for(game.player.farm_xp)
        game.player.gold = field.gold + 7
        game.hud.add_to_inventory(make_item("Planks", field.planks))

    def test_a_field_is_earned_paid_and_cleared_in_hours(self):
        game, field = self.game, FIELDS["west"]
        spot = (38, 150)
        self.assertFalse(game.is_tillable(*spot))
        self.assertFalse(game.start_field("west"))
        self.rich("west")
        people = len(game.npcs)
        self.assertTrue(game.start_field("west"))
        self.assertEqual((7, 0), (game.player.gold, game.hud.item_count("Planks")))
        self.assertGreater(len(game.npcs), people)
        game.draw_grid()
        game.world_time += (field.hours - 1) * HOUR
        game.update(STEP)
        self.assertNotIn("west", game.own_fields)
        self.assertEqual("Ready in 1h 00m", game.field_state("west"))
        game.world_time += 1.1 * HOUR
        game.update(STEP)
        self.assertIn("west", game.own_fields)
        self.assertEqual(people, len(game.npcs))
        self.assertTrue(game.is_tillable(*spot))
        left, top, width, height = field.rect
        for y in range(top, top + height):
            for x in range(left, left + width):
                tile = game.outdoor_world["tiles"][y][x]
                self.assertFalse(tile["tree"] or tile["object"], (x, y))

    def test_every_sign_can_be_reached_and_read(self):
        game = self.game
        for key, field in FIELDS.items():
            x, y = field.sign
            self.assertIsNotNone(game.find_path((58, 148), (x + 1, y)) or game.find_path((58, 148), (x - 1, y)), key)
            game.player.x, game.player.y = x + 1.0, float(y)
            game.update(STEP)
            rect = game.scenery.get_rect(game.tile_center(x, y), variant="farm_sign")
            sign = game.pick_service(rect.center)
            self.assertEqual(("field", key), sign["service"])
            game.start_service(sign)
            game.update(STEP)
            self.assertEqual(key, game.hud.farm.field)
            game.draw_grid()
            game.hud.farm.close()

    def test_rice_grows_only_in_the_wet_field(self):
        game = self.game
        game.season = "Summer"
        game._sync_time_state = lambda: None
        game.own_fields.add("pond")
        game.put_up_signs()
        wet = (48, 159)
        game.player.x, game.player.y = 49.0, 159.0
        self.ready(make_item("Hoe"))
        game._hoe_lands(*wet)
        self.assertIn(wet, game.watered_tiles)
        for tile, grows in ((PLOT, False), (wet, True)):
            self.ready(make_item("Palay Seeds", 2))
            game.tilled_tiles.add(tile)
            game.player.x, game.player.y = tile[0] + 1.0, float(tile[1])
            game.plant_cooldown = 0
            game.start_seed(tile)
            self.run_for(2)
            self.assertEqual(grows, tile in game.planted_tiles)

    def test_hours_read_well(self):
        self.assertEqual(["11h 20m", "45m", "2h 00m"], [hours_words(h) for h in (11 + 1 / 3, 0.75, 2)])


class WineTests(FarmTest):
    def test_wine_needs_the_level_and_the_hours(self):
        game = self.game
        trade = game.hud.trade
        cell = game.placed["outdoor"].add("Tapayan", "tapayan", 0, PLOT).cells[0]
        game.hud.add_to_inventory(make_item("Ubas", 6))
        game.use_jar(cell)
        game.draw_grid()
        self.assertFalse(trade.craft())
        game.player.farm_level = 2
        self.assertTrue(trade.craft())
        self.assertFalse(trade.is_open)
        game.use_jar(cell)
        self.assertEqual(0, game.hud.item_count("Ubas Wine"))
        game.world_time += 25 * HOUR
        game.draw_grid()
        game.use_jar(cell)
        self.assertEqual(1, game.hud.item_count("Ubas Wine"))
        self.assertNotIn(cell, game.jars)


class SavingTests(FarmTest):
    def test_everything_comes_back(self):
        game = self.game
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "deep" / "save.json"
            game.keep_in(path)
            self.plant("mangga", 4.5)
            game.picked_tiles.add(PLOT)
            game.composted.add(PLOT)
            game.watered_tiles.add(PLOT)
            game.hud.inventory.clear()
            game.hud.add_to_inventory(dict(make_item("Mangga", 3), quality=2, title="Golden Mangga"))
            self.ready(dict(make_item("Watering Can"), filled=True, water_charges=9, capacity=12, power=2,
                            title="Large Watering Can"))
            game.player.gold, game.player.farm_xp = 777, 200
            game.placed["outdoor"].add("Scarecrow", "scarecrow", 1, (65, 150))
            game.placed["outdoor"].add("Tapayan", "tapayan", 0, (66, 152))
            game.fill_jar((66, 152), {"name": "Tapuy", "hours": 24})
            game.take_quest(game.offers["seeds"][1])
            game.own_fields.add("west")
            game.field_work["pond"] = game.world_time - 60
            tree = next((x, y) for y, row in enumerate(game.world["tiles"]) for x, t in enumerate(row) if t["tree"])
            game.clear_land(*tree)
            game.world_time += 3000
            game.farm_today = game.farm_day()
            self.assertTrue(game.save_game())
            self.assertEqual(["save.json"], os.listdir(path.parent))

            again = start_game(path)
            self.assertEqual("outdoor", again.scene)
            self.assertEqual((60, 152), (again.player.x, again.player.y))
            for name in ("world_time", "tilled_tiles", "watered_tiles", "planted_tiles", "plant_age", "picked_tiles",
                         "composted", "quests", "offers", "own_fields", "field_work", "jars", "cleared", "farm_seed"):
                self.assertEqual(getattr(game, name), getattr(again, name), name)
            self.assertEqual((777, 200, 3), (again.player.gold, again.player.farm_xp, again.player.farm_level))
            self.assertFalse(again.world["tiles"][tree[1]][tree[0]]["tree"])
            self.assertEqual(2, again.hud.inventory[0]["quality"])
            can = again.hud.item_slots[7]
            self.assertEqual((9, 12, "Large Watering Can"), (can["water_charges"], can["capacity"], can["title"]))
            self.assertLessEqual({"Scarecrow", "Tapayan"}, {t.name for t in again.placed["outdoor"].things()})
            self.assertTrue(again.workers)
            for _ in range(30):
                again.update(STEP)
            again.draw_grid()

    def test_a_spoiled_save_is_kept_and_a_new_game_begins(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "save.json"
            path.write_text('{"version": 1, "time"')
            game = start_game(path)
            self.assertEqual("interior", game.scene)
            self.assertEqual(["save_unreadable.json"], os.listdir(folder))
            self.assertTrue(game.save_game())
            self.assertEqual(1, json.loads(path.read_text())["version"])

    def test_the_chest_fills_once(self):
        hud = self.game.hud
        self.game.show_chest()
        hud.take_all_chest()
        hud.chest_panel.close()
        self.game.show_chest()
        self.assertEqual([], hud.chest_panel.items)

    def test_new_game_asks_twice(self):
        hud = self.game.hud
        hud.save_callback = lambda: None
        hud.toggle_panel("menu")
        self.game.draw_grid()
        hud._run_action("restart")
        self.assertFalse(hud.restart_requested)
        hud._run_action("restart")
        self.assertTrue(hud.restart_requested)


if __name__ == "__main__":
    unittest.main()
