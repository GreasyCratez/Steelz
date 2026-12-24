"""steels.py - the sixteen steel guitars of Steelz, modelled in Blender with our own workshop (gear3d/kit.py of the handbook).

Every neck is built lying flat towards the viewer, head up: x right (the low string on the left), z along the strings with the
bridge at 0, y towards the viewer negative, the deck at y = 0. One unit is 10 cm; sizes are those of real instruments of each kind, every shape is generic: no maker's outline, no name.
Consoles and pedal steels take such necks and stand them on a cabinet with legs (standing()).
"""
import math
import os
import sys
from pathlib import Path

HAND = Path(os.environ.get("GC_HANDBOOK", Path(__file__).resolve().parents[4] / "plugins/GreasyCratez-Handbook")).resolve()
sys.path.insert(0, str(HAND / "shared/gear3d"))
from kit import *  # noqa: E402,F401,F403
import guitars as GT  # noqa: E402
from outlines import spline  # noqa: E402

LEGS = []                                                              # what a small picture leaves out


def mirror(half):
    return half + [(-x, z) for x, z in reversed(half)]


def bend(P, n=7):
    """A smooth line through the points, open at both ends."""
    Q = [P[0]] + list(P) + [P[-1]]
    out = []
    for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]):
        for k in range(n):
            t = k / n
            out.append(tuple(.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3) for i in (0, 1)))
    return out + [P[-1]]


def pearloid(name="Pearloid", base=(214, 210, 202), dark=(150, 150, 156)):
    """Mother of toilet seat: swirling flakes under gloss."""
    if name in MATS:
        return MATS[name]
    m = MATS[name] = bpy.data.materials.new(name)
    m.use_nodes = True
    N = Nodes(m)
    w = N.add("TexCoord").outputs["Object"]
    warp = N.add("TexNoise", {"Vector": w, "Scale": 2.4, "Detail": 3.0}).outputs["Color"]
    v = N.add("VectorMath", {0: w, 1: warp}, operation="ADD").outputs[0]
    cell = N.add("TexVoronoi", {"Vector": v, "Scale": 5.5 if name == "Pearloid" else 9.0})
    s = N.add("SeparateColor", {0: cell.outputs["Color"]}).outputs[0]
    f = N.add("MapRange", {0: s, 1: 0.0, 2: 1.0, 3: .0, 4: 1.0}).outputs[0]
    N.put(N.p.inputs["Base Color"], N.mix(f, rgb(dark), rgb(base)))
    N.put(N.p.inputs["Roughness"], N.math("MULTIPLY_ADD", f, .18, .12))
    N.p.inputs["Metallic"].default_value = .25
    N.p.inputs["Coat Weight"].default_value = 1.0
    N.p.inputs["Coat Roughness"].default_value = .03
    return m


def paint(name, colour, rough=.16, **kw):
    return enamel(name, colour, rough, 1.0, **kw)


def figured(name, tint, kind="flame", axis="z", size=2.6, **kw):
    return wood(kind, axis, .16, 1.0, size=size, tint=tint, **kw)


ALU = lambda: brushed("alu", (206, 208, 212), .22, .0003)
POL = lambda: mat("Polished alu", (222, 224, 228), .10, 1.0, smudge=.10)
PEARL = lambda: mat("Pearl", (232, 228, 214), .16, coat=1.0, noise=.14)
BLACK = lambda: paint("piano black", (9, 8, 9), .12)
INK = lambda: plastic("board black", (12, 11, 12), .42)
MARK = lambda: plastic("mark pearl", (236, 232, 222), .22, .5)
CREAM = lambda: plastic("binding", (234, 216, 172), .3, .4)

at = lambda nut, f: nut * 2 ** (-f / 12)                               # the bridge is at 0


def spots(face, nut, w, frets=24, kind="dot", m=None, only=(3, 5, 7, 9, 12, 15, 17, 19, 21, 24)):
    m = m or PEARL()
    for f in only:
        if f > frets:
            continue
        z, r = at(nut, f), min(.075, w * .22, (at(nut, f - 1) - at(nut, f)) * .36)
        xs = (-w * .5, w * .5) if f in (12, 24) else (0,)
        for x in xs:
            if kind == "dot":
                turn([(r * .7, .001), (0, .0015)], m, (x, face, z), seg=40, name="Inlay")
            elif kind == "diamond":
                prism([[(x, z - r * 1.4), (x + r, z), (x, z + r * 1.4), (x - r, z)]], face - .002, face + .01, m, .001, "Inlay")
            elif kind == "atom":
                turn([(r * .34, .001), (0, .0015)], m, (x, face, z), seg=32, name="Inlay")
                for a in range(3):
                    ring = [(x + math.cos(q) * r * 1.5 * math.cos(a * math.pi / 3) - math.sin(q) * r * .42 * math.sin(a * math.pi / 3), face - .001,
                             z + math.cos(q) * r * 1.5 * math.sin(a * math.pi / 3) + math.sin(q) * r * .42 * math.cos(a * math.pi / 3)) for q in np.linspace(0, TAU, 40)[:-1]]
                    tube(ring, .0045, m, smooth=False, cyclic=True, name="Orbit")
            elif kind == "arrow":
                prism([[(x, z + r * 1.5), (x + r * 1.05, z - r * .2), (x + r * .4, z - r * .2), (x + r * .4, z - r * 1.4), (x - r * .4, z - r * 1.4), (x - r * .4, z - r * .2), (x - r * 1.05, z - r * .2)]], face - .002, face + .01, m, .001, "Inlay")


def board(nut, w0, w1, y, m, line=None, frets=24, thick=.05, inlay="dot", pearl=None, over=.06, raised=False, bind=None, only=(3, 5, 7, 9, 12, 15, 17, 19, 21, 24)):
    """A steel's fretboard is flat, and its frets are only drawn: nothing ever touches them."""
    end = at(nut, frets) - over
    half = lambda z: w0 + (w1 - w0) * (nut - z) / (nut - end)
    prism([[(-w1, end), (w1, end), (w0, nut), (-w0, nut)]], y - thick, y + .01, bind or m, .008, "Fingerboard")
    face = y - thick
    if bind:
        prism([[(-w1, end), (w1, end), (w0, nut), (-w0, nut)]], face - .003, face + .01, m, .001, "Fingerboard", inset=.018)
        face -= .003
    line = line or ink("fret line", (222, 218, 206))
    for f in range(1, frets + 1):
        z, h = at(nut, f), half(at(nut, f)) - (.022 if bind else .006)
        if raised:
            tube([(-h, face - .001, z), (h, face - .001, z)], .010, line, smooth=False, name="Fret")
        else:
            box(-h, face - .0016, z - .0055, h, face + .004, z + .0055, line, 0, name="Fret")
    spots(face, nut, w0, frets, inlay, pearl, only)
    return face


