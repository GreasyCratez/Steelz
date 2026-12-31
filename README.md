# GreasyCratez Steelz 0.1.0

![Steelz](docs/screenshots/steelz.png)

Steel guitars for Akai MPC standalones: sixteen of them, physically modelled, no samples. A steel guitar is played with a bar instead of
fingers on frets, and the later ones have pedals and knee levers that bend single strings while the others stand still. Steelz has a player
who knows how: you ask for a chord, and it finds where the bar goes, which pedals go down and which strings to pick. Or you take over the
bar, the picks and the pedals yourself.

![The sixteen guitars](docs/skin-preview/3-GUITAR.png)

## The guitars

| | |
|---|---|
| With a box | Koa Hollow, Hawaiian, Spider Cone, Three Cones, Biscuit |
| On the lap, electric | Frying Pan, Bakelite, Student Lap, Ash Slab, Lap Eight |
| On legs | Twin Console, Triple Neck, Cable Pedal |
| Pedal steels | Single Ten, Double Ten, Universal |

Choosing one also sets a fitting tuning, pickup, body, bar, strings, amp and cabinet. Change any of them afterwards: 34 tunings of 6, 8, 10
or 12 strings, eight pickups you can slide along the strings, twelve bodies, eight string sets, six bars, ten amps and twenty-one cabinets.
On the Double Ten and the consoles you play one neck at a time; the Tuning knob is the other neck.

## Playing it on an MPC

Load the plugin on a track, open a pad or keyboard screen, and hold **one** pad:

| Notes (from C2, note 36) | What they do |
|---|---|
| 1 to 8 | the eight chords. Hold one: the picking hand keeps going, in time with the MPC. The next one slides there |
| 9, 10, 11 | a sweep, a back stroke, a chop |
| 12, 13, 14 | the bass string, a pinch, a pinch in chimes |
| 15, 16 | press the first two pedals of the MOVES page (on E9 these are A and B) for as long as you hold them |

The same sixteen repeat all over the keyboard. **Play** chooses what a held chord does: *Strum*, *Pattern* (the STRUM page), *Picking* (the
PICK page), *Notes* (an ordinary polyphonic instrument), *Lead* (one line; overlapping notes slide). Mod wheel and pressure add vibrato.

The **KEYS** buttons on PLAY change what the keyboard is:

| KEYS | What a key does |
|---|---|
| PADS | the sixteen above |
| CHORD | the chord in the box beside the buttons, with this key as its root |
| STRINGS | **C3 and up**: every key is a string of the steel, low to high, where the bar now stands. An octave higher the same strings ring in chimes, the next octave is chopped. **C2 to B2** are the pedals P1 to P8 and the levers |
| NOTES | every key is its own note |

Notes are named as on the MPC (note 36 = C2, note 48 = C3).

## The screen

- **PLAY**: eight chords. The left part of the neck moves the bar; the right part picks the strings. Tap a pedal or a lever to hold it, tap again to let go. A lamp is lit while a pedal is down,
  also when the player pressed it. The names at the nut are the open strings; they turn red with the note that sounds.
- **GUITAR**: the sixteen steels. **PEDALS**: what every pedal and lever does in this tuning. A steel without pedals gets five *pulls*: bends a player does with a finger behind the bar.
- **PICK**, **STRUM**: sixteen steps for the picks. **MOVES**: sixteen steps for feet, knees and dips of the bar. **SONG** and **CHORDS**: up to eight chords in turn.
- **Bar / Foot** (PEDALS) decides whether the player goes to the next chord with the pedals or by moving the bar. **Chords** (HAND): *True Steel* only plays what the tuning gives; *Full* adds a small pull where a chord would miss a note.

## Status (honest)

