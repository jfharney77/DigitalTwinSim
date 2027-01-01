"""What the E2426H twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: One line of a 1080p picture at 60 pictures a second.
POINTS = 1920
PIXEL_CLOCK_HZ = 148_500_000
LINES_PER_SECOND = 67_500
BEATS = PIXEL_CLOCK_HZ // LINES_PER_SECOND
PICTURES_PER_SECOND = 60
LINES = LINES_PER_SECOND // PICTURES_PER_SECOND
#: Positions inside one point are counted in 32nds. A quarter of each point is the change from the one before. Invented.
PARTS = 32
EDGE = 8
#: The guess that the story starts with. Invented.
WRONG_BEATS = 2202

_MANUAL = ("Dell E2426H User's Manual, at ManualsLib", "https://www.manualslib.com/manual/4629307/Dell-E2426h.html")
_SISTER = ("Dell E2426HS User's Guide in Polish, at Media Expert", "https://www.mediaexpert.pl/products/files/14/14810792/Instrukcja-obslugi-DELL-E2426HS.pdf")
_SHOP = ("Dell Pro E2426H, at B&H", "https://www.bhphotovideo.com/c/product/2000221-REG/dell_e2426h_pro_24_full_hd.html")
_BIG = ("Dell Pro 27 E2726HS, Dell's shop", "https://www.dell.com/en-us/shop/p/APD/210-BTPT/")
_KB20 = ("Dell E2420H Monitor Usage and Troubleshooting Guide", "https://www.dell.com/support/kbdoc/en-us/000123937/dell-e2420h-monitor-usage-and-troubleshooting-guide")
_KB23 = ("Dell E2423H Monitor Usage and Troubleshooting Guide", "https://www.dell.com/support/kbdoc/en-ca/000203421/dell-e2423h-monitor-usage-and-troubleshooting-guide")
_OLDER = ("Dell E2422HS User's Guide",
          "https://dl.dell.com/manuals/all-products/esuprt_electronics_accessories/esuprt_electronics_accessories_monitor/esuprt_monitor_e_series/dell-e2422hs-monitor_User%27s-Guide_en-us.pdf")
_TODAY = "2026-12-30"

FACTS = [
    from_other("Over VGA the monitor shows 1,920 x 1,080 at up to 60 pictures a second, over HDMI and DisplayPort up to 120. Its menu has Auto Adjust, and Pixel Clock and "
               "Phase for VGA only: the clock is the coarse setting.", *_MANUAL, _TODAY),
    from_other("1,920 x 1,080 at 60 pictures a second is listed with 67.50 thousand lines and 148.50 million points a second. Auto Adjust works with the VGA socket only. "
               "The guide is for the E2426HS, the same monitor on a taller stand.", *_SISTER, _TODAY),
    from_other("23.8 inches, IPS, 300 nits, one HDMI, one DisplayPort and one VGA socket. The stand tilts and does nothing else.", *_SHOP, _TODAY),
    from_dell("The larger sister, E2726HS, has a VGA socket as well and costs 169.99 dollars.", *_BIG, "2026-12-28"),
    from_dell("For a torn or scrambled picture Dell says to use Auto Adjust, or to set Phase and Pixel Clock by hand.", *_KB20, _TODAY),
    from_dell("With DisplayPort \"the positioning adjustments are not available\".", *_KB23, _TODAY),
    from_dell("On an older model: \"Auto Adjust allows the monitor to self-adjust to the incoming video signal\", and it does nothing without a signal.", *_OLDER, _TODAY),
    worked_out("148,500,000 beats divided by 67,500 lines are 2,200 beats to a line, of which 1,920 carry points. 67,500 lines divided by 60 pictures are 1,125 lines."),
    worked_out("With 2,202 beats for 2,200 the cut slips by one point in every 1,101. In each slip it lies in the change for a quarter of the way, and two such bands fall on the screen. Counted point by point that is 552."),
    from_other("HP gives its monitors the same two settings for VGA, Clock and Phase. Clock has to be right first, because Phase depends on it. For the best result HP wants a test picture of its own on the screen while they are adjusted.",
               "HP E243m user guide, Optimizing image performance, at ManualsLib", "https://www.manualslib.com/manual/1424364/Hp-E243m.html?page=31", "2026-12-31"),
    illustrative("That Auto Adjust goes by sharp edges, so that a dark photograph gives it nothing to go by, is an assumption of this twin. Dell's pages name the button and not how it works."),
    from_other("The VGA socket dates from 1987, from IBM's PS/2. No standard says how good a cable has to be for which picture, and a short cable spoils the signal less than a long one.",
               "Wikipedia, VGA connector", "https://en.wikipedia.org/wiki/VGA_connector", "2026-12-31"),
    illustrative("The guess of 2,202, the quarter of each point that is change, and the two buyers. Real edges are softer or harder with the cable, so the panel lets you choose."),
]

#: What was built differently from product_specs/DellE2426H.md, and why.
CHANGES = [
    "Two of the spec's open questions are settled by Dell's manuals: this monitor runs at 60 pictures a second over VGA and at 120 over the digital sockets, and its menu still has "
    "Pixel Clock and Phase.",
    "The 2,200 beats are now worked out from Dell's own table for the sister model, where the spec had them from memory.",
    "Cutting every one of the 1,920 points in the engine gives 552 blurred ones, where the spec had 550 by a rounder sum.",
    "The tour asks what a wrong count looks like, and not which mistake makes two bands, because the map would have given that answer away.",
]
