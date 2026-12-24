"""sz_skin.py - the skin of Steelz: the live parts on top of the rendered panels (from the family's gz_skin.py).

    python tools/sz_skin.py build/params.json skins --preview docs/skin-preview

Needs only Pillow + NumPy; the 3D pictures in tools/chassis/ were rendered once (sz_render.py, gear/, sz_pictures.py) and are
checked in. PLAY: the neck of the chosen guitar, as many strings as its tuning has, the bar that slides over them, two XY pads (one
moves the bar, one picks) and thirteen pedals and levers. GUITAR: sixteen pictures to choose from. PEDALS: a card for every pedal.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

here = Path(__file__).resolve().parent
sdk = Path(os.getenv("MPC_SDK", here.parents[2]))
sys.path.insert(0, str(sdk / "tools"))
from gen_ui import (  # noqa: E402
    Obj, obj, entry, component_definition as comp, action, button_data, hit_button, HIT_IMAGE,
    knob_filmstrip_data, overlay_component, knob_overlay_data, menu_overlay_data, dump_json,
)
import sz_geom as G  # noqa: E402
import sz_paint  # noqa: E402  # prints the Greasy.wtf mark with gc_mark
gz_paint = sz_paint                                                # the name gz_keybar.py, a shared file, looks for
import panel  # noqa: E402
import tunings  # noqa: E402
import guitars  # noqa: E402
from knob_indent_line import indent_line_strip  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("params", type=Path)
ap.add_argument("out", type=Path)
ap.add_argument("--preview", type=Path, required=True)
ap.add_argument("--pages", nargs="*", help="only draw the previews of these pages (tools/look_at.py)")
args = ap.parse_args()
for path in (args.out, args.preview):
    path.mkdir(parents=True, exist_ok=True)

P = json.loads(args.params.read_text(encoding="utf-8"))["params"]
assert len(P) == len(panel.params) and all(p["name"] == q[1] for p, q in zip(P, panel.params)), "tools/panel.py and %s disagree" % args.params
ID, T, CHASSIS = panel.ID, panel.THEME, Path(G.CHASSIS)
PTR = json.loads((CHASSIS / "pointer.json").read_text(encoding="utf-8"))
KNOB, FRAMES, SIZES = 72, 101, (28, 25, 22)
WARM, FOCUS = T["warm"], T["focus"]

# ---- what the previews show where the engine writes while it plays: E9, pedals A and B down at the seventh fret: E major -----------------
SHOW = {}
T0 = tunings.TUNINGS[int(round(P[ID["tuning"]]["default"] * (len(tunings.TUNINGS) - 1)))]
CARDS, USE = tunings.cards()
FRET = 7
SHOW[ID["barx"]] = (40 + 742 * (1 - 2 ** (-FRET / 12.0))) / 596.0
_low = T0["notes"][::-1]
for _k, _n in enumerate(_low):
    _n += FRET + sum(T0["changes"][b].get(len(_low) - _k, 0) for b in ("P1", "P2"))
    _on = _k + 1 in ((1, 3, 5, 6, 7, 8) if len(_low) == 10 else (1, 2, 3, 4, 5))
    SHOW[ID["w%d" % (_k + 1)]] = (2 * panel.SWING + 1 + _k % 4 if _on else 0) / (panel.SWING * panel.ZONES - 1.0)
    SHOW[ID["i%d" % (_k + 1)]] = float(_on)
    SHOW[ID["u%d" % (_k + 1)]] = (_n % 12 if _on else 12) / 12.0
SHOW.update({ID["p1"]: 1.0, ID["o1"]: 1.0, ID["o2"]: 1.0, ID["stepnow"]: 6 / 16.0, ID["movenow"]: 6 / 16.0, ID["songnow"]: 2 / 8.0, ID["glow"]: 4 / 7.0})


STEEL_NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "Bb", "B"]      # as steel players spell them


def handle(i): return "Parameter %d" % i
def rect(*v): return " ".join(str(int(round(x))) for x in v)
def argb(c): return "ff%02x%02x%02x" % tuple(c[:3])
def norm(i): return SHOW.get(i, P[i]["default"])
def ttf(size): return sz_paint.font(size * 0.72, "bold", 1)


assets = {HIT_IMAGE: Image.new("RGBA", (8, 8), (0, 0, 0, 0))}
defs = {"knob overlay": overlay_component("KnobOverlay", knob_overlay_data(False), "ff1a1c1c")}
tabs, links, touch = [], [], []
ACTS = [action("Mouse Down", "Q-Link", "Data", ""), action("Double Click", "Show Overlay", "Data", "knob overlay"),
        action("Enter Pressed", "Show Overlay", "Data", "knob overlay")]


def asset(name, make):
    if name not in assets:
        assets[name] = make()
        assert assets[name].height <= 12000, (name, assets[name].size)
    return name


def frame_of(name, frames, v):
    im = assets[name]
    h = im.height // frames
    f = min(frames - 1, max(0, int(round(v * (frames - 1)))))
    return im.crop((0, f * h, im.width, (f + 1) * h)).convert("RGBA")


def value_label(col, size, just="left"):
    return obj(("version", 1), ("textStyle", obj(
        ("version", 1), ("font", obj(("version", 1), ("name", "Titillium Web"), ("style", "SemiBold"), ("height", float(size)))),
        ("colour", argb(col)), ("justification", just + " verticallyCentred"), ("case", "Original"))), ("type", "Value"), ("handleName", "Data"))


def when(*conditions):
    """[(parameter id, value, how many)] -> the handles that show a thing only while all of them hold."""
    return ["IndexedEnabling/%d/%d/%s" % (v, n, handle(ID[i])) for i, v, n in conditions]


def shown(conditions):
    return all(int(round(norm(ID[i]) * (n - 1))) == v for i, v, n in conditions)


def picture(name, file, frames, i, x, y, only=(), wide=0):
    """A film strip that shows a parameter; it takes no touch of its own. The MPC stretches a strip to its box: wide is the box."""
    im = assets[file]
    data = Obj([("version", 2), ("imageType", "FilmStrip"), ("colour", "0"), ("image", file), ("numFrames", frames), ("handleName", "Data")])
    kids.append(entry(name, "Image", data, rect(x, y, wide or im.width, im.height // frames), "No", "Hide" if only else "Show", "Always", remap=[("Data", handle(i))],
                      invalidating=when(*only) or None))
    if shown(only):
        im = frame_of(file, frames, norm(i))
        fg.alpha_composite(im.resize((wide, im.height), Image.BILINEAR) if wide else im, (int(round(x)), int(round(y))))


def still(name, file, x, y, only=()):
    """A picture that never changes, there only while the conditions hold."""
    im = assets[file]
    data = obj(("version", 2), ("imageType", "Regular"), ("colour", "0"), ("image", file))
    kids.append(entry(name, "Image", data, rect(x, y, im.width, im.height), "No", "Hide" if only else "Show", "Always", remap=[("Data", handle(0))], invalidating=when(*only) or None))
    if shown(only):
        fg.alpha_composite(im.convert("RGBA"), (int(round(x)), int(round(y))))


def words(name, i, x, y, w, h, size, col, just="left"):
    """A live value as plain text."""
    kids.append(entry(name, "Label", value_label(col, size, just), rect(x, y, w, h), "No", "Show", "Always", remap=[("Data", handle(i))]))
    s = P[i]["display"]
    for c in panel.params[i][7] or [s]:
        assert ttf(size).getlength(c) <= w, "%s too wide for %s" % (c, name)
    ax = x + w / 2.0 if just != "left" else x
    ImageDraw.Draw(fg).text((ax, y + h / 2.0), s, font=ttf(size), fill=col, anchor="mm" if just != "left" else "lm")


def pointer_strip():
    c = KNOB / 2.0
    return indent_line_strip(KNOB, FRAMES, (c, c + PTR["dy"]), (PTR["rx"], 0), (0, -PTR["ry"]), sweep=G.SWEEP, rho=(0.16, 0.95), width=0.19, depth=1.0,
                             paint=T["pointer"])


def widest(i):
    """Every text this read-out can show, as far as it is known here."""
    par = panel.params[i]
    return max([P[i]["display"]] + list(par[7] or []), key=ttf(28).getlength)


def cell(i, q):
    """One knob with its live value: the whole cell selects its Q-Link column, the knob's own box turns it."""
    x0, y0, x1, y1 = q
    w, h, p = x1 - x0, y1 - y0, G.parts(q)
    kx, ky = p["knob"]
    a, b, c, e = p["window"]
    room = c - a - 13
    size = next((s for s in SIZES if ttf(s).getlength(widest(i)) <= room), None)
    assert size, "value too wide: %s (%d of %d)" % (widest(i), ttf(22).getlength(widest(i)), room)
    file = asset("pointer.png", pointer_strip)
    key = "cell %d %d" % (w, size)
    if key not in defs:
        defs[key] = comp(ACTS, [
            entry("focus", "Focus", obj(("version", 1), ("backgroundColour", "14ffffff"), ("outlineColour", argb(FOCUS)), ("backgroundInset", 1.0),
                                        ("outlineThickness", 2.0)), rect(0, 0, w, h), "No", "Show", "WhenFocussed"),
            entry("knob", "Knob", knob_filmstrip_data(file, FRAMES), rect(kx - x0 - KNOB / 2, ky - y0 - KNOB / 2, KNOB, KNOB), "No", "Show", "Always"),
            entry("value", "Label", value_label(WARM, size), rect(a - x0 + 9, b - y0, room, e - b), "No", "Show", "Always")], "00000000")
    kids.append(entry(P[i]["name"], key, obj(("version", 1), ("handleName", "Data")), rect(x0, y0, w, h), "Yes", "Hide", "Always", remap=[("Data", handle(i))]))
    touch.append((len(tabs), P[i]["name"], x0, y0, w, h))
    ImageDraw.Draw(fg).text((a + 9, (b + e) / 2.0), P[i]["display"], font=ttf(size), fill=WARM, anchor="lm")
    fg.alpha_composite(frame_of(file, FRAMES, norm(i)), (int(kx - KNOB / 2), int(ky - KNOB / 2)))


