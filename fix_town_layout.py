import json

with open('world.json', 'r') as f:
    data = json.load(f)

tiles = data['tiles']

# Clear ALL building objects
cleared = 0
for row in tiles:
    for tile in row:
        obj = tile.get('object')
        if obj in ('closed_house', 'kubo', 'longhouse', 'closed_longhouse', 'house', 'tent'):
            tile['object'] = None
            cleared += 1
print(f'Cleared {cleared} buildings')

# Town layout with proper spacing:
# closed_house footprint (5,5): covers grid_x..grid_x+4, grid_y..grid_y+4
# kubo footprint (4,4): covers grid_x..grid_x+3, grid_y..grid_y+3
# Space them at least 6 tiles apart so they don't overlap
town_layout = [
    # Top row of town
    (38, 24, 'closed_house'),   # covers 38-42, 24-28
    (46, 24, 'closed_house'),   # covers 46-50, 24-28
    (54, 24, 'kubo'),           # covers 54-57, 24-27
    # Middle row of town
    (38, 30, 'kubo'),           # covers 38-41, 30-33
    (44, 30, 'closed_house'),   # covers 44-48, 30-34
    (52, 30, 'kubo'),           # covers 52-55, 30-33
    # Bottom row of town
    (38, 36, 'closed_house'),   # covers 38-42, 36-40
    (46, 36, 'closed_house'),   # covers 46-50, 36-40
    (54, 36, 'kubo'),           # covers 54-57, 36-39
]

placed = 0
for gx, gy, variant in town_layout:
    # Check if footprint overlaps with existing objects
    footprint_w, footprint_h = (5, 5) if variant == 'closed_house' else (4, 4)
    overlap = False
    for dy in range(footprint_h):
        for dx in range(footprint_w):
            tx, ty = gx + dx, gy + dy
            if ty < len(tiles) and tx < len(tiles[ty]):
                existing = tiles[ty][tx].get('object')
                if existing:
                    overlap = True
                    print(f'  SKIP {variant} at ({gx},{gy}): overlaps {existing} at ({tx},{ty})')
                    break
        if overlap:
            break
    if not overlap:
        # Only set object on the anchor tile
        tiles[gy][gx]['object'] = variant
        print(f'Placed {variant} at grid({gx},{gy}) (footprint covers {gx}-{gx+footprint_w-1},{gy}-{gy+footprint_h-1})')
        placed += 1

print(f'\nPlaced {placed} buildings')

with open('world.json', 'w') as f:
    json.dump(data, f, indent=2)

print('world.json updated')
