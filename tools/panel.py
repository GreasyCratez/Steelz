"""Steelz: the ordered parameter list (ids and order are permanent once released) and the pages it sits on.

    python tools/panel.py        writes src/gp_params.h, src/sz_tunings.h, src/sz_models.h and refreshes plugin.json
"""
import pathlib
import sys

root = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tools"))
import guitars  # noqa: E402
import sz_contract as C  # noqa: E402
import tunings  # noqa: E402
from sz_contract import add, choice, col, page, params, pages, ref, toggle, whole  # noqa: E402,F401

NAME, VERSION, UID = "Steelz", "0.1.0", "Stlz"
DESCRIPTION = (
    "Steel guitars, physically modelled (no samples): sixteen of them, from a hollow koa box of the 1920s over resonators, the "
    "frying pan and lap steels to consoles and a universal twelve-string pedal steel. Thirty-four tunings with their pedals and knee "
    "levers; a player that puts the bar, the feet and the picks where a chord needs them; a bar and pedals you can work by hand, "
    "and sequencers for picks, strums, pedals and chords."
)
NOTES_ = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
TYPES = ["Maj", "min", "7", "Maj7", "m7", "sus2", "sus4", "add9", "m add9", "6", "9", "5", "dim", "aug", "m7b5", "7sus4"]
STRUMS = ["Long Notes", "Half Notes", "Ballad", "Two Step", "Boom Chop", "Back Beat", "Chop", "Western Swing", "Shuffle Stab", "Hula", "Slack Key",
          "Off Beat", "Charleston", "Push", "Eighths", "Sixteenths", "Answer", "Testify", "Train", "Slow Roll"]
PICKINGS = ["Forward Roll", "Rise And Fall", "Slow Climb", "Ballad", "Thumb And Grip", "Sixths", "Banjo", "Square Roll", "Waterfall", "Island Night",
            "Sparse", "Three Three 2", "Stairs", "Harp", "Top Line", "Tremolo"]
MOVES = ["None", "Press And Lift", "Late Lift", "Resolve", "First Only", "See Saw", "Knee", "Sigh", "Cry", "Walk", "Dips", "Slow Wave", "Flutter", "Everything"]
SONGS = ["I IV V I", "I V vi IV", "Honky Tonk", "Teardrop", "Long Highway", "Island Vamp", "Moonlight", "Western Swing", "ii V I", "Blues", "Praise",
         "Minor Trail", "Canyon", "Drift", "Lo-Fi Loop", "Andalusia", "Slow Orbit", "One Chord"]
STRINGSETS = ["Nickel", "Stainless", "Ground", "Flatwound", "Bronze", "Silk", "Gut", "Piano Wire"]
BARMATS = ["Steel", "Chrome", "Glass", "Brass", "Ceramic", "Bone"]
PICKUPS = ["Horseshoe", "Blade", "Slab Coil", "Soap Bar", "Pedal Coil", "Humbucker", "Slim Tube", "Contact"]
BODIES = ["Koa Long", "Koa Parlor", "Flat Top", "Spider", "Three Cones", "Biscuit", "Slab", "Banjo Head", "Tea Chest", "Oil Drum", "Wine Glass", "Icebox"]
AMPS = ["Tweed", "Black Panel", "Chime", "Plexi", "Brit Lead", "Modern", "Jazz Clean", "Tiny Tube", "Dying 9 Volt", "Runaway"]
CABS = ["1x8 Practice", "1x12 Tweed", "4x10 Tweed", "2x12 Black", "2x12 Chime", "4x12 Green", "4x12 Vintage", "4x12 Slant", "2x12 Jazz",
        "1x15 Combo", "Record Crate", "Oil Drum", "Gramophone", "Pocket Radio", "Telephone", "Fish Tank", "Rotor", "Torn Cone", "Glass Jug", "Toy Robot", "Direct"]
RATES = ["1/8", "1/16", "1/8 T", "1/16 T"]
STEPS = ["Rest", "Sweep", "Back", "Chop", "Bass", "Pinch"]
D = guitars.values("Single Ten")                                        # the guitar a new instance opens with