# ---- keys -----------------------------------------------------------------------------------------------------------------
def key_images(page, box, pic, kind):
    """The key off and on, cut from the page's plate and its lit twin; alike keys share one pair."""
    x, y, w, h = box
    base = "%s_%s_%s" % (page.lower(), pic, kind)
    cut = lambda im: lambda: im.crop((x, y, x + w, y + h)).convert("RGB")
    if pic == "rest":                                            # a rest is chosen too, but it should not shout
        return asset(base + ".png", cut(bg)), asset(base + "_on.png", lambda: Image.blend(cut(bg)(), cut(lit)(), 0.30))
    return asset(base + ".png", cut(bg)), asset(base + "_on.png", cut(lit))


def keys(page):
    for name, (box, pic, kind, pid, number, group) in G.keys(page).items():
        x, y, w, h = box
        i = ID[pid]
        if kind in ("pedal", "lever"):
            foot(page, name, box, int(pid[1:]))
            continue
        off, on = key_images(page, box, pic, kind)
        down = norm(i) > 0.5 if group == 1 else int(round(norm(i) * (group - 1))) == number
        if down:
            fg.paste(assets[on], (x, y))
        k = 1 if group == 1 else number
        if kind == "pad":                                        # the chord's name is drawn over the key, so an unseen key on top takes the touch
            kids.append(entry(name + " key", "Button", button_data(on, off, k, group), rect(x, y, w, h), "No", "Show", "Always", remap=[("Data", handle(i))]))
            c = pid[1:]
            words(name + " root", ID["c%sr" % c], x + 8, y + 22, w - 16, 60, 60, T["pad_ink"], "horizontallyCentred")
            words(name + " type", ID["c%st" % c], x + 8, y + 76, w - 16, 34, 29, T["pad_ink"], "horizontallyCentred")
            kids.append(hit_button(name, k, group, rect(x, y, w, h), remap=[("Data", handle(i))]))
        else:
            kids.append(entry(name, "Button", button_data(on, off, k, group), rect(x, y, w, h), "No", "Show", "Always", remap=[("Data", handle(i))]))
        touch.append((len(tabs), P[i]["name"], x, y, w, h))


