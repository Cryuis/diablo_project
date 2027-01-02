"""Record the "What's new" picture of the README by playing each change in the real game.

    python tools/make_whats_new.py          the GIF for the README
    python tools/make_whats_new.py --mp4    a video: larger, smoother, in full color

Needs ffmpeg, numpy, and opencv-python, besides what the game needs. Each scene below is a function that sets
up the game and then calls film.roll(seconds). To announce other changes, edit the
scenes, TITLE and OUT. The result is screenshot/whats_new_farm.gif.
"""

import math
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import pygame  # noqa: E402

import main  # noqa: E402
from main import DAY_LENGTH_SECONDS, GridGame  # noqa: E402
from obj.farm.quests import level_for  # noqa: E402
from obj.foes.foe import Foe  # noqa: E402
from obj.items.catalog import make_item  # noqa: E402

OUT = ROOT / "screenshot/whats_new_farm.gif"
TITLE = "What's new: the farm, a sword, and portals"
VIDEO = "--mp4" in sys.argv
SCALE = 2 if VIDEO else 1
WIDTH, VIEW, BAR = 640, 360, 64  # of the GIF; the video is twice as large
FPS = 30 if VIDEO else 8
COLORS = 160
SAME = 14  # a color that changes less than this is left alone, which keeps the file small
STEP = 1 / 60
GOLD, DIM, EDGE, DARK = (232, 184, 96), (166, 138, 96), (150, 104, 48), (20, 13, 9)


