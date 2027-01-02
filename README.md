# Nexodus

A farming and adventure game set on an island of the old Philippines, before the
galleons came. Part Diablo, part Stardew Valley, made with Python and Pygame
Community Edition (pygame-ce).

## What's new

![The newest changes to Nexodus, shown one by one](./screenshot/whats_new_farm.gif)

- **A farm of your own:** wake up in your house, plow the land, plant, water once a
  day, and harvest. The game saves every time you sleep or quit.
- **Work for the sellers:** grow what they ask for, gain farming levels, and hire
  workers to open new fields.
- **35 Philippine fruits,** such as mangga, langka, durian, and saging. Each grows
  as in real life: on a tree, on the trunk, on a trellis, or on the ground.
- **Seasons:** fruit trees bear in their own season, stand bare when it is over, and
  bear again when it returns.
- **Seven shops and crafting:** buy seeds, sell your harvest, cook, brew, and forge.
- **Build your place:** set down fences, torches, tables, workbenches, and more.
- **A living village:** a datu, warriors, farmers, and shopkeepers who greet you.
- **A living island:** trees sway in the wind, and you can wade through rivers with
  splashes and wet footprints.
- **The hall of portals:** the cave in the north carries you to halls that hang in the
  dark. Step through to Act 1; the other acts are locked and open soon.
- **Fighting:** draw your kampilan against wolves, werewolves, aswang, and the walking
  dead. At night the village guards fight beside you.
- **A new hero, new houses, and a new launcher.**

Every change is listed in the [changelog](./CHANGELOG.md).

## The island

The world is a large island of 240 x 195 tiles. A walled town with a market
stands at the mouth of a river, with rice fields to the west, a farm plateau and
a cave to the north, limestone mountains with waterfalls and old ruins beyond,
docks on the east coast, and three smaller islands offshore. Open the **MAP**
panel to see all of it with the names of its places.

## World editor

![World editor showing the isometric map and tile palette](./screenshot/worldedit.png)

## Download and install

