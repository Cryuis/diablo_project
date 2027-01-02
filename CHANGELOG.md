# Changelog

All notable changes to this project will be documented here.

**The newest changes, January 1 and 2, 2027:**

![The newest changes, one by one](./screenshot/whats_new_farm.gif)

| In the picture | Change | Version |
| --- | --- | --- |
| 1 | Quests from two sellers, and farming levels | 0.1.93 |
| 2 | New fields, cleared by workers while a timer runs | 0.1.93 |
| 3 | Hold and drag to work a whole row | 0.1.93 |
| 4 | Six new crops, and growth overnight | 0.1.93 |
| 5 | Rain, and bamboo irrigation | 0.1.93 |
| 6 | Wine | 0.1.93 |
| 7 | Saving the game | 0.1.93 |
| 8 | A sword and wolves | 0.1.91 |
| 9 | Danger at night, and guards who fight | 0.1.91 |
| 10 | Energy, the green globe | 0.1.92 |
| 11 | The hall of portals, and Act 1 | 0.1.90 |

**The changes of December 31, 2026, one by one:**

![The changes of December 31, 2026, one by one](./screenshot/whats_new.gif)

| In the picture | Change | Version |
| --- | --- | --- |
| 1 | A house and farm of your own | 0.1.78 |
| 2 | 35 Philippine fruits and five shops | 0.1.79 |
| 3 | Things to make and set down | 0.1.80 |
| 4 | A new hero | 0.1.81 |
| 5 | A new launcher, and the name Nexodus | 0.1.82, 0.1.83 |
| 6 | New houses, trees, and shadows | 0.1.84 |
| 7 | Wind in the trees | 0.1.85 |
| 8 | Easier to enter shops | 0.1.85 |
| 9 | New villagers | 0.1.86 |
| 10 | Every plant grows as in real life | 0.1.87 |
| 11 | Trees no longer cover everything | 0.1.88 |
| 12 | Walking in water | 0.1.88 |
| 13 | Trees keep standing after harvest | 0.1.87 |
| 14 | Fruits have seasons | 0.1.88 |

## [0.1.95] - January 2, 2027

### Added

- **NexodusSetup.exe**, an installer that shows pictures of the game while it downloads,
  adds Nexodus to the desktop and the Start menu, and can be removed in the Windows
  settings. `build_installer.bat` builds it from `tools/installer`.

### Fixed

- The README no longer says that GitHub rebuilds the `.exe` files by itself.

## [0.1.94] - January 2, 2027

### Added

- **The old pasture**, a wreck across the road from the hero's house (`obj/farm/ranch.py`). From
  farming level 10 it can be rebuilt with a fence, a gate, and a coop (Kulungan), and
  later made bigger.
- **Alagaan**, a shop kept by Mang Tano, who rebuilds the pasture and sells hens and feed.
- **Hens** in three colors. They walk, peck, and go to bed by themselves. Fill the trough
  and they lay an egg each morning; stroke them daily for silver and golden eggs.
- **The gate** must be shut at night, or a wolf may hurt a hen. Hens never die.
- Patuka, eggs, and torta. `tools/gothic/animals.py` draws the animals.

## [0.1.93] - January 2, 2027

### Added

- **Saving.** The game saves on sleep and on quitting, and goes on from there
  (`obj/farm/saving.py`). The menu can save, and start a new game.
- **Gulayan**, a shop for vegetables and rice kept by Mang Berto, and six new crops:
  palay, talong, sitaw, kalabasa, gabi, and bawang.
- **Quests** from Aling Sinta and Mang Berto, three to choose from every morning.
- **Farming levels**, apart from the fighting level, from harvests and quests.
- **Three fields to open** (`obj/farm/fields.py`). Workers clear them in game hours
  while the sign counts down. Rice grows only in the Pond Field.
- **Hold and drag** to plow, sow, water, or pick a whole row.
- **Wine** in the Tapayan, the **Bamboo Irrigator**, and three new dishes.
- **Rain**, most of it with habagat. Silver and golden crops.
- `tools/make_whats_new.py` records the picture above by playing the real game.
- Creatures may trample unguarded crops at night. Scarecrows, lights and garlic stop them.

### Changed

- Crops grow overnight, once for each day they were watered, instead of by the second.
- A season lasts 14 days instead of 3. Tree seeds cost twice as much.
- Full-grown trees need no watering. The large watering can waters three plots.
- Sleeping after midnight no longer skips a day. The chest at home fills only once.

## [0.1.92] - January 1, 2027

### Added

- **Energy, a green globe** beside the red and the blue one. The sword, fists, axe,
  pickaxe, and hoe use it. It returns slowly during work and fast at rest; food, juice,
  and sleep restore it.
- Without energy, blows do half the harm and tools have to wait.
- Magic will take mana and a little energy (`Player.cast`).

### Changed

- Blows no longer use mana.

## [0.1.91] - January 1, 2027

### Added

- **A sword: the kampilan**, on the sixth belt slot. Click an enemy to fight it, or
  press Space. Five blows follow one another: two slashes, a lunging thrust, an
  overhead cut, and a spin when enemies crowd round (`obj/foes/fighting.py`).
  Panday sells it, and the anvil makes it a Royal Kampilan.
- **Wolves** at Lumang Tore, Lumang Templo, and the Gubat (`obj/foes`).
- **Night in the forest:** its wolves turn into werewolves, and lesser aswang come out.
- **The dead walk at night.** They rise beyond the light, where only their eyes show,
  and follow the player. Others walk to the village. Torches keep them from rising near.
- **Guards fight.** There are four now. They run to anything that hunts near the village
  and strike with long thrusts and wide sweeps.
- Enemies give gold and experience. New levels bring more health and harder blows.
- A player who is struck down wakes at home and loses a tenth of his gold.
- `tools/gothic/fighters.py` draws the sword, the blows, and every creature.

## [0.1.90] - January 1, 2027

### Added

- **The hall of portals.** Walk into the cave (Yungib) in the north of the island, or
  click it, and it carries you to halls of stone that hang in the dark, joined by stairs
  and bridges (`obj/cave`, `tools/portal_cave`). A gateway that looks out of the mouth of the
  cave leads back to the island.
- **A great gateway for each act.** Each shows the world that lies on its other side,
  and a few motes of light float up before it.
- **Act 1 is open.** Its gateway leads to a forest clearing with an old gate; the same
  gateway leads back. The road beyond the old gate opens soon.
- Acts 2 to 5 are barred, chained and locked, and say that they open soon.

## [0.1.89] - December 31, 2026

### Added

- **A real fire in the hearth**, with moving flames, coals, and sparks. Its light
  flickers over the floor, the furniture, and the hero. The forge and the cooking
  pot light the shops too (`obj/house/interior.py`, `tools/gothic/rooms.py`).