def linked(id, name, opts):
    choice(id, name, opts, opts.index(D[id]))


# ---- PLAY and its knobs --------------------------------------------------------------------------------------------------------------------------
page("PLAY")
page("KNOBS")
add("volume", "Volume", -8.0, -40.0, 6.0, "dB", dec=1, hidden=True)          # parameter 0: nudged by the MPC on every load
col("HANDS")
choice("play", "Play", ["Strum", "Pattern", "Picking", "Notes", "Lead"], 1)
choice("strumpat", "Strumming", STRUMS, 0)
choice("pickpat", "Picking", PICKINGS, 0)
choice("song", "Song", ["Off", "On Held", "Auto"], 0)
col("THE BAR")
for i in ("glide", "vib", "scoop", "block"):
    ref(i)
col("THE STEEL")
for i in ("guitar", "tuning", "movepat", "swell"):
    ref(i)
col("SOUND")
for i in ("gain", "echo", "room", "volume"):
    ref(i)
for k in range(1, 9):
    toggle("p%d" % k, "Chord Pad %d" % k)
add("plate", "Strings Across", 0.5, 0, 1, "", dec=3, hidden=True)             # the picking strip
add("platex", "Strings Along", 0.6, 0, 1, "", dec=3, hidden=True)
add("neckx", "Bar Along", 0.4, 0, 1, "", dec=4, hidden=True)                  # a finger on the bar
add("necky", "Bar Shake", 0.3, 0, 1, "", dec=3, hidden=True)
for k in range(1, 9):
    toggle("f%d" % k, "Pedal %d" % k)
for k, n in enumerate(["Left", "Up", "Right"]):
    toggle("f%d" % (9 + k), "Left Knee %s" % n)
for k, n in enumerate(["Left", "Right"]):
    toggle("f%d" % (12 + k), "Right Knee %s" % n)

page("GUITAR")
col("THE STEEL")
choice("guitar", "Guitar", guitars.NAMES, guitars.NAMES.index("Single Ten"))
linked("tuning", "Tuning", tunings.NAMES)
linked("pickup", "Pickup", PICKUPS)
linked("barmat", "Bar", BARMATS)
page("PEDALS")
col("THE RIG")
ref("tuning")
choice("order", "Pedal Order", ["A B C", "C B A"], 0)
add("ptime", "Pedal Time", 28)
add("path", "Bar Or Pedals", 42)

# ---- the sequencers ----------------------------------------------------------------------------------------------------------------------------------
page("PICK")
col("PICK")
ref("pickpat")
choice("prate", "Pick Rate", RATES, 1)
whole("plen", "Pick Steps", 16, 1, 16)
add("thumb", "Thumb", 50)
page("MOVES")
col("MOVES")
choice("movepat", "Movement", MOVES, 0)
choice("mrate", "Move Rate", RATES, 1)
whole("mlen", "Move Steps", 16, 1, 16)
ref("ptime")
page("STRUM")
col("STRUM")
ref("strumpat")
choice("srate", "Strum Rate", RATES, 1)
whole("slen", "Strum Steps", 16, 1, 16)
add("swing", "Swing", 0)
page("SONG")
col("SONG")
choice("prog", "Changes", SONGS, 0)
ref("song")
choice("bars", "Chord Length", ["1/2 Bar", "1 Bar", "2 Bars", "4 Bars"], 1)
whole("songlen", "Song Steps", 4, 1, 8)
for k in range(1, 17):
    choice("s%02d" % k, "Strum %d" % k, STEPS, 5 if k == 1 else 0, hidden=True)
for k in range(1, 17):
    toggle("a%02d" % k, "Accent %d" % k, 1 if k == 1 else 0)
for string in range(6, 0, -1):
    for k in range(1, 17):
        toggle("n%d%02d" % (string, k), "String %d Step %d" % (string, k))
for row in range(1, 7):
    for k in range(1, 17):
        toggle("m%d%02d" % (row, k), ("Move %d Step %d" % (row, k)) if row < 6 else "Dip Step %d" % k)
