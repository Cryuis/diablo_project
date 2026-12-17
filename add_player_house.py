import json

with open('world.json', 'r') as f:
    data = json.load(f)

tiles = data['tiles']

# Place player's house at grid(0,0) which is clear
tiles[0][0]['object'] = 'house'
print('Placed player house at grid(0,0)')

# Verify all buildings
print('\nAll buildings:')
for gy, row in enumerate(data['tiles']):
    for gx, tile in enumerate(row):
        obj = tile.get('object')
        if obj in ('closed_house', 'kubo', 'longhouse', 'closed_longhouse', 'house', 'tent'):
            print(f'  grid({gx},{gy}) object={obj}')

with open('world.json', 'w') as f:
    json.dump(data, f, indent=2)

print('\nworld.json updated')
