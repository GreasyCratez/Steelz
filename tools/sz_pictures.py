"""sz_pictures.py - takes the renders of gear/ into chassis/: scaled to their place on the screen, graded a little.

    sh gear/run.sh hero; sh gear/run.sh small; sh gear/run.sh stage; python tools/sz_pictures.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import guitars  # noqa: E402
import sz_geom as G  # noqa: E402

OUT, TO = HERE / "gear/out", HERE / "chassis"
SIZES = {"hero": (640, 500, 16), "small": (G.THUMB_W, G.THUMB_H, 16), "stage": (848, 400, guitars.LOOKS)}
if __name__ == "__main__":
    for kind, (w, h, n) in SIZES.items():
        for k in range(n):
            im = Image.open(OUT / ("%s_%02d.png" % (kind, k))).convert("RGB").resize((w, h), Image.LANCZOS)
            if kind == "stage":                                        # AgX lifts the blacks: put them back
                a = np.asarray(im, np.float32) / 255
                a = np.clip((a - .055) / .945, 0, 1)
                a = a * (1 - .30 * (1 - a) ** 2)                        # and a little depth below the middle
                g = a.mean(-1, keepdims=True)
                im = Image.fromarray((np.clip(g + (a - g) * 1.14, 0, 1) * 255 + .5).astype(np.uint8))
            im.save(TO / ("%s_%02d.png" % (kind, k)), optimize=True)
    for m in range(6):                                                 # a positive slant puts the high strings (the top) at a lower fret: it leans left
        for t in range(5):
            im = Image.open(OUT / ("bar_%02d.png" % (5 * m + 4 - t))).convert("RGBA").resize((130, 396), Image.LANCZOS)
            im.save(TO / ("bar_%02d.png" % (5 * m + t)), optimize=True)
    im = Image.open(OUT / "small_13.png").convert("RGB")               # the picture on the Sounds tile
    h = im.width * 110 // 270
    im.crop((0, (im.height - h) // 2, im.width, (im.height - h) // 2 + h)).resize((540, 220), Image.LANCZOS).save(TO / "tile.png")
    (TO / "over.json").write_text((OUT / "over.json").read_text())
    print("pictures: %d" % sum(n for _, _, n in SIZES.values()), json.loads((TO / "over.json").read_text()))
