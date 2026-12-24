"""The tunings of Steelz and what every pedal and knee lever does to them: one table for the engine and for the drawn chart.

    python tools/tunings.py        writes src/sz_tunings.h

String 1 comes first, as players write it (the string furthest from the player). A change is {string: semitones}. The charts of the
pedal steels are the common ones a player finds on a new guitar; where no standard exists the entry says so (see docs/DESIGN.md for the
sources). A steel without pedals gets PULLS: what a player does with a finger behind the bar, or with a palm lever.
"""
import pathlib

NOTE = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
BUTTONS = ["P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "LKL", "LKV", "LKR", "RKL", "RKR"]
MAX = 12


def midi(s):
    return NOTE.index(s[:-1]) + 12 * (int(s[-1]) + 1)


E9 = {"P1": {5: 2, 10: 2}, "P2": {3: 1, 6: 1}, "P3": {4: 2, 5: 2}, "LKL": {4: 1, 8: 1}, "LKV": {5: -1, 10: -1}, "LKR": {4: -1, 8: -1},
      "RKL": {1: 2, 2: 1, 6: -2}, "RKR": {2: -2, 9: -1}}
C6 = {"P4": {4: 2, 8: 2}, "P5": {1: 1, 5: -1, 9: 1, 10: 2}, "P6": {2: 1, 6: -1}, "P7": {3: 2, 4: 2}, "P8": {7: 1, 9: -1, 10: -3},
      "LKL": {4: -1}, "LKR": {4: 1}, "RKL": {3: -1}, "RKR": {3: 1}}
UNI = {"P1": {5: 2, 9: 2}, "P2": {3: 1, 6: 1, 10: 1}, "P3": {4: 2, 5: 2}, "P4": {6: 2, 10: 2}, "P5": {1: 1, 7: -1, 11: 1, 12: 2}, "P6": {4: 1, 8: -2},
       "P7": {5: 2, 6: 2}, "P8": {9: 1, 11: -1, 12: -3}, "LKL": {4: 1, 8: 1}, "LKV": {1: 1, 7: 1}, "LKR": {4: -1, 8: -1}, "RKL": {5: -1, 9: -1}, "RKR": {2: -1, 9: 3}}

# name, strings (1 first), changes, the names of the first pedals
TUNINGS = []


def T(name, strings, changes=None, pulls=None, names=None):
    s = strings.split()
    if pulls:
        assert not changes
        changes = {"P%d" % (k + 1): {int(p.split(":")[0]): int(p.split(":")[1])} for k, p in enumerate(pulls.split())}
    TUNINGS.append(dict(name=name, notes=[midi(n) for n in s], text=s, changes=changes or {}, pulls=bool(pulls), names=names or {}))


ABC = {"P1": "A", "P2": "B", "P3": "C"}
# ---- pedal steels
T("E9 Nashville", "F#4 D#4 G#4 E4 B3 G#3 F#3 E3 D3 B2", E9, names=ABC)
T("C6 Pedal", "G4 E4 C4 A3 G3 E3 C3 A2 F2 C2", C6)
T("Universal 12", "F#4 D#4 G#4 E4 B3 G#3 F#3 E3 B2 G#2 E2 B1", UNI, names=ABC)
T("Extended E9", "F#4 D#4 G#4 E4 B3 G#3 F#3 E3 D3 B2 G#2 E2", {**E9, "P2": {3: 1, 6: 1, 11: 1}, "LKR": {4: -1, 8: -1, 12: -1}, "LKL": {4: 1, 8: 1, 12: 1}}, names=ABC)
T("E9 of 1960", "G#4 E4 B3 G#3 F#3 E3 D3 B2 G#2 E2", {"P1": {3: 2, 8: 2}, "P2": {1: 1, 4: 1, 9: 1}, "P3": {2: 2, 3: 2}, "LKL": {2: 1, 6: 1}, "LKR": {2: -1, 6: -1}, "RKL": {4: -2}, "RKR": {7: -1}}, names=ABC)
T("Pedal E9 8", "E4 B3 G#3 F#3 D3 B2 G#2 E2", {"P1": {2: 2, 6: 2}, "P2": {3: 1, 7: 1}, "P3": {1: 2, 2: 2}, "P4": {1: -1, 8: -1}}, names=ABC)
T("Pedal B6 8", "D#4 B3 G#3 F#3 D#3 B2 G#2 F#2", {"P1": {3: 2, 7: 2}, "P2": {1: 1, 5: 1}, "P3": {2: 2, 3: 2}, "P4": {4: -1, 8: -1}})
T("Sacred E7", "G#4 E4 D4 B3 G#3 E3 D3 B2 G#2 E2", {"P1": {4: 2, 8: 2}, "P2": {1: 1, 5: 1, 9: 1}, "P3": {2: 2, 4: 2}, "LKL": {2: 1, 6: 1}, "LKR": {2: -1, 6: -1}, "RKL": {3: 2, 7: 2}, "RKR": {1: -1, 5: -1}})
# ---- eight strings, no pedals
T("C6 Eight", "G4 E4 C4 A3 G3 E3 C3 A2", pulls="1:2 2:1 3:2 3:1 4:1")
T("A6 Eight", "E4 C#4 A3 F#3 E3 C#3 A2 F#2", pulls="1:2 2:1 3:2 3:1 4:1")
T("E13 Western", "G#4 E4 C#4 B3 G#3 E3 D3 B2", pulls="1:1 2:2 3:1 4:2 5:1")
T("E13 Low", "E4 C#4 B3 G#3 F#3 D3 G#2 E2", pulls="1:2 2:1 3:2 4:1 5:1")
T("C6 A7", "E4 C4 A3 G3 E3 C#3 A2 B2", pulls="1:1 2:2 3:1 4:2 5:1")
T("Diatonic", "E4 C4 B3 A3 G3 F3 E3 C3", pulls="1:1 2:2 3:1 4:1 5:1")
T("E9 Eight", "E4 B3 G#3 F#3 E3 D3 B2 G#2", pulls="1:2 2:2 3:1 4:1 5:1")
T("A13 Eight", "E4 C#4 A3 F#3 E3 C#3 A2 G2", pulls="1:2 2:1 3:2 4:1 5:2")
T("C6 Ten", "G4 E4 C4 A3 G3 E3 C3 A2 F2 C2", pulls="1:2 2:1 3:2 3:1 4:1")
# ---- six strings
T("C6 Six", "E4 C4 A3 G3 E3 C3", pulls="1:1 2:2 2:1 3:1 4:1")
T("C6 High G", "G4 E4 C4 A3 G3 E3", pulls="1:2 2:1 3:2 3:1 4:1")
T("A6 Six", "E4 C#4 A3 F#3 E3 C#3", pulls="1:2 2:1 3:2 3:1 4:1")
T("C13 Six", "E4 C4 A3 G3 E3 A#2", pulls="1:1 2:2 2:1 3:1 4:1")
T("E13 Six", "E4 C#4 G#3 E3 D3 B2", pulls="1:2 2:1 3:1 4:1 5:2")
T("B11 Six", "E4 C#4 A3 F#3 D#3 B2", pulls="1:2 2:2 3:2 4:1 5:1")
T("C#m7 Six", "E4 C#4 G#3 E3 C#3 G#2", pulls="1:1 2:2 3:1 4:2 5:1")
T("E7 Six", "E4 B3 G#3 E3 D3 E2", pulls="1:2 2:2 3:1 4:1 5:2")
T("D9 Six", "E4 C4 A3 F#3 D3 A2", pulls="1:2 2:2 3:2 4:1 5:2")
T("Open G", "D4 B3 G3 D3 B2 G2", pulls="1:2 2:1 3:2 4:2 5:1")
T("Low Bass G", "D4 B3 G3 D3 G2 D2", pulls="1:2 2:1 3:2 4:2 5:2")
T("Open D", "D4 A3 F#3 D3 A2 D2", pulls="1:2 2:2 3:1 4:2 5:2")
T("Open E", "E4 B3 G#3 E3 B2 E2", pulls="1:2 2:2 3:1 4:2 5:2")
T("Open A", "E4 C#4 A3 E3 C#3 A2", pulls="1:2 2:1 3:2 4:2 5:1")
T("Low Bass A", "E4 C#4 A3 E3 A2 E2", pulls="1:2 2:1 3:2 4:2 5:2")
T("G6 Six", "D4 B3 G3 E3 B2 G2", pulls="1:2 2:1 3:2 4:1 5:1")
T("Dim Seven", "D4 C4 A#3 G3 E3 C#3", pulls="1:1 2:1 3:1 4:1 5:1")

NAMES = [t["name"] for t in TUNINGS]
FAMILY = {"E9 Nashville", "Extended E9", "Universal 12", "E9 of 1960"}                      # pedals that come in two orders


def lines(t, b):
    """What a button does, for the drawn cards: [(from, to)], and its strings."""
    ch = t["changes"].get(b)
    if not ch:
        return None
    seen = []
    for s in sorted(ch):
        a = NOTE[t["notes"][s - 1] % 12]
        z = NOTE[(t["notes"][s - 1] + ch[s]) % 12]
        if (a, z) not in seen:
            seen.append((a, z))
    title = t["names"].get(b, b) if not t["pulls"] else "PULL"
    return title, tuple(seen), tuple(sorted(ch))


def cards():
    """Every different card once; card 0 is empty. Returns (cards, per tuning thirteen indices)."""
    all_, use = [None], []
    for t in TUNINGS:
        row = []
        for b in BUTTONS:
            c = lines(t, b)
            if c not in all_:
                all_.append(c)
            row.append(all_.index(c) if c else 0)
        use.append(row)
    return all_, use


def moves(t):
    """The five changes the MOVES page works, by default the most played ones."""
    want = ["P1", "P2", "LKL", "LKR", "RKL", "P3", "P5", "P7", "P4", "P6", "P8", "RKR", "LKV"]
    if t["name"] == "C6 Pedal":
        want = ["P5", "P6", "P7", "LKR", "RKL", "P4", "P8"]
    if t["pulls"]:
        want = ["P1", "P2", "P3", "P4", "P5"]
    have = [b for b in want if b in t["changes"]]
    return [BUTTONS.index(b) for b in (have + have[:1] * 5)[:5]]


def write(root):
    all_, use = cards()
    out = ["// Written by tools/tunings.py: do not edit. Index 0 is the string nearest the player (the highest number).", "#pragma once", "#include <cstdint>",
           "namespace sz {", "constexpr int kTunings = %d, kButtons = %d, kMost = %d, kCards = %d;" % (len(TUNINGS), len(BUTTONS), MAX, len(all_)),
           "struct Tuning { const char* name; int n; uint8_t open[12]; int8_t change[13][12]; uint16_t has; uint8_t moves[5]; uint8_t card[13]; bool pulls, twoOrders; };",
           "inline const Tuning& tuning(int i)", "{", "    static const Tuning t[kTunings] = {"]
    for t, row in zip(TUNINGS, use):
        n = len(t["notes"])
        assert n in (6, 8, 10, 12), t["name"]
        ch = []
        for b in BUTTONS:
            v = [0] * n
            for s, d in t["changes"].get(b, {}).items():
                assert 1 <= s <= n, (t["name"], b)
                v[n - s] = d
            ch.append("{" + ",".join(map(str, v)) + "}" if any(v) else "{}")
        has = sum(1 << k for k, b in enumerate(BUTTONS) if b in t["changes"])
        out.append('        { "%s", %d, {%s}, {%s}, 0x%04x, {%s}, {%s}, %s, %s },' % (
            t["name"], n, ",".join(map(str, t["notes"][::-1])), ",".join(ch), has, ",".join(map(str, moves(t))), ",".join(map(str, row)),
            "true" if t["pulls"] else "false", "true" if t["name"] in FAMILY else "false"))
    out += ["    };", "    return t[i < 0 ? 0 : i >= kTunings ? kTunings - 1 : i];", "}", "}  // namespace sz"]
    (root / "src/sz_tunings.h").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("tunings: %d, %d different pedal cards" % (len(TUNINGS), len(all_) - 1))


if __name__ == "__main__":
    write(pathlib.Path(__file__).resolve().parents[1])
