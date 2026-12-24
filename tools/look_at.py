"""look_at.py - PLAY, GUITAR and PEDALS as they look with another guitar:  python tools/look_at.py "Koa Hollow" [slant]  -> build/look/"""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tools"))
import guitars, panel, tunings  # noqa: E401,E402

name, tilt = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2
d = json.loads((root / "build/params.json").read_text(encoding="utf-8"))
P, v = d["params"], guitars.values(name)
t = next(x for x in tunings.TUNINGS if x["name"] == v["tuning"])
low, use = t["notes"][::-1], tunings.cards()[1][tunings.TUNINGS.index(t)]


def put(id, x):
    lo, hi = panel.params[panel.ID[id]][3:5]
    P[panel.ID[id]]["default"] = (x - lo) / float(hi - lo)


put("guitar", guitars.NAMES.index(name)); put("look", guitars.G[guitars.NAMES.index(name)][3]); put("count", len(low) // 2 - 3); put("tilt", tilt)  # noqa: E702
for i in ("tuning", "barmat"):
    put(i, panel.params[panel.ID[i]][7].index(v[i]))
    P[panel.ID[i]]["display"] = v[i]
P[panel.ID["guitar"]]["display"] = name
for k in range(12):
    put("e%d" % (k + 1), low[k] % 12 if k < len(low) else 12)
for k in range(13):
    put("k%d" % (k + 1), use[k])
to = root / "build/look" / name
to.mkdir(parents=True, exist_ok=True)
(to / "params.json").write_text(json.dumps(d), encoding="utf-8")
subprocess.check_call([sys.executable, str(root / "tools/sz_skin.py"), str(to / "params.json"), str(to / "skin"), "--preview", str(to), "--pages", "PLAY", "GUITAR", "PEDALS"])
