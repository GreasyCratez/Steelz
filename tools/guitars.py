"""The sixteen steel guitars of Steelz: what choosing one sets. One table for the engine, the bank and the pictures.

    python tools/guitars.py        writes src/sz_models.h
"""
import pathlib

LINKED = ["tuning", "pickup", "place", "body", "blend", "ampon", "amp", "cab", "gain", "strings", "barmat", "tone"]
# name on the knob, the long name and the line on the picture, neck picture on PLAY, then the linked values
G = [
    ("Koa Hollow", "KOA HOLLOW NECK", "one hollow box from head to tail, 1920s", 0,
     ("Open D", "Contact", 30, "Koa Long", 100, "Off", "Tiny Tube", "1x12 Tweed", 40, "Bronze", "Steel", 80)),
    ("Hawaiian", "HAWAIIAN ACOUSTIC", "a flat top with a raised nut, 1920s", 1,
     ("Low Bass A", "Contact", 30, "Flat Top", 100, "Off", "Tiny Tube", "1x12 Tweed", 40, "Bronze", "Steel", 80)),
    ("Spider Cone", "SPIDER CONE", "a wooden box, one aluminium cone, 1928", 9,
     ("Open G", "Contact", 30, "Spider", 100, "Off", "Tweed", "1x12 Tweed", 40, "Bronze", "Chrome", 85)),
    ("Three Cones", "THREE CONES", "a metal body with three small cones, 1927", 2,
     ("Low Bass G", "Contact", 30, "Three Cones", 100, "Off", "Tweed", "1x12 Tweed", 40, "Bronze", "Steel", 85)),
    ("Biscuit", "STEEL BISCUIT", "a steel body, one cone, a wooden biscuit", 2,
     ("Open D", "Contact", 30, "Biscuit", 100, "Off", "Tweed", "1x12 Tweed", 40, "Bronze", "Brass", 85)),
    ("Frying Pan", "FRYING PAN", "cast aluminium, the first electric, 1932", 3,
     ("Low Bass A", "Horseshoe", 30, "Slab", 0, "On", "Tweed", "1x12 Tweed", 42, "Nickel", "Steel", 72)),
    ("Bakelite", "BAKELITE", "moulded black plastic, chrome covers, 1930s", 4,
     ("C6 Six", "Horseshoe", 26, "Slab", 0, "On", "Tweed", "4x10 Tweed", 46, "Nickel", "Steel", 78)),
    ("Student Lap", "STUDENT LAP", "a pearly beginner's steel, 1940s", 5,
     ("E13 Six", "Blade", 34, "Slab", 0, "On", "Tiny Tube", "1x8 Practice", 48, "Flatwound", "Steel", 80)),
    ("Ash Slab", "ASH SLAB", "a plain plank with a bridge pickup, 1950s", 8,
     ("C#m7 Six", "Slab Coil", 22, "Slab", 0, "On", "Tweed", "4x10 Tweed", 52, "Nickel", "Steel", 82)),
    ("Lap Eight", "LAP EIGHT", "eight strings on the knees", 10,
     ("C6 Eight", "Horseshoe", 28, "Slab", 0, "On", "Black Panel", "1x15 Combo", 34, "Nickel", "Steel", 76)),
    ("Twin Console", "TWIN CONSOLE", "two necks of eight on four legs", 6,
     ("E13 Western", "Slab Coil", 26, "Slab", 0, "On", "Tweed", "1x15 Combo", 40, "Nickel", "Steel", 78)),
    ("Triple Neck", "TRIPLE NECK", "three necks, a tuning on each", 10,
     ("A6 Eight", "Horseshoe", 28, "Slab", 0, "On", "Tweed", "1x15 Combo", 38, "Nickel", "Steel", 74)),
    ("Cable Pedal", "CABLE PEDAL EIGHT", "the first pedals, pulled by cables, 1950s", 6,
     ("Pedal E9 8", "Slab Coil", 26, "Slab", 0, "On", "Black Panel", "4x10 Tweed", 38, "Nickel", "Steel", 80)),
    ("Single Ten", "SINGLE TEN", "ten strings, three pedals, five levers", 7,
     ("E9 Nashville", "Pedal Coil", 28, "Slab", 0, "On", "Black Panel", "1x15 Combo", 32, "Nickel", "Steel", 80)),
    ("Double Ten", "DOUBLE TEN", "E9 and C6 on one frame", 7,
     ("C6 Pedal", "Humbucker", 30, "Slab", 0, "On", "Black Panel", "1x15 Combo", 30, "Stainless", "Steel", 72)),
    ("Universal", "UNIVERSAL TWELVE", "twelve strings, both worlds on one neck", 7,
     ("Universal 12", "Humbucker", 28, "Slab", 0, "On", "Jazz Clean", "1x15 Combo", 32, "Stainless", "Steel", 78)),
]
NAMES = [g[0] for g in G]
LOOKS = 11                                                              # different necks on PLAY


def values(name):
    """What a guitar brings with it, by parameter id."""
    return dict(zip(LINKED, G[NAMES.index(name)][4]))


def write(root, params):
    at = {p[0]: p for p in params}
    rows = []
    for g in G:
        v = []
        for k, x in zip(LINKED, g[4]):
            opts = at[k][7]
            v.append(str(opts.index(x)) if isinstance(x, str) else str(x))
        rows.append("        { %d, {%s} }," % (g[3], ",".join(v)))
    out = ["// Written by tools/guitars.py: do not edit. What choosing a guitar sets.", "#pragma once", '#include "gp_params.h"', "namespace sz {",
           "constexpr int kModels = %d, kLinked = %d;" % (len(G), len(LINKED)), "struct Model { int look; short value[kLinked]; };",
           "constexpr int linkedId[kLinked] = { %s };" % ", ".join("gp::k" + k for k in LINKED), "inline const Model& model(int i)", "{", "    static const Model m[kModels] = {"]
    out += rows + ["    };", "    return m[i < 0 ? 0 : i >= kModels ? kModels - 1 : i];", "}", "}  // namespace sz"]
    (root / "src/sz_models.h").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    import sys
    root = pathlib.Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "tools"))
    import panel
    write(root, panel.params)