1. Download **NexodusSetup.exe** from the
   [Releases page](https://github.com/Cryuis/diablo_project/releases).
2. Open it and press **Install**. It needs internet to download the game.
3. Start Nexodus from the desktop or the Start menu. It updates itself from there.

Windows may say "Windows protected your PC", because the installer is not signed.
Choose **More info**, then **Run anyway**. Removing Nexodus in the Windows settings
keeps the saved games. Python is not needed.

## Setup from the source

From the project directory, install the dependency:

```shell
python -m pip install -r requirements.txt
```

## Play

Start the game with:

```shell
python main.py
```

### Launcher.exe and Nexodus.exe

The `.exe` files contain Python and pygame, not the game. They run the real
`main.py`, so changing the game never requires exporting again.

- **Launcher.exe** shows the update notes from `CHANGELOG.md` and checks GitHub
  for the latest push to `main`. Its big button downloads the files that changed
  into a `game` folder beside it and runs `game/main.py`. This is the only file
  another computer needs. Put it in an empty folder; the first start downloads
  the whole game. Beside a `main.py` of your own, it can run that one instead:
  choose **This folder (my changes)** at the bottom left.
- **Nexodus.exe** runs the `main.py` beside it straight away, including
  changes that are not pushed yet. It does not update anything.

Run `build_exe.bat` to rebuild them only after changing `launcher.py`,
`launcher_window.py`, or adding a package to `requirements.txt`. To try the
launcher without building it, run `python launcher.py`.

### NexodusSetup.exe

The installer carries `Launcher.exe` and downloads the game with it while pictures of
the game go by. Run `build_installer.bat` to rebuild it after `Launcher.exe` or its
pictures in `tools/installer/pictures` change; this needs
[NSIS](https://nsis.sourceforge.io) once. Changing the game itself needs no new
installer. GitHub does not build these files: upload the new `NexodusSetup.exe` to the
Releases page by hand.

### Game controls

- **Left-click a tile:** Move there, routing around trees and practice dummies.
- **Hold left-click and move the cursor:** Follow the cursor's latest tile.
  Release to finish moving to the last valid destination.
- **Click a practice dummy** (placed with the world editor): Move into melee range and attack. Keep holding to
  repeat attacks; the dummy takes 10 damage per hit and recovers after reaching
  zero health.
- **Farm:** Your house stands on your own farm, a short walk from the town's
  south-west gate. You wake up inside it when the game starts; walk onto the
  doorway to go out. Plow the grass anywhere on the farm: with the hoe in hand,
  every plot that can be tilled is outlined. Fill the watering can at the pond.
- **Seasons:** Every seed says when it grows. Out of season, fruit trees stand bare
  until their season returns; other crops die and can be clicked away.
- **Water:** Rivers and the shallow shore can be waded, slowly. Deep sea cannot.
- **Growing:** Water a plot once a day; crops grow overnight. Seeds say how many days
  they need. Hold the mouse button and pull along a row to plow, sow, water, or pick it
  all. Full-grown trees find their own water. Rain waters everything. Some crops come
  out silver or golden, more often with compost and a higher farming level.
- **Quests:** Aling Sinta (Binhi) asks for fruit, Mang Berto (Gulayan) for vegetables.
  Click the counter, then **Quests**, and choose one of three. The QUESTS button shows
  your progress, your farming level, and your fields.
- **New fields:** Read the signs west and south of the farm. Workers clear a field in
  game hours (one hour is 25 seconds); the sign counts down. Sleeping helps.
- **Wine:** From farming level 2, make a Tapayan at the workbench, set it down on the
  farm, and click it to fill it.
- **Animals:** An old pasture lies in ruins across the road from your house. At farming level
  10, Mang Tano (Alagaan) rebuilds it for gold and planks. Buy hens from him, pour Patuka
  into the trough, stroke the hens, and pick up their eggs. Shut the gate at night.
- **Guard your crops:** Creatures may trample open crops at night. Scarecrows, torches,
  and garlic keep them off.
- **Saving:** The game saves when you sleep and when you quit, or from the MENU button.
  The file is `%APPDATA%\Nexodus\save.json`.
- **Fruit:** 35 Philippine fruits grow from seed. Sow in tilled soil, water every
  day, and pick when the golden mark shows. Most keep standing and bear again.
- **Set things down:** Make fences, walls, torches, tables and more at the
  workbench. Put one on the belt and select it to see where it would stand. Click
  to place it, press `R` to turn it, and right-click to pick it up again. Each item
  is for outdoors (your farm), indoors (your house), or anywhere.
- **Shops:** Seven huts in town are shops: Binhi (fruit and tree seeds),
  Gulayan (vegetables and rice), Alagaan (animals), Tindahan
  (general store), Panday (blacksmith), Albularyo (potions), and Karpintero
  (woodwork). Click the counter to trade. Click an item to buy or sell one;
  Shift-click buys five or sells the stack.
- **Crafting tables:** A workbench at home, a cooking pot at Binhi, a forge and an
  anvil at Panday, a potion table at Albularyo, and a saw bench at Karpintero.
  The anvil also turns your tools into steel.
- **Eat and drink:** Ready food or a potion on the belt and click the world.
- **In the village** tools stay on your belt: it is for talking and trading.
- **Click a villager:** Walk over and talk. Click again to hear more. Point at
  one to see their name.
- **WASD or arrow keys:** Step around the map. Press two direction keys
  together to move diagonally.
- **Enter your tent:** Walk onto the player tent in the settlement. The hut
  fades away to reveal the furnished interior, shelves, jars, table, and your
  character inside.
- **Enter a house:** Walk into the cottage's doorway on its front wall. The game
  switches to a furnished room inside, with a plank floor, a stone hearth and
  firewood, a bed, a chest, a table with a stool, and a barrel and pots. Walk
  onto the doorway at the front of the room to step back outside. Click the
  chest to open the chest HUD containing a Pickaxe, Axe, Hoe, Spinach Seeds,
  and a Watering Can; click an item or **TAKE ALL** to move it into your pack,
  then select a belt slot and click a pack item to equip it. Click the alchemy
  table to see discovered recipes. Find crafting materials to reveal recipes
  for Healing Potions and Mana Potions. Put a potion on the belt, ready it, and
  click the world to drink it.
- **Fight:** Ready the kampilan on your belt (key `6`), then click an enemy. You follow it
  and strike until it falls. **Space** strikes at the nearest one; Shift-click strikes
  where you point. Wolves live at the old tower, the old temple, and the forest ruins.
- **Night:** The dead come out of the dark. Stay near torches, or lead them to the guards
  in the village. Everything that the night brought falls to dust at sunrise.
- **The hall of portals:** Walk into the mouth of the cave (Yungib on the map), or
  click it. Climb the stairs and walk into the Act 1 gateway to go through. Walk into
  the gateway marked Way out to return to the island.
- **Sail to the islands:** Walk to the torch at the end of a pier. The boat
  takes you across; walk to the end of the island's pier to come back.
- **CHAR / QUESTS / MAP / INV / SPELLS:** Open that HUD panel. The active
  button stays highlighted in gold. Click the same button again, or press
  Escape, to close it.
- **Number keys 1–7 and 0:** Ready or stow the matching numbered slot in the
  HUD's belt. The readied slot uses its lit selected frame.
- **MENU:** Pause the game and choose Resume or Quit.
- **Energy:** The green globe. Blows and tools use it up; rest, food, and sleep bring it
  back. When it is empty your blows are weak and your tools have to wait.
- **Hover a globe:** Read the current health, mana, or energy total.
- **Belt slots:** Hover one of the item slots along the top of the HUD to read
  its tooltip. Click the hoe to ready it; click it again to stow it. Click a
  belt slot to ready it, then click an item in the INV pack to move that item
  onto the belt; the slot's previous item (such as the hoe) returns to the
  pack. With no slot readied, a pack item drops into the first empty slot.
- **Till soil:** With the hoe readied, click an adjacent grass or dirt tile.
  The warrior swings the hoe and the tile turns into tilled, furrowed ground.
- **Sow seeds:** Take the spinach seeds from the cottage chest, put them on
  the belt, and ready them. Click an adjacent tilled tile and the seeds are
  planted into it, turning the furrows into sown ground; each planting uses
  one seed.
- **Escape:** Close an open panel, or quit when none is open.

Movement stays on the tile grid. Trees and practice dummies block movement,
and diagonal paths cannot pass between blocked corners.

## Edit the world

Start the world editor with:

```shell
python world_editor/worldeditor.py
```

- **Select a palette item:** Left-click it.
- **Find an item:** Click the search field and type a tile or object name.
- **Paint a tile:** Left-click a map tile.
- **Erase a tile:** Right-click it.
- **Browse the palette:** Scroll while the pointer is over the palette.
- **Pan the map:** Drag with the middle mouse button, use the arrow keys, or
  scroll the wheel while the pointer is over the map (Shift+wheel pans sideways).
- **Export:** Press **Ctrl+S** or click **Export World** to save `world.json`.
- **See the whole map:** Press **Tab**, then click where you want to go.
- **Move faster:** Hold Shift with the arrow keys.
- **Reload:** Press **L** or click **Load Exported World**.
- **New map:** Press **N** or click **New Empty World**.
- **Escape:** Quit.

Select **Tree (blocks)** or **Practice dummy** from the palette to place an
obstacle. Select **Rock (blocks)** to place a boulder from
`assets/tiles/rock.png`; big rocks block a 2 x 2 tile base, and small rocks
block one tile. The practice dummy uses an idle animation from
`assets/char/mummy.png`. **Weeds (decorative)** can be placed as small,
non-blocking tufts.
Select **Player tent (enterable)** to place your walk-in tent; unlike the other
settlement props it does not block movement, so you can step inside. Select
**House** to place a timber cottage that occupies and blocks a 5 x 5 tile
footprint, except for the doorway on its front wall. Tiles from
both `assets/tiles/outdoor.png` and the newer `assets/tiles/outdoor_2.png` are
available in the searchable palette.
The editor displays tile outlines to help with placement; they are hidden during
gameplay.

`tools/big_map/build_world.py` lays out the whole island again from scratch. It
replaces `world.json`, including everything painted in the editor. The other
files there paint the scenery and ground tiles.

The editor and game share `world.json`: export your edits before starting the
game to play the updated map.

## Credits

- **Cyrus Cavero** ([Cryuis](https://github.com/Cryuis)): creator, ideas, and direction.
- **Claude** by Anthropic: AI assistant for code, art, and testing.
