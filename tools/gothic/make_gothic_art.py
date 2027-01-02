"""Repaint the game's art in one dark, gritty, 256-color style.

    python tools/gothic/make_gothic_art.py

Needs numpy, scipy, opencv-python, Pillow, git, gcc. The game itself does not.

The ground, trees, plants and flames are painted from nothing. Scenery is
rendered by tools/big_map/scenery_render.c. All other pictures are regraded from
their originals, read from git at ORIGINALS, so running this again never darkens
a picture twice.
"""

import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rooms  # noqa: E402
import crops  # noqa: E402
import fruits  # noqa: E402
import ground  # noqa: E402
import placeables  # noqa: E402
import plants  # noqa: E402
import villagers  # noqa: E402
import hero  # noqa: E402
from common import finish, grade, to_palette  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
WORLD = ROOT / "assets/world"
ORIGINALS = "d4eaac5"
ROOM = ROOT / "assets/interior"
ROOM_PIECES = ("workbench", "anvil", "forge", "counter", "shelf", "potion_table",
               "saw_bench", "fruit_crate", "cooking_pot")
FLAMES = 4
SHOP_SIGNS = {
    "seeds": "assets/items/mangga.png",
    "vegetables": "assets/items/talong.png",
    "animals": "assets/items/egg.png",
    "general": "assets/items/wooden_crate.png",
    "smith": "assets/items/iron_ingot.png",
    "healer": "assets/items/healing_potion.png",
    "carpenter": "assets/items/planks.png",
}

# Sprites with much sunlit thatch or cloth need holding back a little further.
SCENERY_EXPOSURE = {
    "granary": 0.76, "guard_tower": 0.78, "lookout": 0.78, "boathouse": 0.74,
    "stall_red": 0.66, "stall_blue": 0.72, "waterfall": 0.92,
    "balangay_x": 1.0, "balangay_y": 1.15, "bangka_x": 0.92, "bangka_y": 0.95,
    "anito": 1.1, "gate_post": 1.0, "ruin_wall": 1.0, "ruin_gate": 1.0,
    "mountain_large": 0.9, "mountain_medium": 0.9, "mountain_small": 0.88,
    "crag": 0.84, "crag_small": 0.84, "cave": 0.88,
}
# Pictures shown at another size than they are stored: only their colors change.
# path: (exposure, saturation, contrast)
REGRADED = {
    "assets/char/warrior.png": (0.92, 0.50, 1.05),
    "assets/village_obj/kubo.png": (0.88, 0.85, 1.0),
    "assets/village_obj/interrior.png": (0.82, 0.68, 1.12),
    "assets/char/npc/npc_diagonal.png": (0.95, 0.75, 1.05),
    "assets/tiles/rock.png": (0.80, 0.55, 1.10),
    "assets/HUD/precolonial/panel.png": (0.80, 0.72, 1.12),
    # panel.png and energy.png have since been painted again, with a third globe: run
    # make_precolonial_hud.py and grade them like this after changing either.
    "assets/HUD/precolonial/date.png": (0.80, 0.72, 1.12),
    "assets/HUD/precolonial/chest.png": (0.80, 0.72, 1.12),
    "assets/HUD/precolonial/window.png": (0.80, 0.72, 1.12),
    "assets/HUD/precolonial/window_small.png": (0.80, 0.72, 1.12),
    "assets/HUD/precolonial/health.png": (0.74, 0.92, 1.25),
    "assets/HUD/precolonial/mana.png": (0.66, 0.80, 1.25),
    "assets/HUD/sapling.png": (0.80, 0.65, 1.10),
    "assets/HUD/logs.png": (0.80, 0.65, 1.10),
    "assets/HUD/spinach.png": (0.80, 0.65, 1.10),
    "assets/HUD/cabbage.png": (0.80, 0.65, 1.10),
    "assets/HUD/spinach_seed.png": (0.85, 0.65, 1.10),
    "assets/HUD/hoe.png": (0.85, 0.65, 1.10),
    "assets/HUD/axe.png": (0.85, 0.65, 1.10),
    "assets/HUD/pickaxe.png": (0.85, 0.65, 1.10),
    "assets/HUD/watered can.png": (0.85, 0.65, 1.10),
    "assets/HUD/watering can.png": (0.85, 0.65, 1.10),
    **{f"assets/tiles/water{i}.png": (0.42, 0.45, 1.10) for i in (1, 2, 3)},
    **{
        f"assets/tiles/settlement/{name}.png": (0.72, 0.62, 1.10)
        for name in (
            "cabbage", "wood_floor_0",
            "wood_floor_1",
        )
    },
}


def original(path):
    data = subprocess.run(
        ["git", "show", f"{ORIGINALS}:{path}"], cwd=ROOT, check=True, capture_output=True
    ).stdout
    return np.array(Image.open(io.BytesIO(data)).convert("RGBA"))