### Changed

- New floor boards in the house and in every shop, without the grainy dots.
- Rooms are shown whole, in the middle of the screen.

### Fixed

- **A new game no longer starts inside the bed and behind the door.** The hero wakes
  up in the open, near the bed and the fire.
- The bed takes up as much floor as it looks, so nobody can walk into its foot end.

## [0.1.88] - December 31, 2026

### Added

- **Wading.** The player can walk through rivers and along the shallow shore. He
  sinks to the shins or knees, walks slower, splashes at every step, and leaves wet
  footprints when he comes out. Deep sea still stops him, and paths go round by a
  bridge when that is quicker.
- Water ripples round rocks, boats, and torches that stand in it.
- **Fruit seasons.** Most crops grow in one to three seasons, close to their real
  ones; bayabas, buko, kalamansi, papaya, and saging grow all year. The seed says when.
- Out of season a fruit tree drops its fruit and stands brown and bare until its
  season returns. Vegetables, melons, pakwan, and pinya die; click one to clear it.
- A warning on the last day of a season names what will wither.

### Changed

- **Trees no longer grow into each other** or over houses, cliffs, waterfalls, and
  walls. Each one has its own room (`tools/big_map/space_out.py`).
- Watchtowers, signs, and torches moved out from in front of the shops.
- A tree or bush that covers the player turns see-through.
- Seeds can only be planted in their season.

## [0.1.87] - December 31, 2026

### Added

- **Every crop grows as it does in life** (`tools/gothic/crops.py`). Mangoes,
  oranges, and rambutan hang from their trees, langka and kamias sit on the trunk,
  bananas come in one great bunch, coconuts and papayas grow under the leaves,
  grapes hang from a bamboo trellis, and melons, pakwan, pinya, cabbage, and spinach
  grow on the ground.
- Each crop has its own seedling, young plant, green fruit, and ripe fruit.

### Changed

- Fruit and vegetables are bigger and brighter, in the field and in the pack, and
  spinach and cabbage have new pictures.
- A picked tree stays full grown and bears again, instead of shrinking.
- Fruit trees sway in the wind, and a small golden glint marks a ripe plant.

## [0.1.86] - December 31, 2026

### Changed

- **New villagers**, built like the hero and dressed as the people of the islands
  were before the galleons came (`tools/gothic/villagers.py`):
  - Apo Lakan is the datu, with a tall putong, a purple robe, and gold. Dakila and
    Magat are tattooed warriors in hide armor, with spears, a kalasag shield, and
    a sword.
  - Isagani and Banog wear the kangan, and Banog a malong and gold chains. Silong
    carries fruit on his head. Agos, Luntian, and Tala wear the salakot, and Tala
    a baro and tapis. Bagani carries firewood and an axe. Matandang Alon has a
    long white beard.
- The five shopkeepers have looks of their own.
- Villagers stand and breathe instead of stopping in the middle of a step, and
  their feet no longer slide when they walk (`obj/npc/npc.py`).

## [0.1.85] - December 31, 2026

### Added

- **Wind:** trees, palms, bamboo, and banana plants sway, and gusts travel across
  the island (`obj/scenery/wind.py`).
- Doors that can be entered have a glowing step in front of them, and a house
  lights up when the mouse is on it.

### Changed

- **Easier to enter shops and houses:** click anywhere on the house, its name, its
  sign, or its door to walk in. With the keys, walking into the wall beside a door
  counts too.
- Shop names are shown over the roof, so they no longer hide the door.
- Shops turn see-through when the hero is behind them, like the other houses.
- A tree bends when it is hit instead of sliding, and a felled tree tips over from
  its roots, gathers speed, and lands with a small bounce (`obj/tree/tree.py`).

## [0.1.84] - December 31, 2026

### Added

- **New houses:** bahay kubo on stilts, with layered nipa roofs, woven or wooden
  walls, propped-open windows, and ladders. The town has three kinds, and the
  hero's house has its own lantern, bench, and flower pot
  (`tools/big_map/scenery_render.c`, `obj/house/house.py`).
- New jungle trees in five shapes, and new mossy boulders.

### Changed

- **A sharper picture:** the world is drawn at full detail instead of in large
  pixels, and the hero is drawn finer (`WORLD_PIXEL_SIZE` in `main.py`). The colors
  are the same as before.
- **Shadows on the ground:** houses, trees, and boulders cast real shadows, and
  houses stand on trodden earth. Shadows lie under people's feet, and go away when
  a tree is cut or a stone is broken (`obj/terrain/terrain.py`).

## [0.1.83] - December 31, 2026

### Changed

- **The game is now called Nexodus**, in the launcher, the game window, its
  files, and the README. The program that starts the game is `Nexodus.exe`, and
  building it removes the program with the old name (`tools/build_release.py`).
- Maps are saved as Nexodus worlds. Maps saved before still open
  (`world_editor/world_data.py`).
- The combat font is now `font/nexodus.ttf`.

## [0.1.82] - December 31, 2026

### Added

- **A new launcher** with carved wood, woven borders, and the harbor at dusk
  (`launcher_window.py`). It shows these update notes, marks what is new since
  your version, and has a big button to update and play.
- **Version to play:** the latest game from GitHub, or the one in this folder with
  changes that are not online yet.
- A progress bar while an update downloads, a page with the launcher's log, a page
  with help, and links to the project and the game folder.
- Click a version on the right to jump to its notes, or scroll with the mouse
  wheel, the arrow keys, or the bar.
- The programs have an icon of their own: the sun from the date panel
  (`tools/gothic/launcher_art.py`).

### Changed

- The launcher asks before it downloads an update. You can also play without
  updating, or offline.
- Beside a game of your own, the launcher starts that one until you choose the
  other. It remembers your choice.

## [0.1.81] - December 31, 2026

### Changed

- **A new hero:** a fit, broad-shouldered man with white hair, dressed in a black
  medieval tunic with a belt and boots (`tools/gothic/hero.py`). He has his own
  two-handed swing for tools and his own poses for watering and filling the can.
- He is as tall as the villagers, stands ready with his feet apart, and strikes
  with his fist.
- Tools follow his hands in every picture and pass behind him when his body
  hides them (`animation/char/tools.py`).

## [0.1.80] - December 31, 2026

### Added

- **Things to set down:** 19 items such as fences, gates, stone walls, torches,
  tables, and crafting tables (`obj/items/placeables.py`). Ready one on the belt
  to preview it: green where it fits, red where it does not. `R` turns it and a
  right-click picks it back up. Fences and walls have corner pieces.
