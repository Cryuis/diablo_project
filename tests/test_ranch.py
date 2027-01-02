"""Tests for the old pasture: the wreck, rebuilding it, and the hens."""

import os
from pathlib import Path
import random
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from main import DAY_LENGTH_SECONDS, GridGame, start_game
from obj.farm import ranch as pasture
from obj.farm.quests import LEVELS
from obj.farm.ranch import FEED, GATE, LAND, PRICE, SIGN_TILE, STAGES, TROUGH
from obj.items.catalog import make_item

STEP = 1 / 60
HOUR = DAY_LENGTH_SECONDS / 24


class RanchTests(unittest.TestCase):
    def setUp(self):
        random.seed(3)
        self.game = GridGame()
        self.game.rains_on = lambda day: False
        self.game.world_time = 9 * HOUR
        self.game.foes.dens = []
        self.ranch = self.game.ranch

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def run_for(self, seconds, until=lambda: False):
        for _ in range(round(seconds / STEP)):
            self.game.update(STEP)
            if until():
                return True
        return until()

    def rich(self, stage=1):
        self.game.player.farm_xp, self.game.player.farm_level = LEVELS[-1], 10
        self.game.player.gold = STAGES[stage].gold + 9
        self.game.hud.add_to_inventory(make_item("Planks", STAGES[stage].planks))

    def raise_to(self, stage):
        while self.ranch.stage < stage:
            self.rich(self.ranch.stage + 1)
            self.assertTrue(self.ranch.build())
            self.game.world_time += self.ranch.coming.hours * HOUR + 1
            self.game.update(STEP)
        self.game.world_time = (int(self.game.world_time // DAY_LENGTH_SECONDS) + 1) * DAY_LENGTH_SECONDS + 9 * HOUR
        self.game.update(STEP)

    def hens(self, count=1):
        for _ in range(count):
            self.game.player.gold = PRICE
            self.assertTrue(self.ranch.buy_hen())

    def night(self):
        self.game.world_time += DAY_LENGTH_SECONDS
        self.game.update(STEP)

    def test_it_begins_as_a_wreck_that_can_be_walked_into(self):
        game = self.game
        names = {thing.name for thing in self.ranch.things}
        self.assertLessEqual({"Broken Fence", "Fallen Coop"}, names)
        self.assertNotIn("Pasture Fence", names)
        self.assertIsNotNone(game.find_path((58, 148), (42, 134)))
        game.reset_scene((41, 135))
        game.draw_grid()
        self.assertFalse(self.ranch.buy_hen())

    def test_it_needs_level_ten_gold_and_planks(self):
        game = self.game
        self.assertEqual("Needs farming level 10", self.ranch.words())
        self.rich()
        game.player.farm_level = 9
        self.assertFalse(self.ranch.build())
        game.player.farm_level, game.player.gold = 10, 4999
        self.assertFalse(self.ranch.build())
        game.player.gold = 5009
        self.assertTrue(self.ranch.build())
        self.assertEqual((9, 0), (game.player.gold, game.hud.item_count("Planks")))
        self.assertIsNotNone(game.field_trouble("west"))  # one crew for all land
        self.assertTrue(game.workers)
        game.world_time += 23 * HOUR
        game.update(STEP)
        self.assertEqual(0, self.ranch.stage)
        game.world_time += 1.1 * HOUR
        game.update(STEP)
        self.assertEqual(1, self.ranch.stage)
        self.assertFalse(game.workers)

    def test_the_new_fence_has_no_hole_but_the_gate(self):
        game = self.game
        for stage in (1, 2):
            self.raise_to(stage)
            self.assertFalse(self.ranch.gate_open)
            self.assertTrue(all(game.is_blocked(*tile) for tile in self.ranch.border()))
            self.assertIsNone(game.find_path((58, 148), (42, 134)))
            self.ranch.turn_gate()
            self.assertIsNotNone(game.find_path((58, 148), (42, 134)))
            self.assertTrue(self.ranch.is_free(self.ranch.door))
            self.assertIsNotNone(self.ranch.step_towards((37, 133), self.ranch.door))
            self.ranch.turn_gate()
            game.draw_grid()
        self.assertEqual("There is nothing more to build.", self.ranch.trouble())

    def test_fed_hens_lay_and_hungry_ones_do_not(self):
        game, ranch = self.game, self.ranch
        self.raise_to(1)
        self.hens(2)
        self.night()
        self.assertEqual(0, len(ranch.eggs))
        game.hud.add_to_inventory(make_item(FEED, 20))
        ranch.fill_trough()
        self.assertEqual((12, 8), (ranch.feed, game.hud.item_count(FEED)))
        self.night()
        self.assertEqual((2, 10), (len(ranch.eggs), ranch.feed))
        for tile in list(ranch.eggs):
            self.assertTrue(ranch.is_free(tile))
            ranch.take_egg(tile)
        self.assertEqual(2, game.hud.item_count("Egg"))

    def test_stroking_helps_once_a_day(self):
        self.raise_to(1)
        self.hens()
        hen = self.ranch.hens[0]
        self.game.player.x, self.game.player.y = hen.x + 1, hen.y
        before = hen.hearts
        self.ranch.pet(hen)
        self.ranch.pet(hen)
        self.assertEqual(before + 8, hen.hearts)

    def test_room_for_four_then_eight(self):
        for stage, room in ((1, 4), (2, 8)):
            self.raise_to(stage)
            self.hens(room - len(self.ranch.hens))
            self.game.player.gold = PRICE
            self.assertFalse(self.ranch.buy_hen())
        self.assertEqual(8, len({hen.name for hen in self.ranch.hens}))

    def test_hens_stay_inside_and_sleep_in_the_coop(self):
        game, ranch = self.game, self.ranch
        self.raise_to(1)
        self.hens(4)
        ranch.gate_open = True
        ranch.set_up()
        game.reset_scene((41, 135))
        for _ in range(60):
            self.run_for(0.5)
            for hen in ranch.hens:
                self.assertTrue(ranch.holds(*hen.tile) and ranch.is_free(hen.tile), hen.tile)
        game.draw_grid()
        day = game.world_time // DAY_LENGTH_SECONDS * DAY_LENGTH_SECONDS
        game.world_time = day + 18.4 * HOUR
        self.assertTrue(self.run_for(50, lambda: all(hen.inside for hen in ranch.hens)))
        game.draw_grid()
        game.world_time = day + 30.5 * HOUR
        self.run_for(1)
        self.assertFalse(any(hen.inside for hen in ranch.hens))

    def test_an_open_gate_lets_the_wolf_in_and_nobody_dies(self):
        ranch = self.ranch
        self.raise_to(1)
        self.hens(3)
        old, pasture.WOLF_IN = pasture.WOLF_IN, 1.0
        try:
            self.night()
            self.assertFalse(any(hen.hurt for hen in ranch.hens))
            ranch.turn_gate()
            ranch.feed = 9
            self.night()
            self.assertEqual(1, sum(hen.hurt > 0 for hen in ranch.hens))
            ranch.turn_gate()
            ranch.eggs.clear()
            self.night()
            self.assertEqual(2, len(ranch.eggs))
            self.night()
            self.assertEqual(3, len(ranch.hens))
            self.assertFalse(any(hen.hurt for hen in ranch.hens))
        finally:
            pasture.WOLF_IN = old

    def click(self, tile, lift=0):
        game = self.game
        game.center_camera_on_player()
        x, y = game.tile_center(*tile)
        spot = round((x - game.camera_x) * game.zoom), round((y - lift - game.camera_y) * game.zoom)
        game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=spot))
        game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=spot))

    def test_the_mouse_reaches_everything(self):
        game, ranch = self.game, self.ranch
        self.raise_to(1)
        game.hud.selected_slot = None
        game.reset_scene((42, 139))
        self.click(SIGN_TILE, 20)
        self.assertTrue(self.run_for(5, lambda: game.hud.farm.ranch_open))
        game.draw_grid()
        game.hud.farm.close()
        self.click(GATE, 14)
        self.assertTrue(self.run_for(5, lambda: ranch.gate_open))
        self.hens()
        game.hud.add_to_inventory(make_item(FEED, 5))
        self.click(TROUGH, 8)
        self.assertTrue(self.run_for(9, lambda: ranch.feed == 5))
        hen = ranch.hens[0]
        self.click((hen.x, hen.y), 10)
        self.assertTrue(self.run_for(9, lambda: hen.petted == game.farm_day()))
        ranch.eggs[(43, 135)] = 2
        self.click((43, 135), 4)
        self.assertTrue(self.run_for(9, lambda: not ranch.eggs))
        self.assertEqual("Golden Egg", next(i for i in game.hud.inventory if i["name"] == "Egg")["title"])
        # The fence is not for the pack.
        game.start_pick_up((38, LAND[1]))
        self.assertIsNone(game.pending_pick_up)

    def test_the_seller_takes_the_gold(self):
        game = self.game
        self.rich()
        game.player.gold += PRICE
        game.enter_house(tuple(game.outdoor_world["shops"]["animals"]), "kubo")
        game.open_shop_window("animals")
        game.draw_grid()
        press = lambda spot: game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=spot))
        press(game.hud.trade._quest_button().center)
        game.draw_grid()
        press(dict(game.hud.farm._buttons)["build"].center)
        self.assertIsNotNone(self.ranch.work)
        game.draw_grid()
        game.hud.farm.close()  # time stands still while a window is open
        game.world_time += 25 * HOUR
        game.update(STEP)
        game.open_side_window("animals")
        game.draw_grid()
        press(dict(game.hud.farm._buttons)["hen"].center)
        self.assertEqual(1, len(self.ranch.hens))
        game.draw_grid()

    def test_it_is_saved_and_old_saves_still_open(self):
        from obj.farm import saving

        game, ranch = self.game, self.ranch
        self.raise_to(1)
        self.hens(3)
        ranch.feed, ranch.gate_open, ranch.hens[1].hurt = 7, True, 2
        ranch.eggs[(43, 135)] = 1
        self.rich(2)
        ranch.build()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "save.json"
            game.keep_in(path)
            game.save_game()
            again = start_game(path)
            self.assertEqual(ranch.to_dict(), again.ranch.to_dict())
            self.assertTrue(again.workers)
            self.assertTrue(again.ranch.gate_open)
            data = saving.read(path)
            data["ranch"]["hens"][0][2] = [92, 148]  # where the pasture was at first
            data["ranch"]["eggs"] = [[93, 148, 2]]
            saving.write(data, path)
            moved = start_game(path).ranch
            self.assertTrue(all(moved.is_free(hen.tile) for hen in moved.hens))
            self.assertEqual([True], [moved.is_free(tile) for tile in moved.eggs])
            del data["ranch"]
            saving.write(data, path)
            self.assertEqual(0, start_game(path).ranch.stage)
            self.assertEqual(["save.json"], os.listdir(folder))


if __name__ == "__main__":
    unittest.main()