def bar_nut(nut, w, y0, y1, m=None):
    box(-w, y0, nut - .01, w, y1, nut + .05, m or chrome(.1), .012, name="Nut")


def lines(n, half, over_y, nut, posts, tail, half_nut=None, sad=0.0, nut_y=None):
    """The strings: from the tail over the bridge and the nut, on to their posts."""
    half_nut = half_nut or half
    for k in range(n):
        q = -1 + 2 * k / (n - 1)
        pts = [tail(k, q), (q * half, over_y, sad), (q * half_nut, nut_y if nut_y is not None else over_y, nut + .02)]
        if posts:
            pts.append(posts[k])
        t = k / (n - 1)
        tube(pts, .0066 - .0040 * t, GT.wire(0 if t < .3 else 1 if t < .5 else 5), smooth=False, name="String")


def shoe(z, w, y=0.0, high=.44, long=.20, gap=.05, m=None):
    """The horseshoe pickup: two cobalt magnets that reach round the strings, the coil between them."""
    m = m or chrome(.08)
    for s in (-1, 1):
        zc = z + s * (long + gap) / 2
        o = box(-w, y - high, zc - long / 2, w, y + .01, zc + long / 2, m, 0, name="Magnet")
        cut(o, box(-w + .085, y - high + .085, zc - 1, w - .085, y + 1, zc + 1, None, 0))
        e = 1e-3
        round_edges(o, lambda v: abs(v.z - (zc - long / 2)) < 9 and abs(v.y - (y - high)) < e, .07, .012, 6)
    box(-w + .09, y - high * .40, z - .055, w - .09, y, z + .055, plastic("coil", (12, 11, 11), .3), .02, name="Coil")


def bar_pickup(z, w, y, m=None, n=0, half=0, deep=.11, high=.10, rails=False):
    box(-w, y - high, z - deep, w, y + .01, z + deep, m or plastic("pickup black", (13, 12, 13), .26, .3), .03, 5, name="Pickup")
    for k in range(n):
        q = -half + 2 * half * k / (n - 1)
        turn([(.026, 0), (.026, .008), (0, .010)], mat("Magnet", (150, 150, 152), .34, 1.0), (q, y - high, z), seg=24, name="Pole")
    if rails:
        for s in (-1, 1):
            box(-w + .05, y - high - .010, z + s * deep * .45 - .012, w - .05, y - high + .01, z + s * deep * .45 + .012, POL(), .004, name="Rail")


def knob(x, z, y, a=.5, kind="gold"):
    if kind == "alu":
        alu_knob(x, z, y, a, .10)
    elif kind == "cream":
        cream_knob(x, z, y, a, .10)
    elif kind == "black":
        gold_top(x, z, y, a, .105, cap=POL())
    elif kind == "chicken":
        chicken(x, z, y, a, .10)
    else:
        gold_top(x, z, y, a, .105)


def head_plate(nut, n, w, m, metal, L=None, y=.03, button=None, thick=.16, end=None, mark=True, slot=False, pinch=.0):
    """Tuners in two rows; the posts of the low strings on the left."""
    a = (n + 1) // 2
    L = L or .34 + .29 * a
    shape = end or mirror([(w, -.02), (w * (1.10 - pinch), .10), (w * (1.16 - pinch), L * .5), (w * (1.10 - pinch), L - .10), (w * .75, L)])
    q = [(x, nut + z) for x, z in (spline(shape, 6) if len(shape) > 8 else shape)]
    prism([q], y, y + thick, m, .022, "Head", 5)
    if slot:
        for s in (-1, 1):
            prism([rounded(s * w * .46 - .055, nut + .22, s * w * .46 + .055, nut + L - .16, .05)], y - .003, y + .02, plastic("deep", (6, 6, 6), .9), 0, "Slot")
    posts = [None] * n
    for s in (-1, 1):
        many = a if s < 0 else n - a
        for k in range(many):
            x, z = s * w * .62, nut + .30 + (L - .50) * (k / max(1, a - 1))
            tuner(x, z, y - .001, s, metal, button)
            i = k if s < 0 else n - 1 - k
            posts[i] = (x - s * .03, y - .07, z)
    if mark:
        badge(0, nut + L - .14, y - .002, w * .8, mark if mark is not True else POL())
    return posts


def tuner(x, z, y, s, m, button):
    GT.tuner(x, z, y, s, m, button, .17)


def round_hole(o, x, z, r, m_in):
    """A sound hole with its dark inside."""
    cut(o, turn([(r, -1), (r, 1)], None, (x, 0, z), seg=96))
    turn([(r * 1.4, -.5), (0, -.5)], m_in, (x, .0, z), seg=48, name="Inside")
    return o


def rosette(x, z, r, y, rings):
    for r0, r1, m in rings:
        turn([(r0, .001), (r0, .004), (r1, .004), (r1, .001)], m, (x, y, z), seg=96, close=False, name="Rosette")


def rope(points, y, light, dark, w=.030, step=.055, start=0):
    """Rope binding: slanted blocks of light and dark wood along the edge."""
    P = [Vector((x, 0, z)) for x, z in points]
    carry, k = 0.0, start
    for a, b in zip(P, P[1:]):
        d = b - a
        L = d.length
        if L < 1e-6 or L > .4:
            continue
        u, v = d / L, Vector((-d.z / L, 0, d.x / L))
        t = carry
        while t < L:
            c = a + u * t
            q = [c + u * .0 + v * w * .5, c + u * step * .98 + v * w * .5, c + u * (step * .98 - .02) - v * w * .5, c - u * .02 - v * w * .5]
            prism([[(p.x, p.z) for p in q]], y - .004, y + .01, light if k % 2 else dark, 0, "Rope")
            t += step
            k += 1
        carry = t - L


def cone_cover(x, z, r, y, m, holes, dark):
    """A pressed cover plate with its pattern of holes, and the hand rest over the bridge."""
    turn([(r, 0), (r, .012), (r * .97, .025), (r * .90, .028), (r * .84, .060), (r * .40, .115), (0, .118)], m, (x, y, z), seg=128, sharp=30, name="Cover plate")
    lift = lambda q: .118 if q < r * .4 else .115 - .055 * (q - r * .4) / (r * .44) if q < r * .84 else .028
    for hx, hz, hr, kind, a in holes:
        q = math.hypot(hx, hz)
        slope = math.atan2(.055, r * .44) if r * .4 < q < r * .84 else 0
        with made() as t:
            if kind == "o":
                turn([(hr, 0), (hr * .94, .004), (hr * .9, .0035)], m, seg=28, close=False, name="Lip")
                turn([(hr * .92, .003), (0, .003)], dark, seg=28, name="Hole")
            else:
                prism([[(0, -hr * 1.35), (hr * .72, 0), (0, hr * 1.35), (-hr * .72, 0)]] if kind == "d" else [rounded(-hr * .45, -hr * 1.5, hr * .45, hr * 1.5, hr * .4)], -.0035, .0, dark, 0, "Hole")
        th = math.atan2(hx, hz)
        place(t.objs, Matrix.Translation((x + hx, y - lift(q) - .0008, z + hz)) @ Matrix.Rotation(th, 4, "Y") @ Matrix.Rotation(-slope, 4, "X") @ Matrix.Rotation(a, 4, "Y"))
    for k in range(9):
        a = (k + .5) * TAU / 9
        screw(x + .95 * r * math.sin(a), z + .95 * r * math.cos(a), y - .026, .024, m)


