"""sz_render.py - the panels, rendered in Blender 5.x (Cycles).

    python tools/sz_paint.py
    blender -b -P tools/sz_render.py -- --all [--draft]
    blender -b -P tools/sz_render.py -- --page PLAY [--page AMP ...] [--draft]

Writes tools/chassis/plate_<page>.png, plate_<page>_on.png (every key lit) for pages with keys, and pointer.json (where a
knob's cap sits relative to its place on the panel). The MPC build never runs Blender; the plates are checked in.
"""
import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sz_blend import *  # noqa: E402,F401,F403
from sz_blend import ARGS, DRAFT, OUT, ST, CT, T as TILT, Z, box, grain, lamp, lathe, material, projected, setup_scene, slab, srgb, wx, wy  # noqa: E402
import sz_geom as G  # noqa: E402
import panel  # noqa: E402

L = panel.THEME
PAGES = G.PAGES if "--all" in ARGS else [b for a, b in zip(ARGS, ARGS[1:]) if a == "--page"]


def brushed(name, colour):
    """Aluminium, brushed along the end plate, with soft light and dark bands down its length."""
    m = material(name, colour, 1.0, 0.26)
    nt = m.node_tree
    bsdf, geo = nt.nodes["Principled BSDF"], nt.nodes.new("ShaderNodeNewGeometry")
    for scale, out, lo, hi in (((90, .8, 1), "Roughness", .34, .52), ((1.4, .42, 1), "Base Color", .07, .34)):
        mp, noise, ramp = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMapRange")
        mp.inputs["Scale"].default_value = scale
        noise.inputs["Scale"].default_value = 1.0
        noise.inputs["Detail"].default_value = 3.0
        ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = .34, .66
        ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = lo, hi
        nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
        nt.links.new(ramp.outputs["Result"], bsdf.inputs[out])
    return m


