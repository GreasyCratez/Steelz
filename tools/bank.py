"""Steelz's factory programs. python tools/bank.py [--level | --check]   (see sz_bank.py)"""
import panel
from sz_bank import P, main

PROGRAMS = [
    # ---- pedal steel
    P("Stage Right", "Single Ten", play="Pattern", strumpat="Ballad", key="E", prog="I IV V I", swell=20),
    P("Tears In The Glass", "Single Ten", play="Pattern", strumpat="Half Notes", key="A", prog="Teardrop", movepat="Press And Lift", swell=48, swellt=46, room=46, vib=28, path=30),
    P("Crying Lead", "Single Ten", play="Lead", glide=42, vib=30, swell=30, echo=22, etime="1/4", room=38, tuning="E9 Nashville"),
    P("Fast Hands", "Single Ten", play="Picking", pickpat="Forward Roll", key="G", prog="Honky Tonk", gain=30, block=55, edge=74, room=18, glide=20),
    P("Truck Stop", "Single Ten", play="Pattern", strumpat="Boom Chop", key="A", prog="Honky Tonk", block=62, glide=20, room=16, tone=88, edge=78, echo=18),
    P("Knees And Ankles", "Single Ten", play="Pattern", strumpat="Long Notes", key="D", prog="One Chord", movepat="Walk", ptime=36, swell=34, room=44),
    P("Sunday Morning", "Double Ten", play="Pattern", strumpat="Half Notes", key="F", prog="Moonlight", vib=26, swell=40, room=40, warm=20),
    P("Western Swing Six", "Double Ten", play="Pattern", strumpat="Western Swing", key="C", prog="Western Swing", swing=48, block=60, glide=24, room=16, edge=62),
    P("Steel And Brass Section", "Double Ten", play="Pattern", strumpat="Charleston", key="Bb", prog="ii V I", scoop=62, vib=30, swing=40, gain=42, block=48),
    P("Whole Orchestra Pit", "Universal", play="Strum", swell=82, swellt=62, room=66, roomsize=72, chorus=26, vib=22, glide=48, voicing="Wide", speed=40),
    P("Twelve At Once", "Universal", play="Pattern", strumpat="Ballad", voicing="Wide", key="E", prog="Long Highway", room=40, swell=24),
    P("Steel Pad", "Universal", play="Strum", drone=60, swell=90, swellt=70, room=70, roomsize=80, chorus=34, voicing="Wide", tone=50, glide=55, speed=20),
    P("Cable And Pulley", "Cable Pedal", play="Pattern", strumpat="Two Step", key="E", prog="Honky Tonk", movepat="Late Lift", room=24, vib=26),
    P("Slow Hearts", "Cable Pedal", play="Pattern", strumpat="Half Notes", key="E", prog="Teardrop", movepat="Press And Lift", ptime=44, vib=34, trem=20, room=42),
    P("Ankle Workout", "Single Ten", play="Pattern", strumpat="Long Notes", movepat="Flutter", ptime=16, key="E", prog="I V vi IV", echo=26, etime="1/8 .", erep=38),
    # ---- consoles and lap steels
    P("Dance Hall", "Triple Neck", play="Pattern", strumpat="Western Swing", key="G", prog="Western Swing", swing=50, block=58, glide=22, room=20),
    P("Take It Away", "Triple Neck", play="Lead", glide=36, vib=36, gain=50, scoop=18, room=22),
    P("Neon Sign", "Twin Console", play="Pattern", strumpat="Shuffle Stab", key="E", prog="Blues", swing=56, scoop=40, gain=50, block=50, trem=24),
    P("Sliding Doors", "Twin Console", play="Pattern", strumpat="Push", key="A", prog="I IV V I", glide=52, vib=30, echo=24),
    P("Chimes At Midnight", "Lap Eight", play="Picking", pickpat="Slow Climb", chime=100, key="C", prog="Moonlight", room=60, roomsize=66, echo=26, etime="1/4"),
    P("Moon Over Water", "Lap Eight", play="Pattern", strumpat="Hula", key="C", prog="Island Vamp", vib=46, vrate=5.8, glide=48, room=36),
    P("Late Show Lounge", "Lap Eight", play="Notes", vib=34, tone=58, room=40, warm=24, glide=38),
    P("First Electric", "Frying Pan", play="Lead", vib=52, vrate=6.2, glide=46, scoop=20, room=26, age=44),
    P("Island Radio", "Frying Pan", play="Pattern", strumpat="Hula", key="A", prog="Island Vamp", vib=50, vrate=6, cab="Pocket Radio", wild=36, room=22, age=50),
    P("Bakelite Sweetheart", "Bakelite", play="Picking", pickpat="Island Night", key="F", prog="Moonlight", vib=40, room=34, glide=44),
    P("Bakelite Burn", "Bakelite", play="Lead", amp="Plexi", cab="4x12 Green", gain=66, sustain=66, vib=30, glide=30, room=20),
    P("First Lesson", "Student Lap", play="Pattern", strumpat="Two Step", key="E", prog="I IV V I", human=60, drift=62, room=14),
    P("Ice Rink", "Student Lap", play="Picking", pickpat="Sixths", key="A", prog="Lo-Fi Loop", chorus=40, room=44, vib=26),
    P("Plank Blues", "Ash Slab", play="Lead", amp="Tweed", gain=72, glide=36, vib=34, scoop=24, edge=70, room=18, tuning="Open E"),
    P("Dusty Slide", "Ash Slab", play="Pattern", strumpat="Testify", key="E", prog="Blues", gain=66, tuning="Open E", scoop=34, edge=72, swing=30),
    # ---- acoustic
    P("Koa Lullaby", "Koa Hollow", play="Picking", pickpat="Slow Climb", key="D", prog="I V vi IV", vib=30, glide=44, edge=30),
    P("Parlor Hula", "Hawaiian", play="Pattern", strumpat="Hula", key="A", prog="Island Vamp", vib=48, vrate=5.9, glide=50, room=24),
    P("Slack And Easy", "Hawaiian", play="Picking", pickpat="Island Night", key="G", prog="I IV V I", tuning="Open G", room=26, edge=34),
    P("Bluegrass Roll", "Spider Cone", play="Picking", pickpat="Banjo", key="G", prog="I IV V I", edge=88, block=44, glide=16, room=16, human=26),
    P("Porch Slide", "Spider Cone", play="Lead", glide=34, vib=24, scoop=22, edge=72, room=20),
    P("Old Dog Porch", "Biscuit", play="Pattern", strumpat="Shuffle Stab", key="D", prog="Blues", scoop=46, swing=54, edge=76, vib=30, human=36),
    P("Bottleneck Moan", "Biscuit", play="Lead", barmat="Glass", glide=48, scoop=40, vib=38, noise=54, room=24),
    P("Steel Body Rag", "Biscuit", play="Picking", pickpat="Thumb And Grip", key="C", prog="Honky Tonk", tuning="Open G", edge=70, block=40),
    P("Three Cone Serenade", "Three Cones", play="Picking", pickpat="Rise And Fall", key="G", prog="Moonlight", vib=36, glide=42, room=34),
    P("Tin Roof", "Three Cones", play="Pattern", strumpat="Train", key="G", prog="Minor Trail", edge=80, speed=16, room=20),
    # ---- worship and rock
    P("House Of Praise", "Lap Eight", play="Lead", tuning="Sacred E7", amp="Brit Lead", cab="4x12 Vintage", gain=62, vib=36, vrate=6, glide=36, scoop=26, sustain=70, room=32),
    P("Testify", "Lap Eight", play="Pattern", strumpat="Testify", tuning="Sacred E7", amp="Plexi", cab="4x12 Green", gain=58, key="E", prog="Praise", scoop=34, vib=26, room=26),
    P("Arena Slide", "Ash Slab", play="Lead", amp="Brit Lead", cab="4x12 Vintage", gain=70, tuning="Open E", glide=40, vib=30, sustain=72, echo=28, etime="1/4", room=30),
    P("Echo Canyon", "Single Ten", play="Lead", swell=66, swellt=48, echo=54, etime="1/4 .", erep=52, room=58, roomsize=74, glide=44, vib=20),
    P("Dark Side Drive", "Ash Slab", play="Lead", tuning="Open D", amp="Plexi", cab="2x12 Jazz", gain=60, swell=36, echo=46, etime="1/4", erep=46, room=48, glide=52, vib=24),
    # ---- ambient
    P("Glacier", "Universal", play="Pattern", strumpat="Long Notes", bars="2 Bars", key="D", prog="Slow Orbit", swell=88, swellt=78, room=80, roomsize=92, echo=30, erep=50, etime="1/4 .", glide=70, chorus=24, voicing="Wide", late=60),
    P("Night Drive West", "Double Ten", play="Picking", pickpat="Sparse", key="E", prog="Drift", swell=44, echo=46, etime="1/8 .", erep=50, room=60, roomsize=76, vib=22),
    P("Satellite", "Single Ten", play="Notes", chime=80, echo=50, erep=56, etime="1/4", room=70, roomsize=86, swell=40, vib=26),
    P("Floating Bar", "Double Ten", play="Pattern", strumpat="Long Notes", movepat="Slow Wave", key="Ab", prog="Canyon", drone=46, swell=70, swellt=66, room=66, ptime=70, glide=62, voicing="Wide"),
    P("Weeping Machine", "Universal", play="Pattern", strumpat="Half Notes", movepat="Cry", key="C", prog="Minor Trail", echo=30, room=54, chorus=30, vib=24, swell=44),
    P("Backwater", "Three Cones", play="Picking", pickpat="Waterfall", key="C", prog="Drift", room=66, roomsize=80, echo=30, etime="1/8 .", erep=44, dark=60, edge=26),
    # ---- strange
    P("Oil Drum Hula", "Hawaiian", play="Pattern", strumpat="Hula", body="Oil Drum", key="A", prog="Andalusia", strings="Piano Wire", vib=36, stiff=22),
    P("Glass Harmonics", "Koa Hollow", play="Picking", pickpat="Harp", body="Wine Glass", chime=70, key="D", prog="Canyon", room=60, roomsize=70, edge=20),
    P("Tea Chest Blues", "Biscuit", play="Pattern", strumpat="Shuffle Stab", body="Tea Chest", key="D", prog="Blues", scoop=50, swing=56, buzz=36, strings="Gut"),
    P("Broken Radio Ranch", "Student Lap", play="Pattern", strumpat="Boom Chop", cab="Gramophone", amp="Dying 9 Volt", wild=54, key="G", prog="Honky Tonk", drift=48, age=70, block=50),
    P("Under The Pier", "Lap Eight", play="Picking", pickpat="Waterfall", cab="Fish Tank", wild=62, key="F", prog="Slow Orbit", room=52, glide=60),
    P("Spinning Steel", "Double Ten", play="Pattern", strumpat="Ballad", cab="Rotor", wild=56, key="Eb", prog="Moonlight", room=30, gain=44),
    P("Bowed Girders", "Universal", play="Strum", drone=92, stiff=46, amp="Runaway", cab="4x12 Slant", gain=46, swell=80, swellt=74, room=70, roomsize=86, glide=74, voicing="Low Three", speed=10, sustain=88),
    P("Rattlesnake Lap", "Ash Slab", play="Pattern", strumpat="Eighths", buzz=62, weight=14, noise=78, barmat="Bone", amp="Tiny Tube", gain=76, key="E", prog="Andalusia", block=46),
    P("Robot Rodeo", "Cable Pedal", play="Picking", pickpat="Square Roll", cab="Toy Robot", amp="Dying 9 Volt", wild=60, movepat="Everything", ptime=8, block=80, glide=8, key="A", prog="Lo-Fi Loop"),
]

if __name__ == "__main__":
    main(panel.root, PROGRAMS, "volume", target=-18.0)