def hand_rest(x, z, y, w, m):
    with made() as n:
        for s in (-1, 1):
            tube([(x + s * w, y, z), (x + s * w * .93, y - .13, z), (x + s * w * .6, y - .19, z)], 0, m, flat=(.09, .012), name="Rest side")
    for o in n.objs:
        bpy.data.objects.remove(o)
    o = box(x - w, y - .19, z - .085, x + w, y + .02, z + .085, m, 0, name="Hand rest")
    cut(o, box(x - w + .025, y - .165, z - .2, x + w - .025, y + .2, z + .2, None, 0))
    e = 1e-3
    round_edges(o, lambda v: abs(v.y - (y - .19)) < e and (abs(v.x - x - w) < e or abs(v.x - x + w) < e), .07, .006, 6)


GUITAR = mirror([(0, -1.32), (.55, -1.30), (1.10, -1.10), (1.45, -.62), (1.48, .02), (1.28, .55), (1.02, .98), (.98, 1.38), (1.12, 1.88), (1.08, 2.36), (.78, 2.72), (.30, 2.80)])


def shell(outline, thick, top, side, n=12, bevel=.03):
    q = spline(outline, n)
    prism([q], .0, thick, side, .05, "Sides", 6)
    return q, prism([q], -.012, .03, top, .010, "Top", 4)


# ---- 1 to 5: with a box ------------------------------------------------------------------------------------------------------------
def koa():
    nut = 6.35
    k_top = figured("koa", (232, 150, 78), "flame", size=2.2, sat=1.25)
    k_side = wood("walnut", "z", .2, .9, size=3.0, tint=(230, 150, 96))
    h = [(0, -1.45), (.62, -1.40), (1.10, -1.10), (1.30, -.55), (1.28, .05), (1.10, .72), (.92, 1.35), (.86, 1.85), (.90, 2.35), (.82, 2.85), (.60, 3.25), (.44, 3.65), (.36, 4.3), (.325, 5.2), (.31, nut)]
    q, top = shell(mirror(h), .70, k_top, k_side)
    round_hole(top, 0, 2.05, .44, mat("Inside", (30, 17, 9), .9))
    light, dark = plastic("maple rope", (236, 206, 150), .3, .6), plastic("dark rope", (44, 24, 14), .3, .6)
    half = [p for p in q if p[0] >= 0]
    inner = lambda s: [(s * max(0, x - .035), z + (.03 if z < -1.2 else 0)) for x, z in half]
    for s in (-1, 1):
        rope(inner(s), -.012, light, dark)
    rosette(0, 2.05, .44, -.008, ((.455, .475, dark), (.475, .545, light), (.545, .565, dark)))
    circ = [(x, z) for x, z in circle(0, 2.05, .51, 60)]
    rope(circ + circ[:1], -.013, light, dark, .05, .06)
    face = board(nut, .275, .32, -.012, wood("walnut", "z", .3, .5, size=2.4, tint=(200, 130, 90)), line=light, frets=19, thick=.02, inlay="diamond")
    # the bat-wing bridge
    b = wood("walnut", "x", .3, .5, size=1.6, tint=(150, 96, 70))
    w = mirror([(0, -.20), (.30, -.18), (.52, -.05), (.98, -.10), (1.02, .02), (.55, .16), (.30, .12), (0, .13)])
    prism([spline(w, 6)], -.085, -.01, b, .025, "Bridge", 5)
    box(-.30, -.20, -.012, .30, -.07, .018, plastic("bone", (232, 222, 196), .3, .2), .006, name="Saddle")
    for i in range(6):
        ball(-.26 + .104 * i, -.09, -.12, .022, plastic("pins", (238, 230, 210), .25), seg=20)
    box(-.30, -.20, nut - .02, .30, .0, nut + .05, plastic("bone", (232, 222, 196), .3, .2), .01, name="Raised nut")
    posts = head_plate(nut + .02, 6, .30, k_side, nickel(), 1.55, y=.02, button=plastic("ivoroid", (232, 218, 184), .3, .3), mark=gold(.2), slot=True)
    lines(6, .26, -.205, nut, posts, lambda k, q: (q * .26, -.085, -.12), .235)


def hawaiian():
    nut = 6.35
    top = wood("pine", "z", .2, 1.0, size=2.0, tint=(255, 214, 150))
    side = wood("mahogany", "z", .2, 1.0, size=2.4, tint=(190, 110, 80))
    q, t = shell(GUITAR, 1.0, top, side)
    round_hole(t, 0, 1.86, .46, mat("Inside", (30, 17, 9), .9))
    ed = [(x, -.010, z) for x, z in q]
    tube(ed, .018, CREAM(), smooth=False, cyclic=True, name="Binding")
    d, l = plastic("ring dark", (20, 14, 12), .3, .6), plastic("abalone", (120, 176, 164), .2, 1.0, noise=.9)
    rosette(0, 1.86, .46, -.008, ((.48, .495, d), (.50, .545, l), (.55, .565, d), (.60, .612, d)))
    face = board(nut, .27, .33, -.012, wood("rosewood", "z", .36, .2, size=2.4), frets=18, thick=.05, raised=True, line=mat("Fret wire", (214, 208, 196), .14, 1.0), bind=CREAM())
    neck_ = box(-.26, .0, 2.6, .26, .28, nut + .05, side, .05, name="Neck")
    b = wood("rosewood", "x", .34, .3, size=1.6, tint=(150, 110, 96))
    prism([spline(mirror([(0, -.17), (.40, -.17), (.78, -.10), (.80, .05), (.42, .13), (0, .13)]), 6)], -.08, -.01, b, .022, "Bridge", 5)
    box(-.30, -.19, -.012, .30, -.07, .018, plastic("bone", (232, 222, 196), .3, .2), .006, name="Saddle")
    for i in range(6):
        ball(-.26 + .104 * i, -.085, -.10, .022, plastic("pins", (20, 18, 18), .25), seg=20)
    tort = mat("Tortoise", (92, 34, 14), .12, coat=1.0, noise=.95)
    prism([spline([(.46, 1.60), (.62, 1.86), (.80, 1.50), (.98, .92), (.98, .62), (.70, .66), (.52, 1.02)], 8)], -.024, -.01, tort, .004, "Guard")
    box(-.29, -.19, nut - .02, .29, .0, nut + .06, nickel(), .012, name="Raised nut")
    posts = head_plate(nut + .03, 6, .32, enamel("head black", (12, 11, 12), .16, 1.0), nickel(), 1.55, button=plastic("ivoroid", (232, 218, 184), .3, .3), mark=gold(.2))
    lines(6, .26, -.195, nut, posts, lambda k, q: (q * .26, -.08, -.10), .235)


