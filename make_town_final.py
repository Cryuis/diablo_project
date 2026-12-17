import json

with open('world.json', 'r') as f:
    data = json.load(f)

tiles = data['tiles']

# Clear ALL building objects everywhere
cleared = 0
for row in tiles:
    for tile in row:
        obj = tile.get('object')
        if obj in ('closed_house', 'kubo', 'longhouse', 'closed_longhouse', 'house', 'tent'):
            tile['object'] = None
            cleared += 1
print(f'Cleared {cleared} buildings')

# Town cluster: 2 closed_houses + 1 kubo (Diablo 1 style, close together)
town_layout = [
    (36, 22, 'closed_house'),   # house 1
    (44, 22, 'closed_house'),   # house 2 - spaced apart from house 1
    (52, 22, 'kubo'),           # 1 kubo in town
]

# Player's house - placed far away from town at a clear spot
# grid(0,0) is clear (no tree, no dummy)
player_house = (0, 0, 'house')

placed = 0
skipped = 0

# Place town buildings
for gx, gy, variant in town_layout:
    footprint_w, footprint_h = (5, 5) if variant == 'closed_house' else (4, 4)
    overlap = False
    for dy in range(footprint_h):
        for dx in range(footprint_w):
            tx, ty = gx + dx, gy + dy
            if ty < len(tiles) and tx < len(tiles[ty]):
                existing = tiles[ty][tx].get('object')
                is_tree = tiles[ty][tx].get('tree', False)
                is_dummy = tiles[ty][tx].get('practice_dummy', False)
                if existing or is_tree or is_dummy:
                    overlap = True
                    break
        if overlap:
            break
    if not overlap:
        tiles[gy][gx]['object'] = variant
        print(f'Town: Placed {variant} at grid({gx},{gy})')
        placed += 1
    else:
        skipped += 1
        print(f'SKIP {variant} at grid({gx},{gy}) - overlap')

# Place player's house far from town
gx, gy, variant = player_house
footprint_w, footprint_h = (5, 5)
overlap = False
for dy in range(footprint_h):
    for dx in range(footprint_w):
        tx, ty = gx + dx, gy + dy
        if ty < len(tiles) and tx < len(tiles[ty]):
            existing = tiles[ty][tx].get('object')
            is_tree = tiles[ty][tx].get('tree', False)
            is_dummy = tiles[ty][tx].get('practice_dummy', False)
            if existing or is_tree or is_dummy:
                overlap = True
                break
    if overlap:
        break
if not overlap:
    tiles[gy][gx]['object'] = variant
    print(f'Player house: Placed {variant} at grid({gx},{gy}) - far from town')
    placed += 1
else:
    skipped += 1
    print(f'SKIP player house at grid({gx},{gy}) - overlap')

print(f'\nPlaced {placed} buildings total, skipped {skipped}')

with open('world.json', 'w') as f:
    json.dump(data, f, indent=2)

print('world.json updated')