for k in range(1, 9):
    choice("l%d" % k, "Song Step %d" % k, ["Chord %d" % c for c in range(1, 9)], [0, 1, 2, 0, 0, 1, 2, 0][k - 1], hidden=True)
page("CHORDS")
CHORDS = [(4, 0), (9, 0), (11, 0), (11, 2), (6, 1), (1, 1), (4, 2), (9, 9)]     # I IV V I in E
for a in (1, 3, 5, 7):
    col("CHORDS %d + %d" % (a, a + 1))
    for k in (a, a + 1):
        choice("c%dr" % k, "Chord %d" % k, NOTES_, CHORDS[k - 1][0])
        choice("c%dt" % k, "Chord %d Type" % k, TYPES, CHORDS[k - 1][1])

# ---- the sound ------------------------------------------------------------------------------------------------------------------------------------------
page("STRINGS")
col("STRINGS")
linked("strings", "Strings", STRINGSETS)
add("sustain", "Sustain", 50)
add("age", "String Age", 28)
add("couple", "Sympathy", 35)
col("THE PICKS")
add("edge", "Pick Edge", 55)
add("pickpos", "Pick Place", 34)
add("scrape", "Pick Noise", 25)
add("velo", "Velocity", 70)
col("THE BAR")
add("weight", "Bar Weight", 65)
add("noise", "Bar Noise", 30)
add("block", "Blocking", 25)
add("slant", "Bar Slant", 0, -3, 3, "fr", dec=1)
col("WILD")
add("chime", "Chimes", 0)
add("drone", "Endless Bow", 0)
add("buzz", "Buzz", 0)
add("stiff", "Metal", 0)
page("TONE")
col("PICKUP")
ref("pickup")
add("place", "Pickup Place", D["place"])
add("tone", "Tone", D["tone"])
add("level", "Pickup Level", 50)
col("BODY")
linked("body", "Body", BODIES)
add("blend", "Body Blend", D["blend"])
add("size", "Body Size", 50)
add("mic", "Microphone", 40)
col("VOLUME PEDAL")
add("swell", "Swell", 0)
add("swellt", "Swell Time", 40)
add("foot", "Volume Pedal", 100)
choice("ampon", "Amp Power", ["Off", "On"], 1 if D["ampon"] == "On" else 0)
col("TUNING")
add("tune", "Fine Tune", 0, -100, 100, "ct")
add("sweet", "Sweet Thirds", 45)
add("drift", "Drift", 22)
whole("octave", "Octave", 0, -1, 1, "oct")
page("SPACE")
col("REVERB")
add("room", "Reverb", 34)
add("roomsize", "Room Size", 50)
add("dark", "Dark", 45)
add("late", "Distance", 35)
col("ECHO")
add("echo", "Echo", 0)
choice("etime", "Echo Time", ["1/16", "1/8 T", "1/8", "1/8 .", "1/4", "1/4 .", "Slap", "Short"], 6)
add("erep", "Repeats", 28)
add("etone", "Echo Tone", 45)
col("MOTION")
add("trem", "Tremolo", 0)
add("tremr", "Tremolo Rate", 5.4, 0.5, 14, "Hz", "log", dec=1)
add("chorus", "Chorus", 0)
add("width", "Width", 100, 0, 200)
col("COLOUR")
add("warm", "Warmth", 0)
add("low", "Low End", 0, -12, 12, "dB", dec=1)
add("high", "High End", 0, -12, 12, "dB", dec=1)
add("press", "Pressure", 40)

