"""Keeping a game between two sittings.

One file holds everything the player has done. The world itself is not in it, only
what he changed, so edits made in the world editor still show up in an old save.
"""

import json
import os
from pathlib import Path

from obj.farm.fields import FIELDS
from obj.farm.quests import Quest, level_for
from obj.items.catalog import CROPS, ITEMS, make_item
from obj.items.placeables import PLACEABLES

VERSION = 1
KEPT = ("title", "power", "capacity", "quality", "filled", "water_charges", "description")
PLAYER = ("health", "mana", "energy", "gold", "level", "experience", "farm_xp")


def save_path():
    """In the player's own folder, where an update of the game does not touch it."""
    folder = os.environ.get("APPDATA") or os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share"
    return Path(folder) / "Nexodus" / "save.json"


def _item(item):
    if item is None or item["name"] not in ITEMS:
        return None
    return {"name": item["name"], "count": item.get("count", 1), **{k: item[k] for k in KEPT if k in item}}


def _from_item(data):
    if data is None or data["name"] not in ITEMS:
        return None
    item = make_item(data["name"], data["count"])
    item.update({key: data[key] for key in KEPT if key in data})
    if item["name"] == "Watering Can" and item.get("water_charges", 0) > 0:
        from obj.hud.hud import WATERED_CAN_ICON_PATH

        item["icon"] = str(WATERED_CAN_ICON_PATH)
    return item


def _tiles(tiles):
    return sorted(list(tile) for tile in tiles)


def snapshot(game):
    """The whole game as plain lists and words."""
    hud, player = game.hud, game.player
    return {
        "version": VERSION,
        "time": game.world_time,
        "player": {key: getattr(player, key) for key in PLAYER},
        "at": [round(player.x), round(player.y)] if game.scene == "outdoor" and not game.player_down else None,
        "belt": [_item(item) for item in hud.item_slots],
        "pack": [_item(item) for item in hud.inventory],
        "chest": [_item(item) for item in hud.chest_panel.items] if hud.chest_panel.was_opened else None,
        "materials": sorted(hud.discovered_materials),
        "tilled": _tiles(game.tilled_tiles),
        "wet": _tiles(game.watered_tiles),
        "plants": [
            [*tile, kind, round(game.plant_age.get(tile, 0.0), 4), game.plant_dry_days.get(tile, 0),
             tile in game.picked_tiles, tile in game.withered_tiles, tile in game.composted]
            for tile, kind in sorted(game.planted_tiles.items())
        ],
        "saplings": _tiles(game.sapling_tiles),
        "staked": _tiles(game.wood_tiles),
        "crop_season": game.crop_season,
        "cleared": _tiles(game.cleared),
        "placed": {
            scene: [[thing.name, thing.shape, list(thing.cells[0])] for thing in things.things() if thing.name in PLACEABLES]
            for scene, things in game.placed.items()
        },
        "farm_seed": game.farm_seed,
        "quests": {giver: quest.to_dict() for giver, quest in game.quests.items()},
        "offers": {giver: [quest.to_dict() for quest in quests] for giver, quests in game.offers.items()},
        "fields": sorted(game.own_fields),
        "field_work": game.field_work,
        "ranch": game.ranch.to_dict(),
        "jars": [[*cell, name, ready] for cell, (name, ready) in game.jars.items()],
    }


def restore(game, data):
    """Bring a new game to where a saved one stood."""
    if data.get("version") != VERSION:
        raise ValueError(f"Save version {data.get('version')}")
    hud, player = game.hud, game.player
    game.world_time = float(data["time"])
    for key in PLAYER:
        setattr(player, key, data["player"][key])
    player.health = max(1.0, player.health)
    player.farm_level = level_for(player.farm_xp)
    hud.item_slots[:] = [
        hud._belt_item(item) if item else None for item in map(_from_item, data["belt"])
    ]
    hud.selected_slot = None
    hud.inventory[:] = [item for item in map(_from_item, data["pack"]) if item]
    if data["chest"] is not None:
        hud.chest_panel.items = [item for item in map(_from_item, data["chest"]) if item]
        hud.chest_panel.was_opened = True
    hud.discovered_materials.update(data["materials"])
    for x, y in data["cleared"]:
        game.clear_land(x, y)
    game.tilled_tiles.clear()
    game.tilled_tiles.update(map(tuple, data["tilled"]))
    game.watered_tiles.clear()
    game.watered_tiles.update(map(tuple, data["wet"]))
    game.picked_tiles, game.withered_tiles, game.composted = set(), set(), set()
    for x, y, kind, age, dry, picked, withered, fed in data["plants"]:
        if kind not in CROPS:
            continue
        tile = x, y
        game.planted_tiles[tile] = kind
        game.plant_age[tile], game.plant_dry_days[tile] = age, dry
        for flag, tiles in ((picked, game.picked_tiles), (withered, game.withered_tiles), (fed, game.composted)):
            if flag:
                tiles.add(tile)
    game.sapling_tiles.update(map(tuple, data["saplings"]))
    game.wood_tiles.update(map(tuple, data["staked"]))
    game.crop_season = data["crop_season"]
    for scene, things in data["placed"].items():
        for name, shape, cell in things:
            if name in PLACEABLES:
                game.placed[scene].add(name, *PLACEABLES[name].shapes[shape], tuple(cell))
    game._show_placed_indoors()
    game.farm_seed = data["farm_seed"]
    game.quests = {giver: Quest.from_dict(quest) for giver, quest in data["quests"].items()}
    game.offers = {giver: [Quest.from_dict(q) for q in quests] for giver, quests in data["offers"].items()}
    game.own_fields = {key for key in data["fields"] if key in FIELDS}
    game.field_work = {key: start for key, start in data["field_work"].items() if key in FIELDS}
    game.jars = {(x, y): (name, ready) for x, y, name, ready in data["jars"]}
    game.put_up_signs()
    for key in game.field_work:
        game.call_workers(FIELDS[key].rect)
    if "ranch" in data:  # older saves have none
        game.ranch.restore(data["ranch"])
    game.farm_today = game.farm_day()
    game.raining = game.rains_on(game.farm_today)
    game._sync_time_state()
    hud.time_info = game._time_info_dict()
    if data["at"] is not None:
        if game.scene != "outdoor":
            game.exit_house()
        x, y = data["at"]
        spot = (x, y) if not game.is_blocked(x, y) else game.find_open_tile_near((x, y))
        if spot is not None:
            game.reset_scene(spot)


def write(data, path):
    """Write beside the old file first, so that a power cut cannot spoil both."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_suffix(".new")
    fresh.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    fresh.replace(path)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def set_aside(path, name):
    """Keep a file under another name instead of deleting it."""
    if path.is_file():
        path.replace(path.with_name(name))