# ---- pedals and levers: the picture follows the lamp (a foot of the player's own counts too), an unseen key on top takes the touch ---------------
def foot(page, name, box, k):
    x, y, w, h = box
    cut = lambda im: im.crop((x, y, x + w, y + h)).convert("RGB")

    def pair():
        out = Image.new("RGB", (w, 2 * h))
        out.paste(cut(bg), (0, 0))
        out.paste(cut(lit), (0, h))
        return out
    picture(name, asset("%s_%s.png" % (page.lower(), name), pair), 2, ID["o%d" % k], x, y)
    veil = asset("veil_%d.png" % w, lambda: Image.new("RGBA", (w, h), (12, 10, 12, 176)))
    still(name + " idle", veil, x, y, [("k%d" % k, 0, panel.CARDS)])
    kids.append(hit_button("hold " + name, 1, 1, rect(x, y, w, h), remap=[("Data", handle(ID["f%d" % k]))]))
    touch.append((len(tabs), P[ID["f%d" % k]]["name"], x, y, w, h))


# ---- PLAY: the neck, its strings, the bar ----------------------------------------------------------------------------------------------------
GAUGES = [(5.2, True), (4.4, True), (3.6, True), (2.9, False), (2.4, False)]                # low to high
WOUND, PLAIN = (206, 200, 190), (226, 228, 232)
PLACE = lambda f: 742 * (1 - 2 ** (-f / 12.0))                                              # fret -> pixels from the nut


