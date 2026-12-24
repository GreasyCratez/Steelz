"""necks.py - the close-up behind the strings of PLAY: eleven necks, 848 x 400 pixels, the nut to the left, the lowest string at the bottom.

The camera looks straight down, so the frets lie exactly where the plugin draws the strings and the bar: the nut at pixel 40, the
bridge at 782. The page spreads any number of strings over the height, so no part here belongs to one string. OVER says which upright
strips of a picture lie above the strings (magnets, covers, hand rests); the skin cuts them out of the same picture.
"""
import json
from pathlib import Path

from steels import *  # noqa: F401,F403
from steels import ALU, BLACK, CREAM, INK, PEARL, POL, GT  # noqa: F401
import kit as K

PX = 126.0
W, H, NUT_X, BRIDGE_X = 848, 400, 40, 782
SX = lambda X: (BRIDGE_X - X) / PX
XS = lambda z: BRIDGE_X - z * PX
NUT = SX(NUT_X)
FULL, HW = H / 2 / PX + .06, (H / 2 - 9) / PX                           # past the picture's edge; half the fingerboard
END = SX(-60), SX(W + 40)
NAMES = ["koa", "hawaiian", "nickel", "pan", "bakelite", "pearl", "console", "pedal", "ash", "spider", "ivory"]
OVER = {}


def slab(z0, z1, y0, y1, m, w=FULL, bevel=.012, name="Slab"):
    return box(-w, y0, min(z0, z1), w, y1, max(z0, z1), m, bevel, 5, name=name)


def fingerboard(m, line, frets=24, inlay="dot", pearl=None, y=-.06, bind=None, raised=False, w=HW, r=.085):
    z0 = at(NUT, frets) - .05
    if bind:
        slab(z0 - .025, NUT, y + .004, .02, bind, w + .028, .006, "Binding")
    slab(z0, NUT, y, .02, m, w, .006, "Fingerboard")
    for f in range(1, frets + 1):
        z = at(NUT, f)
        if raised:
            tube([(-w + .02, y, z), (w - .02, y, z)], .017, line, smooth=False, name="Fret")
        else:
            box(-w + .01, y - .002, z - .009, w - .01, y + .004, z + .009, line, 0, name="Fret")
    pearl = pearl or PEARL()
    for f in (3, 5, 7, 9, 12, 15, 17, 19, 21, 24):
        if f > frets:
            continue
        z, q = (at(NUT, f) + at(NUT, f)) / 2, min(r, (at(NUT, f - 1) - at(NUT, f)) * .42)
        for x in (-w * .5, w * .5) if f in (12, 24) else (0,):
            mark(inlay, x, z, q, y, pearl)
    return y


def mark(kind, x, z, r, y, m):
    y -= .003
    if kind == "dot":
        turn([(r, .001), (0, .0015)], m, (x, y, z), seg=64, name="Inlay")
    elif kind == "diamond":
        prism([[(x, z - r), (x + r * 1.7, z), (x, z + r), (x - r * 1.7, z)]], y - .001, y + .01, m, .001, "Inlay")
    elif kind == "bar":
        prism([rounded(x - r * 2.6, z - r * .55, x + r * 2.6, z + r * .55, r * .2)], y - .001, y + .01, m, .001, "Inlay")
    elif kind == "atom":
        turn([(r * .34, .001), (0, .0015)], m, (x, y, z), seg=40, name="Inlay")
        for a in range(3):
            c, s = math.cos(a * math.pi / 3), math.sin(a * math.pi / 3)
            tube([(x + math.cos(q) * r * 1.35 * c - math.sin(q) * r * .45 * s, y - .001, z + math.cos(q) * r * 1.35 * s + math.sin(q) * r * .45 * c) for q in np.linspace(0, TAU, 60)[:-1]],
                 .007, m, smooth=False, cyclic=True, name="Orbit")
    elif kind == "arrow":                                             # it points at the nut
        a = [(0, 1.0), (1.15, -.1), (.42, -.1), (.42, -1.0), (-.42, -1.0), (-.42, -.1), (-1.15, -.1)]
        prism([[(x + p * r * 1.25, z + q * r) for p, q in a]], y - .001, y + .01, m, .001, "Inlay")