page("AMP")
col("AMP")
linked("amp", "Amp", AMPS)
add("gain", "Gain", D["gain"])
add("master", "Master", 40)
add("sag", "Sag", 45)
col("AMP TONE")
add("bass", "Bass", 48)
add("middle", "Middle", 50)
add("treble", "Treble", 54)
add("presence", "Presence", 45)
col("CABINET")
linked("cab", "Cabinet", CABS)
add("cabmic", "Mic Place", 40)
add("air", "Air", 14)
add("wild", "Wild", 50)
page("HAND")
col("KEYS")
choice("keys", "Keys", ["Pads", "Scale", "Held"], 0)
choice("key", "Key", NOTES_, 4)
choice("scale", "Scale", ["Major", "Minor", "Dorian", "Mixolydian"], 0)
choice("hold", "Hold", ["Off", "On"], 0)
col("GRIP")
choice("voicing", "Grip", ["Wide", "Four", "High Three", "Low Three", "Pair"], 1)
whole("position", "Lowest Fret", 0, 0, 12)
choice("full", "Chords", ["True Steel", "Full"], 1)
add("speed", "Sweep Speed", 26)
col("STROKE")
add("human", "Human", 22)
add("upstroke", "Back Strokes", 60)
add("release", "Release", 42)
add("snap", "Fret Snap", 80)
col("SLIDE")
add("glide", "Slide Time", 34)
add("scoop", "Scoop", 0)
add("vib", "Vibrato", 22)
add("vrate", "Vibrato Rate", 5.4, 0.5, 12, "Hz", "log", dec=1)

# ---- the pictures the engine drives -------------------------------------------------------------------------------------------------------------------------
SWING, ZONES, CARDS = 6, 6, len(tunings.cards()[0])
COUNTS = [6, 8, 10, 12]
SOUND = len(params)
add("barx", "Bar Shown", 0.3, 0, 1, "", dec=4, hidden=True)
for k in range(1, 13):
    whole("w%d" % k, "Swing %d" % k, 0, 0, SWING * ZONES - 1, hidden=True)
for k in range(1, 13):
    whole("i%d" % k, "In Chord %d" % k, 0, 0, 1, hidden=True)
for k in range(1, 14):
    whole("o%d" % k, "Lamp %d" % k, 0, 0, 1, hidden=True)
for k in range(1, 13):
    whole("u%d" % k, "Sounds %d" % k, 12, 0, 12, hidden=True)
T0 = tunings.TUNINGS[tunings.NAMES.index(D["tuning"])]
for k in range(1, 13):
    whole("e%d" % k, "Open %d" % k, (T0["notes"][::-1][k - 1] % 12) if k <= len(T0["notes"]) else 12, 0, 12, hidden=True)
for k in range(1, 14):
    whole("k%d" % k, "Card %d" % k, tunings.cards()[1][tunings.NAMES.index(D["tuning"])][k - 1], 0, CARDS - 1, hidden=True)
for k in range(1, 6):
    whole("r%d" % k, "Move Card %d" % k, tunings.cards()[1][tunings.NAMES.index(D["tuning"])][tunings.moves(T0)[k - 1]], 0, CARDS - 1, hidden=True)
whole("count", "Strings Shown", COUNTS.index(len(T0["notes"])), 0, 3, hidden=True)
whole("look", "Neck Shown", 7, 0, guitars.LOOKS - 1, hidden=True)
whole("tilt", "Tilt Shown", 2, 0, 4, hidden=True)
whole("stepnow", "Step Now", 0, 0, 16, hidden=True)
whole("movenow", "Move Now", 0, 0, 16, hidden=True)
whole("songnow", "Song Now", 0, 0, 8, hidden=True)
whole("glow", "Glow", 0, 0, 7, hidden=True)
# ---- the player's own, behind the pictures: programs leave them alone -----------------------------------------------------------------------------------------
choice("keymode", "Keyboard", ["Pads", "Chord", "Strings", "Notes"], 0, hidden=True)
choice("keychord", "Key Chord", ["In Key"] + TYPES, 1, hidden=True)
add("bary", "Bar Middle", 0.5, 0, 1, "", dec=1, hidden=True)               # never moves: the picture of the bar needs a height
ID = C.finish()
TABS = [("PLAY", 0, 0), ("KNOBS", 0, 1), ("GUITAR", 1, 0), ("PEDALS", 1, 1), ("PICK", 2, 0), ("MOVES", 2, 1), ("STRUM", 2, 2), ("SONG", 3, 0), ("CHORDS", 3, 1),
        ("STRINGS", 4, 0), ("TONE", 4, 1), ("SPACE", 4, 2), ("AMP", 5, 0), ("HAND", 5, 1)]

