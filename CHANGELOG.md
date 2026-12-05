# Changelog

All notable changes to this project will be documented here.

## [Unreleased]

### Added

- Scrolling camera that keeps the player centered whenever the world is larger than the window, plus map panning in the world editor (middle-drag, arrow keys, mouse wheel).
- Tree and practice-dummy placement in the world editor, with collision in gameplay.
- Search for tiles and objects in the world editor palette.
- Practice-dummy idle, get-hit, death, and stand-up animations from `assets/char/mummy.png`, health feedback, and basic melee combat.
- Diablo 1 warrior 8-directional idle, walk, and 16-frame attack animations loaded directly from `assets/char/warrior.png` with aligned ground anchors.
- Shift + left-click stand-and-attack combat control toward the cursor direction.

### Changed

- Enlarged the world to a 40 x 24 grid with 50 x 25 isometric tiles and larger fence and settlement prop sprites.
- Updated player movement to Diablo 1 grid-locked constant-speed stepping with frame-remainder carryover across tile boundaries and attack movement lock.
- Upgraded pathfinding to isometric screen-distance A* with closest-reachable-tile fallback when clicking blocked tiles or off-grid areas.
- Continuous tile-by-tile movement while holding WASD or arrow keys without OS key-repeat delay.
- Removed the grid overlay and placeholder attack slash line from gameplay while retaining editor grid guides.
- Updated the README with current controls and a screenshot.

### Fixed

- Fixed warrior 8-way isometric facing and attack row mapping (`atan2(-screen_dx, screen_dy)`), floating-point frame truncation, double shadows, and clipped walk sprites.
- Prevented mid-tile path re-targeting from interrupting or diagonally cutting active tile steps.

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

- Expandable world grid.
- Dynamic grid dimensions.
- Camera scrolling and zoom.