- **Outdoor, indoor, and anywhere:** each item knows where it belongs. Outdoor
  things stand on the farm, indoor things in the player's house. Nothing can be
  set down in town, in shops, on tilled soil, before a door, or where it would
  shut you in.
- **Crafting tables of your own:** a workbench, saw bench, forge, anvil, cooking
  pot, or potion table that you set down works like the ones in the shops.
- The workbench sorts its recipes into Materials, Outdoor, Indoor, and Anywhere.
- Torches, iron lamps, and fires light up the night outdoors.

### Changed

- The practice dummies are gone from the town.
- The two huts outside town that are not shops stay shut; they used to open
  into the player's own room.

## [0.1.79] - December 31, 2026

### Added

- **35 Philippine fruits** with their own seeds, plants, pictures, prices, and
  ripening times (`obj/items/catalog.py`, `tools/gothic/fruits.py`). Trees and
  vines keep standing and bear again after picking.
- **Five shops in town** with keepers, signs, and rooms of their own
  (`obj/house/rooms.py`), and a window to buy and sell (`obj/hud/trade_panel.py`).
  The game starts with 120 gold, shown under the date.
- **Crafting tables:** a workbench at home, and a cooking pot, forge, anvil,
  potion table, and saw bench in the shops. Steel tools from the anvil work
  twice as hard, and a large watering can holds 12 uses.
- Compost to hurry a plant along, and food that restores health and mana.

### Changed

- The farm is open grass. Its fence, scarecrow, sign, torch, and ready-made field
  are gone, and the hoe works anywhere on it.
- Hoes, axes, pickaxes, and watering cans cannot be used inside the town wall.
- Villagers no longer stop in doorways.

## [0.1.78] - December 31, 2026

### Added

- **Your own farm**
  - The player's house moved out of town to a fenced farm, a short walk from the
    south-west gate. The game starts inside it, beside the bed. It has a field of 60 plots, a
    pond to fill the watering can, a scarecrow, a sign, and its own name on the map (`world.json`,
    `tools/big_map/add_farm.py`).
  - Rail fences, scarecrow, farm sign, and farm soil for the world editor.

### Changed

- The hoe works only in farm soil. With it in hand, plots that can be tilled are
  outlined, and the tile under the cursor turns green or red (`main.py`).

## [0.1.77] - December 30, 2026

### Added

- **Tools in the hero's hands**
  - The axe, pickaxe, and hoe are seen in the swing, in all eight directions.
    Trees shake, chips and sparks fly, and hits count at the moment the tool
    lands instead of when the swing starts (`animation/char/tools.py`).
  - Watering a plot and filling the can are acted out, with water pouring from
    the can and rings on the water (`animation/char/player.py`, `main.py`).
- **The people of the island**
  - Eleven villagers with their own clothes and gear: an elder, two guards, a
    merchant, a porter, a fisher, two farmers, a woodcutter, and a hermit join
    the townsman (`obj/npc/villagers.py`, `tools/gothic/villagers.py`).
  - Click a villager to walk over and talk. Point at one to see their name. They
    greet you once a day by the hour.
  - Guards walk between posts and keep watch at night. The others go home.

### Fixed

- Fences facing away from the light were almost black.

## [0.1.76] - December 30, 2026

### Changed

- **Old-school pixels**
  - The world is drawn in larger square pixels, like an old 640 x 480 game. The
    HUD stays sharp so its text is easy to read. Change `WORLD_PIXEL_SIZE` in
    `main.py` to make it coarser, or set it to 1 to turn it off.
  - Larger cobblestones in the town square.

### Fixed

- **Bushes changing shape while walking**
  - Weeds picked their shape from their place on the screen, so they reshuffled
    with every step. They now pick it from their tile (`obj/weed/weed.py`).

## [0.1.75] - December 30, 2026

### Changed

- **One dark, gritty look for the whole world**
  - Repainted the ground, trees, palms, bamboo, crops, and tilled soil, and
    re-rendered the mountains, towers, walls, boats, stalls, and ruins with
    weathered materials. They share one muted 256-color palette
    (`assets/tiles/`, `assets/world/`, `tools/gothic/`).
  - Toned the hero, townsfolk, hut interiors, item icons, and HUD to match.
  - Ground tiles join without seams. Stains spread across the land, and
    pebbles, dead leaves, dry grass, and old bones lie about
    (`obj/terrain/terrain.py`).
  - Torches burn with a moving flame.
  - Positions, sizes, and collisions are unchanged.

## [0.1.74] - December 28, 2026

### Added

- **The big island**
  - A new 240 x 195 world, nine times the size of the old one, laid out after the
    concept map: walled town and market, docks, rice fields, farm plateau, cave
    entrance, waterfalls, ruins, beaches, and three islands (`world.json`,
    `tools/big_map/`).
  - New scenery and ground: limestone mountains, palisades and towers, balangay
    and bangka boats, stalls, ruins, palms, jungle trees, crops, sand, and an
    animated sea (`obj/scenery/`, `assets/world/`, `assets/tiles/world/`).
  - Boats at the ends of the piers sail to the islands and back. Places announce
    their names and are labeled on the map panel (`main.py`, `obj/hud/hud.py`).

### Changed

- **Drawing large worlds**
  - Only the area around the player is drawn, so the big world runs as fast as
    the small one did. Different kinds of ground fade into each other
    (`obj/terrain/terrain.py`, `main.py`).
  - `world.json` uses a compact format. Older files are still read if they have
    the new size.
  - Buildings turn see-through only when they really hide the player.
- **World editor**
  - Works on the big map, lists the new scenery, and shows the whole map with
    Tab (`world_editor/worldeditor.py`).

## [0.1.73] - December 28, 2026

### Changed

- **Pre-colonial Philippine HUD**
  - Repainted the bottom bar, date panel, chest, windows, and sleep screens in
    carved wood, hammered gold, and woven patterns. Bulul-style guardians stand
    before the globes, which carry the Baybayin words *buhay* (life) and *diwa*
    (spirit). The layout and controls are unchanged (`obj/hud/hud.py`,
    `obj/hud/chest_panel.py`, `main.py`, `assets/HUD/precolonial/`,
    `tools/make_precolonial_hud.py`).
  - HUD text uses the open-licensed Caesar Dressing and Kurale fonts.

## [0.1.72] - December 28, 2026

### Fixed

- **HUD display**
  - Removed the sprite sheet's teal guide lines around the bottom bar and the
    strip of a neighboring window beside the chest. Long messages wrap inside
    the message box, and crafting ingredients are no longer cut off.
  - The date panel is no longer see-through, and the day wheel shows its number.
  - The mana globe is shaded like the health globe, and both stay behind the
    figures in front of them.
  - Panel buttons light up when hovered and no longer leave a glow behind after
    the panel closes (`obj/hud/hud.py`, `obj/hud/chest_panel.py`).
