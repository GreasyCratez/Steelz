"""sheet.py - a contact sheet of out/<kind>_*.png:  python sheet.py hero 4 [numbers]"""
import sys
from pathlib import Path
from PIL import Image
here = Path(__file__).resolve().parent
kind, cols, only = sys.argv[1], int(sys.argv[2]), [int(a) for a in sys.argv[3:]]
f = [p for p in sorted((here / "out").glob(kind + "_*.png")) if not only or int(p.stem.split("_")[1]) in only]
im = [Image.open(p).convert("RGB") for p in f]
w = 1600 // cols; h = int(w * im[0].height / im[0].width)
s = Image.new("RGB", (w * cols, h * -(-len(im) // cols)))
for k, i in enumerate(im):
    s.paste(i.resize((w, h), Image.LANCZOS), (k % cols * w, k // cols * h))
s.save(here / "out/sheet.png")
