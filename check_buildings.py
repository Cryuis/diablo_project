import json

with open('world.json', 'r') as f:
    data = json.load(f)

tiles = data['tiles']
print(f'Grid size: {len(tiles[0])} x {len(tiles)}')

# Find all house/kubo/tent objects and their actual pixel positions
print("\nAll buildings:")
for grid_y, row in enumerate(tiles):
    for grid_x, tile in enumerate(row):
        obj = tile.get('object')
        if obj in ('closed_house', 'kubo', 'longhouse', 'closed_longhouse', 'house', 'tent'):
            ground = tile.get('ground')
            if isinstance(ground, dict):
                rect = ground.get('rect', [0, 0, 0, 0])
                print(f'  grid({grid_x},{grid_y}) object={obj:18s} rect_x={rect[0]:5d} rect_y={rect[1]:5d}')