def string_strip(gauge, wound):
    """A string in ZONES x SWING states: still, or swinging between the bar (about where the zone is) and the bridge."""
    w, h, q = G.STRING_W // 2, G.STRING_H, 3                         # half as wide as it is shown, to save memory
    tint = np.array(WOUND if wound else PLAIN, np.float32)
    yy = (np.arange(h * q) + 0.5)[:, None] / q - h / 2.0 + 1.5
    xx = np.arange(w * 2)[None, :] + 0.5
    out = Image.new("RGBA", (w, h * panel.SWING * panel.ZONES))
    for f in range(panel.SWING * panel.ZONES):
        zone, swing = divmod(f, panel.SWING)
        node = 0.0 if zone == 0 else PLACE(3.4 * (zone + .5))
        u = np.clip((xx - node) / (742.0 - node), 0, 1)
        amp = 11.5 * (swing / (panel.SWING - 1.0)) ** 0.9 * np.sin(np.pi * u) ** 0.8
        spread = gauge / 2.0 + amp
        v = yy / spread
        body = np.clip((spread - np.abs(yy)) * q * 0.8, 0, 1)
        thin = gauge / 2.0 / spread                                  # the same metal over a wider place
        edge = 1.0 / np.sqrt(np.clip(1 - np.clip(v, -.985, .985) ** 2, 0.03, 1))      # it lingers where it turns round
        alpha = body * np.clip(np.where(amp < 0.3, 1.0, thin * 0.95 * edge + 0.10), 0, 1)
        light = 0.46 + 0.70 * np.exp(-((yy + gauge * 0.16) / (gauge * 0.24)) ** 2) - 0.25 * np.clip(yy / gauge, 0, 1)
        light = np.where(amp < 0.3, light, 0.80 + 0.12 * edge)
        if wound:
            light = light * (0.88 + 0.16 * np.sin((xx + yy * 0.5) * math.tau / 5.0))
        rgb = np.clip(tint[None, None] * light[..., None], 0, 255)
        sh = np.exp(-np.clip(np.abs(yy - 7.0) - spread * 0.6, 0, None) ** 2 / 5.0) * 0.46 * np.clip(1.25 - amp / 13.5, .35, 1)
        a = alpha + sh * (1 - alpha)
        c = np.where(a[..., None] > 1e-4, rgb * alpha[..., None] / np.maximum(a, 1e-4)[..., None], 0)
        im = Image.fromarray(np.dstack([c, np.broadcast_to(a, c.shape[:2]) * 255]).astype(np.uint8), "RGBA").resize((w, h), Image.BOX)
        out.paste(im, (0, f * h))
    return out


def over_strip():
    """What lies above the strings (magnets, covers, hand rests), cut out of the pictures of the necks."""
    where = json.loads((CHASSIS / "over.json").read_text())
    x0 = OVER_X
    w, h = G.STAGE[2] - G.STAGE[0] - x0, G.STAGE[3] - G.STAGE[1]
    out = Image.new("RGBA", (w, h * guitars.LOOKS), (0, 0, 0, 0))
    for k in range(guitars.LOOKS):
        im = Image.open(CHASSIS / ("stage_%02d.png" % k)).convert("RGBA")
        for a, b in where[str(k)]:
            top = 24 if k in (2, 9) else 0                           # a hand rest ends before the edge of the picture
            piece = im.crop((a, top, b, h - top))
            out.paste(piece, (a - x0, k * h + top))
    return out


OVER_X = 620


def tag_strip(live):
    """The twelve note names, and nothing."""
    w, h, q = G.TAG_W, G.TAG_H, 4
    out = Image.new("RGBA", (w, h * 13), (0, 0, 0, 0))
    for k, n in enumerate(STEEL_NOTES):
        im = Image.new("RGBA", (w * q, h * q), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((q, q, (w - 1) * q, (h - 1) * q), 6 * q, fill=T["key_on"] + (255,) if live else (16, 13, 16, 226), outline=(255, 214, 210, 255) if live else (128, 122, 128, 255), width=q)
        d.text((w * q / 2, h * q / 2 - q), n, font=sz_paint.font(22, "semi", q), fill=(255, 246, 240) if live else T["ink"], anchor="mm")
        out.paste(im.resize((w, h), Image.LANCZOS), (0, k * h))
    return out


def bar_image(material, tilt):
    im = Image.open(CHASSIS / ("bar_%02d.png" % (5 * material + tilt))).convert("RGBA")
    a = im.getchannel("A")
    if panel.BARMATS[material] == "Glass":
        a = a.point(lambda v: int(v * .66))
        im.putalpha(a)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh = Image.new("L", im.size, 0)
    sh.paste(a, (9, 5))
    out.putalpha(sh.filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * .62)))
    out.alpha_composite(im)
    return out


