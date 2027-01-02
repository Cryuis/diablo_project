"""The people of the island, built the same way as the hero.

Each is a posable figure in the dress of the islands before the galleons came:
the bahag (loincloth), the kangan (collarless jacket), the putong (head cloth),
the malong and tapis (wrapped skirts), the salakot (wide hat), and gold. Lengths
are as in hero.py, and points are (forward, to the right, up).
"""

import math

import numpy as np

import hero
from common import PALETTE
from hero import (
    BELT, CLOTH, CLOTH2, DARK, EDGE, FOREARM, GOLD, HAIR, HIP, LEATHER, RED, SHIN, SKIN,
    STEEL, STRAW, THIGH, TRIM, UPPER_ARM, WOOD, Figure, bend, turn, unit, vec,
)

CELL = (88, 112)  # width and height of one picture
FEET = 102  # row the soles stand on
WALK, IDLE = 8, 4  # pictures across the sheet: a step cycle, then breathing
KEEPER_FACING = 1  # the row in which a shopkeeper looks towards the door
# The shared palette, white hair, and the purple that only a datu wears.
_T = np.linspace(0, 1, 16)[:, None]
_PURPLE = np.array((16, 7, 18)) * (1 - _T) + np.array((142, 84, 138)) * _T
COLORS = np.concatenate((PALETTE, hero.COLORS[-12:], _PURPLE)).astype(np.float32)

BLACK_HAIR = {HAIR: (30, 25, 24, 0.5)}
WHITE_HAIR = {HAIR: (206, 202, 190, 0.2)}
BROWN, DEEP, LIGHT = (158, 104, 70, 0.14), (134, 84, 56, 0.16), (182, 126, 90, 0.12)


def dress(skin, hair, cloth, second=(150, 138, 112), edge=(188, 156, 92), **more):
    """The colors of one person."""
    colors = {**hair, SKIN: skin, CLOTH: (*cloth, 0.08), CLOTH2: (*second, 0.08), EDGE: (*edge, 0.12)}
    colors[STEEL] = (118, 124, 128, 0.45)
    colors[TRIM] = (44, 50, 62, 0.05)  # tattoo ink
    colors.update({getattr(hero, name): (*color, 0.1) for name, color in more.items()})
    return colors