- **Item stacking**
  - Gathered materials, crops, seeds, and potions pile into one stack instead of
    filling the pack. Loot stays in the chest when the pack is full.

### Changed

- **Larger, clearer panels**
  - Enlarged the HUD panels and text, added tooltips to pack and chest items,
    and drew houses and water on the map (`obj/hud/hud.py`).

## [0.1.71] - December 28, 2026

### Fixed

- **Launcher updates**
  - The launcher looked for a GitHub release that was never published, so it
    could not update. It now reads the latest push to `main` directly and
    downloads only the files that changed (`launcher.py`).

### Changed

- **Programs run the real `main.py`**
  - `Launcher.exe` and the new `Nexodus.exe` hold only Python and pygame, so
    game changes no longer need an export (`launcher.py`,
    `tools/build_release.py`, `build_exe.bat`).

## [0.1.70] - December 23, 2026

### Fixed

- **NPC animation direction**
  - The NPC now draws from the 8-direction `assets/char/npc/npc_diagonal.png`
    sprite sheet (one figure per direction row) instead of stacking figures in
    each cell. It faces the way it walks using isometric screen-dominant facing,
    so it no longer moonwalks or shows the wrong profile when walking
    diagonally (`obj/npc/npc.py`).

### Changed

- **NPC size**
  - The NPC stands at the same height as the player (~65 px figure height), scaled
    proportionally from its source art so it looks natural instead of stretched
    or slender (`obj/npc/npc.py`).
- **NPC walk speed**
  - Slowed the NPC from 105 to 50 px/s, so it walks at half the player's speed
    and its distance-based walk cycle stays in sync with its movement
    (`obj/npc/npc.py`).

### Added

- **NPC player avoidance**
  - The NPC never walks onto the player's tile or within two grid cells of the
    player. Wandering destinations and path steps avoid the player, and if the
    player moves into the NPC's next tile the NPC stops and idles instead of
    getting stuck (`obj/npc/npc.py`).

## [0.1.69] - December 15, 2026

### Changed

- **Town layout refinement**
  - Clustered the six town buildings around a smaller cobbled square, removed
    the campsite-style tent and fire props, and kept only a few small market
    goods. Moved the enterable player cottage farther west and set the initial
    spawn inside the town square (`world.json`, `main.py`).

## [0.1.68] - December 15, 2026

### Added

- **Town district**
  - Turned the existing clearing into a cobbled market square with roads to
    the river and south trail, six varied homes, market shelters, and village
    props. The new longhouses and cabins have closed doors; the existing
    cottage remains enterable. The existing 80×65 map had enough room, so it
    was not enlarged (`world.json`, `main.py`, `obj/house/house.py`).
- **House art variants**
  - Added transparent longhouse and cabin sprites from the unused house art
    (`assets/village_obj/town_longhouse.png`,
    `assets/village_obj/town_cabin.png`,
    `tools/prepare_town_house_assets.py`).

## [0.1.67] - December 15, 2026

### Fixed

- **Visible watering on farm plots**
  - Strengthened the wet-soil sheen and show it on both tilled and seeded
    plots. The effect fades with soil moisture and uses cached overlay
    surfaces (`main.py`).

## [0.1.66] - December 15, 2026

### Changed

- **Watering can works on any ground tile**
  - The player can use the watering action on any ground tile. It consumes a
    charge and plays the can action everywhere, but only outdoor tilled plots
    gain moisture or advance crop care; other tiles have no lasting effect.
    Water tiles remain dedicated refill targets (`main.py`).

## [0.1.65] - December 15, 2026

### Changed

- **Water any outdoor ground tile**
  - The watering can can now water unworked or already-watered ground, not
    only dry tilled soil. Watering refreshes the tile's moisture timer and
    uses one charge, while water tiles remain refill targets
    (`main.py`).

## [0.1.64] - December 15, 2026

### Fixed

- **Outdoor crops showing inside the house**
  - Restrict tilled soil, crop, and sapling overlays to the outdoor scene so
    matching tile coordinates in the interior cannot display farm plants
    (`main.py`).

## [0.1.63] - December 15, 2026

### Changed

- **Dimensional mature crops**
  - Extracted the full spinach plant from `fully grown spinach (2).png` and
    isolated the cabbage plant from its full field tile. Both now use taller,
    transparent sprites anchored above the tilled soil, with crops drawn in
    tile depth order to reduce visual overlap
    (`main.py`, `assets/tiles/settlement/spinach_mature_crop.png`,
    `assets/tiles/settlement/cabbage_mature_crop.png`).

## [0.1.62] - December 15, 2026

### Changed

- **Fuller cabbage crop sprite**
  - Enlarged the cabbage within its transparent 160×80 sprite and added a
    small contrast and sharpness adjustment so its leafy shape reads more
    clearly in the world and inventory (`assets/tiles/settlement/cabbage.png`).

## [0.1.61] - December 15, 2026

### Fixed

- **Mature cabbage asset selection**
  - Use the 160×80 transparent `cabbage.png` crop sprite for mature crops,
    harvested cabbage icons, and growth stage data. The larger
    `cabbage_tile.png` artwork is no longer drawn as an oversized crop
    (`main.py`).

## [0.1.60] - December 14, 2026

### Fixed

- **Clear mature cabbage sprite**
  - Replaced the tiny repeated cabbages from the full field texture with one
    isolated, transparent cabbage head sized to the isometric tile. Mature
    cabbage now renders over tilled soil, with the ripe marker above it
    (`main.py`, `assets/tiles/settlement/cabbage_tile.png`).

## [0.1.59] - December 14, 2026

### Fixed

- **Cabbage tile dimensions**
  - Prepared the mature cabbage art at the 160×80 isometric tile size,
    preserving transparency so it aligns with the farm grid
    (`assets/tiles/settlement/cabbage_tile.png`).

## [0.1.58] - December 14, 2026

### Added

- **Cabbage farming**
  - Added five cabbage seeds to the belt. Cabbage uses the shared planting,
    watering, overnight growth, drying, and withering system, then displays
    the cabbage field tile when mature and can be harvested into inventory
    (`main.py`, `obj/hud/hud.py`, `assets/tiles/settlement/cabbage_tile.png`).

## [0.1.57] - December 14, 2026

### Added

- **Directional player silhouette shadow**
  - Added a flattened shadow from the current player sprite. Its angle,
    length, and opacity change with the time of day and nighttime lighting
    (`main.py`).

## [0.1.56] - December 14, 2026

### Changed

- **Slower day and night cycle**
  - Extended a full in-game day from 2 minutes to 10 minutes. Bedtime still
    advances directly to the next morning (`main.py`).

