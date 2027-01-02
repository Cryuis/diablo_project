"""Small pictures of every crop, seed bag and made thing in the catalog.

The plants they grow on are in crops.py.
"""

import math

import cv2
import numpy as np
from scipy import ndimage

from common import finish

S = 6  # icons are drawn this many times larger
SIZE = 48


class Icon:
    def __init__(self, seed=0):
        self.a = np.zeros((SIZE * S, SIZE * S, 4), np.float32)
        self.rng = np.random.default_rng(seed)
        self.y, self.x = (np.mgrid[0 : SIZE * S, 0 : SIZE * S] + 0.5) / S

    def solid(self, mask, color, texture=None, gloss=0.35, depth=None):
        """Fill a shape as a rounded body lit from the upper left."""
        inside = ndimage.distance_transform_edt(mask) / S
        depth = depth or max(1.0, inside.max())
        t = np.clip(inside / depth, 0, 1)
        height = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) * depth
        height = ndimage.gaussian_filter(height, S * 0.7)
        gy, gx = np.gradient(height, 1 / S)
        n = np.stack((-gx, -gy, np.ones_like(gx)), -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        light = np.clip(n @ np.array((-0.50, -0.62, 0.60)), 0, 1)
        shine = np.clip(n @ np.array((-0.36, -0.46, 0.81)), 0, 1) ** 26
        rgb = np.array(color, float) * (0.24 + 0.98 * light)[..., None]
        if texture is not None:
            rgb = rgb * texture[..., None] if texture.ndim == 2 else rgb * texture
        rgb = rgb + 255 * gloss * shine[..., None]
        rim = np.clip(inside / 1.3, 0, 1)
        rgb *= (0.35 + 0.65 * rim)[..., None]
        self.a[mask] = np.dstack((np.clip(rgb, 0, 255), np.full(mask.shape, 255.0)))[mask]

    def oval(self, cx, cy, rx, ry, turn=0.0, power=2.0):
        c, s = math.cos(turn), math.sin(turn)
        dx, dy = self.x - cx, self.y - cy
        u, v = (dx * c + dy * s) / rx, (-dx * s + dy * c) / ry
        return np.abs(u) ** power + np.abs(v) ** power <= 1

    def outline(self, cx, cy, radius):
        """A shape given as its radius at each angle; 0 is right, down is +90."""
        angle = np.arctan2(self.y - cy, self.x - cx)
        return np.hypot(self.x - cx, self.y - cy) <= radius(angle)

    def speckle(self, amount, cells=60):
        n = ndimage.zoom(self.rng.random((cells, cells)), SIZE * S / cells, order=1)
        return 1 - amount / 2 + amount * n[: SIZE * S, : SIZE * S]

    def scales(self, cx, cy, step, dark=0.45):
        """Overlapping knobs, as on sugar apples and jackfruit."""
        u = (self.x - cx) / step
        v = (self.y - cy) / (step * 0.86)
        row = np.floor(v)
        u = u + 0.5 * (row % 2)
        d = np.hypot((u % 1) - 0.5, (v % 1) - 0.5)
        return np.clip(1.22 - d * 1.35, dark, 1.25)

    def line(self, x0, y0, x1, y1, width, color):
        cv2.line(self.a, (round(x0 * S), round(y0 * S)), (round(x1 * S), round(y1 * S)),
                 (*map(float, color), 255.0), max(1, round(width * S)), cv2.LINE_AA)

    def leaf(self, x, y, angle, length, wide=0.36, color=(66, 88, 40)):
        ex, ey = x + math.cos(angle) * length / 2, y + math.sin(angle) * length / 2
        self.solid(self.oval(ex, ey, length / 2, length * wide / 2, angle, 1.6), color, gloss=0.05)
        self.line(x, y, x + math.cos(angle) * length * 0.9, y + math.sin(angle) * length * 0.9, 0.4, (40, 52, 26))

    def stem(self, x, y, length=5, lean=1.5):
        self.line(x, y, x + lean, y - length, 1.6, (78, 56, 34))

    def picture(self):
        solid = self.a[..., 3:] / 255
        rgb = cv2.resize(self.a[..., :3] * solid, (SIZE, SIZE), interpolation=cv2.INTER_AREA)
        alpha = cv2.resize(solid[..., 0], (SIZE, SIZE), interpolation=cv2.INTER_AREA)
        rgb /= np.maximum(alpha, 1e-3)[..., None]
        return np.dstack((rgb, alpha * 255))


def round_fruit(color, rx=15, ry=14, gloss=0.35, grain=0.12, leaf=True, power=2.0):
    def draw(i):
        i.stem(24, 26 - ry + 2)
        i.solid(i.oval(24, 27, rx, ry, 0, power), color, i.speckle(grain), gloss)
        if leaf:
            i.leaf(25.5, 25 - ry, -0.35, 13)
    return draw


def cluster(color, places, rx, ry, gloss=0.35, leaves=1, turn=0.0):
    def draw(i):
        for x, y in places:
            i.line(24, 9, x, y - ry * 0.7, 0.9, (74, 56, 34))
        for k in range(leaves):
            i.leaf(24, 9, 0.25 + math.pi * (k % 2) + 0.1 * k, 13)
        for n, (x, y) in enumerate(places):
            tone = 0.9 + 0.22 * i.rng.random()
            i.solid(i.oval(x, y, rx, ry, turn * (1 if n % 2 else -1)), np.array(color) * tone, i.speckle(0.1), gloss)
    return draw


TRIO = ((15, 25), (32, 24), (24, 35))
BUNCH = ((14, 20), (24, 17), (34, 20), (19, 28), (29, 28), (15, 35), (33, 35), (24, 38))


def atis(i):
    i.stem(24, 13)
    i.solid(i.oval(24, 28, 15, 14), (156, 184, 96), i.scales(24, 28, 6.2), 0.12)


def avocado(i):
    i.stem(24, 9)
    i.solid(i.outline(24, 29, lambda a: 13.5 + 4.5 * np.clip(-np.sin(a), 0, 1) ** 3), (110, 66, 80), i.speckle(0.35, 90), 0.25)
    i.leaf(25, 9, -0.2, 12)


def starfruit(i):
    i.solid(i.outline(24, 26, lambda a: 13.2 + 4.2 * np.cos((a + math.pi / 2) * 5)), (196, 162, 52), i.speckle(0.1), 0.4)
    for k in range(5):
        a = -math.pi / 2 + k * math.tau / 5
        i.line(24, 26, 24 + math.cos(a) * 15, 26 + math.sin(a) * 15, 0.8, (226, 200, 104))
        i.solid(i.oval(24 + math.cos(a) * 5, 26 + math.sin(a) * 5, 1.9, 0.9, a), (92, 66, 30), gloss=0)


def guava(i):
    i.stem(24, 12)
    i.solid(i.outline(24, 28, lambda a: 13.6 + 1.8 * np.clip(-np.sin(a), 0, 1) ** 2), (146, 158, 82), i.speckle(0.16), 0.25)
    i.solid(i.oval(24, 41, 3, 1.6), (70, 62, 36), gloss=0)
    i.leaf(25, 12, -0.3, 14)


def coconut(i):
    i.solid(i.oval(24, 28, 17, 15.5), (92, 116, 56), i.speckle(0.2), 0.25)
    i.solid(i.oval(24, 16, 9.5, 4.2), (216, 206, 178), gloss=0.05)
    i.solid(i.oval(24, 16.2, 5.6, 2.4), (138, 152, 146), gloss=0.5)
    i.line(27, 16, 34, 4, 1.6, (180, 148, 86))


def star_apple(i):
    round_fruit((92, 44, 82), 15, 14.5)(i)
    ring = i.oval(24, 27, 15, 14.5) & (i.y < 17)
    i.a[ring, :3] = i.a[ring, :3] * 0.5 + np.array((92, 110, 60)) * 0.5


def durian(i):
    i.stem(24, 12, 6)
    spikes = lambda a: 15.5 + 2.6 * np.abs(((a * 13 / math.pi) % 1) - 0.5) * 2
    i.solid(i.outline(24, 28, spikes), (172, 158, 70), i.scales(24, 28, 4.6, 0.32), 0.1)
    for y in range(17, 42, 5):
        for x in range(12 + (y // 5 % 2) * 2, 38, 5):
            if ((x - 24) / 13) ** 2 + ((y - 28) / 12) ** 2 < 1:
                i.line(x, y + 1.4, x - 0.6, y - 1.6, 1.1, (186, 170, 92))


def soursop(i):
    i.stem(25, 11)
    i.solid(i.outline(24, 27, lambda a: 14 + 3.4 * np.clip(np.sin(a), 0, 1) ** 4 + 1.6 * np.cos(a - 0.5)), (86, 140, 58), i.speckle(0.2), 0.15)
    for k in range(34):
        x, y = 24 + (i.rng.random() - 0.5) * 21, 28 + (i.rng.random() - 0.5) * 21
        if (x - 24) ** 2 + (y - 28) ** 2 > 120:
            continue
        i.line(x, y, x - 0.8, y - 2.2, 0.8, (120, 142, 78))


def bilimbi(i):
    for x, y, t in ((16, 27, 1.35), (30, 26, 1.75), (24, 31, 1.55)):
        i.solid(i.oval(x, y, 12, 5, t), (128, 148, 64), i.speckle(0.1), 0.45)
    i.line(24, 8, 16, 16, 1, (74, 56, 34)); i.line(24, 8, 30, 15, 1, (74, 56, 34)); i.line(24, 8, 24, 20, 1, (74, 56, 34))


def cashew(i):
    i.stem(24, 9)
    i.solid(i.outline(24, 23, lambda a: 11.5 + 2.6 * np.sin(a)), (190, 82, 38), i.speckle(0.12), 0.45)
    nut = i.oval(24, 40, 7, 4.6) & ~i.oval(24, 35.5, 4.4, 3.4)
    i.solid(nut, (108, 90, 62), gloss=0.2)
    i.leaf(25, 9, -0.2, 13)


def jackfruit(i):
    i.stem(24, 8, 5)
    i.solid(i.oval(24, 27, 14, 18.5, 0.12), (196, 184, 76), i.scales(24, 27, 3.4, 0.4), 0.06)


def wax_apple(i):
    for x, y in TRIO:
        i.line(24, 8, x, y - 6, 0.9, (74, 56, 34))
    for x, y in TRIO:
        i.solid(i.outline(x, y, lambda a: 7.4 + 1.5 * np.sin(a)), (188, 58, 62), i.speckle(0.1), 0.6)
        i.solid(i.oval(x, y + 7.6, 2.6, 1.2), (92, 40, 34), gloss=0)
    i.leaf(24, 9, 0.1, 13)


def mango(i):
    i.stem(29, 11)
    i.solid(i.outline(24, 27, lambda a: 14.2 + 2.8 * np.cos(a * 2 - 1.9) + 1.2 * np.cos(a - 2.6)), (220, 150, 44), i.speckle(0.1), 0.4)
    blush = i.a[..., 3] > 0
    k = np.clip((i.x - 18) / 26, 0, 0.55)[..., None] * blush[..., None]
    i.a[..., :3] = i.a[..., :3] * (1 - k) + i.a[..., :3] * np.array((0.86, 0.42, 0.32)) * k
    i.leaf(30, 11, -0.1, 13)


def mangosteen(i):
    i.solid(i.oval(24, 29, 15, 13.6), (84, 36, 50), i.speckle(0.12), 0.35)
    for a in (-2.7, -2.0, -1.1, -0.4):
        i.leaf(24, 17, a + 0.3, 9, 0.8, (110, 124, 66))
    i.solid(i.oval(24, 16, 3, 2), (96, 80, 48), gloss=0.1)


def melon(i):
    net = 1 - 0.28 * np.clip(np.sin((i.x + i.y) * 1.5) ** 8 + np.sin((i.x - i.y) * 1.5) ** 8, 0, 1)
    i.stem(24, 13)
    i.solid(i.oval(24, 28, 17, 15), (186, 160, 98), net, 0.15)


def watermelon(i):
    band = 1 - 0.5 * (np.sin((i.x - 24) / np.sqrt(np.clip(1 - ((i.y - 28) / 15.5) ** 2, 0.05, 1)) * 0.92 + 0.6 * np.sin(i.y * 0.9)) > 0.15)
    i.stem(24, 13)
    i.solid(i.oval(24, 28, 18.5, 14.5), (92, 128, 58), band, 0.3)


def papaya(i):
    i.stem(24, 7)
    i.solid(i.outline(24, 28, lambda a: 12.4 + 5.0 * np.abs(np.sin(a)) ** 3 - 1.8 * np.clip(-np.sin(a), 0, 1)), (208, 134, 48), i.speckle(0.12), 0.35)
    top = (i.a[..., 3] > 0) & (i.y < 20)
    k = (np.clip((20 - i.y) / 12, 0, 0.6) * top)[..., None]
    i.a[..., :3] = i.a[..., :3] * (1 - k) + i.a[..., :3] * np.array((0.55, 0.9, 0.7)) * k


def pili(i):
    for x, y, t in ((16, 27, 1.2), (31, 25, 1.9), (24, 33, 1.57)):
        i.solid(i.oval(x, y, 10, 5.4, t, 1.6), (62, 46, 66), i.speckle(0.1), 0.4)
    i.leaf(24, 12, -0.3, 14); i.leaf(24, 12, 3.4, 12)


def pineapple(i):
    for a in (-2.6, -2.2, -1.85, -1.57, -1.3, -0.95, -0.55):
        i.leaf(24, 20, a, 17, 0.24, (78, 104, 56))
    grid = np.clip(1.15 - 0.55 * (np.abs(np.sin((i.x + i.y * 0.9) * 0.72)) ** 14 + np.abs(np.sin((i.x - i.y * 0.9) * 0.72)) ** 14), 0.4, 1.2)
    i.solid(i.oval(24, 32, 11.5, 13.5, 0, 2.4), (196, 138, 46), grid, 0.1)


def rambutan(i):
    for x, y in ((16, 22), (32, 23), (24, 34)):
        for k in range(46):
            a = k / 46 * math.tau
            i.line(x + math.cos(a) * 6, y + math.sin(a) * 6, x + math.cos(a + 0.25) * 10.4, y + math.sin(a + 0.25) * 10.4, 0.6, (176, 78, 44) if k % 2 else (150, 116, 60))
        i.solid(i.oval(x, y, 7.4, 7.2), (170, 44, 36), i.speckle(0.4, 90), 0.1)
    i.leaf(24, 11, -0.2, 12)


def bananas(i):
    for k in range(5):
        x = 12 + k * 5.4
        curve = [(24 + (x - 24) * (0.35 + 0.65 * math.sin(t * 1.9)), 10 + 30 * t) for t in np.linspace(0, 1, 14)]
        mask = np.zeros(i.x.shape, np.uint8)
        for n, (p, q) in enumerate(zip(curve, curve[1:])):
            w = 6.4 * math.sin(math.pi * (0.16 + 0.76 * n / 13)) ** 0.6
            cv2.line(mask, (round(p[0] * S), round(p[1] * S)), (round(q[0] * S), round(q[1] * S)), 1, round(w * S), cv2.LINE_8)
        i.solid(mask > 0, (212, 172, 58), i.speckle(0.08), 0.25)
        i.solid(i.oval(curve[-1][0], curve[-1][1] + 0.6, 1.6, 1.3), (74, 56, 32), gloss=0)
    i.solid(i.oval(24, 9, 4.6, 3), (112, 104, 48), gloss=0.1)


def tamarind(i):
    for x, y, t in ((15, 25, 1.3), (33, 25, 1.85), (24, 31, 1.57)):
        for k in range(-2, 3):
            i.solid(i.oval(x + math.cos(t) * k * 4.3, y + math.sin(t) * k * 4.3 - abs(k) * 0.4, 3.9, 3.9), (132, 92, 54), i.speckle(0.25, 80), 0.1)
        i.line(24, 8, x - math.cos(t) * 11, y - math.sin(t) * 11, 1, (74, 56, 34))
    i.leaf(24, 9, 0.0, 11)


def eggfruit(i):
    i.stem(24, 12)
    i.solid(i.outline(24, 26, lambda a: 12.6 + 5.2 * np.clip(np.sin(a), 0, 1) ** 5), (222, 160, 40), i.speckle(0.08), 0.4)
    i.leaf(25, 13, -0.3, 13)


def mabolo(i):
    round_fruit((150, 66, 46), 15.5, 13.5, 0.08, 0.3, False)(i)
    for a in (-2.6, -1.9, -1.2, -0.5):
        i.leaf(24, 14.5, a, 7, 0.6, (104, 92, 58))


PICTURES = {
    "atis": atis, "abukado": avocado, "balimbing": starfruit,
    "batwan": cluster((122, 140, 72), TRIO, 7.4, 6.8, 0.3, 2),
    "bayabas": guava, "buko": coconut, "caimito": star_apple,
    "chico": round_fruit((132, 94, 58), 13.5, 14.5, 0.06, 0.3, False),
    "dalandan": round_fruit((164, 150, 52), 14.5, 13.8, 0.3, 0.22),
    "dalanghita": round_fruit((214, 122, 36), 15.5, 12.4, 0.3, 0.22),
    "dayap": round_fruit((98, 132, 54), 12.5, 12.5, 0.4, 0.18),
    "duhat": cluster((60, 38, 74), BUNCH, 4.4, 5.8, 0.6, 2),
    "durian": durian, "guyabano": soursop,
    "kalamansi": cluster((124, 142, 48), ((14, 26), (31, 22), (25, 35)), 7.6, 7.4, 0.4, 2),
    "kamias": bilimbi, "kasoy": cashew, "langka": jackfruit,
    "lanzones": cluster((196, 168, 108), BUNCH, 5.6, 5.4, 0.15, 0),
    "mabolo": mabolo, "makopa": wax_apple, "mangga": mango, "mangosteen": mangosteen,
    "melon": melon, "pakwan": watermelon, "papaya": papaya, "pili": pili, "pinya": pineapple,
    "rambutan": rambutan, "saging": bananas, "sampalok": tamarind,
    "santol": round_fruit((204, 156, 82), 15, 14, 0.15, 0.22),
    "suha": round_fruit((168, 170, 84), 17, 15.6, 0.2, 0.2),
    "tiesa": eggfruit,
    "ubas": cluster((96, 48, 96), ((15, 18), (24, 17), (33, 18), (19, 25), (29, 25), (24, 32), (17, 31), (31, 31), (24, 40)), 5.2, 5.2, 0.6, 1),
}


def shrink(picture, size):
    premultiplied = picture.astype(np.float32).copy()
    premultiplied[..., :3] *= premultiplied[..., 3:] / 255
    small = cv2.resize(premultiplied, (size, size), interpolation=cv2.INTER_AREA)
    small[..., :3] /= np.maximum(small[..., 3:] / 255, 1e-3)
    return small


def paste(base, picture, x, y):
    h, w = picture.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(base.shape[1], x + w), min(base.shape[0], y + h)
    part, spot = picture[y0 - y : y1 - y, x0 - x : x1 - x], base[y0:y1, x0:x1]
    alpha = part[..., 3:] / 255
    spot[..., :3] = spot[..., :3] * (1 - alpha) + part[..., :3] * alpha
    spot[..., 3] = np.maximum(spot[..., 3], part[..., 3])


def seed_bag(fruit):
    i = Icon(3)
    i.solid(i.outline(24, 29, lambda a: 15 + 2.4 * np.clip(np.sin(a), 0, 1) + 1.4 * np.abs(np.cos(a)) ** 3), (142, 112, 70), i.speckle(0.4, 100), 0.03)
    i.solid(i.oval(24, 10, 8.5, 4), (128, 100, 62), i.speckle(0.4), 0.02)
    i.line(16.5, 14, 31.5, 14, 2, (96, 40, 28))
    picture = i.picture()
    paste(picture, shrink(fruit, 25), 12, 18)
    return picture


# ---- vegetables ---------------------------------------------------------------
def spinach(i):
    for a, length in ((-2.45, 23), (-0.7, 23), (-2.05, 26), (-1.1, 26), (-1.57, 29)):
        i.line(24, 42, 24 + math.cos(a) * 12, 42 + math.sin(a) * 12, 2.2, (176, 198, 112))
        x, y = 24 + math.cos(a) * length * 0.62, 42 + math.sin(a) * length * 0.80
        i.solid(i.oval(x, y, 9.6, 6.4, a, 1.8), (84, 150, 54), i.speckle(0.18), 0.16)
        i.line(24 + math.cos(a) * 9, 42 + math.sin(a) * 9, x + math.cos(a) * 7, y + math.sin(a) * 7, 0.7, (170, 204, 112))
    i.line(18.5, 38, 29.5, 38, 2.6, (196, 158, 92))


def cabbage(i):
    for a in (2.75, 0.4, 2.1, 1.05):
        i.solid(i.oval(24 + math.cos(a) * 9, 28 + math.sin(a) * 6, 13, 10, a), (74, 134, 70), i.speckle(0.2), 0.08)
    i.solid(i.oval(24, 25, 15, 14), (160, 204, 108), i.speckle(0.14), 0.22)
    i.solid(i.oval(20, 23, 9.5, 12, 0.35), (186, 222, 132), i.speckle(0.1), 0.18)
    for x0, y0, x1, y1 in ((24, 38, 23, 14), (24, 37, 14, 19), (24, 37, 34, 18), (24, 38, 11, 27), (24, 38, 37, 27)):
        i.line(x0, y0, x1, y1, 0.8, (222, 238, 184))


def palay(i):
    for k in range(7):
        a = -2.35 + k * 0.26
        x, y = 24 + math.cos(a) * 24, 42 + math.sin(a) * 27
        i.line(24, 42, x, y, 1.5, (150, 150, 66))
        for j in range(7):
            t = 0.52 + 0.075 * j
            for side in (-1, 1):
                i.solid(i.oval(24 + (x - 24) * t + side * 1.5, 42 + (y - 42) * t, 2.5, 1.7, a + side * 0.5), (226, 180, 76), gloss=0.15)
    i.line(19, 36, 29, 36, 2.8, (140, 60, 36))


def talong(i):
    for x, t in ((16, 1.25), (31, 1.85)):
        i.solid(i.oval(x, 28, 15, 6.6, t, 1.9), (98, 44, 124), i.speckle(0.08), 0.65)
        cx, cy = x - math.cos(t) * 13, 28 - math.sin(t) * 13
        i.solid(i.oval(cx, cy, 5.6, 4.2), (92, 132, 58), gloss=0.1)
        i.line(cx, cy, cx - math.cos(t) * 6, cy - math.sin(t) * 6, 2, (84, 112, 50))


def sitaw(i):
    for k in range(6):
        x = 11 + k * 5
        for j in range(9):
            i.line(x + 2 * math.sin(j * 0.5 + k), 7 + j * 4, x + 2 * math.sin(j * 0.5 + 0.5 + k), 11 + j * 4, 3.4, (70, 104, 38))
            i.line(x + 2 * math.sin(j * 0.5 + k) - 0.5, 7 + j * 4, x + 2 * math.sin(j * 0.5 + 0.5 + k) - 0.5, 11 + j * 4, 2.0, (150, 196, 76) if k % 2 else (126, 174, 64))
    i.solid((np.abs(i.y - 22) < 2.4) & (i.x > 8) & (i.x < 41), (188, 148, 84), gloss=0.1)


def kalabasa(i):
    for x, rx in ((12, 8), (36, 8), (17, 9), (31, 9), (24, 9.5)):
        i.solid(i.oval(x, 29, rx, 13.5), (226, 138, 48), i.speckle(0.16), 0.22)
    i.line(24, 17, 27, 8, 4, (98, 112, 54))
    i.leaf(26, 12, 0.1, 13)


def gabi(i):
    for a in (-2.1, -1.57, -1.05):
        i.line(24, 20, 24 + math.cos(a) * 14, 20 + math.sin(a) * 14, 2.6, (150, 98, 112))
    i.solid(i.oval(24, 30, 12.5, 13), (142, 100, 68), i.speckle(0.35, 80), 0.06)
    for y, w in ((22, 9), (27, 11.6), (32, 12), (37, 9.6)):
        i.line(24 - w, y, 24 + w, y + 0.8, 1.1, (86, 58, 40))


def bawang(i):
    for x, y, r in ((16, 29, 10.5), (32, 31, 10)):
        i.solid(i.outline(x, y, lambda a: r + 9 * np.clip(-np.sin(a), 0, 1) ** 9), (236, 226, 210), i.speckle(0.06), 0.25)
        for d in (-0.5, 0, 0.5):
            i.line(x + d * 2, y - r * 1.3, x + d * r * 1.1, y + r * 0.75, 0.8, (186, 152, 172))


PICTURES.update(spinach=spinach, cabbage=cabbage, palay=palay, talong=talong, sitaw=sitaw,
                kalabasa=kalabasa, gabi=gabi, bawang=bawang)


def bright(picture):
    """Clear colors for small pictures, with a dark line round them."""
    out = finish(picture, exposure=1.22, saturation=1.10, contrast=0.90, palette=False).astype(np.float32)
    solid = out[..., 3] > 110
    ring = ndimage.binary_dilation(solid, np.ones((3, 3))) & ~solid
    out[ring] = (26, 16, 10, 235)
    return out.astype(np.uint8)


# ---- made things -------------------------------------------------------------
WOOD, IRON, PALE = (140, 102, 62), (122, 126, 128), (196, 178, 140)


def box(i, x0, y0, x1, y1, color, grain=0.2, gloss=0.05):
    mask = (i.x > x0) & (i.x < x1) & (i.y > y0) & (i.y < y1)
    i.solid(mask, color, i.speckle(grain), gloss, depth=3)


def planks_icon(i):
    for k in range(4):
        box(i, 7 + k * 1.5, 12 + k * 6.5, 40 + k * 0.6, 17.6 + k * 6.5, np.array(WOOD) * (0.85 + 0.1 * (k % 3)), 0.35)
        for n in range(3):
            i.line(10 + k * 1.5, 13.6 + k * 6.5 + n * 1.3, 38, 13.6 + k * 6.5 + n * 1.3, 0.35, (92, 64, 38))


def block_icon(i):
    i.solid((i.x > 8) & (i.x < 40) & (i.y > 14) & (i.y < 38), (122, 118, 108), i.speckle(0.4, 80), 0.02, 4)
    i.line(9, 21, 39, 21, 0.6, (158, 152, 138))


def ingot_icon(i):
    for x, y in ((14, 32), (31, 32), (22, 21)):
        poly = np.zeros(i.x.shape, np.uint8)
        cv2.fillPoly(poly, [np.array([(x - 9, y + 5), (x - 6, y - 4), (x + 6, y - 4), (x + 9, y + 5)], float).__mul__(S).astype(np.int32)], 1)
        i.solid(poly > 0, IRON, i.speckle(0.1), 0.35, 3)


def compost_icon(i):
    i.solid(i.outline(24, 33, lambda a: 14 - 5 * np.clip(np.sin(a), 0, 1)), (74, 52, 32), i.speckle(0.8, 90), 0)
    i.leaf(22, 22, -2.1, 11); i.leaf(24, 22, -1.0, 12)


def crate_icon(i):
    box(i, 8, 12, 40, 40, (108, 76, 46), 0.3)
    for y in (12, 21.5, 31):
        box(i, 7, y, 41, y + 8.4, WOOD, 0.35)
    for x in (7, 36):
        box(i, x, 11, x + 5, 41, (118, 84, 50), 0.3)


def stool_icon(i):
    for x in (13, 24, 34):
        i.line(24 + (x - 24) * 0.6, 20, x, 41, 3, (104, 74, 46))
    i.line(15, 33, 33, 33, 1.8, (92, 64, 40))
    i.solid(i.oval(24, 18, 14, 6), WOOD, i.speckle(0.3), 0.08)


def anito_icon(i):
    box(i, 14, 38, 34, 43, (96, 66, 40))
    i.solid(i.oval(24, 28, 8, 9), (132, 92, 56), i.speckle(0.25), 0.08)
    for s in (-1, 1):
        i.solid(i.oval(24 + s * 6, 36, 4, 5), (120, 82, 50), gloss=0.05)
        i.line(24 + s * 7, 24, 24 + s * 9, 31, 3, (120, 82, 50))
    i.solid(i.oval(24, 14, 7, 7.6), (140, 98, 60), i.speckle(0.2), 0.1)
    for s in (-1, 1):
        i.solid(i.oval(24 + s * 2.8, 13.6, 1.3, 1), (30, 20, 14), gloss=0)
    i.line(21, 18, 27, 18, 0.8, (50, 32, 20))


def bangka_icon(i):
    hull = i.oval(24, 27, 19, 9) & (i.y > 26)
    i.solid(hull, (124, 80, 48), i.speckle(0.2), 0.08)
    i.line(4, 34, 44, 34, 1.4, (176, 146, 86)); i.line(14, 27, 11, 34, 1, (150, 120, 70)); i.line(34, 27, 37, 34, 1, (150, 120, 70))
    i.line(24, 27, 24, 6, 1.2, (96, 68, 42))
    i.solid((i.x > 25) & (i.x < 25 + (i.y - 7) * 0.7) & (i.y < 24), (188, 164, 118), gloss=0.02)


def nails_icon(i):
    for k in range(7):
        a = -1.9 + k * 0.24
        x, y = 24 + (k - 3) * 2.2, 36 - abs(k - 3)
        i.line(x, y, x + math.cos(a) * 21, y + math.sin(a) * 21, 1.8, np.array(IRON) * (0.7 + 0.08 * k))
        i.solid(i.oval(x + math.cos(a) * 21, y + math.sin(a) * 21, 2.4, 1.8), IRON, gloss=0.3)


def lamp_icon(i):
    i.line(17, 12, 24, 5, 1.2, IRON); i.line(31, 12, 24, 5, 1.2, IRON)
    box(i, 15, 12, 33, 16, IRON, 0.1, 0.3); box(i, 14, 37, 34, 42, IRON, 0.1, 0.3)
    i.solid((i.x > 17) & (i.x < 31) & (i.y > 16) & (i.y < 37), (206, 132, 48), gloss=0.3)
    i.solid(i.oval(24, 28, 3, 6), (255, 220, 130), gloss=0.4)
    for x in (17, 24, 31):
        i.line(x, 15, x, 38, 1.2, np.array(IRON) * 0.7)


def bolo_icon(i):
    poly = np.zeros(i.x.shape, np.uint8)
    cv2.fillPoly(poly, [(np.array([(16, 29), (34, 6), (42, 7), (40, 15), (20, 33)], float) * S).astype(np.int32)], 1)
    i.solid(poly > 0, (150, 154, 154), i.speckle(0.08), 0.4, 3)
    i.line(18, 31, 8, 41, 4.6, (96, 62, 38)); i.line(15, 28, 21, 34, 2.4, IRON)


def cup(liquid, topping=None):
    def draw(i):
        poly = np.zeros(i.x.shape, np.uint8)
        cv2.fillPoly(poly, [(np.array([(12, 14), (36, 14), (32, 42), (16, 42)], float) * S).astype(np.int32)], 1)
        i.solid(poly > 0, (150, 116, 74), i.speckle(0.2), 0.12)
        i.solid(i.oval(24, 14, 12, 4.4), (110, 82, 50), gloss=0.05)
        i.solid(i.oval(24, 14.4, 10, 3.2), liquid, gloss=0.5)
        if topping:
            topping(i)
    return draw


def bowl(liquid, bits):
    def draw(i):
        i.solid(i.oval(24, 27, 18, 14) & (i.y > 24), (120, 76, 48), i.speckle(0.2), 0.12)
        i.solid(i.oval(24, 24, 18, 6.4), (96, 60, 38), gloss=0.05)
        i.solid(i.oval(24, 24, 16, 5.2), liquid, gloss=0.25)
        for n, color in enumerate(bits):
            a = n * 2.4
            i.solid(i.oval(24 + math.cos(a) * 9, 23.4 + math.sin(a) * 2.6, 3.4, 2.5), color, gloss=0.25)
    return draw


def jar_icon(i):
    i.solid((i.x > 12) & (i.x < 36) & (i.y > 14) & (i.y < 42), (212, 138, 42), i.speckle(0.2), 0.45, 5)
    box(i, 13, 7, 35, 14, (176, 146, 92), 0.3)
    i.line(13, 14.5, 35, 14.5, 1.2, (110, 40, 28))


def skewer_icon(i):
    i.line(8, 42, 42, 6, 1.4, (186, 156, 100))
    for k in range(3):
        i.solid(i.oval(16 + k * 8.4, 33 - k * 9, 7.6, 4.6, -0.85 + 1.4), (172, 104, 40), i.speckle(0.3), 0.5)


def potion(color, large=False, star=False):
    def draw(i):
        r = 14 if large else 11.5
        cy = 42 - r
        i.solid((np.abs(i.x - 24) < 4) & (i.y > 9) & (i.y < cy), (150, 160, 158), gloss=0.2, depth=3)
        i.solid(i.oval(24, cy, r, r), (132, 142, 142), gloss=0.2)
        i.solid(i.oval(24, cy + 0.6, r - 1.8, r - 1.8) & (i.y > cy - r * 0.45), color, i.speckle(0.12), 0.6)
        box(i, 19, 4, 29, 10, (150, 116, 72), 0.3)
        i.line(18.6, 12, 29.4, 12, 1.6, (176, 134, 60) if star else (92, 66, 40))
    return draw


def wine(color):
    """A stoppered gourd of clay with a band in the color of the wine."""
    def draw(i):
        i.solid((np.abs(i.x - 24) < 4.4) & (i.y > 9) & (i.y < 22), (150, 92, 60), gloss=0.2, depth=4)
        i.solid(i.oval(24, 30, 14.5, 13), (164, 102, 66), i.speckle(0.16), 0.35)
        band = i.oval(24, 30, 14.5, 13) & (np.abs(i.y - 30 - 0.01 * (i.x - 24) ** 2) < 4.6)
        i.solid(band, color, i.speckle(0.08), 0.4, 9)
        box(i, 20, 4, 28, 10, (186, 156, 104), 0.3)
        i.line(19, 13, 29, 13, 1.8, (120, 40, 30))
    return draw


def strips_icon(i):
    for k in range(6):
        i.solid(i.oval(13 + k * 4.4, 25 + 3 * (k % 2), 13, 4.4, 1.25 + 0.1 * (k % 3), 2.4), (232, 148, 46), i.speckle(0.3, 90), 0.2)


def eggs(i):
    for x, y, c in ((17, 30, (226, 190, 150)), (31, 31, (240, 222, 196)), (24, 20, (214, 170, 126))):
        i.solid(i.outline(x, y, lambda a: 9.5 + 2.2 * np.clip(-np.sin(a), 0, 1) ** 2), c, i.speckle(0.07), 0.5)


def feed_sack(i):
    i.solid(i.oval(24, 30, 15, 13), (176, 142, 92), i.speckle(0.18, 60), 0.08)
    i.solid(i.oval(24, 17, 10.5, 4), (118, 90, 54), gloss=0.05)
    i.solid(i.oval(24, 16, 9, 4.4), (224, 178, 82), i.speckle(0.4, 90), 0.1)
    i.line(15, 21, 33, 21, 2, (120, 44, 32))


def torta(i):
    i.solid(i.oval(24, 27, 20, 14), (120, 82, 54), gloss=0.2)
    i.solid(i.oval(24, 25, 16.5, 10), (232, 182, 72), i.speckle(0.28, 70), 0.3)
    for x, y in ((16, 24), (25, 21), (31, 26), (22, 29)):
        i.solid(i.oval(x, y, 3.4, 1.9, 0.4), (112, 62, 104), gloss=0.2)


GOODS = {
    "egg": eggs, "patuka": feed_sack, "torta": torta,
    "ubas_wine": wine((112, 40, 84)), "duhat_wine": wine((74, 48, 126)), "mango_wine": wine((230, 158, 46)),
    "lambanog": wine((206, 216, 206)), "tapuy": wine((226, 206, 150)), "dried_mango": strips_icon,
    "pinakbet": bowl((122, 92, 48), ((110, 52, 128), (226, 138, 48), (126, 168, 62), (236, 222, 190), (150, 190, 72))),
    "sinangag": bowl((226, 206, 158), ((240, 228, 196), (214, 172, 92), (236, 220, 180), (196, 150, 74), (120, 160, 70))),
    "planks": planks_icon, "stone_block": block_icon, "iron_ingot": ingot_icon,
    "compost": compost_icon, "wooden_crate": crate_icon, "stool": stool_icon,
    "carved_anito": anito_icon, "toy_bangka": bangka_icon, "nails": nails_icon,
    "iron_lamp": lamp_icon, "bolo_knife": bolo_icon,
    "kalamansi_juice": cup((206, 176, 60)), "buko_juice": cup((206, 204, 184)),
    "mango_jam": jar_icon, "banana_cue": skewer_icon,
    "sinigang": bowl((166, 112, 58), ((98, 118, 56), (182, 78, 50), (196, 178, 140), (92, 110, 52))),
    "fruit_salad": bowl((206, 190, 150), ((214, 126, 40), (206, 168, 60), (176, 52, 44), (110, 132, 60), (214, 150, 60))),
    "healing_potion": potion((176, 40, 32)), "mana_potion": potion((44, 88, 158)),
    "greater_healing_potion": potion((196, 40, 30), True, True),
    "greater_mana_potion": potion((40, 92, 184), True, True),
    "elixir": potion((206, 158, 48), True, True),
}


def make_all():
    """Yield (file name, finished picture) for assets/items."""
    from_catalog = __import__("obj.items.catalog", fromlist=["CROPS"]).CROPS
    # Small pictures keep their own colors: the shared palette has no purple.
    icon = dict(saturation=0.92, contrast=1.0, palette=False)
    for n, key in enumerate(from_catalog):
        i = Icon(n + 20)
        PICTURES[key](i)
        fruit = i.picture()
        yield f"assets/items/{key}.png", bright(fruit)
        yield f"assets/items/{key}_seeds.png", bright(seed_bag(fruit))
    for n, (name, draw) in enumerate(GOODS.items()):
        i = Icon(n)
        draw(i)
        yield f"assets/items/{name}.png", finish(i.picture(), **icon)