def head(m, nut_m, z=.055, y=-.12):
    slab(NUT + .03, END[0], -.01, .06, m, name="Head")
    slab(NUT, NUT + z, y, .03, nut_m, HW + .03, .014, "Nut")


def over(n, *zz):
    OVER[n] = [[round(XS(max(a, b))), round(XS(min(a, b)))] for a, b in zz]


def magnets(n, z=.98, m=None):
    for s in (-1, 1):
        zc = z + s * .155
        slab(zc - .115, zc + .115, -.46, -.36, m or chrome(.10), FULL + .1, .045, "Magnet")
    slab(z - .035, z + .035, -.14, .0, plastic("coil", (12, 11, 11), .3), HW - .05, .02, "Coil")
    over(n, (z + .272, z + .038), (z - .038, z - .272))


def bridge(m, saddle, a=.12, b=-.60, y=-.10):
    slab(a, b, y, .01, m, HW - .06, .03, "Bridge")
    slab(.022, -.022, y - .11, y, saddle, HW - .10, .012, "Saddle")


def tail(n, m, a=-.11, b=-.36, y=-.30, more=()):
    """What the strings disappear into."""
    slab(a, b, y, .0, m, HW - .06, .045, "Tail")
    over(n, (a, b), *more)


def ash_tray(n, m, a=.24, b=-.36):
    slab(a, b, -.48, -.40, m, FULL + .1, .06, "Bridge cover")
    for z in (a - .10, b + .10):
        slab(z - .008, z + .008, -.486, -.47, m, FULL + .1, .004, "Pressed line")
    over(n, (a, b))


def bone():
    return plastic("bone", (232, 222, 196), .3, .2)


def wired():
    return mat("Fret wire", (214, 208, 196), .16, 1.0)


def hole(n, z, r, rings, top_m):
    turn([(r, .0), (r, -.004), (0, -.004)][::-1], mat("Inside", (15, 8, 5), .95), (0, -.013, z), seg=128, name="Inside")
    for r0, r1, m in rings:
        turn([(r0, .001), (r0, .006), (r1, .006), (r1, .001)], m, (0, -.012, z), seg=160, close=False, name="Rosette")


# ---- the necks ---------------------------------------------------------------------------------------------------------------------------
def koa(n):
    slab(*END, -.012, .02, figured("koa", (222, 138, 70), "flame", size=2.6, sat=1.25), name="Top")
    light, dark = plastic("maple rope", (236, 206, 150), .3, .6), plastic("dark rope", (44, 24, 14), .3, .6)
    hole(n, .96, .50, ((.52, .55, dark), (.65, .68, dark)), None)
    for k in range(48):
        p = lambda r, a: (r * math.cos((k + a) * TAU / 48), .96 + r * math.sin((k + a) * TAU / 48))
        prism([[p(.555, 0), p(.555, .97), p(.645, 1.35), p(.645, .38)]], -.022, .0, light if k % 2 else dark, 0, "Rope")
    fingerboard(wood("walnut", "z", .34, .4, size=2.6, tint=(170, 104, 74)), light, 19, "diamond", None, -.04)
    for s in (-1, 1):
        for k in range(80):
            z = NUT - .075 * k
            if z > 1.95:
                x = s * (HW + .034)
                prism([[(x - .032, z), (x + .032, z - .03), (x + .032, z - .10), (x - .032, z - .07)]], -.048, .0, light if k % 2 else dark, .002, "Rope")
    head(figured("koa", (222, 138, 70), "flame", size=2.6, sat=1.25), bone())
    b = wood("walnut", "x", .3, .5, size=1.8, tint=(140, 88, 64))
    bridge(b, bone(), .20, -.70)
    tail(n, b, -.12, -.30, -.24)


def hawaiian(n):
    slab(*END, -.012, .02, wood("pine", "z", .24, .9, size=2.4, tint=(244, 196, 128)), name="Top")
    d, l = plastic("ring dark", (20, 14, 12), .3, .6), plastic("abalone", (120, 176, 164), .2, 1.0, noise=.9)
    hole(n, .96, .50, ((.52, .54, d), (.555, .62, l), (.635, .655, d), (.69, .705, d)), None)
    fingerboard(wood("rosewood", "z", .38, .2, size=2.4), wired(), 19, "dot", None, -.06, CREAM(), True)
    head(enamel("head black", (12, 11, 12), .3, 1.0), nickel())
    b = wood("rosewood", "x", .34, .3, size=1.8, tint=(150, 110, 96))
    bridge(b, bone(), .20, -.70)
    tail(n, b, -.12, -.30, -.24)


