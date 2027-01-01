"""What the Alienware 25 560 Hz QD-OLED (AW2527HX) twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_other, illustrative, worked_out

#: The panel, and the two shapes of picture.
PANEL_W, PANEL_H = 1920, 1080
SQUARE_W, SQUARE_H = 1280, 960
WIDE = PANEL_W / PANEL_H
SQUARE = SQUARE_W / SQUARE_H
#: Half the height of the view, as a tangent. It is what makes the square shape 90 degrees wide.
UP_DOWN = 3 / 4
PICTURES_A_SECOND = 560

#: The opponents of the story.
TARGET_DOTS = 60
RUN_DOTS = 300
DOOR = 47

_FAIR = ("Club386, hands on with the Alienware AW2527HX at the IFA fair", "https://www.club386.com/alienware-aw2527hx-hands-on-ifa/")
_SHEET = ("Alienware's fact sheet for the AW2527HX, at mobiflip.de", "https://www.mobiflip.de/wp-content/uploads/2026/09/aw2527hx_fact-sheet.pdf")
_PORTS = ("PC Monitors, Dell Alienware AW2527HX", "https://pcmonitors.info/dell/dell-alienware-aw2527hx-560hz-fhd-qd-oled/")
_WORLD = ("PCWorld, Alienware's 560 Hz OLED", "https://www.pcworld.com/article/3222270/alienwares-560hz-oled-gives-esports-players-what-tn-monitors-cant.html")
_PROS = ("ProSettings, Counter-Strike 2 resolutions", "https://prosettings.net/blog/cs2-resolutions/")
_VIEW = ("GamingProMax, field of view in Counter-Strike 2", "https://gamingpromax.com/tools/fov-calculator/cs2/")
_PANEL = ("NVIDIA Control Panel Help, Adjust desktop size and position",
          "https://www.nvidia.com/content/Control-Panel-Help/vLatest/en-us/mergedProjects/nvdsp/Adjust_Desktop_Size_and_Position_-_Windows_Vista_and_Later.htm")
_SIDES = ("lurppis, The 16:9 vs 4:3 aspect ratio argument", "https://medium.com/@lurppis/the-16-9-vs-4-3-aspect-ratio-argument-667bd771b342")

FACTS = [
    from_other("A button switches the picture to 1280 × 960 and stretches it over the whole panel, \"so everything is wider\". Team Liquid's players argue \"that wider targets are easier to hit\".", *_FAIR, "2026-12-30"),
    from_other("The fact sheet calls it \"a dedicated esports button for stretched aspect ratios (4:3 / 3:2)\". A 3-year warranty covers burn-in.", *_SHEET, "2026-12-30"),
    from_other("Not on sale yet. Expected in the first quarter of 2027, without a price.", *_FAIR, "2026-12-30"),
    from_other("24.5 inches, 1920 × 1080, one DisplayPort 2.1 and two HDMI 2.1 ports. The stand moves up and down by 155 mm.", *_PORTS, "2026-12-30"),
    from_other("560 pictures a second on a QD-OLED panel. The stand tilts by up to 45 degrees and has a small foot.", *_WORLD, "2026-12-30"),
    from_other("A colour mode \"washes out the colours\" for players who are used to older screens.", *_FAIR, "2026-12-30"),
    from_other("In Counter-Strike 2 the square shape shows 90 degrees from side to side and the wide one 106.26. Up and down it is 73.74 degrees in both.", *_VIEW, "2026-12-30"),
    from_other("In the wide shape \"the top and bottom remain the same, but more is drawn at the horizontal edges\".", *_SIDES, "2026-12-30"),
    from_other("Of the professionals in Counter-Strike 2, 71% play a stretched picture, 15% keep black bars, and 53% use 1280 × 960.", *_PROS, "2026-12-30"),
    worked_out("The view follows from the shape: 2 × atan(4/3 × 3/4) is 90 degrees, and 2 × atan(16/9 × 3/4) is 106. A stretched target is 16/9 divided by 4/3 as wide, which is 1.33 times. 1280 × 960 is 59% of the "
               "dots of 1920 × 1080."),
    worked_out("A running target gets wider and faster by the same 1.33, so the time it takes to pass one point of the screen stays the same."),
    from_other("A graphics card can do it too. NVIDIA's control panel has a full-screen setting that \"stretches the desktop to fill the entire display screen\".", *_PANEL, "2026-12-31"),
    illustrative("The twin takes it that the hand on the mouse turns the view by degrees. A stretched target covers as many degrees as before, so it asks for just as exact a hand."),
    illustrative("A target 60 dots wide in the normal picture, which runs across it at 300 dots a second, and an opponent 47 degrees to the left. The player looks straight ahead."),
]

#: What was built differently from product_specs/DellAlienware25QDOLED.md, and why.
CHANGES = [
    "The spec advised to wait for Dell's own product page. There is none yet, so this twin rests on the fact sheet and on reports from the fair, and says that the monitor is not on sale.",
    "The target is 60 dots wide in the normal picture and not 40. It then fills whole squares of the drawing in both shapes: 60 becomes 80.",
    "A sixth step was added: the opponent at the door, seen in the wide picture. It shows what the button takes away.",
    "The 90 and 106 degrees were read on a page about Counter-Strike 2. Games that cut the top and bottom in place of the sides are not drawn.",
    "What the button does that a graphics card can't is not published. The twin says that the stretching itself is nothing new.",
]