THEME = dict(                                                          # rosewood body, black fretboards bound in aluminium, pearl and ruby inlays
    wood=((30, 13, 10), (76, 38, 26), (124, 68, 46)), fret=(150, 148, 150), inlay=((226, 222, 212), (222, 66, 84)), panel=(17, 16, 18), ink=(238, 234, 226), soft=(182, 176, 174), rule=(150, 128, 116), frame=(204, 204, 208),
    tab=(226, 222, 214), tabtext=(26, 21, 25), accent=(240, 44, 62), warm=(255, 238, 220), focus=(248, 84, 98),
    knob=(188, 190, 196), knob_metal=1.0, knob_cap=(20, 18, 21), collar=(244, 244, 248), pointer=(250, 246, 238), bezel=(210, 212, 218), bezel_metal=1.0,
    screw=(214, 216, 222), cheek=(200, 202, 208), piping=(214, 216, 222), panel_rough=0.46, panel_coat=0.10, exposure=0.84,
    key_a=(240, 235, 226), key_b=(196, 190, 188), key_pad=(240, 235, 226), key_on=(236, 34, 54), key_ink=(44, 36, 40), key_soft=(150, 142, 142),
    key_on_ink=(255, 244, 238), key_pad_on=(226, 40, 56), pad_ink=(26, 18, 22), pick=((206, 22, 42), (74, 4, 16)),
)
TILE_ACCENT = "#ffe8283c"
SUBTITLE = {
    "PLAY": "", "KNOBS": "how it plays, how it sounds", "GUITAR": "sixteen steels, their tunings, their pickups", "PEDALS": "what every pedal and knee lever does",
    "PICK": "six picks, sixteen steps", "MOVES": "pedals, levers and dips in time", "STRUM": "sixteen steps for the right hand", "SONG": "up to eight chords, in turn",
    "CHORDS": "the eight chords on the pads", "STRINGS": "what rings, and what touches it", "TONE": "pickup, body, volume pedal, tuning",
    "SPACE": "echo, reverb, motion", "AMP": "ten amps, twenty-one cabinets", "HAND": "keys, grip, stroke, slide",
}
SHORT = {
    "prate": "Rate", "plen": "Steps", "mrate": "Rate", "mlen": "Steps", "srate": "Rate", "slen": "Steps", "songlen": "Steps", "bars": "Each Chord", "ptime": "Pedal Time",
    "path": "Bar / Foot", "age": "Age", "pickpos": "Place", "scrape": "Noise", "edge": "Edge", "weight": "Weight", "noise": "Noise", "slant": "Slant", "place": "Place",
    "order": "Order", "level": "Level", "blend": "Blend", "size": "Size", "swellt": "Time", "roomsize": "Size", "etime": "Time", "etone": "Tone", "tremr": "Trem Rate",
    "cabmic": "Mic Place", "upstroke": "Back Level", "vrate": "Vib Rate", "sweet": "Sweet 3rds", "foot": "Pedal", "ampon": "Amp Power", "tune": "Fine Tune", "movepat": "Moves",
}
for _k in range(1, 9):
    SHORT["c%dt" % _k] = "Type %d" % _k
SCENES = {"AMP": ("THE STACK", ["Amp on the shelf, cabinet below.", "Wild: the odd ones get odder."])}
SCENE_PARAM = {"AMP": [("amp", "heads.png", 10, 0, 150), ("cab", "cabs.png", 21, 150, 300)]}
PROGRAM_KNOBS = [["play", "strumpat", "pickpat", "song"], ["glide", "vib", "scoop", "block"], ["guitar", "tuning", "movepat", "swell"], ["gain", "echo", "room", "volume"]]

if __name__ == "__main__":
    tunings.write(root)
    C.write(root, VERSION, UID, DESCRIPTION, SOUND)
    guitars.write(root, params)
