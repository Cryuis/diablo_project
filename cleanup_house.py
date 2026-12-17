import json

with open('world.json', 'r') as f:
    data = json.load(f)

tiles = data['tiles']

# Remove the house at grid(10,10) which overlaps with a tree
tiles[10][10]['object'] = None
print('Removed house at grid(10,10) - overlaps with tree')

# Verify current state
print('\nAll buildings:')
for gy, row in enumerate(data['tiles']):
    for gx, tile in enumerate(row):
        obj = tile.get('object')
        if obj in ('closed_house', 'kubo', 'longhouse', 'closed_longhouse', 'house', 'tent'):
            print(f'  grid({gx},{gy}) object={obj}')

with open('world.json', 'w') as f:
    json.dump(data, f, indent=2)

print('\nworld.json updated')
