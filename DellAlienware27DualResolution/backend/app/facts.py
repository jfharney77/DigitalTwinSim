"""What the AW2725QF twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The panel's own dots, and the dots of the picture in each mode.
PANEL = (3840, 2160)
PICTURE = {"4k": (3840, 2160), "1080p": (1920, 1080)}
#: Most pictures a second, as delivered and with the overclock setting at its highest.
TOP_HZ = {"4k": (165, 180), "1080p": (330, 360)}
#: Invented for the story: what the processor needs to prepare one picture of a fast game.
PROCESSOR_MS = 4

_SHOP = ("Dell, Alienware 27 4K Dual-Resolution Gaming Monitor, AW2725QF",
         "https://www.dell.com/en-us/shop/monitors/apd/alienware-27-4k-dual-resolution-gaming-monitor-aw2725qf/aw2725qf_monitor/-")
_GUIDE = ("Dell AW2725QF User's Guide, on a price site", "https://gzhls.at/blob/ldb/d/b/c/7/744b8eb4bc6eb901f72d665b2664a2699663.pdf")
_TOMS = ("Tom's Hardware, Alienware AW2725QF review",
         "https://www.tomshardware.com/monitors/gaming-monitors/alienware-aw2725qf-27-inch-4k-dual-mode-gaming-monitor-review")
_TOMS2 = ("Tom's Hardware, Alienware AW2725QF review, response and lag",
          "https://www.tomshardware.com/monitors/gaming-monitors/alienware-aw2725qf-27-inch-4k-dual-mode-gaming-monitor-review/2")
_TRENDS = ("Digital Trends, Alienware AW2725QF review", "https://digitaltrends.com/computing/alienware-aw2725qf-review")
_RADAR = ("TechRadar, Alienware AW2725QF review", "https://techradar.com/computing/monitors/alienware-aw2725qf-review-two-resolutions-one-monitor")

FACTS = [
    from_dell("3840 x 2160 at up to 180 Hz, or 1920 x 1080 at up to 360 Hz. Two HDMI 2.1 and one DisplayPort 1.4. A USB-C socket for accessories that gives 15 W. $499.99. Read from a copy of 2026-12-25.", *_SHOP, "2026-12-30"),
    from_other("As delivered the limits are 165 Hz in 4K and 330 Hz in the fast mode. An overclock setting, off by default, raises them to 180 and 360.", *_GUIDE, "2026-12-30"),
    from_other("\"Press and hold joystick for two seconds\" to switch. Close the game first. 0.1554 mm from dot to dot, which is 163 to the inch.", *_GUIDE, "2026-12-30"),
    from_other("Both kinds of socket are listed for both modes, with compression on DisplayPort. The rate can follow the computer from 48 Hz up.", *_GUIDE, "2026-12-30"),
    from_other("A second picture beside or inside the first works in 4K only: \"FHD mode cannot support PIP/PBP mode\".", *_GUIDE, "2026-12-30"),
    from_other("\"A square of four pixels essentially turns into one.\"", *_TRENDS, "2026-12-30"),
    from_other("The fast mode works by \"pixel doubling\". \"Everything looks just a little jagged and pixelated\" on the desktop, and in games it is forgotten much of the time.", *_RADAR, "2026-12-30"),
    from_other("In the fast mode the picture is \"a little softer than 4K\". The overclock can be set for each mode.", *_TOMS, "2026-12-30"),
    from_other("3 ms for a dot to change its colour in the 360 Hz mode, as measured by this review. Dell gives 0.5 ms as the best case.", *_TOMS2, "2026-12-30"),
    worked_out("3840 x 2160 is 8,294,400 dots and 1920 x 1080 is 2,073,600, exactly a quarter. At 180 and 360 pictures a second that is 1,493 and 746 million dots a second. A quarter of the dots "
               "twice as often is a half."),
    worked_out("One second divided by 180 is 5.6 ms, by 360 it is 2.8 ms. A processor that needs 4 ms for a picture prepares 250 a second."),
    illustrative("A game whose processor needs 4 ms for each picture, a graphics card that keeps up with every mode, the player's week, and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellAlienware27DualResolution.md, and why.
CHANGES = [
    "The spec asked whether the monitor repeats each dot plainly. Three reviews say so: one speaks of four pixels turning into one, two of pixel doubling. The ledger can stand on that.",
    "Whether a computer really passes through 1080p at 180 Hz when the monitor switches is not known. The second step keeps that state because it shows the two halves of the change one at a time, and "
    "says that a computer may go straight to the higher rate.",
    "The spec asked whether a dot has time to change at 360 Hz. A review measured 3 ms, a little more than the 2.8 ms a picture lasts. The third step says it.",
    "The spec wants strips of a whole second with 180 and 360 marks. The map shows a tenth of a second with 36 fields, which can be counted by eye.",
    "Whether 4K at 180 Hz is compressed on DisplayPort 1.4 is still open. Dell's guide lists compression and the twin says no more than that.",
    "No picture is compared: no steady address of one was seen on Dell's page.",
]