def save(path, picture):
    path = Path(path)
    picture = np.clip(picture, 0, 255).astype(np.uint8)
    Image.fromarray(picture, "RGBA").save(path, optimize=True)


def make_ground():
    # The outline the game already used, so tiles overlap just as before.
    old = Image.fromarray(original("assets/tiles/world/grass_0.png"))
    alpha = np.array(old.resize(ground.TILE, Image.NEAREST))[..., 3]
    alpha = np.where(alpha > 40, 255, 0)
    folder = ROOT / "assets/tiles/world"
    for name, rgb in ground.make_tiles():
        save(folder / name, np.dstack((to_palette(rgb, 5), alpha)))
    for name, rgb in ground.make_plots():
        save(ROOT / "assets/tiles/settlement" / name, np.dstack((to_palette(rgb, 5), alpha)))
    save(WORLD / "mottling.png", np.dstack((ground.mottling(), np.full((512, 512), 255))))
    for side in range(4):
        for frame in range(3):
            name = f"assets/world/surf_{side}_{frame}.png"
            surf = original(name).astype(np.float32)
            surf[..., :3] = grade(surf[..., :3], 0.62, 0.3)
            surf[..., 3] *= 0.7
            save(ROOT / name, surf)


def make_plants():
    rng = np.random.default_rng
    look = dict(saturation=0.95, dither=5.0)
    for i, (lean, tall) in enumerate(((16, 108), (-20, 120), (8, 92))):
        save(WORLD / f"palm_{i}.png", finish(plants.palm(rng(i + 1), lean, tall), **look))
    save(WORLD / "bamboo.png", finish(plants.bamboo(rng(2)), **look))
    save(WORLD / "banana.png", finish(plants.banana(rng(3)), **look))
    crops = {
        "rice_green": ((66, 72, 34), None, 9),
        "rice_gold": ((100, 82, 44), (128, 104, 58), 13),
        "taro": ((50, 58, 32), (84, 42, 40), 7),
    }
    for i, (name, spec) in enumerate(crops.items()):
        save(WORLD / f"{name}.png", finish(plants.crop(rng(i + 4), *spec), **look))
    for kind in ("spinach", "cabbage"):
        save(ROOT / f"assets/tiles/settlement/{kind}_mature_crop.png",
             finish(plants.ripe(rng(9), kind), **look))
    for kind in ("pebbles", "bones", "leaves", "tuft"):
        for i in range(2):
            save(WORLD / f"litter_{kind}_{i}.png", finish(plants.litter(rng(i + 20), kind), **look))


def make_scenery():
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        (folder / "spr").mkdir()
        tools = ROOT / "tools/big_map"
        subprocess.run(
            ["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp",
             str(tools / "scenery_render.c"), "-lm", "-o", str(folder / "render")], check=True)
        subprocess.run([sys.executable, str(tools / "make_world_sprites.py")],
                       cwd=folder, check=True, stdout=subprocess.DEVNULL)
        catalog = json.loads((WORLD / "scenery.json").read_text(encoding="utf-8"))
        anchors = json.loads((folder / "spr/meta.json").read_text())
        ROOM.mkdir(exist_ok=True)
        (ROOM / "anchors.json").write_text(
            json.dumps({name: anchors[name]["anchor"] for name in ROOM_PIECES}, indent=1) + "\n")
        catalog["houses"], catalog["boulders"], catalog["shadows"] = {}, {}, {}
        for path in sorted((folder / "spr").glob("*.png")):
            name = path.stem.rsplit("_", 1)[0] if path.stem.startswith("waterfall") else path.stem
            if name in ROOM_PIECES:
                picture = np.array(Image.open(path).convert("RGBA"))
                save(ROOM / path.name, finish(picture, 0.95, 0.72, 0.98, 5))
                continue
            if path.stem.endswith("_ground"):
                # Shadow and bare earth, which the ground painter lays on the land.
                name = path.stem.removesuffix("_ground")
                picture = np.array(Image.open(path).convert("RGBA")).astype(np.float32)
                height, width = picture.shape[:2]
                y, x = np.mgrid[0:height, 0:width]
                edge = np.minimum(np.minimum(x, width - 1 - x), np.minimum(y, height - 1 - y))
                picture[..., 3] *= np.clip(edge / 24, 0, 1)
                picture[..., :3] = grade(picture[..., :3], 0.95, 0.8, 0.98)
                save(WORLD / path.name, picture)
                catalog["shadows"][name] = anchors[name]["ground_anchor"]
                continue
            group = next((group for group, start in (
                ("trees", "jungle_"), ("boulders", "boulder_"), ("houses", "kubo_"),
                ("houses", "player_house")) if name.startswith(start)), None)
            if group is not None:
                picture = np.array(Image.open(path).convert("RGBA"))
                save(WORLD / path.name, finish(picture, 1.0, 0.82, 0.98, 5))
                catalog[group][name] = anchors[name]["anchor"]
                continue
            if anchors[name]["anchor"] != catalog["scenery"][name]["anchor"]:
                raise SystemExit(f"{name} moved; update scenery.json")
            picture = np.array(Image.open(path).convert("RGBA"))
            if name == "torch":
                for frame in range(FLAMES):
                    lit = plants.flame(picture, frame, None)
                    save(WORLD / f"torch_{frame}.png",
                         finish(lit, saturation=1.0, contrast=1.0, dither=4))
                continue
            save(WORLD / path.name,
                 finish(picture, SCENERY_EXPOSURE.get(name, 0.92), 0.70, 0.98, 5))
        text = json.dumps(catalog, indent=1)
        (WORLD / "scenery.json").write_text(text + "\n", encoding="utf-8")