## [0.1.55] - December 14, 2026

### Fixed

- **Farming and movement checks**
  - Made farming and input helpers safe when used with partially initialized
    game objects, kept tilled plots walkable while preserving object collision,
    and aligned the world-size check with the current map dimensions
    (`main.py`, `tests/test_settlement_objects.py`).
- **Sleep crop care**
  - Sleeping now applies watered or dry growth and removes crops after three
    unwatered nights, leaving the tilled ground (`main.py`).

## [0.1.54] - December 14, 2026

### Changed

- **Crop care across sleep**
  - Sleeping advances spinach by a day: watered crops grow faster, dry crops
    grow more slowly, and three consecutive unwatered nights wither a crop,
    leaving tilled soil (`main.py`).

## [0.1.53] - December 14, 2026

### Changed

- **Larger date HUD text**
  - Increased the date and clock text size while keeping the smaller sizing
    used elsewhere in the interface (`obj/hud/hud.py`).

## [0.1.52] - December 14, 2026

### Changed

- **Fit Diablo text to the interface**
  - Reduced text sizes across the HUD, sleep screens, and combat damage
    indicators so labels fit their panels and buttons (`main.py`,
    `obj/hud/hud.py`, `obj/pr_dummy/pr_dummy.py`).

## [0.1.51] - December 14, 2026

### Changed

- **Diablo font on combat text**
  - Applied the custom font to practice-dummy damage numbers too
    (`obj/pr_dummy/pr_dummy.py`).

## [0.1.50] - December 14, 2026

### Changed

- **Use the added Diablo font**
  - Applied `font/nexodus.ttf` to HUD text, panels, crafting, and the sleep
    prompt and morning report (`obj/hud/hud.py`, `main.py`).

## [0.1.49] - December 14, 2026

### Changed

- **Compact sleep interface**
  - Reduced the sleep prompt and morning report panel, type, and buttons
    (`main.py`).

## [0.1.48] - December 14, 2026

### Changed

- **Diablo-inspired sleep interface**
  - Restyled the sleep confirmation and morning report with Georgia serif type,
    dark beveled panels, and restrained brass framing to fit the existing HUD
    (`main.py`).

## [0.1.47] - December 14, 2026

### Added

- **Sleep at the bed**
  - Clicking the cottage bed prompts for confirmation. Confirming fades to
    black, advances the calendar to the next morning, and shows a morning
    report with daily enemy defeats and items sold (`main.py`,
    `obj/house/interior.py`).

## [0.1.46] - December 14, 2026

### Changed

- **Floating harvest marker**
  - Centered the ripe spinach exclamation over its tile and added a gentle
    vertical bob (`main.py`).

## [0.1.45] - December 14, 2026

### Added

- **Spinach harvest readiness**
  - Mature crops now use the `fully grown spinach.png` art, show a gold
    exclamation marker, and switch to the interaction cursor. Clicking a ripe
    crop harvests spinach into the inventory (`main.py`,
    `assets/tiles/settlement/fully_grown_spinach_tile.png`).

## [0.1.44] - December 14, 2026

### Changed

- **Five watering can charges**
  - River refills now give the watering can five charges. Each watered tile
    uses one charge, and the belt indicator shows the remaining charges
    (`main.py`, `obj/hud/hud.py`).

## [0.1.43] - December 14, 2026

### Changed

- **Water-dependent spinach growth**
  - Crops now advance through growth stages only while their soil is moist.
    Soil dries over time, the wet seed art fades back to dry, and growth pauses
    until watered again. Added a tile-sized version of `spinach_growing.png`
    for the intermediate growth stage (`main.py`,
    `assets/tiles/settlement/spinach_growing_tile.png`).

## [0.1.42] - December 14, 2026

### Changed

- **Zoom out limit**
  - Raised the minimum camera zoom to 0.8× so scrolling out keeps the world
    closer and easier to read (`main.py`).

## [0.1.41] - December 14, 2026

### Added

- **Mouse wheel camera zoom**
  - Scroll up to zoom in and down to zoom out. The player stays centered and
    the HUD remains at its normal screen size (`main.py`).

## [0.1.40] - December 14, 2026

### Changed

- **Water planted seed tiles**
  - A full watering can can now water a planted seed tile as well as bare
    tilled soil. Watered seeds show the wetted seed texture, and watering
    empties the can (`main.py`).

## [0.1.39] - December 14, 2026

### Changed

- **Seeded soil textures**
  - Planted patches now use the new `tilled_seed.png` and `wetted_seed.png`
    art for their early growth stages. Added tile-sized transparent derivatives
    so both textures align with the isometric grid (`main.py`,
    `assets/tiles/settlement/`).

## [0.1.38] - December 13, 2026

### Changed

- **Clearer wet soil and watering cursor**
  - Added a subtle cool sheen and moisture highlights to watered furrows. The
    interaction cursor now appears over river tiles when the can needs filling
    and dry tilled soil when the can is full (`main.py`).

## [0.1.37] - December 13, 2026

### Added

- **Water tilled soil**
  - A full watering can can now water dry, empty tilled tiles. The soil changes
    to the wet tilled texture and the can becomes empty (`main.py`).

## [0.1.36] - December 13, 2026

### Changed

- **Watering can fill indicator**
  - Added a blue belt-slot bar that lights up when the watering can is full
    (`obj/hud/hud.py`).

## [0.1.35] - December 13, 2026

### Added

- **Watering can and river refill**
  - Added an empty watering can to the belt. With it selected, clicking a river
    tile walks the player to the bank and plays a brief bobbing refill animation.
    The can then switches to the filled `watered can.png` icon
    (`obj/hud/hud.py`, `main.py`).

## [0.1.34] - December 13, 2026

### Changed

- **Restored original HUD**
  - Switched the game back to `assets/HUD/hud.png` and restored its original
    orb, button, and belt layout. Crafting remains available from the table
    (`obj/hud/hud.py`). This supersedes the updated-art HUD trial below.

## [0.1.33] - December 13, 2026

### Changed

- **Compact updated HUD**
  - Tried the updated HUD at a smaller scale and removed its baked sample
    message and gold value so live values could be drawn. This HUD trial was
    later replaced by the original artwork in version 0.1.34 (`obj/hud/hud.py`).

## [0.1.32] - December 13, 2026

### Changed

- **Updated HUD artwork**
  - Rebuilt the bottom HUD from `hud updated.png`, aligned its button and belt
    hit areas, kept health and mana levels responsive, and replaced the baked
    sample message and gold amount with live game values. This HUD trial was
    later replaced by the original artwork in version 0.1.34
    (`obj/hud/hud.py`, `main.py`).

## [0.1.31] - December 13, 2026

### Changed

