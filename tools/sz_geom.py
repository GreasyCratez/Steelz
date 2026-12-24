"""sz_geom.py - where everything sits on the pages of Steelz (from the family's gz_geom.py), in final screen pixels (1280 x 628).

The print painter (sz_paint.py), the Blender bake (sz_render.py) and the skin (sz_skin.py) all read this one file and the
plugin's own panel.py (parameters, pages, THEME), so the art, the hardware and the touch areas cannot drift apart.
The camera is orthographic and tilted TILT degrees: a rectangle on the panel stays a rectangle on the screen, a point of
the panel's top lands exactly where it is written here, and only things that stand up shift upwards.
"""
import math
import os

import panel

T = panel.THEME
W, H = 1280, 628
PPU = 100.0
TILT = 15.0
CT = math.cos(math.radians(TILT))
PANEL_Z = 0.42
CHEEK = 36
KNOB = (0.33, 0.37)               # skirt radius and height, in units (1 unit = PPU pixels)
CAP = 0.56
SWEEP = 270.0
HEADER_Y = 32
COL_TOP, COL_BOT = 64, 620
TAB_H = 26
ROW0, PITCH, CELL_H = 98, 129, 124
WIN_H = 42

PAGES = [t[0] for t in panel.TABS]

# ---- PLAY: chord pads, the neck under its strings and its bar, a row of pedals and knee levers --------------------------------
CHORD_FRAME = (44, COL_TOP, 352, COL_BOT)
PLAY_FRAME = (360, COL_TOP, 1236, COL_BOT)
STAGE = (374, 98, 1222, 498)               # 848 x 400: the picture of the neck (gear/necks.py)
NUT, BRIDGE = 40, 782                      # in it; sz_player.h places the frets with the same numbers
COUNTS = (6, 8, 10, 12)
STRING_W, STRING_H = 750, 34               # from the nut to just past the bridge
BAR_TOUCH = (374, 98, 970, 498)            # where a finger moves the bar
PICK_TOUCH = (976, 98, 1222, 498)          # where it picks
TAG_W, TAG_H = 36, 28                      # the note names at the nut
PAD_X, PAD_Y, PAD_W, PAD_H, PAD_GAP = 56, 100, 138, 120, 8
PEDAL_X, PEDAL_Y, PEDAL_W, PEDAL_H = 375, 506, 65, 108


def string_y(n, k):
    """The middle of string k of n (1 = the nearest to the player, at the bottom)."""
    return STAGE[1] + (n - k + 0.5) * (STAGE[3] - STAGE[1]) / n


# ---- GUITAR and PEDALS -----------------------------------------------------------------------------------------------------
HERO = (58, 102, 698, 602)                 # 640 x 500
THUMB_X, THUMB_Y, THUMB_W, THUMB_H, THUMB_DX, THUMB_DY = 710, 98, 128, 59, 132, 64
CARD_X, CARD_W, CARD_H, CARD_DX = 54, 108, 116, 114
CARD_Y = (98, 354)
FOOT_H = 120
LIST = (640, 354, 966, 594)                # the strings, low to high
MINI_W, MINI_H = 90, 78                    # a card beside a row of MOVES

# ---- the sequencers ----------------------------------------------------------------------------------------------------
GRID_FRAME = (44, COL_TOP, 978, COL_BOT)
GRID_X, STEP_W = 140, 52                   # sixteen steps
SONG_X, SONG_W = 190, 97                   # eight steps
HEAD_Y, HEAD_H = 96, 14                    # the running light
ROWS_Y = 114

# ---- the picture pages (AMP, BODY): a dark stage on the left -------------------------------------------------------------
LEFT_FRAME = (44, COL_TOP, 462, COL_BOT)
SCENE = (58, 98, 448, 548)                 # 390 x 450
HEAD_PART = 150                            # AMP: the amp's part of it; the cabinet stands under it


def has_scene(page):
    return page in panel.SCENES


def columns_x(page):
    """(x of the first column, column width, gap)."""
    if page in ("STRUM", "PICK", "MOVES", "SONG", "GUITAR", "PEDALS"):
        return (986, 250, 8)
    return (470, 250, 8) if has_scene(page) else (44, 292, 8)


def cell_rect(page, c, r):
    x0, w, gap = columns_x(page)
    x = x0 + (w + gap) * c
    return (x + 5, ROW0 + PITCH * r, x + w - 5, ROW0 + PITCH * r + CELL_H)