def fan(r):                                                            # the pattern of slits of a spider's plate
    h = []
    for k in range(24):
        a = k * TAU / 24
        if abs(math.sin(a)) > .985:
            continue
        for q, z in ((.52, .055), (.66, .062)):
            h.append((r * q * math.sin(a), r * q * math.cos(a), r * z, "s", 0))
    return h


def sieve(r):
    h = []
    for g in range(4):
        a0 = math.radians(45 + 90 * g)
        for i in range(-3, 4):
            for j in range(4 - abs(i) // 2):
                a = a0 + i * .118
                q = .46 + .105 * j + .02 * abs(i)
                if q < .82:
                    h.append((r * q * math.sin(a), r * q * math.cos(a), r * .036, "d", 0))
    return h


def spider():
    nut, zb = 6.30, 0
    top = figured("burst brown", (150, 74, 34), "flame", size=2.4)
    side = wood("mahogany", "z", .2, 1.0, size=2.4, tint=(120, 60, 44))
    q, t = shell(GUITAR, .95, top, side)
    tube([(x, -.010, z) for x, z in q], .018, CREAM(), smooth=False, cyclic=True, name="Binding")
    m, dark = nickel(), plastic("deep", (7, 6, 6), .9)
    cone_cover(0, 0, 1.18, -.012, chrome(.10), fan(1.18), dark)
    hand_rest(0, 0, -.125, .40, chrome(.08))
    for s in (-1, 1):                                                  # the two screens
        turn([(.30, 0), (.30, .02), (.25, .026), (.235, .012)], m, (s * .62, -.012, 2.02), seg=72, close=False, name="Ring")
        turn([(.24, .012), (0, .012)], mat("Screen", (120, 118, 112), .4, 1.0, height="diamond_h", size=.35, bump=.02), (s * .62, -.012, 2.02), seg=48, name="Screen")
    face = board(nut, .27, .33, -.012, wood("ebony", "z", .32, .3, size=2.4), frets=19, thick=.06, raised=True, line=mat("Fret wire", (214, 208, 196), .14, 1.0), bind=CREAM())
    box(-.27, .0, 2.6, .27, .42, nut + .05, side, .03, name="Square neck")
    box(-.30, -.20, nut - .02, .30, .0, nut + .05, plastic("bone", (232, 222, 196), .3, .2), .01, name="Raised nut")
    posts = head_plate(nut + .02, 6, .31, side, m, 1.55, slot=True, mark=gold(.2))
    for s in (-1, 1):
        tube([(s * .10, -.02, -1.34), (s * .20, -.10, -1.20), (s * .26, -.14, -.92)], .024, m)
    box(-.32, -.16, -.95, .32, -.12, -.84, m, .015, name="Tailpiece")
    lines(6, .26, -.235, nut, posts, lambda k, q: (q * .27, -.145, -.90), .235, nut_y=-.205)


def metal_body(m, zz=GUITAR):
    q, t = shell(zz, .85, m, m)
    tube([(x, -.004, z) for x, z in q], .022, m, smooth=False, cyclic=True, name="Rolled edge")
    return q


def three_cones():
    nut = 6.35
    m = mat("Nickel silver", (222, 218, 208), .15, 1.0, height="scratch_h", size=1.6, bump=.0006, smudge=.14)
    metal_body(m)
    dark, hi = plastic("deep", (7, 6, 6), .9), chrome(.08)
    # the triangular cover with three lattices, and the T-shaped bridge under its rest
    tri = spline(mirror([(0, -1.02), (.72, -1.00), (.98, -.78), (.90, -.40), (.52, .50), (.34, .74), (0, .80)]), 7)
    prism([tri], -.050, -.01, hi, .018, "Cover plate", 5)
    for cx, cz, s in ((-.46, -.62, .30), (.46, -.62, .30), (0, .36, .27)):
        pts = [(cx, cz + s * 1.05), (cx + s * .98, cz - s * .62), (cx - s * .98, cz - s * .62)]
        prism([[(cx + (x - cx) * 1.1, cz + (z - cz) * 1.1) for x, z in pts]], -.058, -.045, hi, .008, "Rim")
        prism([pts], -.062, -.055, dark, 0, "Dark")
        for k in range(-7, 8):                                        # the lattice
            for a in (1, -1):
                x0, x1 = cx + k * s * .16 - a * s, cx + k * s * .16 + a * s
                seg = [(x0 + (x1 - x0) * t, cz - s + 2.2 * s * t) for t in np.linspace(0, 1, 60)]
                ok = [p for p in seg if p[1] > cz - s * .62 and abs(p[0] - cx) < (cz + s * 1.05 - p[1]) * .585]
                if len(ok) > 2:
                    tube([(ok[0][0], -.064, ok[0][1]), (ok[-1][0], -.064, ok[-1][1])], .0085, hi, smooth=False, name="Lattice")
    hand_rest(0, 0, -.05, .42, hi)
    box(-.40, -.115, -.05, .40, -.05, .05, hi, .02, name="T bridge")
    for s in (-1, 1):
        prism([rounded(s * .66 - .24, 1.62, s * .66 + .24, 2.42, .10)], -.020, -.005, hi, .008, "Frame")
        prism([rounded(s * .66 - .20, 1.66, s * .66 + .20, 2.38, .07)], -.026, -.015, dark, 0, "Dark")
        for k in range(-9, 10):
            for a in (1, -1):
                seg = [(s * .66 + k * .085 + a * (t - .5) * .75, 1.66 + .72 * t) for t in np.linspace(0, 1, 50)]
                ok = [p for p in seg if abs(p[0] - s * .66) < .20]
                if len(ok) > 2:
                    tube([(ok[0][0], -.028, ok[0][1]), (ok[-1][0], -.028, ok[-1][1])], .008, hi, smooth=False, name="Lattice")
    # engraved lines round the edge
    for g in (.10, .13):
        prism([spline([(x * (1 - g), .74 + (z - .74) * (1 - g * .8)) for x, z in GUITAR], 10), spline([(x * (1 - g - .012), .74 + (z - .74) * (1 - g * .8 - .010)) for x, z in GUITAR], 10)], -.014, -.0, mat("Engraving", (70, 68, 64), .4, 1.0), 0, "Engraving")
    board(nut, .27, .33, -.012, wood("ebony", "z", .32, .3, size=2.4), frets=19, thick=.06, raised=True, line=mat("Fret wire", (214, 208, 196), .14, 1.0), bind=CREAM(), inlay="diamond")
    box(-.27, .0, 2.6, .27, .42, nut + .05, m, .03, name="Square neck")
    box(-.30, -.20, nut - .02, .30, .0, nut + .05, plastic("bone", (232, 222, 196), .3, .2), .01, name="Raised nut")
    posts = head_plate(nut + .02, 6, .31, pearloid(), nickel(), 1.55, slot=True, mark=ink("black", (20, 16, 12)))
    for s in (-1, 1):
        tube([(s * .10, -.02, -1.34), (s * .20, -.08, -1.26), (s * .26, -.12, -1.12)], .024, hi)
    box(-.32, -.14, -1.14, .32, -.10, -1.04, hi, .015, name="Tailpiece")
    lines(6, .26, -.215, nut, posts, lambda k, q: (q * .27, -.13, -1.09), .235, nut_y=-.205)


def biscuit():
    nut = 6.30
    m = paint("duco", (24, 74, 66), .22, wear=((150, 146, 138), .30))
    metal_body(m)
    dark, hi = plastic("deep", (7, 6, 6), .9), chrome(.12)
    cone_cover(0, 0, 1.16, -.012, hi, sieve(1.16), dark)
    hand_rest(0, 0, -.125, .38, hi)
    from guitars import f_hole
    for s in (-1, 1):
        f = [(x * .72 + (s * .02), (z - 2.1) * .78 + 1.98) for x, z in f_hole(s)]
        prism([f], -.016, -.005, dark, 0, "f")
    board(nut, .27, .33, -.012, wood("rosewood", "z", .36, .2, size=2.4), frets=19, thick=.06, raised=True, line=mat("Fret wire", (214, 208, 196), .14, 1.0))
    box(-.27, .0, 2.6, .27, .42, nut + .05, wood("mahogany", "z", .2, 1.0, size=2.4, tint=(120, 60, 44)), .03, name="Square neck")
    box(-.30, -.20, nut - .02, .30, .0, nut + .05, plastic("bone", (232, 222, 196), .3, .2), .01, name="Raised nut")
    posts = head_plate(nut + .02, 6, .31, enamel("head black", (12, 11, 12), .16, 1.0), nickel(), 1.55, slot=True)
    for s in (-1, 1):
        tube([(s * .10, -.02, -1.34), (s * .20, -.10, -1.22), (s * .26, -.14, -.98)], .024, hi)
    box(-.32, -.16, -1.00, .32, -.12, -.90, hi, .015, name="Tailpiece")
    lines(6, .26, -.235, nut, posts, lambda k, q: (q * .27, -.145, -.95), .235, nut_y=-.205)


# ---- 6 to 10: on the lap ---------------------------------------------------------------------------------------------------------------
def pan():
    nut = 5.72
    m = mat("Cast alu", (196, 197, 200), .20, 1.0, height="scratch_h", size=1.2, bump=.0010, smudge=.22)
    turn([(.92, -.28), (.94, -.20), (.94, -.02), (.90, .03), (.82, .045), (.70, .030), (0, .030)], m, (0, 0, -.05), seg=128, name="Pan")
    neck_ = [(-.30, .55), (.30, .55), (.275, nut), (-.275, nut)]
    prism([neck_], -.075, .30, m, .04, "Cast neck", 6)
    face = board(nut, .262, .285, -.066, mat("Cast face", (176, 178, 182), .30, 1.0, height="brushed_h", size=1.0, bump=.0008), line=ink("cast fret", (30, 30, 32)), frets=24, thick=.012, inlay="dot", pearl=ink("enamel dot", (24, 24, 26)))
    shoe(.30, .43, -.02, .42, .19, .05, chrome(.09))
    prism([rounded(-.38, -.30, .38, .04, .06)], -.10, -.0, chrome(.1), .02, "Bridge")
    box(-.31, -.21, -.02, .31, -.09, .02, chrome(.1), .012, name="Saddle")
    knob(.56, -.46, -.03, .6, "black")
    knob(-.56, -.46, -.03, -.5, "black")
    bar_nut(nut, .285, -.20, .0, m)
    posts = head_plate(nut + .03, 6, .30, m, nickel(), 1.45, slot=True, mark=ink("black", (20, 16, 12)), button=plastic("ivoroid", (232, 218, 184), .3, .3))
    lines(6, .25, -.212, nut, posts, lambda k, q: (q * .25, -.06, -.26), .225, nut_y=-.205)


def bakelite():
    nut = 5.75
    m = plastic("bakelite body", (13, 10, 10), .10, .9, smudge=.22)
    h = [(0, -.86), (.52, -.84), (.90, -.62), (1.00, -.18), (.92, .28), (.70, .58), (.62, .86), (.70, 1.16), (.62, 1.44), (.38, 1.62), (.31, 1.9)]
    prism([spline(mirror(h), 9)], .0, .42, m, .09, "Body", 8)
    prism([[(-.31, 1.6), (.31, 1.6), (.29, nut), (-.29, nut)]], -.03, .34, m, .05, "Neck", 6)
    hi = chrome(.07)
    for s in (-1, 1):                                                  # five chrome covers over the hollow chambers
        prism([spline([(s * .50, -.60), (s * .82, -.42), (s * .86, -.10), (s * .78, .22), (s * .52, .36), (s * .47, .0)], 7)], -.022, .01, hi, .010, "Chamber cover")
        prism([spline([(s * .40, .92), (s * .56, 1.02), (s * .54, 1.24), (s * .40, 1.38), (s * .36, 1.15)], 7)], -.022, .01, hi, .010, "Chamber cover")
    board(nut, .275, .30, -.028, plastic("bakelite board", (18, 13, 12), .16, .7), line=ink("white", (236, 236, 232)), thick=.02, inlay="dot", pearl=ink("white", (236, 236, 232)))
    shoe(.34, .42, .0, .40, .19, .05, chrome(.08))
    prism([rounded(-.36, -.32, .36, .04, .05)], -.09, .0, hi, .02, "Bridge")
    box(-.30, -.195, -.02, .30, -.08, .02, hi, .012, name="Saddle")
    knob(.66, -.55, -.02, .4, "chicken")
    knob(-.66, -.55, -.02, -.7, "chicken")
    bar_nut(nut, .30, -.19, .0)
    posts = head_plate(nut + .03, 6, .31, m, nickel(), 1.40, button=plastic("ivoroid", (232, 218, 184), .3, .3))
    lines(6, .25, -.198, nut, posts, lambda k, q: (q * .25, -.06, -.27), .23, nut_y=-.195)


def student():
    nut = 5.70
    m = pearloid()
    st = [(.98, -.95), (.98, .55), (.80, .55), (.80, 1.05), (.62, 1.05), (.62, 1.55), (.44, 1.55), (.44, 2.05), (.33, 2.05), (.30, nut)]
    prism([st + [(-x, z) for x, z in reversed(st)]], .0, .38, m, .035, "Body", 6)
    red = paint("lipstick", (150, 16, 28), .16)
    a = [(.80, -.78), (.80, .40), (.63, .40), (.63, .92), (-.63, .92), (-.63, .40), (-.80, .40), (-.80, -.78)]
    prism([a], -.018, .01, red, .006, "Panel")
    face = board(nut, .275, .30, .0, red, line=ink("white", (236, 236, 232)), thick=.02, inlay="diamond", pearl=ink("white", (236, 236, 232)))
    GT.lipstick(0, .36, -.03, L=.80, w=.12)
    prism([rounded(-.40, -.34, .40, .06, .05)], -.06, .0, chrome(.09), .02, "Bridge")
    box(-.30, -.175, -.02, .30, -.05, .02, chrome(.09), .012, name="Saddle")
    knob(.58, -.56, -.018, .5, "cream")
    knob(-.58, -.56, -.018, -.4, "cream")
    bar_nut(nut, .30, -.175, .0)
    posts = head_plate(nut + .03, 6, .32, m, nickel(), 1.40, end=[(.31, 0), (.40, .22), (.40, 1.20), (.24, 1.20), (.24, 1.40), (-.24, 1.40), (-.24, 1.20), (-.40, 1.20), (-.40, .22), (-.31, 0)], mark=ink("red mark", (150, 16, 28)))
    lines(6, .25, -.178, nut, posts, lambda k, q: (q * .25, -.05, -.28), .23)


def ash():
    nut = 5.72
    m = wood("ash", "z", .22, .9, size=2.2, tint=(255, 208, 136))
    h = [(.88, -.92), (.92, -.60), (.90, .10), (.74, .55), (.52, .90), (.40, 1.35), (.34, 2.0), (.30, nut)]
    q = bend(h)
    prism([q + [(-x, z) for x, z in reversed(q)]], .0, .40, m, .05, "Slab", 7)
    face = board(nut, .275, .305, .0, INK(), line=ink("white", (236, 236, 232)), thick=.022, inlay="atom", pearl=ink("white", (236, 236, 232)))
    p = chrome(.09)
    prism([rounded(-.44, -.62, .44, .62, .06)], -.02, .01, p, .008, "Plate")
    bar_pickup(.33, .40, -.02, None, 6, .26, .10, .085)
    o = box(-.42, -.30, -.16, .42, -.02, .14, p, 0, name="Bridge cover")
    cut(o, box(-.38, -.26, -1, .38, 1, 1, None, 0))
    round_edges(o, lambda v: abs(v.y + .30) < 1e-3, .06, .008, 6)
    box(-.30, -.155, -.02, .30, -.02, .02, p, .012, name="Saddle")
    prism([rounded(.52, -.62, .80, .36, .06)], -.02, .01, p, .008, "Control plate")
    knob(.66, .12, -.02, .3, "alu")
    knob(.66, -.34, -.02, -.6, "alu")
    bar_nut(nut, .30, -.16, .0)
    posts = head_plate(nut + .03, 6, .31, m, nickel(), 1.40, mark=ink("black", (20, 16, 12)))
    lines(6, .25, -.158, nut, posts, lambda k, q: (q * .25, -.03, -.40), .23)


def lap_eight():
    nut = 5.75
    m, w = BLACK(), paint("ivory", (226, 216, 192), .16)
    h = [(1.02, -.98), (1.04, .10), (.96, .60), (.72, .92), (.56, 1.30), (.46, 2.0), (.42, nut)]
    q = bend(h)
    prism([q + [(-x, z) for x, z in reversed(q)]], .0, .42, m, .05, "Body", 7)
    b = [(.86, -.84), (.88, .06), (.80, .48), (.60, .76), (.46, .76), (.46, -.84)]
    for s in (-1, 1):
        prism([[(s * x, z) for x, z in bend(b[:5]) + b[5:]]], -.020, .01, w, .007, "Wing")
        for k in range(3):
            box(s * (.52 + .09 * k) - .012, -.026, -.76, s * (.52 + .09 * k) + .012, -.01, -.30, chrome(.1), .004, name="Speed line")
    board(nut, .37, .40, .0, plastic("ivory board", (226, 216, 192), .2, .8), line=ink("black", (20, 16, 12)), thick=.022, inlay="dot", pearl=ink("red dot", (170, 20, 26)))
    shoe(.34, .50, .0, .40, .19, .05, chrome(.08))
    prism([rounded(-.46, -.36, .46, .04, .05)], -.09, .0, chrome(.08), .02, "Bridge")
    box(-.38, -.195, -.02, .38, -.08, .02, chrome(.08), .012, name="Saddle")
    knob(.70, .22, -.02, .5, "black")
    knob(-.70, .22, -.02, -.4, "black")
    bar_nut(nut, .41, -.19, .0)
    posts = head_plate(nut + .03, 8, .42, m, nickel(), 1.60, button=plastic("ivoroid", (232, 218, 184), .3, .3), slot=True)
    lines(8, .34, -.198, nut, posts, lambda k, q: (q * .34, -.06, -.30), .32, nut_y=-.195)


# ---- on legs: necks as modules ---------------------------------------------------------------------------------------------------------------
def console_neck(n, nut, pick="bar", inlay="atom", face=None, line=None):
    """An old console's neck: board, pickup, bridge under a chrome ash tray, an open pan of tuners. Bottom at y = 0."""
    half = (n - 1) * .0475
    w = half + .10
    box(-w, -.16, -.62, w, .02, nut + .02, ALU(), .02, name="Neck")
    f = board(nut, w - .01, w - .01, -.16, face or INK(), line=line or ink("white", (236, 236, 232)), thick=.02, inlay=inlay, pearl=line or ink("white", (236, 236, 232)))
    if pick == "shoe":
        shoe(.40, w + .10, -.10, .40, .19, .05)
        box(-w, -.29, -.03, w, -.16, .03, chrome(.09), .015, name="Bridge")
    else:
        bar_pickup(.36, w - .02, -.16, None, n, half, .10, .09)
        o = box(-w - .03, -.42, -.22, w + .03, -.10, .16, chrome(.07), 0, name="Bridge cover")
        cut(o, box(-w + .01, -.38, -1, w - .01, 1, 1, None, 0))
        round_edges(o, lambda v: abs(v.y + .42) < 1e-3, .07, .008, 6)
        box(-w, -.285, -.03, w, -.16, .03, chrome(.09), .015, name="Bridge")
    box(-w, -.24, -.62, w, -.14, -.40, chrome(.1), .03, name="Tail block")
    bar_nut(nut, w, -.285, .0)
    L = .36 + .25 * ((n + 1) // 2)
    o = box(-w - .02, -.24, nut + .03, w + .02, .02, nut + L, ALU(), .03, name="Tuner pan")
    cut(o, box(-w * .62, -1, nut + .14, w * .62, -.05, nut + L - .12, None, 0))
    posts = [None] * n
    a = (n + 1) // 2
    for s in (-1, 1):
        for k in range(a if s < 0 else n - a):
            z = nut + .24 + (L - .40) * k / max(1, a - 1)
            turn([(.034, 0), (.034, .16), (.026, .17), (.030, .20), (0, .20)], nickel(), (s * w * .36, -.05, z), seg=28, name="Post")
            tube([(s * (w + .01), -.15, z), (s * (w + .13), -.15, z)], .018, nickel(), smooth=False)
            b = ball(0, 0, 0, .075, plastic("ivoroid", (232, 218, 184), .3, .3), (.8, 1.0, .5), 24, "Button")
            place([b], Matrix.Translation((s * (w + .18), -.15, z)))
            posts[k if s < 0 else n - 1 - k] = (s * w * .32, -.20, z)
    lines(n, half, -.292, nut, posts, lambda k, q: (q * half, -.245, -.50))
    return w


def pedal_neck(n, nut, rails=True, inlay="arrow", face=None, pearl=None):
    """A pedal steel's neck: aluminium, a changer with one finger for each string, a roller nut, an open keyhead."""
    half = (n - 1) * .044
    w = half + .12
    box(-w, -.36, .62, w, .02, nut + .02, POL(), .035, 5, name="Neck")
    board(nut, w - .015, w - .015, -.36, face or INK(), line=ink("silver line", (206, 206, 210)), thick=.018, inlay=inlay, pearl=pearl or PEARL())
    # the changer: end casting and fingers
    box(-w - .04, -.30, -.78, w + .04, .02, .16, ALU(), .06, 6, name="Changer casting")
    for k in range(n):
        x = -half + 2 * half * k / (n - 1)
        turn([(.17, -.036), (.18, -.030), (.18, .030), (.17, .036)], chrome(.05), (x, -.285, 0), "right", seg=64, name="Finger")
        box(x - .022, -.32, -.70, x + .022, -.27, -.16, chrome(.1), .008, name="Tail finger")
    for s in (-1, 1):
        box(s * (w - .01) - .05, -.50, -.30, s * (w - .01) + .05, -.02, .20, POL(), .05, 6, name="Cheek")
    # pickup in its cradle
    bar_pickup(.42, w - .05, -.30, None, 0 if rails else n, half, .13, .10, rails)
    box(-w, -.32, .27, w, .02, .57, POL(), .02, name="Pickup cradle")
    # roller nut and keyhead
    box(-w - .01, -.42, nut - .01, w + .01, .02, nut + .10, POL(), .02, name="Nut block")
    for k in range(n):
        x = -half + 2 * half * k / (n - 1)
        turn([(.048, -.026), (.048, -.012), (.040, 0), (.048, .012), (.048, .026)], chrome(.05), (x, -.425, nut + .03), "right", seg=32, name="Roller")
    a = (n + 1) // 2
    L = .42 + .25 * a
    out = [(w, .08), (w + .02, L * .5), (w * .92, L - .04), (w * .55, L + .08)]
    inn = [(w - .11, .16), (w - .10, L * .5), (w * .92 - .12, L - .14), (w * .48, L - .06)]
    ring = [(x, nut + z) for x, z in spline(mirror(out), 8)]
    hole = [(x, nut + z) for x, z in spline(mirror(inn), 8)]
    prism([ring, hole], -.34, -.10, POL(), .03, "Keyhead", 6)
    prism([ring], -.12, .02, ALU(), .02, "Keyhead floor")
    posts = [None] * n
    for s in (-1, 1):
        for k in range(a if s < 0 else n - a):
            z = nut + .27 + (L - .48) * k / max(1, a - 1)
            turn([(.040, 0), (.040, .18), (.028, .19), (.034, .235), (0, .24)], nickel(), (s * w * .40, -.12, z), seg=28, name="Post")
            tube([(s * w * .8, -.22, z), (s * (w + .16), -.22, z)], .020, nickel(), smooth=False)
            b = ball(0, 0, 0, .082, nickel(), (.8, 1.0, .5), 24, "Button")
            place([b], Matrix.Translation((s * (w + .20), -.22, z)))
            posts[k if s < 0 else n - 1 - k] = (s * w * .36, -.31, z)
    badge(0, nut + L - .30, -.124, w * .9, ink("black", (20, 16, 12)))
    lines(n, half, -.474, nut, posts, lambda k, q: (q * half, -.33, -.62))
    return w


FLAT = Matrix(((0, 0, -1, 0), (1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 0, 1)))        # lying flat, head to the left, the low string towards the player


def lay(build, Y, Z, X=0.0, *a, **k):
    with made() as n:
        w = build(*a, **k)
    place([o for o in n.objs if o.parent is None], Matrix.Translation((X, Y, Z)) @ FLAT)
    return w


def standing(x0, x1, y0, y1, z, m, high=.85, pedals=0, levers=0, legs="chrome", trim=True, steps=(), cables=False):
    """The cabinet, its legs, and what hangs under it. Its deck is at height z."""
    body = box(x0, y0, z - high, x1, y1, z, m, .10, 6, name="Cabinet")
    al = POL()
    if trim:
        for a, b in ((x0 - .05, x0 + .13), (x1 - .13, x1 + .05)):
            box(a, y0 - .045, z - high - .05, b, y1 + .045, z + .035, al, .05, 6, name="End plate")
        for yy in (y0 - .02, y1 + .02):
            box(x0 + .1, yy - .03, z - .13, x1 - .1, yy + .03, z + .02, al, .02, name="Rail")
        badge((x0 + x1) / 2 + .1, z - high * .55, y0 - .004, 1.45, MARK())
    with made() as low:
        leg = chrome(.07)
        for sx, x in ((-1, x0 + .34), (1, x1 - .34)):
            for sy, y in ((-1, y0 + .26), (1, y1 - .26)):
                foot = (x + sx * .34, y + sy * .20, .10)
                turn([(.17, 0), (.17, .05), (.13, .12)], al, (x, y, z - high - .12), "up", seg=40, name="Socket")
                tube([(x, y, z - high), foot], .078, leg, smooth=False, name="Leg")
                mid = Vector((x, y, z - high)).lerp(Vector(foot), .55)
                turn([(.10, -.16), (.115, -.12), (.115, .12), (.10, .16)], al, mid, "up", seg=40, name="Clamp")
                turn([(.14, 0), (.17, .03), (.12, .13), (.09, .2)], mat("Rubber", (16, 16, 16), .75, dust=.2), (foot[0], foot[1], 0), "up", seg=40, name="Foot")
        if pedals:
            yb = y1 + .02
            a, b = x0 + .34 - .30, x1 - .34 + .30
            box(a, yb - .10, .50, b, yb + .14, .74, m, .05, 5, name="Pedal bar")
            box(a - .06, yb - .14, .46, a + .16, yb + .18, .78, al, .04, name="Bar end")
            box(b - .16, yb - .14, .46, b + .06, yb + .18, .78, al, .04, name="Bar end")
            for k in range(pedals):
                x = a + .62 + .60 * k
                with made() as p:
                    box(-.17, -1.15, -.035, .17, .10, .035, al, .03, 5, name="Pedal")
                    for g in range(7):
                        box(-.13, -1.08 + .07 * g, .033, .13, -1.05 + .07 * g, .046, plastic("grip", (18, 18, 19), .6), .004, name="Grip")
                place(p.objs, Matrix.Translation((x, yb, .62)) @ Matrix.Rotation(math.radians(-7), 4, "X"))
                tube([(x, yb - .35, .60), (x + .10, y1 - .55, z - high)], .016 if not cables else .010, leg, smooth=False, name="Rod")
        for k in range(levers):
            x = x0 + 2.0 + [0, .55, 1.1, 2.5, 3.1][k]
            tilt = [-.12, .0, .12, -.12, .12][k]
            with made() as p:
                box(-.045, -.24, -1.35, .045, .24, -.55, al, .04, 6, name="Lever")
                box(-.03, -.05, -.60, .03, .05, .05, al, .015, name="Arm")
            M = Matrix.Translation((x, y0 + .75, z - high)) @ Matrix.Rotation(tilt, 4, "Y")
            if k == 1:
                M = Matrix.Translation((x, y0 + .75, z - high)) @ Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Rotation(-.2, 4, "Y")
            place(p.objs, M)
    LEGS.extend(low.objs)
    return body


def twin():
    m = wood("walnut", "x", .2, 1.0, size=3.0, tint=(190, 120, 84))
    standing(-7.7, 1.0, -.95, .15, 6.9, m, .72, trim=False)
    box(-7.7, .10, 6.18, 1.0, 1.25, 7.12, m, .10, 6, name="Step")
    for y, z in ((-.40, 6.9), (.70, 7.12)):
        lay(console_neck, y, z, 0, 8, 6.1, "bar", "atom")
    prism_knobs(-.0, [(.70, -.70, 6.9), (.70, -.28, 6.9)])
    trimline(-7.7, 1.0, -.95, 6.3)


def prism_knobs(_, spots_):
    for x, y, z in spots_:
        with made() as n:
            knob(0, 0, 0, .4, "black")
        place(n.objs, Matrix.Translation((x, y, z)) @ FLAT)


def trimline(x0, x1, y, z):
    box(x0 + .1, y - .012, z - .025, x1 - .1, y + .01, z + .025, POL(), .008, name="Trim")
    box(x0 + .1, y - .012, z + .06, x1 - .1, y + .01, z + .075, POL(), .004, name="Trim")
    badge((x0 + x1) / 2 + .1, z + .32, y - .004, 1.2, MARK())


def triple():
    m = figured("honey", (255, 190, 104), "flame", "x")
    standing(-7.7, 1.0, -1.45, -.38, 6.8, m, .72, trim=False)
    box(-7.7, -.42, 6.08, 1.0, .66, 7.05, m, .10, 6, name="Step")
    box(-7.7, .62, 6.08, 1.0, 1.72, 7.30, m, .10, 6, name="Step")
    for y, z in ((-.92, 6.8), (.12, 7.05), (1.18, 7.30)):
        lay(console_neck, y, z, 0, 8, 6.1, "shoe", "diamond", plastic("ivory board", (226, 216, 192), .42), ink("black", (20, 16, 12)))
    prism_knobs(0, [(.78, -1.15, 6.8), (.78, -.70, 6.8)])
    trimline(-7.7, 1.0, -1.45, 6.2)


def cable():
    m = figured("blonde", (255, 226, 172), "flame", "x")
    standing(-7.8, 1.1, -.85, .95, 6.9, m, .80, pedals=4, cables=True)
    lay(console_neck, .05, 6.9, 0, 8, 6.1, "bar", "atom", plastic("oxblood board", (92, 14, 20), .4))
    prism_knobs(0, [(.62, -.58, 6.9), (.10, -.62, 6.9)])


def single():
    m = figured("ruby", (190, 22, 34), "flame", "x")
    standing(-7.75, 1.15, -.90, .95, 6.9, m, pedals=3, levers=5)
    lay(pedal_neck, .02, 6.9, 0, 10, 6.12)


def double():
    m = figured("black maple", (40, 34, 38), "maple", "x")
    standing(-7.75, 1.15, -1.45, 1.45, 6.9, m, pedals=8, levers=5)
    lay(pedal_neck, -.72, 6.9, 0, 10, 6.12, True, "arrow")
    lay(pedal_neck, .74, 6.9, 0, 10, 6.12, True, "arrow")


def universal():
    m = figured("midnight", (26, 74, 122), "flame", "x")
    standing(-7.9, 1.15, -1.0, 1.05, 6.9, m, pedals=7, levers=5)
    lay(pedal_neck, .02, 6.9, 0, 12, 6.2, True, "diamond", None, mat("Blue pearl", (150, 206, 226), .14, coat=1.0, noise=.2))


BUILD = [koa, hawaiian, spider, three_cones, biscuit, pan, bakelite, student, ash, lap_eight, twin, triple, cable, single, double, universal]
ON_LEGS = 10


# ---- the stage they are shown on -------------------------------------------------------------------------------------------------------------------
def curtain(y, x0=-26, x1=26, z0=-14, z1=26, fold=1.0, colour=(58, 4, 12)):
    m = mat("Velvet", colour, .82, spec=.06, sheen=.22, noise=.10, bump=.004, noise_scale=60)
    bm = bmesh.new()
    n = 900
    lo, hi = [], []
    for k in range(n + 1):
        x = x0 + (x1 - x0) * k / n
        q = x / fold
        d = .34 * fold * (math.sin(q * 3.1 + .9 * math.sin(q * .7)) + .35 * math.sin(q * 7.7 + 1.3 * math.sin(q * .43)))
        lo.append(bm.verts.new((x, y + d * 1.05, z0)))
        hi.append(bm.verts.new((x + .10 * math.sin(q), y + d, z1)))
    for k in range(n):
        bm.faces.new((lo[k], lo[k + 1], hi[k + 1], hi[k]))
    return solid("Curtain", bm, m, 80)


def floor():
    m = wood("floor", "z", .12, .9, size=5.5, tint=(70, 58, 56))
    for k in range(44):
        x = -26.4 + 1.2 * k
        o = box(-.596, -34, -.3, .596, 14, 0, m, .010, 2, name="Plank")
        place([o], Matrix.Translation((x, 0, 0)))