# colors, and how each is built and dressed. Words not given mean "without".
LOOKS = {
    # Isagani, a freeman of the town
    "townsman": (dress(BROWN, BLACK_HAIR, (140, 44, 32), (120, 104, 78)), dict(
        top="jacket", bottom="bahag", putong=RED, gold=("ears", "ankles"), belt=True)),
    # Apo Lakan, the datu: a tall putong, purple robe and heavy gold
    "elder": (dress(BROWN, WHITE_HAIR, (92, 44, 88), (150, 52, 38), (214, 164, 72)), dict(
        size=0.86, lean=6, top="robe", bottom="malong", putong=RED, crown=True, beard=True,
        gold=("ears", "chain", "arms", "wrists", "belt"), sash=True, hold="staff")),
    # Dakila and Magat, warriors with spear, shield and tattoos
    "guard": (dress(DEEP, BLACK_HAIR, (122, 40, 30), (104, 74, 46)), dict(
        size=0.90, broad=1.08, top="armor", bottom="bahag", putong=RED, tattoos=True,
        gold=("ears", "arms"), hold="spear", shield=True)),
    "watchman": (dress(BROWN, BLACK_HAIR, (44, 66, 92), (86, 74, 56)), dict(
        size=0.89, broad=1.05, top="armor", bottom="bahag", putong=CLOTH, tattoos=True,
        gold=("ears",), hold="spear", sword=True)),
    # Lakandula and Sumakwel, who came to the watch when the dead began to walk
    "spearman": (dress(BROWN, BLACK_HAIR, (52, 84, 52), (110, 84, 52), (206, 168, 90)), dict(
        size=0.91, broad=1.12, top="armor", bottom="bahag", putong=CLOTH, tattoos=True, beard=True,
        gold=("ears", "wrists"), hold="spear", shield=True)),
    "sentry": (dress(DEEP, BLACK_HAIR, (168, 120, 42), (92, 66, 44)), dict(
        size=0.88, broad=1.04, top="armor", bottom="bahag", putong=CLOTH, tattoos=True, long_hair=True,
        gold=("ears", "arms", "ankles"), hold="spear", sword=True)),
    # Banog, who has been to every port
    "merchant": (dress(LIGHT, BLACK_HAIR, (176, 124, 44), (70, 86, 82), (142, 48, 34)), dict(
        size=0.85, belly=1.22, top="jacket", sleeves="long", bottom="malong", putong=CLOTH2,
        gold=("ears", "chain", "wrists"), pouch=True, belt=True, mustache=True)),
    # Silong, a porter with a full basket on his head
    "porter": (dress(DEEP, BLACK_HAIR, (184, 174, 146), (128, 112, 84), (150, 48, 34)), dict(
        broad=1.04, top="bare", bottom="bahag", putong=CLOTH, tattoos=True, basket=True)),
    # Agos, a fisher
    "fisher": (dress(DEEP, BLACK_HAIR, (42, 92, 104), (120, 112, 90)), dict(
        size=0.86, top="bare", bottom="bahag", salakot=True, hold="rod", creel=True)),
    # Luntian, a rice farmer
    "farmer": (dress(BROWN, BLACK_HAIR, (78, 102, 48), (134, 118, 82)), dict(
        size=0.86, top="jacket", bottom="bahag", salakot=True, bolo=True, belt=True)),
    # Tala, who plants taro on the plateau
    "planter": (dress(LIGHT, BLACK_HAIR, (184, 168, 132), (132, 46, 40), (206, 168, 90)), dict(
        size=0.81, woman=True, top="blouse", bottom="tapis", salakot=True, long_hair=True,
        gold=("ears", "wrists"))),
    # Bagani, a woodcutter
    "woodcutter": (dress(DEEP, BLACK_HAIR, (98, 68, 42), (92, 58, 36)), dict(
        size=0.90, broad=1.12, top="vest", bottom="bahag", putong=CLOTH2, beard=True,
        firewood=True, hold="axe", belt=True)),
    # Matandang Alon, the hermit
    "hermit": (dress(BROWN, WHITE_HAIR, (92, 88, 76), (74, 70, 60), (112, 104, 86)), dict(
        size=0.82, lean=15, thin=0.9, top="robe", bottom="malong", beard="long", long_hair=True,
        salakot=True, hold="staff")),
}
# Behind the counters
KEEPERS = {
    "sinta": (dress(LIGHT, BLACK_HAIR, (150, 164, 96), (112, 62, 38), (210, 176, 96)), dict(
        size=0.81, woman=True, top="blouse", bottom="tapis", bun=True, flower=True,
        gold=("ears", "chain"))),
    "berto": (dress(BROWN, BLACK_HAIR, (88, 118, 58), (150, 116, 66), (204, 164, 84)), dict(
        size=0.85, top="jacket", bottom="bahag", putong=CLOTH2, belt=True, beard=True)),
    "tano": (dress(DEEP, WHITE_HAIR, (126, 84, 46), (78, 88, 96), (196, 170, 112)), dict(
        size=0.86, broad=1.06, top="vest", bottom="malong", putong=RED, mustache=True, belt=True)),
    "ador": (dress(BROWN, BLACK_HAIR, (62, 92, 96), (138, 104, 60)), dict(
        size=0.86, belly=1.28, top="jacket", bottom="malong", putong=RED, mustache=True, belt=True)),
    "bakal": (dress(DEEP, BLACK_HAIR, (76, 52, 38), (70, 62, 56)), dict(
        size=0.92, broad=1.18, top="bare", bottom="malong", putong=RED, beard=True, apron=True,
        tattoos=True, hold="hammer")),
    "ilaya": (dress(BROWN, WHITE_HAIR, (142, 40, 34), (184, 172, 142), (214, 164, 72)), dict(
        size=0.79, woman=True, lean=7, top="blouse", bottom="tapis", long_hair=True, putong=CLOTH2,
        gold=("ears", "chain", "arms", "wrists"), sash=True)),
    "isko": (dress(LIGHT, BLACK_HAIR, (112, 92, 56), (86, 66, 46)), dict(
        size=0.87, top="vest", bottom="bahag", putong=CLOTH2, belt=True, hold="hammer")),
}


