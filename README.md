# diablo_project

This is a Diablo-like project made in Python.

Run `python world_editor/worldeditor.py` to edit the map. Select **Tree
(blocks)** in the palette, then left-click a tile to place it. Right-click a
tile to erase it, and press **Ctrl+S** to export the world.

Run `python main.py` to play the exported map. Clicking a destination routes
around trees, and WASD or the arrow keys cannot step onto a blocked tile.
Press two movement keys together to step diagonally; diagonal paths stay on
the grid and cannot squeeze between blocked corners.
Movement eases into each step, and the walk cycle continues across queued
steps for a heavier, less floaty feel.
Hold the left mouse button and move the cursor to keep retargeting the player;
release it to let the current destination finish.