- **Darker green riverbanks**
  - Changed the shoreline accents to muted dark green (`main.py`).

## [0.1.30] - December 13, 2026

### Changed

- **Warmer riverbanks**
  - Shifted the shoreline accents to earthy brown and tan tones (`main.py`).

## [0.1.29] - December 13, 2026

### Changed

- **River shoreline and flow**
  - Extended the northwest pond to the west map edge with a winding channel.
    Added bank lines on water-to-land edges while leaving internal water tile
    seams unmarked (`world.json`, `main.py`).

## [0.1.28] - December 13, 2026

### Added

- **Animated water**
  - Cycles the three water textures with a small per-tile phase offset to
    animate ripples across the pond (`main.py`).

## [0.1.27] - December 13, 2026

### Added

- **Pond and water tiles**
  - Added a pond in an open northwest patch of the farm using the supplied
    detailed water tiles, and made water impassable and unsuitable for tilling.
    The tiles are available in the world editor palette
    (`assets/tiles/water1.png` through `water3.png`, `world.json`, `main.py`).

## [0.1.26] - December 13, 2026

### Changed

- **Watered soil texture**
  - Cropped the supplied wet-soil image to its diamond and normalized it to
    the game's 160 x 80 tile format. The planted crop's wet growth stage now
    uses the damp furrow art (`assets/tiles/settlement/tilled_wet.png`).

## [0.1.25] - December 12, 2026

### Changed

- **Clearer tilled soil**
  - Cropped `tilled.png` to its soil diamond and normalized it to the same
    2:1 tile dimensions as the other ground assets, so the furrows fill one
    tile instead of shrinking inside it (`assets/tiles/settlement/tilled.png`).

## [0.1.24] - December 12, 2026

### Changed

- **Crafting recipe discovery**
  - The alchemy table starts with an empty recipe list and explains that
    materials must be discovered. Picking up a crafting ingredient reveals
    recipes that use it (`obj/hud/hud.py`).

## [0.1.23] - December 12, 2026

### Added

- **Alchemy table and usable potions**
  - Repositioned the cottage table and stool to open the doorway walkway.
    Clicking the table opens a crafting panel
    for Healing Potions (spinach + logs) and Mana Potions (spinach seeds + a
    sapling). Potions restore health or mana when readied on the belt and used
    with a world click (`obj/house/interior.py`, `obj/hud/hud.py`, `main.py`).

## [0.1.22] - December 12, 2026

### Added

- **Solid big and small rocks**
  - Big rocks block a 2 x 2 tile footprint; added small rock sprites that block
    one tile. The editor prevents placing rocks over occupied footprints, and
    90 small rocks were scattered across the outer farm areas (`obj/rock/rock.py`,
    `world_editor/worldeditor.py`, `main.py`, `world.json`).

## [0.1.21] - December 12, 2026

### Changed

- **Removed the settlement fences**
  - Cleared all 124 fence pieces from the current world map. Fence placement
    remains available in the editor (`world.json`).
- **Faster large-world rendering**
  - Cached static terrain and redraw only the visible camera area plus changed
    farm tiles, instead of repainting the full map every frame (`main.py`).

## [0.1.20] - December 12, 2026

### Added

- **Expanded farm world**
  - Increased the map to 80 x 65 tiles and kept the original settlement centered.
    Filled the new land with grass and generated clustered trees, boulders, and
    non-blocking decorative weeds (`world.json`, `world_editor/world_data.py`).
- **Weed decoration**
  - Added procedurally drawn weed tufts as a placeable, non-blocking world
    object (`obj/weed/weed.py`, `world_editor/worldeditor.py`, `main.py`).

## [0.1.19] - December 12, 2026

### Added

- **Placeable rocks**
  - Added **Rock (blocks)** to the world editor, using the transparent boulder
    from `assets/tiles/rock.png`. Rocks are saved as world objects, appear in
    both the editor and game, and block player movement (`obj/rock/rock.py`,
    `world_editor/world_data.py`, `world_editor/worldeditor.py`, `main.py`).

## [0.1.18] - December 12, 2026

### Added

- **Tree chopping and felling animation**
  - Tree hits keep the full tree sprite, shake it, and scatter visible leaves and
    wood chips. The final hit animates the tree falling away from the player.
    The tree disappears when the fall finishes; the cropped half-tree image
    and stump rendering were removed (`main.py`, `obj/tree/tree.py`).
- **Sprite depth ordering**
  - Sort trees, fences, and the player together by their ground position so
    nearby tree and fence sprites draw in the correct order (`main.py`).

### Fixed

- **World editor house placement**
  - Prevent placing a house where its footprint would overlap another house,
    prop, tree, or practice dummy. The editor reports when the footprint must
    be cleared first (`world_editor/worldeditor.py`).
- **Sapling icon filename**
  - Corrected the icon name to `sapling.png` in the asset and game reference.
- **Generated Python files in Git status**
  - Added ignore rules for Python bytecode and pytest cache files (`.gitignore`).

## [0.1.17] - December 10, 2026

### Added

- **Sowing spinach seeds**
  - With the spinach seeds readied on the belt, clicking an adjacent tilled
    tile plants them there (`main.py`). Only already-tilled soil can take a
    seed, a patch can be sown once, and each planting spends one seed; running
    out stows the empty stack (`obj/hud/hud.py`).
  - Added `assets/tiles/settlement/seeded_0.png`, the furrowed ground with
    pale seeds resting in its rows, painted by `tools/make_seeded_soil.py`. A
    sown tile draws this art instead of plain tilled soil.

## [0.1.16] - December 10, 2026

### Added

- **Moving pack items onto the belt**
  - Click an item in the INV pack to move it onto the belt. With a belt slot
    readied first, the pack item takes that slot and the item it held (such as
    the hoe) swaps back into the pack (`obj/hud/hud.py`).
  - With no slot readied, pack items fill the first empty belt slot; a full
    belt refuses the move with a log message. Pack items now highlight under
    the cursor, and their loot-card icons are loaded into belt-ready art.

## [0.1.15] - December 10, 2026

### Added

- **Tilling soil**
  - With the hoe readied from the belt, clicking an adjacent grass or dirt
    tile plays a hoe swing and turns that tile into tilled, furrowed ground
    (`main.py`, `animation/char/player.py`). The sheet has no dedicated hoe
    animation, so the existing attack swing is reused at a slower rate.
  - Added `assets/tiles/settlement/tilled_0.png`, a furrowed variant of the
    settlement dirt tile painted by `tools/make_tilled_soil.py`. Tilled tiles
    live in memory only; `world.json` is not rewritten.

## [0.1.14] - December 10, 2026

### Added

