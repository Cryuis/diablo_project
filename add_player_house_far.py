import json

with open('world.json', 'r') as f:
    data = json.load(f)

tiles = data['tiles']

# Find clear spot far from town buildings for player house
# Town buildings are at grid(30,20), grid(60,20), grid(45,40)
# Look for clear spot far away
player_placed = False
for gy in range(50, 62):
    for gx in range(0, 25):
        tile = tiles[gy][gx]
        if (tile.get('object') is None 
            and not tile.get('tree', False) 
            and not tile.get('practice_dummy', False)):
            tile['object'] = 'house'
            print(f'Player house (enterable) at grid({gx},{gy}) - far from town')
            player_placed = True
            break
    if player_placed:
        break

if not player_placed:
    # Try top area
    for gy in range(0, 15):
        for gx in range(60, 80):
            tile = tiles[gy][gx]
            if (tile.get('object') is None 
                and not tile.get('tree', False) 
                and not tile.get('practice_dummy', False)):
                tile['object'] = 'house'
                print(f'Player house (enterable) at grid({gx},{gy}) - far from town')
                player_placed = True
                break
        if player_placed:
            break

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