def cone(n, body, holes, plate, nutm, board_m, inlay, bind):
    slab(*END, -.012, .02, body, name="Top")
    r = 1.52
    cone_cover(0, -.10, r, -.012, plate, holes(r), plastic("deep", (7, 6, 6), .9))
    fingerboard(board_m, wired(), 18, inlay, None, -.10, bind, True)
    slab(.16, -.24, -.30, -.10, plate, HW - .15, .05, "Hand rest")
    over(n, (.16, -.24))


def nickel_neck(n):
    m = mat("Nickel silver", (222, 218, 208), .17, 1.0, height="scratch_h", size=1.6, bump=.0006, smudge=.14)
    cone(n, m, sieve, chrome(.12), bone(), wood("ebony", "z", .34, .3, size=2.4), "diamond", CREAM())
    head(pearloid("Fine pearl", (226, 222, 214), (186, 184, 188)), bone(), y=-.18)


def spider_neck(n):
    cone(n, figured("burst brown", (128, 60, 28), "flame", size=2.4), fan, chrome(.12), bone(), wood("ebony", "z", .34, .3, size=2.4), "dot", CREAM())
    head(wood("mahogany", "z", .2, 1.0, size=2.4, tint=(120, 60, 44)), bone(), y=-.18)


def pan_neck(n):
    m = mat("Cast alu", (186, 188, 192), .24, 1.0, height="scratch_h", size=1.2, bump=.0010, smudge=.22)
    slab(*END, -.01, .02, m, name="Casting")
    fingerboard(mat("Cast face", (128, 131, 136), .36, 1.0, height="brushed_h", size=1.0, bump=.0008), ink("cast fret", (16, 16, 18)), 24, "dot", ink("enamel dot", (16, 16, 18)), -.05)
    head(m, chrome(.12))
    magnets(n)
    bridge(chrome(.12), chrome(.08), .16, -.70)
    tail(n, chrome(.12), more=[SPAN[0], SPAN[1]])


SPAN = ((1.252, 1.018), (.942, .708))


def bakelite_neck(n):
    m = plastic("bakelite body", (17, 11, 10), .14, .9, smudge=.22)
    slab(*END, -.01, .02, m, name="Moulding")
    fingerboard(plastic("bakelite board", (22, 14, 12), .24, .6), ink("white", (236, 236, 232)), 24, "dot", ink("white", (236, 236, 232)), -.05)
    head(m, chrome(.10))
    for s in (-1, 1):
        prism([spline([(s * 1.05, .40), (s * 1.7, .46), (s * 1.7, -.6), (s * 1.12, -.5), (s * .98, -.05)], 9)], -.04, .01, chrome(.12), .012, "Chamber cover")
    magnets(n)
    bridge(chrome(.10), chrome(.08), .16, -.70)
    tail(n, chrome(.10), more=SPAN)


def pearl_neck(n):
    slab(*END, -.01, .02, pearloid("Fine pearl", (226, 222, 214), (186, 184, 188)), name="Pearl")
    fingerboard(paint("lipstick", (128, 12, 24), .22), ink("white", (236, 236, 232)), 24, "diamond", ink("white", (236, 236, 232)), -.05)
    head(pearloid("Fine pearl", (226, 222, 214), (186, 184, 188)), chrome(.10))
    slab(1.16, .80, -.16, .0, mat("Lipstick tube", (212, 212, 216), .16, 1.0, smudge=.1), HW - .06, .07, "Pickup")
    bridge(chrome(.12), chrome(.08), .16, -.70)
    tail(n, chrome(.12))


def console_top(n):
    slab(*END, -.02, .02, ALU(), name="Neck")
    fingerboard(INK(), ink("white", (236, 236, 232)), 24, "atom", ink("white", (236, 236, 232)), -.05, r=.10)
    head(ALU(), chrome(.10))
    slab(1.20, .78, -.15, .0, plastic("pickup black", (13, 12, 13), .26, .3), HW - .04, .05, "Pickup")
    for z in (1.08, .90):
        slab(z + .02, z - .02, -.16, -.1, POL(), HW - .14, .006, "Rail")
    slab(.02, -.02, -.28, .0, chrome(.09), HW - .06, .012, "Bridge")
    ash_tray(n, chrome(.12), .26, -.44)