def render_page(page, on=False):
    scene = setup_scene(exposure=L.get("exposure", 0.86))
    PANEL = srgb(L["panel"])
    body = material("Knob", srgb(L["knob"]), L.get("knob_metal", 0.0), 0.40, 0.0, 0.32)
    top = material("Knob cap", srgb(L["knob_cap"]), 0.0, 0.58, 0.0, 0.20)
    collar = material("Collar", srgb(L["collar"]), 1.0, 0.26)
    bezel = material("Bezel", srgb(L["bezel"]), L.get("bezel_metal", 0.0), 0.34, 0.15)
    rim = material("Window rim", (0.007, 0.006, 0.008), 0.0, 0.28, 0.4)
    slot = material("Slot", (0.002, 0.002, 0.003), 0.0, 0.8)
    glass = material("Readout glass", (0.007, 0.006, 0.005), 0.0, 0.45, 0.0, 0.10)
    lens = material("Big glass", (0.004, 0.004, 0.004), 0.0, 0.45, 0.0, 0.05)
    steel = material("Screw", srgb(L["screw"]), 1.0, 0.30)
    base = material("Chassis", (0.010, 0.009, 0.012), 0.0, 0.6)
    rubber = material("Rubber", (0.006, 0.006, 0.007), 0.0, 0.55, 0.0, 0.3)
    R, KH = G.KNOB

    def knob(px, py):
        x, y, h = wx(px), wy(py, Z), KH
        lathe(scene, "Knob skirt", x, y, Z, [(0, 0.965 * R, 0), (0.03 * h, R, 0), (0.09 * h, R, 0), (0.13 * h, 0.95 * R, 0),
                                             (0.22 * h, 0.76 * R, 0), (0.24 * h, 0.70 * R, 0)], body)
        lathe(scene, "Knob grip", x, y, Z, [(0.20 * h, 0.735 * R, 0), (0.25 * h, 0.735 * R, 1), (0.86 * h, 0.70 * R, 1), (0.90 * h, 0.695 * R, 0)],
              body, flutes=L.get("flutes", 40), depth=0.05, seg=360)
        lathe(scene, "Knob collar", x, y, Z, [(0.89 * h, 0.70 * R, 0), (0.95 * h, 0.70 * R, 0), (0.995 * h, 0.655 * R, 0), (h, 0.60 * R, 0)], collar)
        lathe(scene, "Knob cap", x, y, Z, [(0.99 * h, 0.61 * R, 0), (1.012 * h, 0.585 * R, 0), (1.008 * h, 0.40 * R, 0), (1.004 * h, 0.02 * R, 0)], top)

    def rims(q, w, z, h, mat, bevel):
        x0, y0, x1, y1 = q
        for a in ((x0 - w, y0 - w, x1 + w, y0), (x0 - w, y1, x1 + w, y1 + w), (x0 - w, y0 - w, x0, y1 + w), (x1, y0 - w, x1 + w, y1 + w)):
            slab("Rim", *a, Z + z, h, mat, bevel, 4)

    def window(q):
        x0, y0, x1, y1 = q
        slab("Well", x0 - 2, y0 - 2, x1 + 2, y1 + 2, Z + 0.004, 0.02, slot, 0)
        slab("Glass", x0, y0, x1, y1, Z + 0.012, 0.02, glass, 0)
        rims(q, 4, 0.045, 0.06, rim, 0.014)

    def big_glass(q):
        x0, y0, x1, y1 = q
        slab("Big well", x0 - 3, y0 - 3, x1 + 3, y1 + 3, Z + 0.005, 0.02, slot, 0)
        slab("Big glass", x0, y0, x1, y1, Z + 0.014, 0.02, lens, 0)
        rims(q, 6, 0.065, 0.09, bezel, 0.020)

    def foot(q, kind, pic, down):
        """A pedal (or a knee lever) of cast aluminium with rubber ribs, and a jewel that is lit while it is held."""
        x, y, w, h = q
        slab("Pedal well", x, y, x + w, y + h, Z + 0.006, 0.02, slot, 0)
        z = Z + (0.10 if down else 0.20)
        face = projected(material("Pedal face", (.5, .5, .5), 1.0, 0.30, 0.0), "keys_%s_%s.png" % (page.lower(), "on" if on else "off"), 0, 0, G.W, G.H, z, top_only=srgb((196, 198, 204)))
        cx = x + w / 2.0
        half = w / 2.0 - 5 if kind == "pedal" else min(w * .30, 26)
        top = y + 27
        if kind == "pedal":
            slab("Pedal", cx - half, top, cx + half, y + h - 6, z, 0.16, face, 0.045, 6)
            n = int((h - 27 - 6 - 40) / 9)
            for k in range(n):
                slab("Rib", cx - half + 7, top + 7 + 9 * k, cx + half - 7, top + 12 + 9 * k, z + 0.035, 0.05, rubber, 0.014, 4)
        else:                                                      # a paddle on its arm
            slab("Lever arm", cx - 5, top - 2, cx + 5, top + 26, z - 0.02, 0.10, face, 0.02, 4)
            slab("Lever", cx - half, top + 16, cx + half, y + h - 6, z, 0.16, face, 0.060, 8)
        jewel = material("Jewel", srgb((255, 40, 52)) if down else srgb((86, 6, 16)), 0.0, 0.12, 1.0)
        if down:
            b = jewel.node_tree.nodes["Principled BSDF"]
            b.inputs["Emission Color"].default_value = (*srgb((255, 60, 64)), 1)
            b.inputs["Emission Strength"].default_value = 1.5
        jx, jy = wx(cx), wy(y + 13, Z)
        lathe(scene, "Jewel ring", jx, jy, Z, [(0, .098, 0), (.05, .098, 0), (.06, .088, 0), (.05, .072, 0)], collar, seg=64)
        lathe(scene, "Jewel", jx, jy, Z, [(.03, .073, 0), (.055, .068, 0), (.080, .045, 0), (.088, .01, 0)], jewel, seg=48)

    def keys():
        side = {k: srgb(L["key_" + k]) for k in ("a", "b", "pad", "on", "pad_on")}
        mats = {}
        for box_, pic_, kind, *_ in G.keys(page).values():
            x, y, w, h = box_
            if kind in ("pedal", "lever"):
                foot(box_, kind, pic_, on)
                continue
            slab("Key well", x, y, x + w, y + h, Z + 0.006, 0.02, slot, 0)
            kind = ("pad_on" if kind == "pad" else "on") if on else kind
            if kind not in mats:
                m = material("Key " + kind, side[kind], 0.0, 0.30, 0.35, 0.25)
                mats[kind] = projected(m, "keys_%s_%s.png" % (page.lower(), "on" if on else "off"), 0, 0, G.W, G.H, Z + 0.12, top_only=side[kind],
                                       emit=0.22 if on else 0.0)
            slab("Key cap", *G.cap(box_), Z + 0.12, 0.14, mats[kind], 0.040, 5)

    def screw(px, py, r=0.075):
        x, y = wx(px), wy(py, Z)
        lathe(scene, "Screw", x, y, Z, [(0, r, 0), (0.02, r, 0), (0.035, 0.8 * r, 0), (0.04, 0.5 * r, 0), (0.04, 0.01, 0)], steel, seg=48)
        box("Screw slot", (x, y, Z + 0.04), (1.5 * r, 0.22 * r, 0.02), slot, 0)

    slab("Chassis", -120, -120, G.W + 120, G.H + 160, 0.10, 0.4, base, 0)
    panel_m = grain(projected(material("Panel", PANEL, L.get("panel_metal", 0.0), L.get("panel_rough", 0.6), L.get("panel_coat", 0.0), 0.15),
                              "print_%s.png" % page.lower(), 0, 0, G.W, G.H, Z, top_only=PANEL), 420.0, 0.02)
    slab("Panel", G.CHEEK - 2, -60, G.W - G.CHEEK + 2, G.H + 90, Z, 0.30, panel_m, 0.02, 3)
    cheek = projected(material("Cheek", srgb(L["wood"][1]), 0.0, 0.34, 0.25, 0.15), "print_cheek.png", 0, 0, G.W, G.H, Z + 0.34, top_only=srgb(L["wood"][1]))
    slab("Cheek L", -80, -90, G.CHEEK, G.H + 140, Z + 0.34, 0.9, cheek, 0.06, 8)
    slab("Cheek R", G.W - G.CHEEK, -90, G.W + 80, G.H + 140, Z + 0.34, 0.9, cheek, 0.06, 8)
    if "piping" in L:
        pipe = material("Piping", srgb(L["piping"]), 1.0, 0.30)
        slab("Pipe L", G.CHEEK, -60, G.CHEEK + 5, G.H + 90, Z + 0.06, 0.1, pipe, 0.024, 6)
        slab("Pipe R", G.W - G.CHEEK - 5, -60, G.W - G.CHEEK, G.H + 90, Z + 0.06, 0.1, pipe, 0.024, 6)

    for _, cell, _ in G.cells(page):
        p = G.parts(cell)
        knob(*p["knob"])
        window(p["window"])
    if page == "PLAY":                                             # the neck and all that moves on it is laid in by the skin
        big_glass(G.STAGE)
    if page == "GUITAR":
        big_glass(G.HERO)
        for k in range(16):
            x, y = G.THUMB_X + G.THUMB_DX * (k % 2), G.THUMB_Y + G.THUMB_DY * (k // 2)
            slab("Frame", x - 2, y - 2, x + G.THUMB_W + 2, y + G.THUMB_H + 2, Z + 0.03, 0.05, bezel, 0.012, 4)
    if page == "PEDALS":
        for k in range(13):
            x, y = G.card_at(k)
            slab("Card", x, y, x + G.CARD_W, y + G.CARD_H, Z + 0.014, 0.02, lens, 0)
            rims((x, y, x + G.CARD_W, y + G.CARD_H), 2, 0.04, 0.05, bezel, 0.010)
        for k in range(12):
            x, y, w, h = G.list_at(k + 1)
            slab("String", x, y, x + w, y + h, Z + 0.014, 0.02, lens, 0)
            rims((x, y, x + w, y + h), 1.5, 0.04, 0.05, bezel, 0.008)
    if G.has_scene(page):
        big_glass(G.SCENE)
    if page in ("STRUM", "PICK", "MOVES", "SONG"):
        x0, n, w = (G.SONG_X, 8, G.SONG_W) if page == "SONG" else (G.GRID_X, 16, G.STEP_W)
        slab("Lights", x0, G.HEAD_Y, x0 + n * w, G.HEAD_Y + G.HEAD_H, Z + 0.006, 0.02, glass, 0)
    keys()
    screw(50, G.HEADER_Y)
    screw(G.W - 50, G.HEADER_Y)

    # the house studio: warm key, soft front, cool right edge, a strip behind
    lamp("Key softbox", (-8, 6, 15), 760, (1.0, 0.97, 0.92), 9, 6)
    lamp("Front fill", (2, -12, 9), 300, (1.0, 0.98, 0.96), 14, 4)
    lamp("Right edge", (12, 2, 7), 230, (0.90, 0.95, 1.0), 4, 8)
    lamp("Back strip", (0, 10, 7), 220, (1.0, 0.95, 0.88), 13, 1.2)
    bpy.ops.object.camera_add(location=(0, -ST * 40, CT * 40), rotation=(TILT, 0, 0))
    cam = bpy.context.object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = G.W / G.PPU
    cam.data.clip_end = 500
    scene.camera = cam
    (OUT / "pointer.json").write_text(json.dumps(dict(dy=round(-KH * 1.008 * ST * G.PPU, 2), rx=round(R * G.CAP * G.PPU, 2),
                                                      ry=round(R * G.CAP * CT * G.PPU, 2)), indent=1) + "\n")
    scene.render.filepath = str(OUT / ("%s_%s%s.png" % ("draft" if DRAFT else "plate", page.lower(), "_on" if on else "")))
    bpy.ops.render.render(write_still=True)


for name in PAGES:
    print("Rendering", name, flush=True)
    render_page(name)
    if G.keys(name):
        render_page(name, True)
