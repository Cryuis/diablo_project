"""Take the pictures of the installer in the real game.

    python tools/installer/make_pictures.py

They go to tools/installer/pictures. 1 is for the first page, the last for the final
page, and those between are shown one after another while the game is downloaded.
"""

import os
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import make_whats_new as film  # noqa: E402  (it also sets up a game without a window)
import pygame  # noqa: E402

from main import DAY_LENGTH_SECONDS, GridGame  # noqa: E402
from obj.farm.ranch import STAGES  # noqa: E402
from obj.foes.foe import Foe  # noqa: E402
from obj.items.catalog import CROPS, make_item  # noqa: E402

OUT = Path(__file__).resolve().parent / "pictures"
SIZE = (700, 394)
GOLD, CREAM, DARK = (236, 190, 104), (232, 218, 190), (12, 8, 6)
TEXT = str(ROOT / "font/kurale.ttf")
TITLE = str(ROOT / "font/nexodus.ttf")


def new_game(hour=10):
    random.seed(7)
    game = GridGame()
    game.world_time = DAY_LENGTH_SECONDS * hour / 24
    game.rains_on = lambda day: False
    game.foes.dens = []
    game.foes.hunter_in = game.foes.raid_in = 9999
    game.hud.draw = lambda *args: None
    game.draw_speech = lambda *args: None
    pygame.mouse.get_pos = lambda: (0, 0)
    return game


def look(game, x, y, seconds=0.5, zoom=1.0):
    game.reset_scene((x, y))
    for _ in range(round(seconds * 60)):
        game.update(1 / 60)
    game.scene_fade_alpha = 0
    game.zoom = zoom


def shot(game, across=980, up=0, side=0):
    """The middle of the screen, a little brighter than in the game."""
    game.scene_fade_alpha = 0
    game.draw_grid()
    high = round(across * SIZE[1] / SIZE[0])
    area = pygame.Rect(0, 0, across, high)
    area.center = 640 + side, 360 - up
    area.clamp_ip(game.screen.get_rect())
    view = pygame.transform.smoothscale(game.screen.subsurface(area), SIZE)
    light = pygame.Surface(SIZE)
    light.blit(view, (0, 0))
    light.fill((74, 74, 74), special_flags=pygame.BLEND_RGB_MULT)
    view.blit(light, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    return view


def shade(view, strength=235, high=150):
    """Darker towards the bottom, where the words are."""
    for y in range(high):
        line = pygame.Surface((SIZE[0], 1), pygame.SRCALPHA)
        line.fill((*DARK, round(strength * (y / high) ** 1.1)))
        view.blit(line, (0, SIZE[1] - high + y))


def write(view, text, size, color, center, font=TEXT):
    face = pygame.font.Font(font, size)
    for dx, dy, tone in ((2, 3, DARK), (-1, 0, DARK), (1, 0, DARK), (0, 0, color)):
        line = face.render(text, True, tone)
        view.blit(line, line.get_rect(center=(center[0] + dx, center[1] + dy)))


def caption(view, title, words):
    shade(view)
    write(view, title, 32, GOLD, (SIZE[0] // 2, SIZE[1] - 62))
    write(view, words, 18, CREAM, (SIZE[0] // 2, SIZE[1] - 28))
    return view


def logo(view, words):
    veil = pygame.Surface(SIZE, pygame.SRCALPHA)
    veil.fill((*DARK, 96))
    view.blit(veil, (0, 0))
    shade(view, 245, 210)
    write(view, "NEXODUS", 84, GOLD, (SIZE[0] // 2, SIZE[1] - 118), TITLE)
    write(view, words, 21, CREAM, (SIZE[0] // 2, SIZE[1] - 48))
    return view


def garden(game):
    kinds = ("sitaw", "talong", "mangga", "gabi", "pinya", "kalabasa", "bawang")
    for i, kind in enumerate(kinds):
        film.grow(game, [(57 + i, 147 + j) for j in range(4)], kind, 6)
    game.turn_crops = lambda season: None


def pasture(game):
    ranch = game.ranch
    ranch.stage, ranch.feed = len(STAGES) - 1, 20
    ranch.set_up()
    for _ in range(8):
        game.player.gold = 150
        ranch.buy_hen()
    for quality in (0, 1, 2, 0):
        ranch.lay(quality)


def main():
    pygame.init()
    OUT.mkdir(exist_ok=True)
    pictures = []

    game = new_game()
    look(game, 97, 122, 3)
    town = shot(game, 1180)
    pictures.append(logo(town, "A farm, an island, and what walks at night"))

    game = new_game()
    garden(game)
    look(game, 60, 152)
    pictures.append(caption(shot(game, 820), "Grow your farm", f"{len(CROPS)} crops of the islands, from mangga to palay"))

    game = new_game()
    look(game, 92, 126, 4)
    pictures.append(caption(shot(game, 900), "Meet the village", "Trade, take on work, and learn who lives in the bayan"))

    game = new_game()
    pasture(game)
    look(game, 44, 136, 6)
    pictures.append(caption(shot(game, 820), "Raise animals", "Rebuild the old pasture and look after your hens"))

    game = new_game(21)
    guards = [npc for npc in game.npcs if npc.keeps_watch]
    game.npcs = guards
    look(game, 58, 152)
    game.hud.item_slots[7] = game.hud._belt_item(make_item("Kampilan"))
    game.hud.selected_slot = 7
    for kind, at in (("werewolf", (62, 152)), ("zombie", (58, 156)), ("zombie_old", (54, 153)), ("aswang", (61, 148))):
        game.foes.all.append(Foe(kind, at))
    for i in range(95):
        game.player.health = game.player.energy = 100
        if i > 50:
            game.strike_out()
        game.update(1 / 60)
    pictures.append(caption(shot(game, 620), "Fight what walks at night", "Draw your kampilan against wolves, the dead, and the aswang"))

    game = new_game()
    game.npcs = []
    game.enter_portal_cave()
    steps = {number: tile for tile, number in game.interior.steps.items()}
    way = game.find_path(game.interior.spawn_tile, steps[1])
    look(game, *way[-3], 0.6)
    pictures.append(caption(shot(game, 900, up=40), "Step through the portals", "Each gateway leads to another part of the story"))

    game = new_game(17.6)
    look(game, 56, 149, 0.5)
    pictures.append(logo(shot(game, 900), "Your farm is waiting"))

    for old in OUT.glob("*.png"):
        old.unlink()
    for number, view in enumerate(pictures, 1):
        pygame.image.save(view, str(OUT / f"{number}.png"))
    print(len(pictures), "pictures")


if __name__ == "__main__":
    main()