def finger_picks():
    """The picking hand: a plectrum of ruby celluloid."""
    q, n = 4, 88
    pts = []
    for k in range(120):
        a = k * math.tau / 120
        r = 30.0 * (1 + 0.17 * math.cos(3 * (a - math.pi / 2)))
        pts.append(((n / 2 + r * math.cos(a)) * q, (n / 2 - 1 + r * math.sin(a)) * q))
    im = Image.new("RGBA", (n * q, n * q), (0, 0, 0, 0))
    sh = Image.new("L", im.size, 0)
    ImageDraw.Draw(sh).polygon([(x + 4 * q, y + 7 * q) for x, y in pts], fill=150)
    im.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(4 * q)))
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    yy, xx = np.mgrid[0:n * q, 0:n * q] / float(n * q)
    blot = np.clip(sz_paint.noise(np.random.default_rng(8), n * q, n * q, 74, 100) * 2.2 + 0.4, 0, 1)
    c = np.array(T["pick"][0], np.float32) * (1 - blot[..., None]) + np.array(T["pick"][1], np.float32) * blot[..., None]
    c = c * (1.22 - 0.5 * yy[..., None]) + 60 * np.exp(-(((xx - .40) / .14) ** 2 + ((yy - .33) / .09) ** 2))[..., None]
    im.paste(Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)), (0, 0), m)
    return im.resize((n, n), Image.LANCZOS)


def pad(name, file, box, px, py, only=(), live=True):
    a, b, c, e = box
    kids.append(entry(name, "XYPad", obj(("version", 1), ("xPositionHandle", handle(ID[px])), ("yPositionHandle", handle(ID[py])), ("image", file)),
                      rect(a, b, c - a, e - b), "No", "Hide" if only else "Show", "Always", invalidating=when(*only) or None))
    if live:
        touch.append((len(tabs), name, a, b, c - a, e - b))
    if shown(only) and file != HIT_IMAGE:
        im = assets[file]
        at = (int(a + norm(ID[px]) * (c - a) - im.width / 2), int(b + (1 - norm(ID[py])) * (e - b) - im.height / 2))
        sheet = Image.new("RGBA", fg.size, (0, 0, 0, 0))
        sheet.paste(im, at)
        clip = Image.new("RGBA", fg.size, (0, 0, 0, 0))
        clip.paste(sheet.crop(box), box[:2])
        fg.alpha_composite(clip)


def play_stage():
    x0, y0 = G.STAGE[:2]
    picture("neck", asset("stage.png", frames_of("stage", guitars.LOOKS, (848, 400))), guitars.LOOKS, ID["look"], x0, y0)
    for g, (gauge, wound) in enumerate(GAUGES):
        asset("string_%d.png" % g, lambda: string_strip(gauge, wound))
    spots = [(c, n, k) for c, n in enumerate(G.COUNTS) for k in range(n, 0, -1)]
    for c, n, k in spots:
        g = int(round((k - 1) / (n - 1.0) * (len(GAUGES) - 1)))
        picture("string %d of %d" % (k, n), "string_%d.png" % g, panel.SWING * panel.ZONES, ID["w%d" % k], x0 + G.NUT, G.string_y(n, k) - G.STRING_H / 2, [("count", c, 4)], G.STRING_W)
    picture("covers", asset("covers.png", over_strip), guitars.LOOKS, ID["look"], x0 + OVER_X, y0)
    asset("notes.png", lambda: tag_strip(False))
    asset("notes_on.png", lambda: tag_strip(True))
    for c, n, k in spots:
        for what, file in (("e", "notes.png"), ("u", "notes_on.png")):
            picture("%s %d of %d" % ({"e": "open", "u": "sounds"}[what], k, n), file, 13, ID["%s%d" % (what, k)], x0 + 2, G.string_y(n, k) - G.TAG_H / 2, [("count", c, 4)])
    for m in range(len(panel.BARMATS)):
        for t in range(5):
            file = asset("bar_%d%d.png" % (m, t), lambda: bar_image(m, t))
            pad("bar %s %d" % (panel.BARMATS[m], t), file, G.BAR_TOUCH, "barx", "bary", [("barmat", m, len(panel.BARMATS)), ("tilt", t, 5)], live=False)
    pad("move the bar", HIT_IMAGE, G.BAR_TOUCH, "neckx", "necky")
    pad("pick here", asset("plectrum.png", finger_picks), G.PICK_TOUCH, "platex", "plate")


