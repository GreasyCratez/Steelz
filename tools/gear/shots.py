"""shots.py - the pictures of the sixteen guitars.

    blender -b -P shots.py -- hero|small|stage|bar [--only N ...] [--draft]
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import steels as S  # noqa: E402
from kit import *  # noqa: E402,F401,F403
import kit as K  # noqa: E402

A = K.ARGS
KIND = next(a for a in A if a in ("hero", "small", "stage", "bar"))
ONLY = [int(b) for a, b in zip(A, A[1:]) if a == "--only"]
DRAFT = "--draft" in A
OUT = Path(__file__).resolve().parent / "out"
OUT.mkdir(exist_ok=True)
SIZE = {"hero": (640, 500), "small": (130, 60)}


def hero(objs, n, w, h, file):
    legs = n >= S.ON_LEGS
    small = KIND == "small"
    if small and legs:
        gone = {o.name for o in S.LEGS}
        objs = [o for o in objs if o.name not in gone]
        for o in list(S.LEGS):
            bpy.data.objects.remove(o)
    if legs:
        S.curtain(7.5 if not small else 9, fold=1.5)
        if not small:
            S.floor()
        z = 6.2
        lamp("Key", (-6.5, -8, 17), (-3.4, .4, z), 2300, (1.0, .94, .86), 3.5, 3.5)
        lamp("Fill", (9, -13, 8), (-3, 0, z - 1), 620, (.84, .90, 1.0), 6, 6)
        lamp("Edge", (6, 5.5, 13), (-3, .5, z), 1300, (1.0, .82, .64), 2, 6).visible_glossy = False
        lamp("Edge left", (-13, 4.5, 10), (-3.5, .5, z), 900, (.78, .86, 1.0), 1.6, 6)
        lamp("Front card", (-6, -22, 3), (-3.4, 0, z), 420, (1.0, .97, .94), 14, 4)
        lamp("Curtain", (-3.4, 1.5, 19), (-3.4, 7.5, 7), 1100, (1.0, .42, .34), 5, 1.2, 100).visible_glossy = False
        lamp("Floor", (-3.4, -3, 15), (-3.4, 0, 0), 420, (1.0, .9, .8), 1.2, 1.2, 50)
        yaw, pitch, fill, exp = (-14, 40, (.95, .90), .20) if small else (-27, 30, (.93, .92), .20)
    else:
        a = 90 if small else 51 if n not in (0, 1, 2, 3, 4) else 49
        S.place([o for o in objs if o.parent is None], Matrix.Rotation(math.radians(-a), 4, "Y"))
        bpy.context.view_layer.update()
        S.curtain(3.4, fold=1.15)
        pts = [o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" for c in o.bound_box]
        x, z = (min(p.x for p in pts) + max(p.x for p in pts)) / 2, (min(p.z for p in pts) + max(p.z for p in pts)) / 2
        lamp("Key", (x - 5, -8, z + 7), (x, 0, z), 950, (1.0, .94, .86), 3, 4)
        lamp("Fill", (x + 7, -9, z - 2), (x, 0, z), 210, (.84, .90, 1.0), 5, 7)
        lamp("Edge", (x + 5.5, 1.8, z + 4), (x, .2, z), 420, (1.0, .82, .64), 1, 6)
        lamp("Edge left", (x - 6.5, 1.6, z - 1), (x, .2, z), 330, (.78, .86, 1.0), 1, 6)
        lamp("Front card", (x + 5, -20, z + 6), (x, 0, z), 300, (1.0, .98, .95), 14, 6)
        lamp("Curtain", (x, 1.6, z + 7.5), (x, 3.4, z + .5), 200, (1.0, .42, .34), 5, .6, 110)
        yaw, pitch, fill, exp = (-3, 6, (.96, .92), .35) if small else (-9, 8, (.93, .93), .32)
    names = {o.name for o in objs}
    objs = [o for o in bpy.data.objects if o.name in names]
    K.shoot(objs, w, h, file, yaw=yaw, pitch=pitch, fill=fill, samples=40 if DRAFT else 200, scale=1 if DRAFT and not small else 2 if not small else 4, exposure=exp, dist=34)


def one(n):
    K.reset()
    K.CLOTH = 1.75
    K.random.seed(n)
    K.world(1.15)
    S.LEGS.clear()
    t0 = time.time()
    if KIND == "stage":
        import necks
        return necks.shoot(n, OUT / ("stage_%02d.png" % n), 48 if DRAFT else 200, 1 if DRAFT else 2)
    if KIND == "bar":
        import necks
        return necks.bar(n, OUT / ("bar_%02d.png" % n), 64, 2)
    with K.made() as new:
        S.BUILD[n]()
    print("  built in %.1f s" % (time.time() - t0), flush=True)
    hero(new.objs, n, *SIZE[KIND], OUT / ("%s_%02d.png" % (KIND, n)))


for n in ONLY or range({"stage": 11, "bar": 30}.get(KIND, 16)):
    print("Rendering", KIND, n, flush=True)
    one(n)
    print("  done", flush=True)
