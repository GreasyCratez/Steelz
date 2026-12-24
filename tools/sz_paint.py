"""sz_paint.py - the print on the panel and on its keys, one picture per page (3 x screen pixels).

    python tools/sz_paint.py          writes tools/chassis/print_<page>.png and keys_<page>_off/on.png

The Greasy.wtf mark (gc_mark.stamp, never the name in a font) and the plugin's wordmark in the header, a thin frame with
a title tab round every Q-Link column, scale marks round every knob, names, notes. Colours come from panel.THEME.
Original lettering and drawings; no maker's marks but our own.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gc_mark  # noqa: E402
import sz_geom as G  # noqa: E402
import panel  # noqa: E402

S = 3
T = panel.THEME
OUT = G.CHASSIS
BOARD = None                                                             # the black of the fretboards, drawn once in main
FRETS = [G.ROW0 + G.PITCH * k - 2.5 for k in (1, 2, 3)]                     # in the middle between two knobs


def font(size, kind="semi", s=S):
    name = {"semi": "BarlowSemiCondensed-SemiBold.ttf", "medium": "BarlowSemiCondensed-Medium.ttf",
            "black": "TitilliumWeb-Black.ttf", "bold": "TitilliumWeb-Bold.ttf"}[kind]
    return ImageFont.truetype(os.path.join(HERE, "fonts", name), int(round(size * s)))


def width(s, size, track=0.0, kind="semi"):
    f = font(size, kind)
    return sum(f.getlength(c) for c in s) / S + track * (len(s) - 1) if track else f.getlength(s) / S


def ink(im, box, fill):
    return fill


def text(d, x, y, s, size, fill, anchor="lm", track=0.0, kind="semi"):
    f = font(size, kind)
    if hasattr(d, "_image"):
        w = width(s, size, track, kind)
        left = x - (w / 2 if anchor[0] == "m" else w if anchor[0] == "r" else 0)
        fill = ink(d._image, (left, y - size * .4, left + max(w, 1), y + size * .4), fill)
    if not track:
        d.text((x * S, y * S), s, font=f, fill=fill, anchor=anchor)
        return f.getlength(s) / S
    w = width(s, size, track, kind)
    cx = x - w / 2.0 if anchor[0] == "m" else x - w if anchor[0] == "r" else x
    for c in s:
        d.text((cx * S, y * S), c, font=f, fill=fill, anchor="l" + anchor[1])
        cx += f.getlength(c) / S + track
    return w


def wrap(s, size, room, track, kind):
    lines, line = [], ""
    for word in s.split():
        t = (line + " " + word).strip()
        if line and width(t, size, track, kind) > room:
            lines.append(line)
            line = word
        else:
            line = t
    return lines + [line]


def frame(d, box, title, frets=None):
    """A fretboard let into the wood, bound in aluminium. frets: its place in the row, for a column of knobs; a fret stands between two knobs."""
    x0, y0, x1, y1 = box
    q = [int(v * S) for v in box]
    mask = Image.new("L", (q[2] - q[0], q[3] - q[1]), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, mask.width - 1, mask.height - 1], radius=9 * S, fill=255)
    d._image.paste(BOARD.crop(q), q[:2], mask)
    if frets is not None:
        for k in range(3):
            y, x = FRETS[k], (x0 + x1) / 2.0
            d.line([(x0 + 2) * S, y * S, (x1 - 2) * S, y * S], fill=T["fret"], width=int(1.7 * S))
            kind = ("spade", "diamond", "club", "heart")[(k + frets) % 4]
            suit(d, kind, x, y, 13, T["panel"])
            suit(d, kind, x, y, 9.8, T["inlay"][(k + frets) % 2])
    d.rounded_rectangle(q, radius=9 * S, outline=T["frame"], width=int(2.2 * S))
    w = width(title, 19, 1.8)
    assert x0 + w + 30 < x1, "tab too wide: " + title
    d.rounded_rectangle([x0 * S, y0 * S, (x0 + w + 30) * S, (y0 + G.TAB_H) * S], radius=9 * S, fill=T["tab"])
    d.rectangle([x0 * S, (y0 + 12) * S, (x0 + 12) * S, (y0 + G.TAB_H) * S], fill=T["tab"])
    d.rectangle([(x0 + w + 18) * S, y0 * S, (x0 + w + 30) * S, (y0 + 12) * S], fill=T["tab"])
    text(d, x0 + 15, y0 + G.TAB_H / 2.0 - 0.5, title, 19, T["tabtext"], "lm", 1.8)


def scale(d, x, y, bipolar, steps=0):
    r = G.KNOB[0] * G.PPU
    n = steps if 2 <= steps <= 12 else 11
    for i in range(n):
        a = math.radians(-G.SWEEP / 2.0 + G.SWEEP * i / (n - 1))
        major = i in (0, n - 1) or (n % 2 == 1 and i == n // 2) or 2 <= steps <= 12
        centre = bipolar and n % 2 == 1 and i == n // 2
        p = [(x + q * math.sin(a), y - q * math.cos(a)) for q in (r + 5, r + (13.5 if centre else 12 if major else 9.5))]
        d.line([(p[0][0] * S, p[0][1] * S), (p[1][0] * S, p[1][1] * S)], fill=T["accent"] if centre else T["ink"] if major else T["soft"],
               width=int((3.4 if centre else 2.2 if major else 1.5) * S))


def noise(rng, h, w, dh, dw):
    return np.asarray(Image.fromarray((rng.random((h // dh + 2, w // dw + 2)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255 - 0.5


def wood(w, h, seed=12, along=0):
    """Rosewood, as the body of a pedal steel: straight grain in dark and red-brown streaks, fine pores. along: 0 across the panel, 1 up the cheeks."""
    if along:
        return wood(h, w, seed).transpose(Image.ROTATE_90)
    rng = np.random.default_rng(seed)
    yy = np.arange(h, dtype=np.float32)[:, None] / S
    bend = 9 * noise(rng, h, w, 260, 1500) + 3 * noise(rng, h, w, 120, 620)             # the grain wanders a little, never in rings
    line = rng.random(4096).astype(np.float32)
    def streak(step, off):
        v = (yy + bend + 40) / step + off
        i = np.floor(v).astype(int)
        f = v - i
        f = f * f * (3 - 2 * f)
        return line[i % 4096] * (1 - f) + line[(i + 1) % 4096] * f - 0.5
    v = 0.95 * streak(15.0, 7) + 0.75 * streak(5.2, 300) + 0.42 * streak(1.7, 900) + 0.5 * noise(rng, h, w, 40, 1100)
    v = np.clip(v / 1.9 + 0.46, 0, 1)
    pores = np.clip(noise(rng, h, w, 2, 90) - 0.27, 0, 1) * 4
    lo, mid, hi = (np.array(c, np.float32) for c in T["wood"])
    t = v[..., None]
    im = np.where(t < 0.5, lo + (mid - lo) * t * 2, mid + (hi - mid) * (t * 2 - 1)) * (1 - 0.45 * np.clip(pores, 0, 1))[..., None]
    return Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))


def ebony(w, h, seed=3):
    """The fretboards: black, with a breath of grain."""
    rng = np.random.default_rng(seed)
    v = 3.0 * noise(rng, h, w, 420, 7) + 2.4 * noise(rng, h, w, 600, 21)
    return Image.fromarray(np.clip(np.array(T["panel"], np.float32)[None, None] + v[..., None], 0, 255).astype(np.uint8))


def suit(d, kind, cx, cy, r, c):
    """The card suits that mark the frets of many steels."""
    def poly(pts):
        d.polygon([((cx + x * r) * S, (cy + y * r) * S) for x, y in pts], fill=c)
    def disc(x, y, q):
        d.ellipse([(cx + (x - q) * r) * S, (cy + (y - q) * r) * S, (cx + (x + q) * r) * S, (cy + (y + q) * r) * S], fill=c)
    heart = [(0.0625 * 16 * math.sin(t) ** 3, -0.0625 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in (k * math.tau / 72 for k in range(72))]
    foot = [(-.07, .1), (.07, .1), (.13, .75), (.42, 1.05), (-.42, 1.05), (-.13, .75)]
    if kind == "diamond":
        poly([(0, -1.15), (.8, 0), (0, 1.15), (-.8, 0)])
    elif kind == "heart":
        poly(heart)
    elif kind == "spade":
        poly([(x * .95, -y * .9 - .15) for x, y in heart])
        poly(foot)
    else:
        for x, y in ((0, -.55), (-.52, .2), (.52, .2)):
            disc(x, y, .47)
        poly([(-.2, -.3), (.2, -.3), (.2, .3), (-.2, .3)])
        poly(foot)


def pearl(w, h, colour, seed=5):
    """Mother-of-pearl celluloid, polished: a broad soft shimmer."""
    rng = np.random.default_rng(seed)
    v = 9 * noise(rng, h, w, 90, 150) + 5 * noise(rng, h, w, 34, 60)
    im = np.array(colour, np.float32)[None, None] + v[..., None] * np.array([1, 1, .95], np.float32) + (7 * noise(rng, h, w, 80, 110))[..., None] * np.array([.8, -.2, .7], np.float32)
    return Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))


def header(im, d, page):
    gc_mark.stamp(im, 64 * S, int((G.HEADER_Y - 100 / gc_mark.ASPECT / 2) * S), 100 * S, ink(im, (64, 14, 164, 50), T["ink"]))
    x = 182 + text(d, 182, G.HEADER_Y - 1, panel.NAME.upper(), 31, T["ink"], "lm", 5.5, "black") + 20
    if page == "PLAY" and any(p[0] == "keymode" for p in panel.params):      # the KEYS buttons stand here (gz_keybar.py, drawn by the skin)
        import gz_keybar
        at = gz_keybar.label_x()
        assert at - text(d, at, G.HEADER_Y, "KEYS", 22, T["ink"], "rm", 1.6) > x - 14, "no room for KEYS"
        end = gz_keybar.layout()[0]
    else:
        d.line([x * S, (G.HEADER_Y - 14) * S, x * S, (G.HEADER_Y + 14) * S], fill=ink(im, (x - 4, 18, x + 4, 46), T["soft"]), width=int(1.4 * S))
        end = x + 20 + text(d, x + 20, G.HEADER_Y, panel.SUBTITLE[page], 22, T["soft"], "lm", 0.4, "medium")
    w = text(d, G.W - 74, G.HEADER_Y, page, 22, T["ink"], "rm", 3.2)
    # a small steel bar before the page's name
    cx, cy = G.W - 74 - w - 26, G.HEADER_Y
    assert end < cx - 24, "header text collides on " + page
    d.rounded_rectangle([(cx - 16) * S, (cy - 6) * S, (cx + 12) * S, (cy + 6) * S], radius=6 * S, fill=T["accent"])
    d.rounded_rectangle([(cx - 11) * S, (cy - 3.4) * S, (cx + 6) * S, (cy - 1.2) * S], radius=S, fill=(255, 176, 176))
    d.line([44 * S, 57 * S, (G.W - 44) * S, 57 * S], fill=T["rule"], width=int(1.2 * S))


# ---- the pictures on keys ------------------------------------------------------------------------------------------------
def icon(d, kind, cx, cy, c, big=1.0):
    q = lambda *v: [(cx + a * big) * S if i % 2 == 0 else (cy + a * big) * S for i, a in enumerate(v)]
    w = int(3.4 * S * big)
    if kind == "rest":
        d.rounded_rectangle(q(-6, -1.7, 6, 1.7), radius=S, fill=c)
    elif kind in ("down", "up"):
        s = 1 if kind == "down" else -1
        d.line(q(0, -14 * s, 0, 8 * s), fill=c, width=w)
        d.polygon(q(-9, 3 * s, 9, 3 * s, 0, 16 * s), fill=c)
    elif kind == "chuck":
        d.line(q(-9, -10, 9, 10), fill=c, width=w)
        d.line(q(-9, 10, 9, -10), fill=c, width=w)
    elif kind == "bass":
        d.ellipse(q(-10, -10, 10, 10), fill=c)
    elif kind == "pinch":
        for k in (-1, 0, 1):
            d.ellipse(q(-4.6, k * 12 - 4.6, 4.6, k * 12 + 4.6), fill=c)
    elif kind == "press":                            # a foot going down on a pedal
        d.line(q(0, -20, 0, 2), fill=c, width=w)
        d.polygon(q(-9, -3, 9, -3, 0, 9), fill=c)
        d.rounded_rectangle(q(-13, 14, 13, 19), radius=2 * S, fill=c)
    elif kind == "dip":                              # the bar rolls down and back
        d.line([v * S for k in range(25) for v in (cx + (-15 + 1.25 * k) * big, cy + (-7 + 15 * math.exp(-((k - 12) / 5.0) ** 2)) * big)], fill=c, width=w, joint="curve")
    elif kind == "accent":
        d.line(q(-9, -9, 9, 0, -9, 9), fill=c, width=w, joint="curve")
    elif kind.startswith("pick"):                    # a plectrum, larger for the low strings (6)
        k = int(kind[4:])
        r = 6.5 + 1.3 * k
        pts = []
        for n in range(48):
            a = n * math.tau / 48
            rr = r * (1 + 0.17 * math.cos(3 * (a - math.pi / 2)))
            pts += [rr * math.cos(a), rr * math.sin(a)]
        d.polygon(q(*pts), fill=c)
    elif kind.startswith("num"):
        text(d, cx, cy, kind[3:], 25 * big, c, "mm", 0, "bold")


def arrow(d, cx, cy, way, c, r=9):
    q = {"left": [(-r, 0), (r * .7, -r), (r * .7, r)], "right": [(r, 0), (-r * .7, -r), (-r * .7, r)], "vee": [(0, -r), (r, r * .7), (-r, r * .7)]}[way]
    d.polygon([((cx + a) * S, (cy + b) * S) for a, b in q], fill=c)


def keys_print(page, on):
    im = Image.new("RGB", (G.W * S, G.H * S), T["key_a"])
    look = {} if on else {k: pearl(G.W * S, G.H * S, T["key_" + k]) for k in ("a", "b")}
    d = ImageDraw.Draw(im)
    for box, pic, kind, *_ in G.keys(page).values():
        if kind in ("pedal", "lever"):                                 # aluminium: only its number is printed
            foot(d, box, pic, kind, on)
            continue
        x0, y0, x1, y1 = G.cap(box)
        q = [int(v * S) for v in (x0 - 3, y0 - 3, x1 + 3, y1 + 6)]
        if on:
            d.rectangle(q, fill=T["key_pad_on" if kind == "pad" else "key_on"])
        else:
            im.paste(look["b" if kind == "b" else "a"].crop(q), q[:2])
        ink = T["key_on_ink"] if on else T["key_ink"]
        if kind == "pad":
            text(d, x0 + 17, y0 + 20, pic[3:], 25, T["pad_ink"] if on else T["key_soft"], "mm", 0, "bold")
        else:
            icon(d, pic, (x0 + x1) / 2.0, (y0 + y1) / 2.0, ink if on or pic != "rest" else T["key_soft"], 1.0)
    im.save(os.path.join(OUT, "keys_%s_%s.png" % (page.lower(), "on" if on else "off")))


def foot(d, box, pic, kind, on):
    x, y, w, h = box
    d.rectangle([x * S, y * S, (x + w) * S, (y + h) * S], fill=(196, 198, 204) if not on else (236, 226, 226))
    cx, cy, c = x + w / 2.0, G.foot_label(box, kind), (176, 6, 26) if on else (34, 30, 34)
    if kind == "pedal":
        text(d, cx, cy, pic, 27, c, "mm", 0, "bold")
    else:
        arrow(d, cx, cy, pic, c, 10)


def paint(page, base):
    im = base.copy()
    d = ImageDraw.Draw(im)
    header(im, d, page)
    for k, (caption, box, _) in enumerate(G.columns(page)):
        frame(d, box, caption, k)
    if page == "PLAY" and G.keys(page):
        frame(d, G.CHORD_FRAME, "CHORDS")
        frame(d, G.PLAY_FRAME, "SLIDE THE BAR, PICK THE STRINGS, WORK THE PEDALS")
    if page == "GUITAR":
        frame(d, G.GRID_FRAME, "PICK A GUITAR")
    if page == "PEDALS":
        frame(d, G.GRID_FRAME, "PEDALS AND KNEE LEVERS")
        x = G.CARD_X + G.CARD_DX
        for a, b, words in ((0, 3, "LEFT KNEE"), (3, 5, "RIGHT KNEE")):
            x0, x1 = G.CARD_X + G.CARD_DX * a, G.CARD_X + G.CARD_DX * b - 6
            half = width(words, 22, 1.4) / 2 + 10
            for p, q in ((x0 + 4, (x0 + x1) / 2 - half), ((x0 + x1) / 2 + half, x1 - 4)):
                d.line([p * S, 607 * S, q * S, 607 * S], fill=T["frame"], width=int(1.5 * S))
            text(d, (x0 + x1) / 2, 606, words, 22, T["ink"], "mm", 1.4)
        text(d, (G.LIST[0] + G.LIST[2]) / 2, G.LIST[1] + 8, "THE STRINGS, LOW TO HIGH", 22, T["ink"], "mm", 1.0)
    if page == "STRUM":
        frame(d, G.GRID_FRAME, "THE RIGHT HAND")
        for r, s in enumerate(["REST", "SWEEP", "BACK", "CHOP", "BASS", "PINCH"]):
            text(d, G.GRID_X - 12, G.ROWS_Y + 70 * r + 34, s, 22, T["ink"], "rm", 1.0)
        text(d, G.GRID_X - 12, G.ROWS_Y + 430 + 34, "ACCENT", 22, T["ink"], "rm", 1.0)
    if page == "PICK":
        frame(d, G.GRID_FRAME, "THE PICKS")
        for r, s in enumerate(["HIGH", "5TH", "4TH", "3RD", "2ND", "LOW"]):
            text(d, G.GRID_X - 12, G.ROWS_Y + 83 * r + 40, s, 22, T["ink"], "rm", 1.0)
    if page == "MOVES":
        frame(d, G.GRID_FRAME, "FEET AND KNEES IN TIME")
        text(d, G.GRID_X - 12, G.ROWS_Y + 83 * 5 + 40, "DIP", 22, T["ink"], "rm", 1.0)
    if page == "SONG":
        frame(d, G.GRID_FRAME, "WHICH CHORD, WHEN")
    if G.has_scene(page):
        title, lines = panel.SCENES[page]
        frame(d, G.LEFT_FRAME, title)
        for k, line in enumerate(lines):
            assert 62 + text(d, 62, 575 + 26 * k, line, 22, T["soft"], "lm", 0.2, "medium") < G.LEFT_FRAME[2] - 8, line
    for i, cell, name in G.cells(page):
        p = G.parts(cell)
        par = panel.params[i]
        steps = len(par[7]) if par[6] == "choice" else par[4] - par[3] + 1 if par[6] == "int" else 0
        scale(d, p["knob"][0], p["knob"][1], par[3] == -par[4], steps)
        assert p["name"][0] + text(d, p["name"][0], p["name"][1], name, 22, T["ink"], "lm", 1.4) <= cell[2] + 1, "name too wide: " + name
    im.save(os.path.join(OUT, "print_%s.png" % page.lower()))
    if G.keys(page):
        keys_print(page, False)
        keys_print(page, True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    BOARD = ebony(G.W * S, G.H * S)
    base = wood(G.W * S, G.H * S)
    wood(G.W * S, G.H * S, 31, 1).save(os.path.join(OUT, "print_cheek.png"))
    for page in G.PAGES:
        paint(page, base)
    print("print: %d pages" % len(G.PAGES))
