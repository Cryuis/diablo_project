"""Draw everything the player can place, from each side it can face."""

import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image

from common import finish
import plants
from obj.items.placeables import EVERYTHING, MODELS

FLAMES = 4


def draw(render, folder, model, turn):
    """One picture as RGBA, and the pixel on the center of its first tile."""
    spec, raw = MODELS[model], Path(folder) / "o.raw"
    subprocess.run([str(render), str(spec.number), "0", str(spec.size), str(spec.height),
                    str(raw), str(spec.margin), str(turn)], check=True)
    width, height, left, up = np.fromfile(raw, np.int32, 4)
    a = np.fromfile(raw, np.float32, offset=16).reshape(height, width, 4)
    a[..., :3] *= 1.12
    y, x = np.mgrid[0:height, 0:width]
    # Fade the ground shadow out before the edge of the picture cuts it off.
    edge = np.clip(np.minimum(np.minimum(x, width - 1 - x), np.minimum(y, height - 1 - y)) / 10, 0, 1)
    a[..., 3] = np.where(a[..., :3].max(2) < 4, a[..., 3] * edge, a[..., 3])
    return np.clip(a, 0, 255), (int(left), int(up))


def make_all(render, folder):
    """Yield (file name, picture); the last is the table of anchors."""
    anchors = {}
    for model, turn in sorted({shape for item in EVERYTHING.values() for shape in item.shapes}):
        picture, (left, up) = draw(render, folder, model, turn)
        if model == "torch":
            pictures = [plants.flame(picture, frame, None) for frame in range(FLAMES)]
            look = dict(saturation=1.0, contrast=1.0, dither=4)
        else:
            pictures, look = [picture], dict(exposure=0.95, saturation=0.72, contrast=0.98, dither=5)
        done = [finish(p, **look) for p in pictures]
        solid = np.max([p[..., 3] for p in done], 0) > 4
        rows, columns = np.nonzero(solid.any(1))[0], np.nonzero(solid.any(0))[0]
        y0, x0 = rows[0], columns[0]
        for frame, p in enumerate(done):
            name = f"{model}_{turn}" + (f"_{frame}" if len(done) > 1 else "")
            yield f"{name}.png", p[y0 : rows[-1] + 1, x0 : columns[-1] + 1]
        anchors[f"{model}_{turn}"] = [int(left - x0), int(up - y0)]
    yield "anchors.json", json.dumps(anchors, indent=1) + "\n"