def pose_for(move, frame, look):
    """The hero's walk, with a shorter step and hands that may be full."""
    if move == "idle":
        breath = 0.5 - 0.5 * math.cos(2 * math.pi * frame / IDLE)
        pose = {**hero.REST, "breath": breath, "right": (4, 13.4, 37 + 0.6 * breath),
                "left": (4.5, -13.2, 37 + 0.6 * breath),
                "right_foot": (-1.6, 5.4, 0), "left_foot": (2.2, -5.2, 0), "hips": (0, 0, 1.8)}
        bob = 0.0
    else:
        pose = dict(hero.pose_for("walk", frame))
        for side in ("right", "left"):
            f, r, u = pose[f"{side}_foot"]
            pose[f"{side}_foot"] = (f * (0.74 if "malong" in str(look.get("bottom")) or look.get("woman") else 0.92), r, u * 0.8)
        bob = 1.2 * math.sin(4 * math.pi * frame / WALK)
    pose["lean"] = float(pose["lean"]) + look.get("lean", 0)
    held = look.get("hold")
    if held in ("spear", "staff", "rod"):
        pose["right"] = (11, 14.5, (49 if held != "rod" else 44) + bob)
    elif held in ("axe", "hammer"):
        f, r, u = pose["right"]
        pose["right"] = (f * 0.6 + 4, r, u + 2)
    if look.get("shield"):
        pose["left"] = (11, -14, 44 + bob * 0.5)
    if look.get("basket"):
        pose["left"] = (3, -9.5, 85 + bob * 0.3)
    return pose