def pedal_top(n):
    slab(*END, -.02, .02, POL(), name="Neck")
    fingerboard(INK(), ink("silver line", (206, 206, 210)), 24, "arrow", None, -.05, r=.10)
    red = ink("ruby", (214, 20, 38))
    for f in (12, 24):
        z = at(NUT, f)
        for x in (0,):
            turn([(.05 if f == 12 else .03, .001), (0, .0015)], red, (x, -.053, z), seg=48, name="Inlay")
    slab(NUT + .03, END[0], -.03, .06, ALU(), name="Keyhead")
    slab(NUT - .012, NUT + .15, -.10, .0, POL(), HW + .05, .02, "Nut block")
    turn([(.045, -HW), (.045, HW)], chrome(.06), (0, -.12, NUT + .045), "right", seg=48, name="Roller")
    slab(1.40, .62, -.05, .0, POL(), HW + .05, .03, "Cradle")
    slab(1.22, .80, -.16, .0, plastic("pickup black", (13, 12, 13), .26, .3), HW - .07, .05, "Pickup")
    for z in (1.10, .92):
        slab(z + .018, z - .018, -.168, -.1, POL(), HW - .15, .006, "Rail")
    # the changer: its fingers, one narrow disc beside the other
    slab(.34, -.72, -.10, .0, ALU(), FULL, .03, "Changer")
    k = int(2 * (HW - .07) / .046)
    for i in range(k):
        x = -(HW - .07) + .046 * (i + .5)
        turn([(.150, -.020), (.158, -.014), (.158, .014), (.150, .020)], chrome(.09), (x, -.06, 0), "right", seg=72, name="Finger")
    slab(-.17, -.50, -.30, .0, ALU(), FULL, .05, "Changer cover")
    for x in (-1.2, 1.2):
        screw(x, -.335, -.30, .05, chrome(.12))
    over(n, (-.17, -.52))


def ash_neck(n):
    slab(*END, -.01, .02, wood("ash", "z", .26, .8, size=2.4, tint=(246, 196, 122)), name="Slab")
    fingerboard(INK(), ink("white", (236, 236, 232)), 24, "atom", ink("white", (236, 236, 232)), -.05, r=.10)
    head(wood("ash", "z", .26, .8, size=2.4, tint=(246, 196, 122)), chrome(.10))
    slab(1.30, -.74, -.03, .0, chrome(.12), HW - .10, .012, "Plate")
    slab(1.16, .80, -.14, .0, plastic("pickup black", (13, 12, 13), .26, .3), HW - .16, .05, "Pickup")
    slab(.02, -.02, -.28, .0, chrome(.09), HW - .16, .012, "Bridge")
    ash_tray(n, chrome(.12), .26, -.44)


def ivory_neck(n):
    slab(*END, -.01, .02, BLACK(), name="Body")
    fingerboard(plastic("ivory board", (206, 194, 164), .30, .6), ink("black", (20, 16, 12)), 24, "dot", ink("red dot", (170, 20, 26)), -.05)
    head(BLACK(), chrome(.10))
    magnets(n)
    bridge(chrome(.10), chrome(.08), .16, -.70)
    tail(n, chrome(.10), more=SPAN)


BUILD_ = [koa, hawaiian, nickel_neck, pan_neck, bakelite_neck, pearl_neck, console_top, pedal_top, ash_neck, spider_neck, ivory_neck]


def card(zc):
    """Seen by shiny things only: light and dark bands that lean a little, as a room full of soft boxes would give."""
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((-4, -10.5, zc - 6), (4, -10.5, zc - 6), (4, -10.5, zc + 6), (-4, -10.5, zc + 6))]
    bm.faces.new(v)
    m = bpy.data.materials.new("Card")
    m.use_nodes = True
    N = Nodes(m)
    c = N.add("SeparateXYZ", {0: N.add("TexCoord").outputs["Object"]})
    x, z = c.outputs[0], N.math("SUBTRACT", c.outputs[2], zc)
    a = N.math("ADD", N.math("MULTIPLY", x, 1.9), N.math("MULTIPLY", z, .62))
    b = N.math("MULTIPLY_ADD", N.math("SINE", a), .5, .5)
    e = N.math("ADD", N.math("MULTIPLY", N.math("POWER", b, 2.2), 1.15), N.math("MULTIPLY_ADD", x, .05, .22))
    em = N.add("Emission", {"Color": (1.0, .97, .93, 1), "Strength": e})
    m.node_tree.links.new(em.outputs[0], next(q for q in m.node_tree.nodes if q.type == "OUTPUT_MATERIAL").inputs[0])
    o = solid("Card", bm, m)
    o.visible_camera = o.visible_diffuse = o.visible_shadow = False


