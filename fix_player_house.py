import json

with open('world.json', 'r') as f:
    data = json.load(f)

tiles = data['tiles']

# Find clear spots far from town for player's house
# Town is at grid_x 36-56, grid_y 22-26 area
# Look for clear tiles far from town
clear_spots = []
for gy in range(0, 65, 5):
    for gx in range(0, 80, 5):
        # Skip town area
        if 30 <= gx <= 60 and 18 <= gy <= 30:
            continue
        tile = tiles[gy][gx]
        obj = tile.get('object')
        is_tree = tile.get('tree', False)
        is_dummy = tile.get('practice_dummy', False)
        if obj is None and not is_tree and not is_dummy:
            clear_spots.append((gx, gy))

print(f'Found {len(clear_spots)} clear spots far from town:')
for spot in clear_spots[:20]:
    print(f'  grid({spot[0]},{spot[1]})')

# Use the first clear spot far from town
if clear_spots:
    gx, gy = clear_spots[0]
    tiles[gy][gx]['object'] = 'house'
    print(f'\nPlaced player house at grid({gx},{gy}) - far from town')

with open('world.json', 'w') as f:
    json.dump(data, f, indent=2)

print('world.json updated')
