import pygame

pygame.init()
pygame.display.set_mode((1, 1))

img = pygame.image.load('c:/Users/Fujitsu/Documents/Cyrus Coding/diablo remake/assets/tiles/outdoor_extra.png')
img = img.convert_alpha()
width, height = img.get_size()
print('Size:', width, 'x', height)

MAGENTA = (255, 0, 255, 255)

# Content bands found from coarse scan
bands = [
    (100, 260),
    (340, 1240),
    (1440, 1560),
    (1700, 2300),
    (2400, 2500),
    (2800, 3300),
    (3400, 3540),
    (3580, 4060),
    (4160, 4520),
    (4560, 5580),
]

for i, (y_start, y_end) in enumerate(bands):
    print('\n=== Band %d: rows %d-%d ===' % (i, y_start, y_end))
    
    step = 8
    content_cols = []
    for x in range(0, width, step):
        has_content = False
        for y in range(y_start, min(y_end + 1, height), step):
            try:
                if img.get_at((x, y)) != MAGENTA:
                    has_content = True
                    break
            except:
                pass
        if has_content:
            content_cols.append(x)
    
    if not content_cols:
        print('  No content columns found')
        continue
    
    # Group into column bands (sprites)
    col_bands = []
    c_start = content_cols[0]
    c_end = content_cols[0]
    for x in content_cols[1:]:
        if x <= c_end + step * 3:
            c_end = x
        else:
            col_bands.append((c_start, c_end))
            c_start = x
            c_end = x
    col_bands.append((c_start, c_end))
    
    print('  Column bands (sprites): %d' % len(col_bands))
    for j, (cs, ce) in enumerate(col_bands):
        sprite_w = ce - cs + step
        sprite_h = y_end - y_start
        print('    Sprite %d: x~%d-~%d (w~%d), y~%d-~%d (h~%d)' % (
            j, cs, ce, sprite_w, y_start, y_end, sprite_h))

pygame.quit()