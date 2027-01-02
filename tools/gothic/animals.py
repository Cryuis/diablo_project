"""The animals of the farm, drawn like the creatures in fighters.py.

    python tools/gothic/animals.py            all of them, about a minute
    python tools/gothic/animals.py red_hen    only some

Each sheet has 8 facings down, in the same order as the hero's.
"""

import math
import sys

import numpy as np

import fighters
from fighters import CHAR, FEET, Actor, draw, save, turn, vec, write
from hero import CLOTH, CLOTH2, DARK, EDGE, GOLD, HAIR, RED

OUT = CHAR / "animals"
MOVES = {"idle": 4, "walk": 8, "peck": 8}
CUT = (38, FEET - 42, 52, 52)
FOOT = (64 - CUT[0], FEET - CUT[1])
# The body, the wings and tail, the breast, and the neck.
HENS = {
    "red_hen": ((168, 84, 38), (70, 40, 30), (196, 118, 58), (214, 138, 62)),
    "white_hen": ((226, 218, 200), (186, 176, 160), (240, 234, 220), (232, 222, 200)),
    "black_hen": ((52, 48, 54), (30, 32, 40), (74, 66, 66), (150, 96, 48)),
}


def hen(look, move, frame, row):
    body, wing, breast, neck = HENS[look]
    colors = {CLOTH: (*body, 0.08), HAIR: (*wing, 0.12), EDGE: (*breast, 0.06), CLOTH2: (*neck, 0.08),
              RED: (202, 40, 34, 0.25), GOLD: (226, 166, 62, 0.2), DARK: (14, 10, 10, 0.7)}
    p = 2 * math.pi * frame / MOVES[move]
    dip, bob, reach, feet = 0.0, 0.0, 0.0, {1: (0.5, 0), -1: (-0.5, 0)}
    if move == "walk":
        reach, bob = 1.5 * math.sin(2 * p), 0.5 * abs(math.sin(p))  # the head goes forward in jerks
        for side, q in ((1, p), (-1, p + math.pi)):
            feet[side] = 4.6 * math.cos(q), 2.6 * max(0, -math.sin(q))
    elif move == "peck":
        dip = (0, 0.5, 1, 0.82, 1, 0.82, 1, 0.45)[frame]
    else:
        bob = 0.25 * math.sin(p)
    fig = Actor(row, 1.06, colors)
    lean = turn(0, 20 * dip)
    mid = vec(0, 0, 11.5 + bob)

    def at(f, r, u):
        return mid + lean @ vec(f, r, u)

    for side in (1, -1):
        f, u = feet[side]
        foot = vec(f, side * 2.4, u)
        hip = at(-0.5, side * 2.4, -3)
        fig.cone(CLOTH, hip, 2.5, hip * 0.55 + (foot + vec(0, 0, 1)) * 0.45, 1.3, 1)
        fig.cone(GOLD, hip * 0.5 + (foot + vec(0, 0, 1)) * 0.5, 0.75, foot + vec(-0.3, 0, 0.8), 0.65, 0)
        for toe in (-1.5, 0, 1.5):
            fig.cone(GOLD, foot + vec(-0.3, 0, 0.6), 0.55, foot + vec(2.9, toe, 0.4), 0.4, 0)
    fig.egg(CLOTH, at(-0.8, 0, 0.3), (8.0, 5.5, 5.5), lean, 3)
    fig.egg(EDGE, at(3.6, 0, -0.3), (4.8, 4.7, 5.0), lean, 3)
    for side in (1, -1):
        fig.egg(HAIR, at(-1.8, side * 4.6, 1.0), (6.0, 1.7, 3.5), lean @ turn(0, -12), 1)
        fig.egg(CLOTH, at(0.6, side * 5.0, 1.8), (3.6, 1.4, 2.5), lean @ turn(0, -12), 1)
    for k, (r, high, back) in enumerate(((0, 9.5, -12), (1.4, 8.2, -13), (-1.4, 8.2, -13), (0, 5.4, -14))):
        fig.cone(HAIR if k != 3 else CLOTH, at(-6, r * 0.6, 2.5), 2.5, at(back, r, high), 0.9, 2)
    # the neck bends down to the ground
    up = vec(6.2 + reach, 0, 21.5 + bob)
    down = vec(13.5, 0, 4.2)
    head = up * (1 - dip) + down * dip
    fig.cone(CLOTH2, at(4.6, 0, 2.2), 3.9, head + vec(-0.8, 0, -0.8 + 1.6 * dip), 2.1, 3)
    way = turn(0, 62 * dip)

    def face(f, r, u):
        return head + way @ vec(f, r, u)

    fig.egg(CLOTH2, head, (2.9, 2.35, 2.5), way, 1)
    fig.cone(GOLD, face(2.0, 0, -0.2), 1.0, face(5.0, 0, -0.8), 0.25, 0)
    for k, (f, u) in enumerate(((1.6, 3.0), (0.1, 3.7), (-1.5, 3.1))):
        fig.egg(RED, face(f, 0, u), (1.15, 0.75, 1.55), way, 0.5)
    fig.egg(RED, face(2.3, 0, -2.5), (0.9, 0.8, 1.6), way, 0)
    for side in (1, -1):
        fig.egg(DARK, face(1.2, side * 1.95, 0.6), (0.75, 0.6, 0.75), way, 0)
    return fig


def make(name):
    figures = [hen(name, move, frame, row) for row in range(8) for move, count in MOVES.items() for frame in range(count)]
    left, top, wide, high = CUT
    pictures = [p[top:top + high, left:left + wide] for p in draw(figures, fighters.villagers.COLORS)]
    across = sum(MOVES.values())
    sheet = np.concatenate([np.concatenate(pictures[r * across:(r + 1) * across], 1) for r in range(8)], 0)
    save(sheet, OUT / f"{name}.png")
    write(OUT / f"{name}.json", {"moves": MOVES, "cell": [wide, high], "foot": FOOT, "eyes": {}})


if __name__ == "__main__":
    for which in sys.argv[1:] or HENS:
        make(which)
        print(which, "done", flush=True)