# ---- GUITAR and PEDALS ---------------------------------------------------------------------------------------------------------------------------
def heroes():
    """The sixteen portraits with their names, one under the other."""
    w, h = G.HERO[2] - G.HERO[0], G.HERO[3] - G.HERO[1]
    out = Image.new("RGB", (w, h * len(guitars.G)))
    yy = np.linspace(0, 1, h)[:, None]
    shade = 1 - .72 * np.clip((yy - .70) / .22, 0, 1) ** 1.4
    for k, g in enumerate(guitars.G):
        im = np.asarray(Image.open(CHASSIS / ("hero_%02d.png" % k)).convert("RGB"), np.float32) * shade[..., None]
        im = Image.fromarray(im.astype(np.uint8))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((24, h - 82, 30, h - 24), 3, fill=T["accent"])
        d.text((44, h - 66), g[1], font=sz_paint.font(38, "black", 1), fill=T["ink"], anchor="lm")
        d.text((44, h - 33), g[2], font=sz_paint.font(24, "medium", 1), fill=T["warm"], anchor="lm")
        assert 44 + sz_paint.font(38, "black", 1).getlength(g[1]) < w - 20 and 44 + sz_paint.font(24, "medium", 1).getlength(g[2]) < w - 20, g[1]
        out.paste(im, (0, k * h))
    return out