def shoot(n, file, samples, scale):
    with made():
        BUILD_[n](n)
    scene = bpy.context.scene
    K.gpu(scene, samples)
    zc = SX(424)
    # light from above the picture (+x) and a little from the left; what the metal mirrors is a card with soft bands over it all
    K.world(.22)
    lamp("Key", (4.6, -5.0, zc + 3.4), (0, 0, zc), 420, (1.0, .95, .88), 1.8, 1.8)
    lamp("Fill", (-4.5, -4.8, zc - 3.6), (0, 0, zc), 90, (.86, .93, 1.0), 3, 3)
    lamp("Glance", (2.7, -1.5, zc - .6), (0, 0, zc), 45, (1.0, .88, .74), 4.2, .5)
    card(zc)
    cam = link(bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")))
    cam.matrix_world = Matrix(((0, 1, 0, 0), (0, 0, -1, -9), (-1, 0, 0, zc), (0, 0, 0, 1)))
    cam.data.type, cam.data.ortho_scale = "ORTHO", W / PX
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = int(W * scale), int(H * scale)
    GT.finish(scene, file, None, .42)
    f = Path(file).parent / "over.json"
    have = json.loads(f.read_text()) if f.exists() else {}
    have[str(n)] = OVER[n]
    f.write_text(json.dumps(have))


# ---- the bars: six materials, five slants, seen from above on nothing --------------------------------------------------------------------------
BAR_W, BAR_H, BAR_R = 130, 396, .172
METALS = [("Steel bar", (206, 208, 212), .16, 1.0), ("Chrome bar", (244, 246, 250), .04, 1.0), ("Glass bar", (196, 226, 230), .03, .55), ("Brass bar", (226, 178, 92), .14, 1.0),
          ("Ceramic bar", (232, 226, 214), .16, .0), ("Bone bar", (214, 190, 146), .34, .0)]


def bar(n, file, samples, scale):
    name, colour, rough, metal = METALS[n // 5]
    m = mat(name, colour, rough, metal, coat=0 if metal == 1 else 1.0)
    L = 3.02
    p = [(0, 0), (.10, 0), (BAR_R - .02, .012), (BAR_R, .035)] + [(BAR_R, L - BAR_R)] + [(BAR_R * math.cos(a), L - BAR_R + BAR_R * math.sin(a)) for a in np.linspace(.12, math.pi / 2 - .01, 14)]
    with made() as t:
        o = turn(p, m, (-L / 2, 0, 0), "right", seg=160, name="Bar")
    place([o], Matrix.Rotation(math.radians((n % 5 - 2) * SLANT), 4, "Y"))
    scene = bpy.context.scene
    K.gpu(scene, samples)
    K.world(.55)
    lamp("Key", (4.6, -5.0, 3.4), (0, 0, 0), 300, (1.0, .95, .88), 1.8, 3.8)
    lamp("Fill", (-1.5, -4.0, -4.6), (0, 0, 0), 160, (.80, .88, 1.0), 6, 1.2)
    lamp("Strip", (0, -5.0, 1.0), (0, 0, 0), 60, (1.0, 1.0, 1.0), 5, .25)
    card(0)
    cam = link(bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")))
    cam.matrix_world = Matrix(((0, 1, 0, 0), (0, 0, -1, -9), (-1, 0, 0, 0), (0, 0, 0, 1)))
    cam.data.type, cam.data.ortho_scale = "ORTHO", BAR_H / PX
    scene.camera = cam
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = int(BAR_W * scale), int(BAR_H * scale)
    scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure = "AgX", "AgX - Medium High Contrast", .30
    scene.render.image_settings.file_format, scene.render.filepath = "PNG", str(file)
    scene.render.image_settings.color_mode = "RGBA"
    bpy.ops.render.render(write_still=True)


SLANT = 4.2