class Film:
    """Saves what the camera sees, with the name of the change below it."""

    def __init__(self, folder):
        self.folder, self.count, self.scene, self.scenes = Path(folder), 0, 0, 1
        self.title = self.words = ""
        self.game = self.last = self.video = None
        self.mouse = (0, 0)
        self.window = None  # the part of the screen that is shown; None is round the hero
        pygame.mouse.get_pos = lambda: self.mouse
        text = str(main.TEXT_FONT_PATH)
        self.big, self.small = pygame.font.Font(text, 23 * SCALE), pygame.font.Font(text, 15 * SCALE)
        self.name = pygame.font.Font(str(ROOT / "font/nexodus.ttf"), 74 * SCALE)

    def new_game(self, hour=10, day=0):
        random.seed(7)
        self.mouse, self.window = (0, 0), None
        game = self.game = GridGame()
        game.world_time = DAY_LENGTH_SECONDS * (day + hour / 24)
        game.rains_on = lambda day: False
        game.farm_today, game.raining = game.farm_day(), False
        game.foes.dens = []
        game.foes.hunter_in = game.foes.raid_in = 9999
        game.player_hud = game.hud.draw
        game.hud.draw = lambda *args: None
        return game

    def show_hud(self):
        self.game.hud.draw = self.game.player_hud

    def stand(self, x, y, facing=None):
        game = self.game
        game.reset_scene((x, y))
        game.scene_fade_alpha = 0
        if facing:
            game.player.animation.direction_row = game.player.animation.direction_row_for_delta(*facing)

    def on_screen(self, tile):
        game = self.game
        x, y = game.tile_center(*tile)
        return round((x - game.camera_x) * game.zoom), round((y - game.camera_y) * game.zoom)

    def press(self, position, held=False):
        self.mouse, self.last = position, None  # a window may open: start clean
        self.game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=position))
        if not held:
            self.let_go()

    def let_go(self):
        self.game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=self.mouse))

    def run(self, seconds):
        for _ in range(round(seconds / STEP)):
            self.game.update(STEP)

    def roll(self, seconds, each=None, until=None):
        frames = round(seconds * FPS)
        for i in range(frames):
            if each is not None:
                each(i / max(1, frames - 1))
            self.run(1 / FPS)
            self.game.draw_grid()
            self.shoot(self.game.screen)
            if until is not None and until():
                return

    def shoot(self, screen):
        k = SCALE
        area = self.window or pygame.Rect(320, 160, WIDTH, VIEW)
        view = screen.subsurface(area)
        if area.size != (WIDTH * k, VIEW * k):
            view = pygame.transform.smoothscale(view, (WIDTH * k, VIEW * k))
        sheet = pygame.Surface((WIDTH * k, (VIEW + BAR) * k))
        sheet.fill(DARK)
        sheet.blit(view, (0, 0))
        pygame.draw.line(sheet, EDGE, (0, VIEW * k), (WIDTH * k, VIEW * k), k)
        if self.title:
            number = self.small.render(f"{self.scene}/{self.scenes}", True, DIM)
            sheet.blit(number, (12 * k, (VIEW + 23) * k))
            sheet.blit(self.big.render(self.title, True, GOLD), (68 * k, (VIEW + 7) * k))
            sheet.blit(self.small.render(self.words, True, (206, 184, 146)), (68 * k, (VIEW + 36) * k))
            pygame.draw.rect(sheet, GOLD, (0, (VIEW + BAR - 4) * k, WIDTH * k * self.scene // self.scenes, 4 * k))
        self.save(sheet)

    def save(self, sheet):
        if VIDEO:
            self.video.stdin.write(pygame.image.tobytes(sheet, "RGB"))
            self.count += 1
            return
        now = pygame.surfarray.array3d(sheet).astype(np.int16)
        if self.last is not None:
            still = np.abs(now - self.last).max(2) < SAME
            if still.mean() > 0.75:  # a whole new picture starts clean
                now[still] = self.last[still]
            sheet = pygame.surfarray.make_surface(now.astype(np.uint8))
        self.last = now
        pygame.image.save(sheet, str(self.folder / f"{self.count:05}.png"))
        self.count += 1

    def title_card(self, seconds):
        game = self.new_game()
        self.stand(58, 152)
        self.run(0.2)
        game.draw_grid()
        k = SCALE
        sheet = pygame.Surface((WIDTH * k, (VIEW + BAR) * k))
        sheet.fill(DARK)
        view = game.screen.subsurface((320, 160, WIDTH, VIEW))
        sheet.blit(pygame.transform.smoothscale(view, (WIDTH * k, VIEW * k)) if k > 1 else view, (0, 0))
        veil = pygame.Surface((WIDTH * k, VIEW * k), pygame.SRCALPHA)
        veil.fill((8, 6, 5, 190))
        sheet.blit(veil, (0, 0))
        for font, text, y in ((self.name, "NEXODUS", 140), (self.big, TITLE, 216)):
            line = font.render(text, True, GOLD if font is self.name else (226, 210, 178))
            sheet.blit(line, line.get_rect(center=(WIDTH * k // 2, y * k)))
        for _ in range(round(seconds * FPS)):
            self.save(sheet)


def grow(game, tiles, kind, stage):
    for tile in tiles:
        game.tilled_tiles.add(tile)
        game.planted_tiles[tile], game.plant_age[tile] = kind, float(stage)
        game.plant_dry_days[tile] = 0


def ready(game, item):
    game.hud.item_slots[7] = game.hud._belt_item(item)
    game.hud.selected_slot = 7


# ---- the scenes ------------------------------------------------------------------
def portals(film):
    "The hall of portals | Walk into the cave. Act 1 is open, the others open soon"
    game = film.new_game()
    game.npcs = []
    game.enter_portal_cave()
    game.scene_fade_alpha = 0
    steps = {number: tile for tile, number in game.interior.steps.items()}
    way = game.find_path(game.interior.spawn_tile, steps[1])
    film.stand(*way[-7])
    film.roll(0.8)
    game.move_player_to(steps[1])
    film.roll(6, until=lambda: game.interior is not game.portal_cave())
    film.roll(1.8)


def sword(film):
    "A sword and new enemies | Ready the kampilan and click an enemy, or press Space"
    game = film.new_game()
    game.npcs = []
    film.stand(58, 152)
    game.hud.selected_slot = next(i for i, x in enumerate(game.hud.item_slots) if x and x["name"] == "Kampilan")
    for tile in ((62, 151), (61, 155), (55, 155)):
        foe = Foe("wolf", tile)
        foe.health *= 1.6
        game.foes.all.append(foe)

    def fight(_):
        game.player.health = game.player.energy = 100
        if game.foe_target is None or not game.foe_target.alive:
            game.strike_out()
    film.roll(4.5, fight)


def night(film):
    "Danger at night | The dead walk, wolves turn into werewolves, and guards fight back"
    game = film.new_game(hour=21)
    guards = [npc for npc in game.npcs if npc.keeps_watch]
    game.npcs = guards
    post = max(  # the most open place of the village
        ((x, y) for x in range(88, 112) for y in range(112, 134)),
        key=lambda t: sum(not game.is_blocked(t[0] + i, t[1] + j) for i in range(-3, 8) for j in range(-3, 8)))
    for guard in guards:
        guard.greeted_day = int(game.total_days)
    for guard, (dx, dy) in zip(guards, ((-1, 1), (1, -1), (-2, 2), (2, -1))):
        guard.x, guard.y = float(post[0] + dx), float(post[1] + dy)
        guard.move_target, guard.move_path = None, []
    film.stand(post[0] - 1, post[1] - 1, (1, 1))
    game.hud.selected_slot = None
    for kind, (dx, dy) in (("zombie", (-3, 4)), ("zombie_old", (-5, 2)), ("werewolf", (4, -4)), ("zombie", (1, -5))):
        tile = game.find_open_tile_near((post[0] + dx, post[1] + dy))
        foe = Foe(kind, tile)
        foe.health *= 2.5  # long enough to be seen
        game.foes.all.append(foe)

    def safe(_):
        game.player.health = 100
    film.roll(4.2, safe)


def energy(film):
    "Energy, the green globe | Fighting, chopping, mining and plowing use it. Rest to get it back"
    game = film.new_game()
    film.show_hud()
    film.window = pygame.Rect(160, 180, 960, 540)
    game.npcs = []
    film.stand(58, 152)
    game.hud.selected_slot = next(i for i, x in enumerate(game.hud.item_slots) if x and x["name"] == "Kampilan")

    def swing(part):
        if part < 0.7:
            game.strike_out()
            game.player.energy = min(game.player.energy, 100 * (1 - part * 1.2))
    film.roll(2.8, swing)
    film.roll(1.2)


def quests(film):
    "Quests from two sellers | Fruit for Aling Sinta, vegetables for Mang Berto"
    game = film.new_game()
    film.show_hud()
    film.window = pygame.Rect(160, 62, 960, 540)
    game.player.gold = 340
    game.enter_house(tuple(game.outdoor_world["shops"]["vegetables"]), "kubo")
    game.scene_fade_alpha = 0
    game.open_shop_window("vegetables")
    film.mouse = (600, 420)
    film.roll(1)
    film.mouse = game.hud.trade._quest_button().center
    film.roll(0.6)
    film.press(film.mouse)
    film.roll(1.6)
    film.mouse = dict(game.hud.farm._buttons)[0].center
    film.roll(0.6)
    film.press(film.mouse)
    film.roll(1.0)
    name, count = next(iter(game.quests["vegetables"].wants.items()))
    game.hud.add_to_inventory(make_item(name, count))
    film.roll(0.8)
    film.mouse = dict(game.hud.farm._buttons)["hand in"].center
    film.roll(0.5)
    film.press(film.mouse)
    film.roll(1.0)


def crops(film):
    "Six new crops | Palay, talong, sitaw, kalabasa, gabi and bawang. They grow overnight"
    game = film.new_game()
    game.turn_crops = lambda season: None  # shown together, whatever the season
    kinds = ("palay", "sitaw", "talong", "gabi", "kalabasa", "bawang")
    plots = {(57 + i, 148 + j): kind for i, kind in enumerate(kinds) for j in range(4)}
    for tile, kind in plots.items():
        grow(game, [tile], kind, 2)
        game.watered_tiles.add(tile)
    film.stand(60, 153, (0, -1))
    game.zoom = 1.5

    def days(part):
        for tile in plots:
            game.plant_age[tile] = float(min(6, 2 + int(part * 6)))
    film.roll(4, days)


def drag(film):
    "Hold and drag | Plow, plant, water or harvest a whole row at once"
    game = film.new_game()
    game.npcs = []
    film.stand(61, 152, (0, -1))
    film.run(0.1)
    row = [(x, 150) for x in range(57, 66)]
    for item, speed in (
        (make_item("Hoe"), 2), (make_item("Spinach Seeds", 20), 2),
        (dict(make_item("Watering Can"), filled=True, water_charges=12, capacity=12), 2),
        (None, 2),
    ):
        if item is None:
            game.hud.selected_slot = None  # bare hands pick the crops
        else:
            ready(game, item)
        film.press(film.on_screen(row[0]), held=True)

        def pull(part):
            at = row[min(len(row) - 1, int(part * len(row)))]
            film.mouse = film.on_screen(at)
            game.player.energy = 100
            film.run(speed / FPS)
        film.roll(1.1, pull)
        film.let_go()

        def quick(_):
            game.player.energy = 100
            film.run(speed * 2 / FPS)
        film.roll(1.2, quick)
        for _ in range(3000):  # what is left of the row, out of the picture
            if not game.work_line and not game.is_farm_busy():
                break
            game.player.energy = 100
            film.run(STEP)
        if item and item["name"] == "Watering Can":
            for tile in game.planted_tiles:
                game.plant_age[tile] = 6.0
            film.roll(0.5)


def fields(film):
    "A bigger farm | Level up, hire workers, and watch the sign count down"
    game = film.new_game()
    game.player.farm_xp = 200
    game.player.farm_level = level_for(200)
    game.player.gold = 1400
    game.hud.add_to_inventory(make_item("Planks", 10))
    film.stand(44, 149, (1, -1))
    game.start_field("west")
    for worker in game.workers:
        worker.greeted_day = int(game.total_days)
    film.run(0.3)
    start = game.world_time
    film.roll(4.4, lambda part: setattr(game, "world_time", start + part * 12.2 * DAY_LENGTH_SECONDS / 24))
    film.roll(0.8)


def wine(film):
    "Make your own wine | Fill a Tapayan with fruit, wait a day, and sell it for more"
    game = film.new_game()
    jars = ((59, 150), (61, 150), (63, 150))
    for jar in jars:
        game.placed["outdoor"].add("Tapayan", "tapayan", 0, jar)
    film.stand(61, 152, (0, -1))
    film.show_hud()
    film.window = pygame.Rect(160, 62, 960, 540)
    game.player.farm_level = 2
    game.hud.add_to_inventory(make_item("Mangga", 9))
    game.use_jar(jars[1])
    trade = game.hud.trade
    trade.recipe = 2
    film.mouse = trade._craft_button().center
    film.roll(1.8)
    film.press(film.mouse)
    game.hud.draw = lambda *args: None
    film.window = None
    film.run(0.1)
    for jar in (jars[0], jars[2]):
        game.fill_jar(jar, {"name": "Duhat Wine", "hours": 30})
    film.mouse = film.on_screen((61, 150))
    film.mouse = film.mouse[0], film.mouse[1] - 14
    start = game.world_time
    film.roll(3, lambda part: setattr(game, "world_time", start + part * 31 * DAY_LENGTH_SECONDS / 24 * 0.999
                                      if part > 0.9 else start + part * 9 * DAY_LENGTH_SECONDS / 24))


def rain(film):
    "Rain, and bamboo irrigation | Both water your plots for you"
    game = film.new_game()
    plots = [(x, y) for x in range(57, 64) for y in range(147, 152)]
    beds = [tile for tile in plots if tile != (60, 149)]
    for i, tile in enumerate(beds):
        grow(game, [tile], ("cabbage", "talong", "spinach")[tile[1] % 3], 4 + i % 3)
    game.placed["outdoor"].add("Bamboo Irrigator", "irrigator", 0, (60, 149))
    film.stand(61, 153, (0, -1))
    game.zoom = 1.3
    film.roll(1.2)
    game.run_irrigators()
    film.roll(0.6)
    game.raining = True
    game.wet(beds)
    film.roll(1.8)


def saving(film):
    "Your game is saved | When you sleep, when you quit, or from the menu"
    game = film.new_game(hour=19)
    film.show_hud()
    film.window = pygame.Rect(160, 90, 960, 540)
    game.start_at_home()
    game.scene_fade_alpha = 0
    film.roll(0.8)
    game.choose_sleep(True)
    film.roll(0.9)
    film.run(3)
    game.sleep_summary = {"enemies": 4, "sold": 12, "news": [
        "Habagat rain waters your farm today.", "9 crops are ready to harvest."]}
    film.roll(1.8)
    game.sleep_transition = None
    game.sleep_fade_alpha = 0
    game.hud.save_callback = lambda: None
    game.hud.toggle_panel("menu")
    film.roll(0.5)
    film.mouse = dict(game.hud._panel_buttons)["save"].center
    film.game.hud.hovered_panel_button = "save"
    film.roll(1.5)


SCENES = (quests, fields, drag, crops, rain, wine, saving, sword, night, energy, portals)


def make_palette(folder):
    """The colors of the picture. Small bright things, such as the globes, get their share."""
    rng, seen = np.random.default_rng(1), []
    for file in sorted(folder.glob("*.png"))[::4]:
        pixels = pygame.surfarray.array3d(pygame.image.load(str(file))).reshape(-1, 3).astype(np.float32)
        vivid = pixels.max(1) - pixels.min(1)
        chance = 0.02 + (vivid / 255) ** 2
        seen.append(pixels[rng.choice(len(pixels), 1500, p=chance / chance.sum())])
    rules = cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.5
    cv2.setRNGSeed(1)
    _, _, colors = cv2.kmeans(np.concatenate(seen), COLORS, None, rules, 2, cv2.KMEANS_PP_CENTERS)
    palette = np.zeros((256, 3), np.uint8)
    palette[:COLORS] = colors.round()
    pygame.image.save(pygame.surfarray.make_surface(palette.reshape(16, 16, 3)), str(folder / "palette.png"))


def record(names=()):
    chosen = [scene for scene in SCENES if not names or scene.__name__ in names]
    pygame.init()
    pygame.display.set_mode((1, 1))
    with tempfile.TemporaryDirectory() as folder:
        film = Film(folder)
        film.scenes = len(chosen)
        if VIDEO:
            film.video = subprocess.Popen([
                "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                "-s", f"{WIDTH * SCALE}x{(VIEW + BAR) * SCALE}", "-r", str(FPS), "-i", "-",
                "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(OUT.with_suffix(".mp4"))], stdin=subprocess.PIPE)
        film.title_card(1.5)
        for film.scene, scene in enumerate(chosen, 1):
            film.title, film.words = scene.__doc__.split(" | ")
            first, film.last = film.count, None
            scene(film)
            print(f"{scene.__name__}: {(film.count - first) / FPS:.1f} s", flush=True)
        if VIDEO:
            film.video.stdin.close()
            if film.video.wait():
                raise SystemExit("ffmpeg could not write the video")
            print(OUT.with_suffix(".mp4").name, film.count, "pictures")
            return
        make_palette(Path(folder))
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{folder}/%05d.png",
            "-i", f"{folder}/palette.png",
            "-filter_complex", "paletteuse=dither=none:diff_mode=rectangle", str(OUT)], check=True)
    print(f"{OUT.name}: {film.count} pictures, {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    record([name for name in sys.argv[1:] if name != "--mp4"])