- **0.1.1** (2026-12-25). Tested on an MPC Key 61 with MPC OS 3.11. Not tried on a 64-bit (Gen2) MPC.
- The programs were written from how the engine works and levelled by measurement.
- Tests (`tests/`): strings in tune within 1.4 cents before Drift and Sweet Thirds, every tuning and its pedals, full chords (all notes but perhaps the fifth) found in 6501 of 6528 cases, pedals bend the
  interval they say, silence after loading, every program sounds and stays in range, random use at 44.1 / 48 / 96 kHz, no memory allocation while playing.
- CPU on the PC, one core: about 2.5 % for the default, up to about 8 % for the heaviest programs; no spikes when changing guitar or program (`tests/spikes.cpp`). An MPC is several times slower; no CPU figure has been taken on the hardware.
- The skin holds many pictures: expect the plugin's screen to take a few seconds to open the first time. Not timed.
- No MPE. An instrument: it does not run on the MPC Sample.

## Where it comes from

Everything is written for this family (MIT). No samples, no captured impulses, no code copied.

- pedals and levers: [Copedent](https://en.wikipedia.org/wiki/Copedent), [E9 tuning](https://en.wikipedia.org/wiki/E9_tuning), [C6 tuning](https://en.wikipedia.org/wiki/C6_tuning). Setups differ from player to player;
  Sacred E7, Pedal E9 8, Pedal B6 8 and E9 of 1960 are partly our own choice.
- tunings of steels without pedals: [a player's collection](https://people.well.com/user/wellvis/tuning.html) and [common lap steel tunings](https://petersontuners.com/myinstrument/lapSteel)
- how the instruments are built: [steel guitar](https://en.wikipedia.org/wiki/Steel_guitar), [resonator guitar](https://en.wikipedia.org/wiki/Resonator_guitar), [pedal steel](https://en.wikipedia.org/wiki/Pedal_steel_guitar)
- the sliding bar: [Pakarinen, Puputti and Välimäki 2008](https://nime.org/proc/nime2008_pakarinen/) on slide guitar with digital waveguides; the strings: the waveguide literature from [CCRMA](https://ccrma.stanford.edu/realsimple/faust_strings/)

Names of guitars, amps and cabinets describe types; the shapes are our own. This plugin is not connected with or endorsed by any maker.

## Install

Copy the folder `GreasyCratez - VST - Steelz` into the `VST2 Plugins` folder of a drive in your MPC. Needs MPC OS 3.10.1 or later and
Preferences > Enhancements (Beta) > Enable Enhancements and External Plugin Support.

## Build

`python tools/build_all.py` inside the MPC Plugin SDK 1.2 (`<sdk>/plugins/Steelz`): tests, both ARM builds, skin, host simulator, previews, zip.
MIT, copyright 2026 GreasyCratez. Fonts: Barlow and Titillium Web (OFL).

## Changes

- **0.1.1** (2026-12-25): fixes a high whistle (a G, about 392 Hz) that could build up in the Air room while you play, and the chord list of the KEYS buttons shows its names on screen again (it was blank).
- **0.1.0** (2026-12-23): first public release.

## Contact

Found a bug? Open an issue here with the plugin version, your MPC model and MPC OS version.
Anything else: [support@greasy.wtf](mailto:support@greasy.wtf). New releases and announcements:
[Discord](https://greasy.wtf/discord). Made something with it? We love being tagged:
[X @GreasyCratez](https://x.com/GreasyCratez) · [Instagram @greasy.wtf](https://instagram.com/greasy.wtf) ·
[Reddit u/GreasyCratez](https://www.reddit.com/user/GreasyCratez/),
or post it in #show-and-tell on [Discord](https://greasy.wtf/discord).
All GreasyCratez plugins: [greasy.wtf/cratez](https://greasy.wtf/cratez) and [mpcplug.com](https://mpcplug.com).
The plugins are free. [Leave a tip](https://ko-fi.com/greazy).

## Licence

MIT, Copyright (c) 2026 GreasyCratez. Fonts: Barlow Semi Condensed and Titillium Web (SIL Open Font License, see
`tools/fonts/`).