def build(move, frame, row, colors, look):
    pose = pose_for(move, frame, look)
    fig = Figure(row, look.get("size", 0.87), colors)
    has = look.get
    woman, broad, belly = has("woman"), has("broad", 1.0) * has("thin", 1.0), has("belly", 1.0)
    if woman:
        broad *= 0.80
    gold = has("gold", ())
    hips = vec(0, 0, HIP) + np.array(pose["hips"], float)
    twist, lean, roll = (float(pose[k]) for k in ("twist", "lean", "roll"))
    low, body = turn(twist * 0.35, lean * 0.25, roll * -0.6), turn(twist, lean, roll)
    breath = float(pose["breath"])

    def trunk(f, r, u):
        return hips + body @ vec(f, r, u - HIP)

    def ring(material, center, radii, frame, melt=0.0):
        fig.egg(material, center, radii, frame, melt)

    # ---- legs, bare to the foot
    skirt = has("bottom") in ("malong", "tapis")
    hems = []
    for side, sign in (("right", 1), ("left", -1)):
        top = hips + low @ vec(0, sign * 3.6, 0)
        foot = np.array(pose[f"{side}_foot"], float)
        knee, ankle = bend(top, foot + vec(-1, 0, 4.0), THIGH, SHIN, vec(1, sign * 0.2, 0.1))
        calf = knee + (ankle - knee) * 0.35
        if not skirt:
            fig.cone(SKIN, top, 5.3, knee, 3.7)
            fig.cone(SKIN, knee, 3.7, calf, 3.9)
        if skirt:
            fig.cone(SKIN, calf + (ankle - calf) * 0.5, 3.0, ankle, 2.4)
        else:
            fig.cone(SKIN, calf, 3.9, ankle, 2.4)
        toe = unit(vec(1, sign * 0.22, 0))
        fig.cone(SKIN, ankle + vec(-0.8, 0, -1.6), 2.3, ankle + toe * 6.0 + vec(0, 0, -2.3), 1.7)
        if "ankles" in gold:
            fig.cone(GOLD, ankle + vec(0, 0, 1.4), 3.0, ankle + vec(0, 0, 1.0), 3.0, 0)
        if has("tattoos"):
            for t in (0.30, 0.48, 0.66):
                at = knee + (ankle - knee) * t
                fig.cone(TRIM, at, 4.05 - 1.1 * t, at + vec(0, 0, -0.5), 4.05 - 1.1 * t, 0)
        if skirt:  # a wrapped skirt that follows both legs
            hems.append(top + (ankle - top) * (0.90 if woman else 0.82))
            fig.cone(CLOTH2, top + vec(0, 0, 1.5), 5.8, hems[-1] + vec(0, 0, 5.5), 6.2, 8.0)
            fig.cone(CLOTH2, top, 5.4, knee, 4.9, 8.0)
            fig.cone(CLOTH2, knee, 4.9, hems[-1] + vec(0, 0, 5.5), 5.2, 8.0)
    if skirt:
        middle, apart = (hems[0] + hems[1]) / 2, np.abs(hems[0] - hems[1]) / 2
        wide = (6.4 + apart[0], 6.0 + apart[1])
        fig.cone(CLOTH2, hips + vec(0, 0, 1), 6.6, middle + vec(0, 0, 6), 6.6, 8.0)
        flat = np.eye(3)
        fig.egg(CLOTH2, middle + vec(0, 0, 3.0), (*wide, 4.0), flat, 6.0)
        fig.egg(EDGE, middle, (wide[0] + 2.3, wide[1] + 2.0, 1.2), flat, 0)
        fig.egg(EDGE, middle + vec(0, 0, 4.6), (wide[0] + 1.7, wide[1] + 1.7, 0.75), flat, 0)
    else:  # bahag: wound round the hips, with a flap before and behind
        fig.egg(CLOTH, hips + low @ vec(0, 0, 0.5), (6.0, 7.5, 4.3), low, 3)
        swing = 1.2 * math.sin(2 * math.pi * frame / WALK) if move == "walk" else 0
        for f, drop in ((6.6, 0), (-5.8, -1.5)):
            for k in range(4):
                at = hips + low @ vec(f + (0.2 * k if f > 0 else -0.1 * k), swing * k * 0.3, -1.5 - 3.6 * k - drop)
                fig.egg(CLOTH, at, (1.1, 3.6 - 0.12 * k, 3.0), low, 2.5)
            at = hips + low @ vec(f + (0.7 if f > 0 else -0.4), swing, -14.4 - drop)
            fig.egg(EDGE, at, (1.3, 3.5, 1.3), low, 0)

    # ---- the trunk
    top = has("top")
    covered = {"jacket": CLOTH, "robe": CLOTH, "vest": CLOTH, "blouse": CLOTH, "armor": LEATHER}.get(top, SKIN)
    waist = SKIN if top in ("blouse", "bare") else covered
    fig.egg(CLOTH2 if skirt else CLOTH, hips + low @ vec(0, 0, 2), (5.8, 7.0 if not woman else 7.6, 5.0), low, 4)
    fig.egg(waist, trunk(0.4 + (belly - 1) * 9, 0, 47), (6.0 * belly + breath * 0.2, 7.2 * (belly if not woman else 0.86), 8.5), body, 5)
    fig.egg(covered, trunk(-0.2, 0, 57.0), (7.2 + breath * 0.5, 10.6 * broad + breath * 0.3, 7.6 if not woman else 6.8), body, 5)
    for sign in (1, -1):
        size = (4.4, 4.2, 3.8) if woman else (4.0, 4.9 * broad, 3.7)
        fig.egg(covered, trunk(4.0 if woman else 3.5, sign * 4.4 * (0.86 if woman else broad), 57.4 if woman else 58.4), size, body, 3)
    if top in ("jacket", "vest"):  # open down the front, with woven edges
        fig.egg(SKIN, trunk(6.4 + (belly - 1) * 14, 0, 54), (1.9, 1.9, 9.0), body, 0)
        for sign in (1, -1):
            fig.cone(EDGE, trunk(6.2 + (belly - 1) * 17, sign * 2.4, 43.5), 0.85, trunk(7.7, sign * 2.6, 60.5), 0.85, 0)
        ring(EDGE, trunk(0.3 + (belly - 1) * 9, 0, 42.6), (6.7 * belly, 8.0 * belly, 1.0), body)
    if top == "robe":
        fig.cone(EDGE, trunk(6.4, 0, 43), 1.3, trunk(7.4, 0.5, 60.5), 1.3, 0)
        ring(EDGE, trunk(0, 0, 63.6), (5.4, 6.6, 1.5), body)
    if top == "blouse":
        ring(EDGE, trunk(0.3, 0, 51.6), (6.9, 8.0, 0.9), body)
        ring(EDGE, trunk(0.6, 0, 63.4), (5.0, 5.8, 0.9), body)
    if top == "armor":  # a cuirass of hide and cords
        for k in range(5):
            ring(BELT, trunk(0.2, 0, 45.5 + 3.9 * k), (6.9 + 0.35 * k, 7.9 * broad + 0.72 * k, 0.85), body)
        for sign in (1, -1):
            fig.cone(BELT, trunk(6.2, sign * 5.6, 60.5), 1.5, trunk(-5.0, sign * 5.6, 61.5), 1.5, 2)
    if top == "bare" and has("tattoos"):
        for k in range(3):
            for sign in (1, -1):
                fig.cone(TRIM, trunk(7.4 - k * 0.5, sign * 2.0, 60.5 - k * 2.4), 0.55, trunk(6.2 - k * 0.6, sign * 7.4, 62.0 - k * 2.4), 0.55, 0)
    if has("apron"):
        fig.egg(LEATHER, trunk(5.6, 0, 50), (2.6, 5.6, 9.5), body, 3)
        fig.egg(LEATHER, hips + low @ vec(6.4, 0, -7), (2.2, 6.4, 10.0), low, 4)
    if has("belt") or "belt" in gold:
        ring(GOLD if "belt" in gold else BELT, trunk(0.3 + (belly - 1) * 7, 0, 40.8), (7.0 * belly, 8.4 * (1 + (belly - 1) * 0.7), 1.8), body)
        fig.egg(GOLD, trunk(7.4 * belly, 0, 40.9), (1.2, 2.0, 1.9), body, 0)
    if has("sash"):  # a woven band over one shoulder
        fig.cone(EDGE, trunk(7.6, 5.4, 60.5), 1.7, trunk(6.6, -5.4, 44.0), 1.7, 0)
        fig.cone(EDGE, trunk(-6.4, 5.4, 61.5), 1.7, trunk(-5.6, -5.4, 44.0), 1.7, 0)
    if "chain" in gold:
        ring(GOLD, trunk(1.6, 0, 62.2), (6.6, 6.4, 1.1), body @ turn(0, 22, 0))
        fig.egg(GOLD, trunk(8.6, 0, 58.6), (1.2, 2.0, 2.0), body, 0)

    # ---- arms
    sleeve = {"jacket": 0.75, "robe": 2.0, "blouse": 0.8}.get(top, 0.0)
    if has("sleeves") == "long":
        sleeve = 2.0
    hands = {}
    slim = 0.80 if woman else broad
    for side, sign in (("right", 1), ("left", -1)):
        shoulder = trunk(-0.4, sign * 11.2 * broad, 60.6 + breath * 0.4)
        elbow, hand = bend(shoulder, np.array(pose[side], float), UPPER_ARM, FOREARM,
                           vec(-0.7, sign * 0.75, -0.55) if not (has("basket") and side == "left") else vec(0.4, sign, 0.1))
        hands[side] = hand
        under = covered if covered != LEATHER and covered != SKIN and top != "vest" else SKIN
        fig.egg(under, shoulder, (4.6 * slim, 4.4 * slim, 4.6 * slim), body, 3)
        fig.cone(SKIN, shoulder, 4.2 * slim, elbow, 3.3 * slim, 3)
        fig.cone(SKIN, elbow, 3.3 * slim, hand, 2.4 * slim, 2)
        if sleeve:
            end = shoulder + (elbow - shoulder) * min(1, sleeve)
            fig.cone(CLOTH, shoulder, 4.6 * slim, end, 4.5 * slim, 3)
            if sleeve > 1:
                cuff = elbow + (hand - elbow) * 0.66
                fig.cone(CLOTH, elbow, 4.4 * slim, cuff, 4.6 * slim, 2)
                end = cuff
            along = unit(end - shoulder)
            fig.cone(EDGE, end, 4.75 * slim, end + along * 0.7, 4.75 * slim, 0)
        if has("tattoos"):
            for t in (0.42, 0.62, 0.82):
                at = shoulder + (elbow - shoulder) * t
                fig.cone(TRIM, at, (4.45 - 0.9 * t) * slim, at + unit(elbow - shoulder) * 0.5, (4.45 - 0.9 * t) * slim, 0)
            for t in (0.25, 0.5):
                at = elbow + (hand - elbow) * t
                fig.cone(TRIM, at, (3.55 - 0.9 * t) * slim, at + unit(hand - elbow) * 0.5, (3.55 - 0.9 * t) * slim, 0)
        if "arms" in gold:
            at = shoulder + (elbow - shoulder) * 0.55
            fig.cone(GOLD, at, 4.7 * slim, at + unit(elbow - shoulder), 4.7 * slim, 0)
        if "wrists" in gold:
            at = elbow + (hand - elbow) * 0.80
            fig.cone(GOLD, at, 3.5 * slim, at + unit(hand - elbow) * 0.8, 3.5 * slim, 0)
        fig.cone(SKIN, hand, 2.8 * slim ** 0.5, hand + unit(hand - elbow) * 1.6, 2.6 * slim ** 0.5, 1)

    # ---- the head
    look_at = turn(twist * 0.3, lean * 0.45 + float(pose["nod"]), 0)
    neck = trunk(0.4, 0, 64.6)
    middle = neck + look_at @ vec(1.4, 0, 8.0)

    def head(f, r, u):
        return middle + look_at @ vec(f, r, u)

    fig.cone(SKIN, neck, 3.4 if not woman else 2.8, head(-0.5, 0, -3), 3.3 if not woman else 2.8)
    fig.egg(SKIN, middle, (5.6, 4.9, 6.2), look_at)
    fig.egg(SKIN, head(1.8, 0, -3.4), (3.8, 3.6 if not woman else 3.1, 3.2), look_at)
    fig.egg(SKIN, head(6.0, 0, -0.9), (1.3, 1.2, 1.5), look_at, 1)
    for sign in (1, -1):
        fig.egg(DARK, head(5.2, sign * 2.3, 0.3), (0.9, 1.15, 0.95), look_at, 0)
        fig.egg(HAIR, head(5.5, sign * 2.4, 2.1), (0.8, 1.5, 0.45), look_at, 0)
        fig.egg(HAIR, head(-1.6, sign * 4.5, 0.4), (3.0, 1.3, 3.8), look_at, 2)
        if "ears" in gold:
            fig.egg(GOLD, head(0.4, sign * 5.7, -2.6), (1.0, 0.9, 1.4), look_at, 0)
    fig.egg(HAIR, head(-1.8, 0, 3.6), (6.0, 5.5, 4.4), look_at, 2)
    fig.egg(HAIR, head(-4.0, 0, -0.8), (3.0, 4.7, 5.0), look_at, 3)
    if has("long_hair"):
        for k in range(4):
            fig.egg(HAIR, trunk(-5.8 - 0.5 * min(k, 2), 0, 67 - 4.4 * k), (2.4, 4.8 - 0.4 * k, 4.0), body, 4)
        for sign in (1, -1):
            fig.cone(HAIR, head(-1.0, sign * 4.8, -1), 1.7, trunk(1.0, sign * 5.6, 60), 1.3, 2)
    if has("bun"):
        fig.egg(HAIR, head(-6.6, 0, 3.4), (3.4, 3.6, 3.4), look_at, 1)
    if has("flower"):
        for k in range(5):
            a = k * math.tau / 5
            fig.egg(RED, head(1.0 + 1.3 * math.cos(a), 5.6, 2.6 + 1.3 * math.sin(a)), (1.0, 0.8, 1.0), look_at, 0)
        fig.egg(GOLD, head(1.0, 6.2, 2.6), (0.7, 0.7, 0.7), look_at, 0)
    if has("beard"):
        long = has("beard") == "long"
        fig.egg(HAIR, head(3.6, 0, -5.4), (3.0, 3.4, 2.6), look_at, 2)
        fig.cone(HAIR, head(4.4, 0, -6.0), 2.4, head(5.0 if long else 4.8, 0, -13 if long else -8.6), 1.0 if long else 1.6, 2)
    if has("beard") or has("mustache"):
        for sign in (1, -1):
            fig.egg(HAIR, head(5.6, sign * 1.5, -2.7), (0.8, 1.6, 0.6), look_at, 0)
    if has("putong") is not None:  # a cloth wound round the head and knotted
        cloth = has("putong")
        for k in range(3 if has("crown") else 2):
            tilt = look_at @ turn(0, -6 + 5 * k, 5 - 8 * k)
            fig.egg(cloth, head(-1.7, 0, 3.0 + 2.3 * k), (7.5 - 0.5 * k, 6.3 - 0.45 * k, 1.8), tilt, 1.2)
        if has("crown"):
            fig.egg(cloth, head(-1.0, 0, 9.0), (4.4, 4.2, 3.4), look_at, 2)
            for k in range(3):
                fig.egg(EDGE, head(-1.7, 0, 4.4 + 2.3 * k), (7.0 - 0.5 * k, 5.9 - 0.45 * k, 0.6), look_at, 0)
            fig.egg(GOLD, head(5.2, 0, 6.2), (1.0, 2.2, 2.6), look_at, 0)
        else:
            fig.cone(cloth, head(-5.6, 3.0, 3.0), 1.4, head(-8.4, 4.6, -1.6), 0.9, 1)
            fig.cone(cloth, head(-5.6, 3.0, 3.0), 1.4, head(-8.6, 2.0, -3.2), 0.9, 1)
    if has("salakot"):
        for radius, height, at in ((13.2, 1.5, 4.6), (10.6, 2.1, 5.9), (7.6, 2.6, 7.4), (4.4, 2.6, 9.4)):
            fig.egg(STRAW, head(-0.8, 0, at), (radius, radius, height), look_at, 2.5)
        fig.egg(BELT, head(-0.8, 0, 4.4), (13.4, 13.4, 0.55), look_at, 0)
        fig.egg(BELT, head(-0.8, 0, 7.3), (9.2, 9.2, 0.9), look_at, 0)
        fig.egg(EDGE, head(-0.8, 0, 12.2), (1.3, 1.3, 1.6), look_at, 0)

    # ---- what they carry
    up = vec(0, 0, 1)
    right = hands["right"]
    held = has("hold")
    if held == "spear":
        foot, tip = vec(right[0], right[1], 1.5), vec(right[0], right[1], 101)
        fig.cone(WOOD, foot, 0.95, tip, 0.9, 0)
        fig.egg(STEEL, tip + up * 4.5, (0.8, 2.3, 6.5), turn(45), 0)
        fig.cone(RED, tip - up * 1.0, 1.7, tip - up * 4.5, 1.2, 0)
    elif held == "staff":
        crook = vec(right[0], right[1], 84)
        fig.cone(WOOD, vec(right[0] + 1, right[1], 1.5), 1.2, crook, 1.1, 0)
        rich = "chain" in gold
        fig.egg(GOLD if rich else WOOD, crook + up * 1.5, (2.3, 2.3, 2.6), np.eye(3), 0)
        if rich:
            fig.cone(GOLD, crook - up * 4, 1.7, crook - up * 5, 1.7, 0)
    elif held == "rod":
        far = right + vec(17, 3, 52)
        fig.cone(STRAW, right + vec(-5, -1, -15), 1.1, far, 0.6, 0)
        fig.cone(EDGE, far, 0.35, far + vec(3, 0, -30), 0.35, 0)
        fig.egg(STEEL, far + vec(3, 0, -31), (0.7, 0.7, 1.3), np.eye(3), 0)
    elif held in ("axe", "hammer"):
        along = unit(vec(0.72, 0.1, -0.7 if held == "axe" else 0.5))
        far = right + along * (19 if held == "axe" else 12)
        fig.cone(WOOD, right - along * 6, 1.1, far, 1.1, 0)
        side = unit(np.cross(along, vec(0, 1, 0)))
        if held == "axe":
            fig.egg(STEEL, far - along * 1.5 - side * 3.2, (4.2, 0.9, 3.4), turn(6), 0)
        else:
            fig.cone(STEEL, far + side * 3.4, 2.1, far - side * 3.4, 2.1, 0)
    if has("shield"):  # the tall kalasag
        at = hands["left"] + vec(3.4, -1.0, 0)
        face = turn(-18)
        fig.egg(WOOD, at, (1.5, 6.6, 17), face, 0)
        for sign in (1, -1):
            for r in (-3.4, 0, 3.4):
                fig.cone(WOOD, at + up * sign * 12, 1.6, at + face @ vec(0, r * 1.25, 0) + up * sign * (20 if r else 19), 0.9, 2)
        for u in (-9, 0, 9):
            fig.egg(EDGE, at + face @ vec(0.55, 0, u), (1.35, 5.9 if u else 6.5, 0.8), face, 0)
        fig.egg(BELT, at + face @ vec(1.4, 0, 0), (1.6, 2.4, 2.8), face, 0)
    if has("sword") or has("bolo"):
        hilt = trunk(3.0, -9.4, 43)
        end = trunk(-13 if has("sword") else -7, -11.5, 26 if has("sword") else 30)
        fig.cone(WOOD, hilt, 1.6, end, 1.9, 0)
        fig.cone(EDGE, hilt, 1.9, hilt + (end - hilt) * 0.06, 1.9, 0)
        fig.cone(BELT, hilt, 1.2, hilt + unit(hilt - end) * 5, 1.4, 0)
    if has("pouch"):
        fig.egg(LEATHER, trunk(4.4, 9.6, 38), (3.0, 2.6, 3.4), body, 0)
    if has("creel"):
        fig.egg(STRAW, trunk(-2.0, -10.4, 38), (4.2, 3.4, 5.0), body, 0)
        fig.egg(BELT, trunk(-2.0, -10.4, 41.6), (3.8, 3.2, 0.9), body, 0)
        fig.cone(BELT, trunk(3.0, -7.8, 44), 0.6, trunk(6.8, 4, 61), 0.6, 0)
    if has("basket"):
        fig.egg(CLOTH2, head(-0.8, 0, 8.0), (5.0, 5.0, 1.6), look_at, 0)
        base = head(-0.8, 0, 8.6)
        for k, wide in enumerate((7.2, 8.2, 9.0, 9.6)):
            fig.egg(STRAW, base + up * (1.4 + 2.2 * k), (wide, wide, 1.7), np.eye(3), 1.2)
        for k in (0.4, 2.6):
            fig.egg(BELT, base + up * (1.4 + 2.2 * k), (8.4 + 0.5 * k, 8.4 + 0.5 * k, 0.55), np.eye(3), 0)
        for k in range(9):
            a, far = k * 2.4, 0 if k == 0 else 5.4
            fig.egg((RED, GOLD, EDGE)[k % 3], base + vec(far * math.cos(a), far * math.sin(a), 10.6 + (1.6 if k == 0 else 0)), (2.7, 2.7, 2.5), np.eye(3), 0)
    if has("firewood"):
        for k in range(8):
            u, f = 46 + 4.1 * (k // 2) , -9.6 - 3.6 * (k % 2)
            a, b = trunk(f, -11.5 + (k % 3), u), trunk(f, 11.5 - (k * 2 % 3), u + 0.6)
            fig.cone(WOOD, a, 2.05, b, 2.05, 0)
            for end, back in ((a, b), (b, a)):
                fig.cone(STRAW, end, 1.5, end + unit(end - back) * 1.3, 1.4, 0)
        for r in (5.6, -5.6):
            fig.cone(BELT, trunk(-15.4, r, 45), 0.7, trunk(-15.0, r, 61), 0.7, 0)
            fig.cone(BELT, trunk(-7.0, r, 62), 0.9, trunk(6.8, r, 60), 0.9, 0)
    return fig


def _cut(picture):
    """The part of a drawn picture that a sheet keeps, feet on row FEET."""
    left, top = 64 - CELL[0] // 2, 116 - FEET
    return picture[top : top + CELL[1], left : left + CELL[0]]


def _row(k):
    """Sheets run front, front-right, right...; the hero turns the other way."""
    return (8 - k) % 8


def make_all():
    """Yield (name, sheet) for the villagers, then one picture per keeper."""
    frames = [("walk", i) for i in range(WALK)] + [("idle", i) for i in range(IDLE)]
    for name, (colors, look) in LOOKS.items():
        figures = [build(move, i, _row(k), colors, look) for k in range(8) for move, i in frames]
        cells = [_cut(p) for p in hero.render(figures, COLORS)]
        rows = [np.concatenate(cells[k * len(frames) : (k + 1) * len(frames)], 1) for k in range(8)]
        yield f"villager_{name}", np.concatenate(rows, 0)
    figures = [build("idle", 0, _row(KEEPER_FACING), *spec) for spec in KEEPERS.values()]
    for name, picture in zip(KEEPERS, hero.render(figures, COLORS)):
        yield f"keeper_{name}", _cut(picture)