def guitar_page():
    n = len(guitars.G)
    picture("portrait", asset("guitars.png", heroes), n, ID["guitar"], G.HERO[0], G.HERO[1])
    for k in range(n):
        x, y, w, h = G.THUMB_X + G.THUMB_DX * (k % 2), G.THUMB_Y + G.THUMB_DY * (k // 2), G.THUMB_W, G.THUMB_H
        im = Image.open(CHASSIS / ("small_%02d.png" % k)).convert("RGB")

        def face(on):
            out = Image.fromarray(np.clip(np.asarray(im, np.float32) * (1.12 if on else .80), 0, 255).astype(np.uint8))
            if on:
                d = ImageDraw.Draw(out)
                for r, c in ((0, T["accent"]), (1, T["accent"]), (2, T["accent"]), (3, (255, 214, 206))):
                    d.rectangle((r, r, w - 1 - r, h - 1 - r), outline=c)
            return out
        off, on = asset("pick_%02d.png" % k, lambda: face(False)), asset("pick_%02d_on.png" % k, lambda: face(True))
        kids.append(entry("choose " + guitars.NAMES[k], "Button", button_data(on, off, k, n), rect(x, y, w, h), "No", "Show", "Always", remap=[("Data", handle(ID["guitar"]))]))
        fg.paste(assets[on if int(round(norm(ID["guitar"]) * (n - 1))) == k else off], (x, y))
        touch.append((len(tabs), "choose " + guitars.NAMES[k], x, y, w, h))


def card_strip(w, h, most, size=22):
    """What a pedal does: its name, then every note it bends and where to. Card 0: nothing on this pedal."""
    q = 3
    out = Image.new("RGB", (w, h * panel.CARDS), (12, 10, 12))
    f = sz_paint.font(size, "semi", q)
    name = lambda n: STEEL_NOTES[tunings.NOTE.index(n)]
    for k, card in enumerate(CARDS):
        im = Image.new("RGB", (w * q, h * q), (12, 10, 12))
        d = ImageDraw.Draw(im)
        if card is None:
            d.line([(w / 2 - 8) * q, h / 2 * q, (w / 2 + 8) * q, h / 2 * q], fill=(92, 86, 92), width=2 * q)
        else:
            title, pairs, _ = card
            d.rectangle((0, 0, w * q, 25 * q), fill=(120, 8, 22))
            d.text((w * q / 2, 12.5 * q), title, font=f, fill=(255, 240, 234), anchor="mm")
            for r, (a, b) in enumerate(pairs[:most]):
                y = (26 + (h - 26) * (r + .5) / max(2, min(most, len(pairs)))) * q
                up = tunings.NOTE.index(b) - tunings.NOTE.index(a)
                up = up - 12 if up > 6 else up + 12 if up < -6 else up
                c = T["warm"]
                d.text((w * q * .30, y), name(a), font=f, fill=T["soft"], anchor="mm")
                d.text((w * q * .72, y), name(b), font=f, fill=c, anchor="mm")
                x, r_ = w * q * .51, 5.5 * q
                d.polygon([(x - r_, y + r_ * .7), (x + r_, y + r_ * .7), (x, y - r_)] if up > 0 else [(x - r_, y - r_ * .7), (x + r_, y - r_ * .7), (x, y + r_)], fill=T["accent"])
        out.paste(im.resize((w, h), Image.LANCZOS), (0, k * h))
    return out


def pedal_page():
    for k in range(13):
        x, y = G.card_at(k)
        picture("card %d" % (k + 1), "cards.png", panel.CARDS, ID["k%d" % (k + 1)], x, y)
    dot = asset("dot.png", dots)
    for k in range(1, 13):
        x, y, w, h = G.list_at(k)
        picture("in chord %d" % k, dot, 2, ID["i%d" % k], x + w / 2 - 9, y + 6)
        picture("open %d" % k, "big.png", 13, ID["e%d" % k], x + 3, y + 28)
        picture("sounds %d" % k, "big_on.png", 13, ID["u%d" % k], x + 3, y + 65)


def dots():
    q = 4
    out = Image.new("RGBA", (18, 36), (0, 0, 0, 0))
    for f in (0, 1):
        im = Image.new("RGBA", (18 * q, 18 * q), (0, 0, 0, 0))
        ImageDraw.Draw(im).ellipse((4 * q, 4 * q, 14 * q, 14 * q), fill=T["accent"] + (255,) if f else (70, 62, 68, 255))
        out.paste(im.resize((18, 18), Image.LANCZOS), (0, 18 * f))
    return out


def big_strip(live):
    w, h, q = 46, 34, 4
    out = Image.new("RGBA", (w, h * 13), (0, 0, 0, 0))
    for k, n in enumerate(STEEL_NOTES):
        im = Image.new("RGBA", (w * q, h * q), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        if live:
            d.rounded_rectangle((q, q, (w - 1) * q, (h - 1) * q), 7 * q, fill=T["key_on"] + (255,))
        d.text((w * q / 2, h * q / 2 - q), n, font=sz_paint.font(27 if live else 24, "semi", q), fill=(255, 246, 240) if live else T["soft"], anchor="mm")
        out.paste(im.resize((w, h), Image.LANCZOS), (0, k * h))
    return out


# ---- the running light, the pictures of amps, cabinets and bodies ------------------------------------------------------------
def light_strip(n, w):
    h, q = G.HEAD_H, 3
    out = Image.new("RGBA", (n * w, h * (n + 1)), (0, 0, 0, 0))
    for f in range(n + 1):
        im = Image.new("RGBA", (n * w * q, h * q), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for k in range(n):
            on = k == f - 1
            cx = (k + .5) * w * q
            half = (w * .5 - 7) * q
            d.rounded_rectangle((cx - half, 4.5 * q, cx + half, (h - 4.5) * q), 2.5 * q, fill=T["key_on"] + (255,) if on else (84, 78, 84, 255))
            if on:
                d.rounded_rectangle((cx - half - 4 * q, 1.5 * q, cx + half + 4 * q, (h - 1.5) * q), 5 * q, outline=T["key_on"] + (110,), width=2 * q)
        out.paste(im.resize((n * w, h), Image.LANCZOS), (0, f * h))
    return out


def glow_strip():
    w, h = 390, G.HEAD_PART
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    g = np.exp(-(((xx - w / 2) / 150) ** 2 + ((yy - h * .55) / 60) ** 2))
    out = Image.new("RGBA", (w, h * 8), (0, 0, 0, 0))
    for f in range(8):
        a = np.clip(g * 74 * (f / 7.0) ** 1.2, 0, 255)
        out.paste(Image.fromarray(np.dstack([np.full_like(g, 255), np.full_like(g, 132), np.full_like(g, 44), a]).astype(np.uint8), "RGBA"), (0, f * h))
    return out


def frames_of(kind, n, size):
    """tools/chassis/<kind>_00.png ... one under the other."""
    def stack():
        out = Image.new("RGB", (size[0], size[1] * n))
        for k in range(n):
            im = Image.open(CHASSIS / ("%s_%02d.png" % (kind, k))).convert("RGB")
            assert im.size == size, (kind, k, im.size)
            out.paste(im, (0, size[1] * k))
        return out
    return stack


def scene(page):
    x, y = G.SCENE[:2]
    for pid, file, n, dy, h in panel.SCENE_PARAM.get(page, []):
        kind = file.split(".")[0]
        picture(kind, asset(file, frames_of(kind, n, (390, h))), n, ID[pid], x, y + dy)
        if kind == "heads" and "glow" in ID:
            picture("glow", asset("glow.png", glow_strip), 8, ID["glow"], x, y + dy)


# ---- page plumbing ---------------------------------------------------------------------------------------------------------
def qmap(groups):
    q = {13 + c - 4 * r: v for c, col in enumerate(groups) for r, v in enumerate(col)}
    return Obj(("Q-Link %d" % n, q.get(n, -1)) for n in range(1, 17))


def build_page(name):
    global bg, fg, kids, lit
    bg = Image.open(CHASSIS / ("plate_%s.png" % name.lower())).convert("RGBA")
    assert bg.size == (G.W, G.H)
    if G.keys(name):
        lit = Image.open(CHASSIS / ("plate_%s_on.png" % name.lower())).convert("RGBA")
    fg, kids = Image.new("RGBA", bg.size, (0, 0, 0, 0)), []
    keys(name)
    if name == "PLAY":
        play_stage()
        import gz_keybar
        gz_keybar.place(globals())
    if name == "GUITAR":
        guitar_page()
    if name == "PEDALS":
        asset("cards.png", lambda: card_strip(G.CARD_W, G.CARD_H, 4))
        asset("big.png", lambda: big_strip(False))
        asset("big_on.png", lambda: big_strip(True))
        pedal_page()
    if name in ("STRUM", "PICK", "MOVES"):
        picture("light", asset("light16.png", lambda: light_strip(16, G.STEP_W)), 17, ID["movenow" if name == "MOVES" else "stepnow"], G.GRID_X, G.HEAD_Y)
    if name == "MOVES":
        asset("moves.png", lambda: card_strip(G.MINI_W, G.MINI_H, 2))
        for r in range(5):
            picture("move %d" % (r + 1), "moves.png", panel.CARDS, ID["r%d" % (r + 1)], 47, G.ROWS_Y + 83 * r + 2)
    if name == "SONG":
        picture("light", asset("light8.png", lambda: light_strip(8, G.SONG_W)), 9, ID["songnow"], G.SONG_X, G.HEAD_Y)
        for r in range(8):
            y = G.ROWS_Y + 62 * r + 8
            words("row %d root" % (r + 1), ID["c%dr" % (r + 1)], 58, y, 44, 44, 34, T["ink"])
            words("row %d type" % (r + 1), ID["c%dt" % (r + 1)], 102, y + 2, 84, 42, 26, T["soft"])
    scene(name)
    groups, boxes = [], []
    for _, (fx0, _, fx1, _), col in G.columns(name):
        for i, q in col:
            cell(i, q)
        groups.append([i for i, _ in col])
        boxes.append(rect(fx0 + 3, G.ROW0 - 3, fx1 - fx0 - 6, G.PITCH * (len(col) - 1) + G.CELL_H + 6))
    if name == "PLAY" and not groups:                              # no knob on the page, but the Q-Links go on doing what KNOBS shows
        groups = [ids for _, ids in panel.pages["KNOBS"]]
    num = len(tabs)
    tab, fn, sub = panel.TABS[num]
    file = "page_%d.png" % num
    assets[file] = bg.convert("RGB")
    tabs.append(obj(("version", 1), ("tabName", tab), ("fnKeyIndex", fn), ("fnKeySubIndex", sub),
                    ("componentDefinition", comp([], kids, argb(T["panel"]), bg_image=file)), ("qlinkBoundsData", boxes)))
    links.append(obj(("Tab", fn + 1), ("SubTab", sub + 1), ("Bank Direction", "Column"), ("Q-Links", qmap(groups))))
    im = bg.copy()
    im.alpha_composite(fg)
    im.convert("RGB").save(args.preview / ("%d-%s.png" % (num + 1, name)))
    return im


for name in G.PAGES:
    if args.pages and name not in args.pages:
        tabs.append(None)
    else:
        build_page(name)
if args.pages:
    sys.exit()

# ---- checks ---------------------------------------------------------------------------------------------------------------
for a in range(len(touch)):
    for b in range(a + 1, len(touch)):
        ta, na, ax, ay, aw, ah = touch[a]
        tb, nb, bx, by, bw, bh = touch[b]
        if ta == tb and ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
            sys.exit("touch areas overlap on page %d: %s / %s" % (ta + 1, na, nb))
placed = {n for _, n, *_ in touch} | {"Strings Across", "Strings Along", "Bar Along", "Bar Shake"}
missing = [p[1] for p in panel.params[:panel.SOUND] if p[1] not in placed]
assert not missing, "not on any page: %s" % missing

total = 0
with ThreadPoolExecutor(6) as pool:
    list(pool.map(lambda a: a[1].save(args.out / a[0], optimize=True), assets.items()))
for name, im in assets.items():
    if not name.startswith("page_"):
        total += im.width * im.height * 4
print("skin: %d images, film strips and pictures unpack to %.1f MB (pages %.1f MB)" % (len(assets), total / 1e6, len(tabs) * G.W * G.H * 4 / 1e6))

strings = [obj(("key", handle(p["index"])), ("value", p["choices"])) for p in P if p["choices"] and panel.params[p["index"]][6] == "choice"]
info = obj(("version", 1), ("type", "CompleteDescription"))
tui = obj(("version", 1), ("componentDefinitions", obj(("version", 2), ("importFiles", []),
                                                       ("localComponentDefinitions", [obj(("key", k), ("value", v)) for k, v in defs.items()]))),
          ("replacementStrings", strings), ("info", info), ("tabs", tabs))
q = obj(("version", 4), ("info", info), ("Screen Mode Q-Links", obj(("version", 4), ("map", links))),
        ("Program Mode Q-Links", qmap([[ID[k] for k in col] for col in panel.PROGRAM_KNOBS])))
for fn, data in (("TUI", obj(("pageData", tui))), ("Q-Links", q)):
    (args.out / (fn + ".json")).write_text(dump_json(data) + "\n", encoding="utf-8")