- **HUD belt slots**
  - The eight item slots painted along the top of the HUD are now live. Hover
    a slot for an item tooltip, and click an occupied slot to ready its item,
    with a gold selection frame and a message in the log. Click it again to
    stow it (`obj/hud/hud.py`).
  - Added a hoe item to the first belt slot, using a transparent icon cut from
    `assets/HUD/hoe.jpeg` (`assets/HUD/hoe.png`).

## [0.1.13] - December 9, 2026

### Added

- **HUD**
  - Added the bottom control panel from `assets/HUD/hud.png`, with live
    health and mana globes, a scrolling combat message well, and hover
    tooltips that read the player's current values (`obj/hud/hud.py`).
  - The CHAR, QUESTS, MAP, INV, SPELLS, and MENU buttons now open panels: a
    character sheet, quest log, minimap, inventory grid, spellbook, and a
    pause menu with Resume and Quit (`obj/hud/hud.py`).
  - The HUD consumes its own clicks so the warrior no longer walks when the
    player clicks a button, and standing over the panel clears the world tile
    highlight (`main.py`).
  - Melee swings now spend a little mana, which regenerates over time, so the
    globes track the character's resources (`obj/player/player.py`).

## [0.1.12] - December 9, 2026

### Fixed

- **Cottage interior**
  - Set the hearth against the back wall close to the room's corner but off the
    corner tile itself, so its chimney no longer reads as a stone block wedged
    into the wall trim and it no longer floats away from the corner. The
    firewood stack sits beside it and the pots moved down the left wall, clear
    of its chimney (`obj/house/interior.py`).
  - Dropped the bed one tile down the room, so it stands a little out from the
    wall base instead of crowding it (`obj/house/interior.py`).

## [0.1.11] - December 8, 2026

### Fixed

- **Cottage interior walls**
  - Rebuilt each wall as one continuous run (`obj/interior/walls.py`) instead
    of butting the sheet's wall panels together. The plain-board face, stone
    base, and top rail are cut out of the concept art, levelled, and replayed
    column by column down the floor's isometric edge, so the walls no longer
    read as separate boards with a post every couple of tiles.
  - Made the walls 132 pixels tall instead of 75, so they stand above the
    84-pixel warrior and the hearth instead of looking like a waist-high fence
    around the planks.
  - Both walls now start at the room's top corner and follow the floor's outer
    edges, which closes the corner and stops the wall bases from overhanging
    the floor.
  - The window is cropped from the sheet's window panel and stamped once onto
    each wall; it previously arrived as one of the repeating wall panels.

## [0.1.10] - December 8, 2026

### Changed

- **Cottage interior**
  - Added visible timber walls: the room's two far edges are now dressed with
    the plank, window, and plaster wall panels cropped from
    `assets/village_obj/interrior.png` (`obj/interior/walls.py`), and the front
    edge stays open as a cut-away room.
  - The open front edge gets the sheet's plank door, standing at the doorway
    tile; the door side has no wall behind it.
  - Tidied the furniture layout: bed and chest line the back wall without
    overlapping, and the table, stool, pots, and barrel sit clear of the
    doorway path.

### Fixed

- **Cottage interior**
  - Wall panels are now scaled to the edge span they stand on, so they meet
    flush instead of overlapping and doubling their end posts into a
    stair-stepped wall; the left wall also starts at the back corner so the
    two walls join instead of leaving it open.
  - The hearth's chimney now stands clear of the wall trim instead of ending
    flush with it, where it read as a stone block wedged into the corner.

## [0.1.9] - December 8, 2026

### Changed

- **Cottage interior**
  - Rebuilt the room from the furnished-house concept art
    (`assets/village_obj/interrior.png`): the floor now uses that sheet's plank
    diamonds, and the room is furnished with its hearth, firewood, bed, chest,
    table, stool, pots, and barrel.
  - Added one module per furnishing under `obj/interior/` (`bed.py`,
    `hearth.py`, `chest.py`, `table.py`, `stool.py`, `pots.py`, `barrel.py`,
    `firewood.py`) on a shared `prop.py` sprite loader, so the room's contents
    are declared as a short placement list instead of inline sprite crops.
  - Removed the old room contents: the invisible tile props (crates, barrel,
    pots, firewood) that blocked tiles without drawing anything, the
    `village2.png` feast table, item table, stool, and shelf crops, and the
    dirt doorstep patch that read as a hole in the floor.
  - Added `tools/make_interior_tiles.py`, which crops the four plank floor
    diamonds out of the concept sheet into
    `assets/tiles/settlement/interior_floor_0..3.png`.

## [0.1.8] - December 7, 2026

### Added

- **Cottage interiors**
  - The doorway on each cottage's front wall is now walkable. Stepping onto it
    switches the game to a furnished room inside: plank floor, timber walls, a
    bed, table, chest, and rug, plus crates, a barrel, pots, and firewood.
  - The doorway at the front of the room leads back out to the cottage's
    doorstep, keeping the outdoor world exactly as it was left.

## [0.1.7] - December 7, 2026

### Changed

- **Settlement houses**
  - Extended the cottage collision footprint by one tile row at the front-left, where the drawn wall base overhangs the 5 x 5 block, so the player can no longer walk into that wall.

- **Settlement fence**
  - Removed the inner fence ring around the cottage and camp, leaving the map border fence that frames the world.
  - Fences no longer fade near the warrior. A boundary fence the player has walked behind (inside the fence) is now drawn over the player at full opacity, so the player no longer ghosts through it; a fence the player stands in front of stays behind the sprite like any other normal prop.

## [0.1.6] - December 7, 2026

### Changed

- **Settlement houses**
  - Removed the four houses scattered across the wilderness, leaving only the two cottages inside the fence.
  - The cottage collision footprint now matches the drawn walls (4 x 4 tiles instead of 2 x 2), so the player can no longer walk through a house. The two remaining houses were re-anchored so their sprites stay in the same place while their footprints grow up and to the left.

## [0.1.5] - December 7, 2026

### Changed

- **House sprite**
  - Replaced the three inaccurate atlas-crop house variants (stone, wood, and
    thatched wall pieces cut out of `outdoor_extra_clean.png`) with one intact
    timber cottage built from `assets/village_obj/proper house.jfif`.
  - Added `tools/make_house_sprite.py`, which removes the render's black
    backdrop, keeps the building's shaded gaps solid instead of punching holes
    in the walls, trims the empty border, and saves
    `assets/village_obj/proper_house.png` with transparency.
  - Enlarged the cottage to 224 x 163 pixels while keeping its 2 x 2 tile
    footprint and ground anchoring, so it reads as a real building next to the
    fences, tents, and warrior instead of a small wall fragment.
  - Renamed the world object to `house` and updated `world.json`, the world
    editor palette, and the settlement tests to match.

## [0.1.4] - December 6, 2026

