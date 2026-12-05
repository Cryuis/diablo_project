# Changelog

All notable changes to this project will be documented here.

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
- Upgraded pathfinding to isometric screen-distance A*.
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

- Zoomed camera controls.
- Additional enemy types and combat behaviors.
- Expandable and dynamically sized worlds.