def parts(cell):
    x0, y0, x1, y1 = cell
    return dict(knob=(x0 + 50, y0 + 66), name=(x0 + 104, y0 + 36), window=(x0 + 100, y0 + 56, x1 - 9, y0 + 56 + WIN_H))


def columns(page):
    x0, w, gap = columns_x(page)
    return [(cap, (x0 + (w + gap) * c, COL_TOP, x0 + (w + gap) * c + w, COL_BOT), [(i, cell_rect(page, c, r)) for r, i in enumerate(ids)])
            for c, (cap, ids) in enumerate(panel.pages[page])]


def short(i, page=""):
    pid, name = panel.params[i][:2]
    return (name if page == "KNOBS" else panel.SHORT.get(pid, name)).upper()      # KNOBS mixes pages: whole names there


def cells(page):
    return [(i, q, short(i, page)) for _, _, col in columns(page) for i, q in col]


# ---- keys: name -> (box, picture, kind, parameter id, button number, buttons in the group) --------------------------------
STROKES = ["rest", "down", "up", "chuck", "bass", "pinch"]
FEET = ["1", "2", "3", "4", "5", "6", "7", "8", "left", "vee", "right", "left", "right"]


def keys(page):
    out = {}
    if page == "PLAY":
        for k in range(8):
            x, y = PAD_X + (PAD_W + PAD_GAP) * (k % 2), PAD_Y + (PAD_H + PAD_GAP) * (k // 2)
            out["pad%d" % (k + 1)] = ((x, y, PAD_W, PAD_H), "num%d" % (k + 1), "pad", "p%d" % (k + 1), 0, 1)
        for k in range(13):
            out["foot%d" % (k + 1)] = ((PEDAL_X + PEDAL_W * k, PEDAL_Y, PEDAL_W, PEDAL_H), FEET[k], "pedal" if k < 8 else "lever", "f%d" % (k + 1), 0, 1)
    if page == "PEDALS":
        for k in range(13):
            x, y = card_at(k)
            out["foot%d" % (k + 1)] = ((x, y + CARD_H + 4, CARD_W, FOOT_H), FEET[k], "pedal" if k < 8 else "lever", "f%d" % (k + 1), 0, 1)
    if page == "STRUM":
        for r, icon in enumerate(STROKES):
            for k in range(16):
                out["%s%d" % (icon, k)] = ((GRID_X + STEP_W * k, ROWS_Y + 70 * r, STEP_W, 70), icon, "a" if k // 4 % 2 == 0 else "b", "s%02d" % (k + 1), r, 6)
        for k in range(16):
            out["accent%d" % k] = ((GRID_X + STEP_W * k, ROWS_Y + 430, STEP_W, 70), "accent", "a" if k // 4 % 2 == 0 else "b", "a%02d" % (k + 1), 0, 1)
    if page == "PICK":                                             # the highest string on top, as on PLAY
        for r in range(6):
            for k in range(16):
                out["s%dk%d" % (r + 1, k)] = ((GRID_X + STEP_W * k, ROWS_Y + 83 * r, STEP_W, 83), "pick%d" % (r + 1), "a" if k // 4 % 2 == 0 else "b", "n%d%02d" % (r + 1, k + 1), 0, 1)
    if page == "MOVES":
        for r in range(6):
            for k in range(16):
                out["m%dk%d" % (r + 1, k)] = ((GRID_X + STEP_W * k, ROWS_Y + 83 * r, STEP_W, 83), "press" if r < 5 else "dip", "a" if k // 4 % 2 == 0 else "b", "m%d%02d" % (r + 1, k + 1), 0, 1)
    if page == "SONG":
        for r in range(8):
            for k in range(8):
                out["c%dk%d" % (r + 1, k)] = ((SONG_X + SONG_W * k, ROWS_Y + 62 * r, SONG_W, 62), "num%d" % (r + 1), "a" if k % 2 == 0 else "b", "l%d" % (k + 1), r, 8)
    return out


def card_at(k):
    """The left upper corner of the card of pedal or lever k."""
    return CARD_X + CARD_DX * (k if k < 8 else k - 8), CARD_Y[k // 8]


def list_at(k):
    """The cell of string k (1 = low) on PEDALS: two rows of six, low to high."""
    q = k - 1
    return LIST[0] + 55 * (q % 6), LIST[1] + 22 + 112 * (q // 6), 52, 104


def foot_label(box, kind):
    """Where the number of a pedal, or the arrow of a lever, is printed: near its foot."""
    return box[1] + box[3] - 22


def cap(box):
    x, y, w, h = box
    return (x + 3, y + 3, x + w - 3, y + h - 6)


CHASSIS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chassis")