### Fixed

- **Player tent/house rendering**
  - Rescaled the hut from the oversized 0.72 factor to 0.6 and tightened its
    atlas crop to the sprite's real bounds, so it sits at the same scale as the
    fences and camp props instead of towering over the settlement.
  - Entering the hut now fades the thatched exterior out while the furnished
    interior fades in, replacing the old semi-transparent "see-through roof"
    look with a clean step inside.
  - Scaled the interior sprite to the hut's width so the shelves, jars, and
    table line up with the building instead of floating inside it.
  - The world editor now draws the hut solid so its preview matches gameplay.
  - The thatched cottage now stands on a proper 2 x 2 isometric footprint
    instead of a single tile: its walls meet the ground at the footprint's
    front corner, so it no longer hovers over the grass, and it blocks and
    sorts in front of/behind the player across that whole footprint in both
    the game and the editor.
  - Rebuilt the `house` object's sprite from the ruined, gutted hut crop into an
    intact thatched cottage with walls, a door, a window, and a shadow, so the
    settlement's house reads as a house instead of a pile of planks.

## [0.1.3] - December 6, 2026

### Changed

- **Settlement layout redesign**
  - Replaced the patchwork of mixed atlas and settlement tiles in the fenced yard with a single dirt ground, so the base no longer reads as visual noise.
  - Added a cobblestone plaza and a cross-shaped street that leads from the fence gate past the campfire to the player tent.
  - Organized the camp into clear zones: a back row with the player tent and sleeping tents, a central campfire plaza, side storage, and a practice-dummy training area beside the gate.
  - Spaced out tents, crates, barrels, pots, and supply stacks to stop their sprites from piling up.
  - Opened the fence gate with posts on both sides so the player can walk in and out of the yard, and extended the gate's dirt road to the map edge.
  - Replaced the dense tree wall with a natural forest ring that frames the settlement and keeps the fence and gate readable.

## [0.1.2] - December 5, 2026

### Added

- **Enterable player tent**
  - Added a player tent to the settlement using the hut and furnished interior sprites from `assets/village_obj/village2.png`.
  - The tent is walkable; while the player is inside, its thatched roof fades to reveal shelves, jars, baskets, and a table, with the player drawn inside.
  - Registered the `player_tent` object for saving, loading, gameplay, and world-editor placement.

- **Outdoor 2 tile atlas**
  - Added `assets/tiles/outdoor_2.png` as a second searchable atlas in the world-editor palette.
  - Used its dirt tiles to surface the expanded settlement yard.

### Changed

- Enlarged the fenced settlement yard from 12 x 9 to 20 x 12 tiles and rearranged the camp props, trees, and cobblestone paths so the base feels less cramped.
- Updated the README controls and editor notes for the enterable tent and the new tile atlas.

## [0.1.1] - December 5, 2026

### Added

- **Scrolling player camera**
  - Automatically follows the player while the 40 x 24 world is larger than the game window.
  - Clamps scrolling at every map boundary so the camera never reveals empty areas.
  - Converts mouse positions through the active camera offset for correct tile selection and combat targeting.

- **World editor camera and navigation**
  - Added middle-mouse drag panning, arrow-key camera movement, and vertical or Shift + horizontal mouse-wheel panning.
  - Added a centered default camera position and boundary clamping for smooth navigation around a larger map.

- **Searchable world palette**
  - Added a text search field for filtering tiles and objects by name.
  - Included trees, practice dummies, settlement props, ground tiles, overlays, and outdoor atlas tiles in the searchable palette.
  - Added scrolling and keyboard text handling for finding assets in large palettes.

- **Environmental and settlement placement**
  - Added tree placement with gameplay collision.
  - Added wood fences and fence corners/posts, fence gateposts, and stakes.
  - Added camp tents, canvas shelters, supply stacks, crates, barrels, campfires, firewood piles, and clay pots.
  - Added settlement ground tiles and enlarged village and fence prop sprites for a more detailed map.
  - All blocking settlement objects are preserved in `world.json` and loaded in both the editor and game.

- **Practice-dummy combat target**
  - Added placement and rendering of practice dummies from `assets/char/mummy.png`.
  - Added idle, get-hit, death, stand-up, and health-restoration animation states.
  - Made dummies block movement and targetable from the isometric grid.
  - Clicking or holding left-click on a dummy moves the warrior into melee range and performs repeated attacks.
  - Added 10-damage hits, a 0.6-second attack interval, temporary health feedback, and automatic recovery after death.

- **Diablo-style warrior animation**
  - Loaded the warrior idle, walk, and 16-frame attack animations directly from `assets/char/warrior.png`.
  - Added eight-direction idle and walk facing.
  - Added an eight-direction attack row mapping using the isometric facing formula `atan2(-screen_dx, screen_dy)`.
  - Aligned player and attack sprites to the same ground anchor, with separate facing and animation state updates.

- **Combat controls**
  - Added Shift + left-click to stop the warrior and attack toward the cursor direction.
  - Added hold-left-click mouse following for continuous movement and dummy attacks.
  - Added movement locking while the warrior is attacking.

- **Expanded world**
  - Enlarged the editable and playable world to a 40 x 24 isometric grid.
  - Updated tile dimensions to 50 x 25 pixels and added a larger settlement footprint.

### Changed

- Updated player movement to Diablo 1-style grid-locked constant-speed stepping.
- Added frame-remainder carryover so movement remains smooth and consistent across variable frame rates.
- Upgraded pathfinding to isometric screen-distance A\*.
- Added closest-reachable-tile fallback when clicking blocked tiles or positions outside the world.
- Added continuous tile-by-tile WASD and arrow-key movement without OS key-repeat delay.
- Added support for combining two directional keys for diagonal input.
- Removed the gameplay grid overlay and placeholder attack slash line while retaining editor placement guides.
- Updated the README with the current game, editor, combat, camera, and settlement controls.

### Fixed

- Fixed warrior eight-way isometric facing and attack row mapping.
- Prevented floating-point frame truncation and clipped walk frames.
- Removed duplicate player shadows.
- Prevented mid-tile path re-targeting from interrupting or diagonally cutting active tile steps.
- Prevented practice-dummy and mouse-follow combat interactions from targeting invalid or removed objects.

## [0.1.0] - December 4, 2026

### Added

- Initial development of the Diablo-inspired game.
- Isometric world rendering.
- Python-based world editor.
- Tile painting and erasing functionality.
- Outdoor tile asset integration.
- Tile palette for browsing available assets.
- World exporting and loading functionality.

### Changed

- Improved world editor interface.
- Organized project structure.

### Fixed

- Initial bug fixes and improvements.

---

## Upcoming Features

- Additional enemy types and combat behaviors.
