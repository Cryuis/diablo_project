# Diablo Remake

An isometric action RPG prototype made with Python and Pygame Community
Edition (pygame-ce).

## Screenshot

![World editor showing the isometric map and tile palette](./screenshot/worldedit.png)

## Setup

From the project directory, install the dependency:

```shell
python -m pip install -r requirements.txt
```

## Play

Start the game with:

```shell
python main.py
```

### Game controls

- **Left-click:** Move to a destination. The player routes around trees.
- **Hold left-click and move the cursor:** Follow the cursor's latest tile.
  Release to finish moving to the last valid destination.
- **WASD or arrow keys:** Step around the map. Press two direction keys
  together to move diagonally.
- **Escape:** Quit.

Movement stays on the tile grid. Trees block movement, and diagonal paths
cannot pass between blocked corners.

## Edit the world

Start the world editor with:

```shell
python world_editor/worldeditor.py
```

- **Select a palette item:** Left-click it.
- **Paint a tile:** Left-click a map tile.
- **Erase a tile:** Right-click it.
- **Browse the palette:** Scroll while the pointer is over the palette.
- **Export:** Press **Ctrl+S** or click **Export World** to save `world.json`.
- **Reload:** Press **L** or click **Load Exported World**.
- **New map:** Press **N** or click **New Empty World**.
- **Escape:** Quit.

Select **Tree (blocks)** from the palette to place a tree obstacle. The
editor displays tile outlines to help with placement; they are hidden during
gameplay. The tree sprite is loaded from `assets/tree/tree.png`.

The editor and game share `world.json`: export your edits before starting the
game to play the updated map.