def make_villagers():
    """Everyone who lives on the island, and the keepers of the shops."""
    for name, sheet in villagers.make_all():
        save(ROOT / f"assets/char/npc/{name}.png", sheet)


def make_items():
    for folder in ("assets/items", "assets/crops"):
        (ROOT / folder).mkdir(exist_ok=True)
    for name, picture in fruits.make_all():
        save(ROOT / name, picture)
    for name, picture in crops.make_all():
        save(ROOT / "assets/crops" / name, picture)
    # Shop signs: the board of the farm sign, with a picture of the trade.
    board = np.array(Image.open(WORLD / "farm_sign.png").convert("RGBA")).astype(np.float32)
    for shop, icon in SHOP_SIGNS.items():
        sign = np.zeros((board.shape[0] + 14, board.shape[1], 4), np.float32)
        sign[14:] = board
        picture = np.array(Image.open(ROOT / icon).convert("RGBA"))
        fruits.paste(sign, fruits.shrink(picture, 28), 20, 3)
        save(WORLD / f"sign_{shop}.png", sign)


def make_hero():
    """The player's figure, and where his hands are for the tools."""
    sheet, hands = hero.make_hero()
    save(ROOT / "assets/char/hero.png", sheet)
    (ROOT / "assets/char/hero_hands.json").write_text(hands)


def make_placeables():
    """The things made at a crafting table, facing every way."""
    out = ROOT / "assets/placeables"
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        render = Path(folder) / "render"
        subprocess.run(
            ["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp",
             str(ROOT / "tools/big_map/scenery_render.c"), "-lm", "-o", str(render)], check=True)
        for name, picture in placeables.make_all(render, folder):
            if name.endswith(".json"):
                (out / name).write_text(picture)
            else:
                save(out / name, picture)
    # The pack shows each thing as it stands on the ground.
    for item in placeables.PLACEABLES.values():
        model, turn = item.shapes[0]
        end = "_0" if item.frames > 1 else ""
        picture = np.array(Image.open(out / f"{model}_{turn}{end}.png").convert("RGBA"))
        picture[picture[..., 3] < 200] = 0
        rows, columns = np.nonzero(picture[..., 3].any(1))[0], np.nonzero(picture[..., 3].any(0))[0]
        picture = picture[rows[0] : rows[-1] + 1, columns[0] : columns[-1] + 1]
        name = item.name.lower().replace(" ", "_")
        save(ROOT / f"assets/items/{name}.png", picture)


def make_rooms():
    """The floor boards of every room, and the frames of the hearth fire in a row."""
    mask = np.array(Image.open(ROOT / "assets/tiles/world/plaza_0.png").convert("RGBA"))[..., 3]
    for column, row, picture in rooms.floor(mask):
        save(ROOT / f"assets/tiles/settlement/room_floor_{column}_{row}.png", picture)
    save(ROOT / "assets/interior/hearth_fire.png", np.hstack(list(rooms.fire())))


def regrade():
    for name, look in REGRADED.items():
        picture = original(name)
        rgb = grade(picture[..., :3], *look)
        # Transparent parts keep their exact color: some sheets are color keyed.
        clear = picture[..., 3] == 0
        for key in ((255, 0, 255), (255, 255, 255)):
            clear |= (picture[..., :3] == key).all(-1)
        rgb = np.where(clear[..., None], picture[..., :3], rgb)
        save(ROOT / name, np.dstack((rgb, picture[..., 3])))


if __name__ == "__main__":
    os.chdir(ROOT)
    for step in (make_ground, make_plants, make_scenery, make_villagers, make_hero, make_items, make_placeables, make_rooms, regrade):
        print(step.__name__, flush=True)
        step()
