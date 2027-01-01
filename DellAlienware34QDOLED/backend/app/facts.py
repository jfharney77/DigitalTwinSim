"""What the AW3426DW twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The picture the monitor shows, before and after the change.
PIXELS = (3440, 1440)
PITCH_MM = 0.2315
PER_INCH = 25.4 / PITCH_MM

#: The letters that can be drawn. ``#`` is black, everything else white. A pixel each.
_BAR, _STEM, _BOTH, _MID = "#" * 10, "##........", "##......##", "....##...."
LETTERS = {
    "E": [_BAR] * 2 + [_STEM] * 4 + ["##########"] * 2 + [_STEM] * 4 + [_BAR] * 2,
    "H": [_BOTH] * 6 + [_BAR] * 2 + [_BOTH] * 6,
    "L": [_STEM] * 12 + [_BAR] * 2,
    "T": [_BAR] * 2 + [_MID] * 12,
    "I": ["##"] * 14,
}

#: Middle of each lamp inside its pixel, as (from the left, from the top), 0 to 1.
LAMPS = {
    "triangle": {"red": (0.25, 0.75), "green": (0.5, 0.25), "blue": (0.75, 0.75)},
    "row": {"red": (1 / 6, 0.5), "green": (0.5, 0.5), "blue": (5 / 6, 0.5)},
    "row-reversed": {"red": (5 / 6, 0.5), "green": (0.5, 0.5), "blue": (1 / 6, 0.5)},
}

_SHOP = ("Dell, Alienware 34 280Hz QD-OLED Gaming Monitor, AW3426DW",
         "https://www.dell.com/en-us/shop/alienware-34-280hz-qd-oled-gaming-monitor-aw3426dw/apd/210-bwfr")
_TECHSPOT = ("TechSpot, Dell Alienware AW3426DW review", "https://www.techspot.com/review/3145-dell-alienware-aw3426dw/")
_TFT = ("TFTCentral, Dell Alienware AW3426DW review", "https://tftcentral.co.uk/reviews/dell-alienware-aw3426dw")
_NEWS = ("TFTCentral, Samsung Display's 34-inch panel with V-Stripe layout",
         "https://tftcentral.co.uk/news/samsung-display-announce-mass-production-of-new-34-qd-oled-panel-with-v-stripe-sub-pixel-layout")
_FRINGE = ("PC Monitors, QD-OLED and WOLED fringing issues", "https://pcmonitors.info/articles/qd-oled-and-woled-fringing-issues/")
_TRIANGLE = ("CinemaConfig, QD-OLED triangular subpixel", "https://cinemaconfig.com/reference/qd-oled-triangular-subpixel")
_CLEARTYPE = ("Microsoft, ClearType overview", "https://learn.microsoft.com/en-us/typography/cleartype/")
_HEISE = ("heise online, OLED with true RGB", "https://heise.de/-11127454")
_POWERTOYS = ("GitHub, PowerToys issue 25595, on ClearType and QD-OLED", "https://www.github.com/microsoft/PowerToys/issues/25595")

FACTS = [
    from_dell("\"RGB stripe subpixels\", 3440 x 1440 at 280 Hz, 0.2315 mm from pixel to pixel, 300 cd/m² typical and 1,300 at its peak, $799.99. Read from a copy of "
              "2026-12-15.", *_SHOP, "2026-12-30"),
    from_dell("Three years of warranty that include burn-in. Two HDMI 2.1, one DisplayPort 1.4, USB-C with up to 15 W.", *_SHOP, "2026-12-30"),
    from_other("\"You will not see the pink and green fringing artifacts that appeared on earlier QD-OLED monitors.\" Text is like that of an LCD with as many pixels to the inch. "
               "27% brighter than the model before in an ordinary picture, from around 250 to more than 300 cd/m², and the same price.", *_TECHSPOT, "2026-12-30"),
    from_other("\"Perfect text rendering with none of the fringing.\" About 110 pixels to the inch, as on the models before.", *_TFT, "2026-12-30"),
    from_other("The lamps of the new panel stand \"vertically like pillars\", in place of \"the typical triangular sub-pixel arrangement\".", *_NEWS, "2026-12-30"),
    from_other("In the triangle green sits above red and blue. Letters get magenta \"on upper surfaces\" and green at the bottom. On the new layout nothing is left above and below, and "
               "a thin line at upright edges can still be seen in places, such as the rim of the screen.", *_FRINGE, "2026-12-30"),
    from_other("\"The green subpixel positioned above the red and blue subpixels.\"", *_TRIANGLE, "2026-12-30"),
    from_other("ClearType, the sharpening in Windows, works \"by accessing the individual vertical color stripe elements in every pixel\", red, green and blue.", *_CLEARTYPE, "2026-12-30"),
    from_other("ClearType only knows red, green, blue. On the new panel the red stripe is a little taller than the green and the green than the blue.", *_HEISE, "2026-12-30"),
    from_other("ClearType \"is unaware\" of the triangle, and the lines at the top and bottom of letters stay in all of its modes.", *_POWERTOYS, "2026-12-30"),
    worked_out("Round a capital E of 10 by 14 pixels there are 52 level pixel edges (10 + 8 + 8 above its bars, 8 + 8 + 10 below) and 28 upright ones (14 + 6 + 8): 80 in all. At "
               "0.2315 mm to a pixel it is 2.3 mm wide. A 27-inch 4K monitor has 163 pixels to the inch."),
    worked_out("An edge counts as coloured when its three lamps don't end at the same distance from it. Sharpening evens out sideways distances for lamps that stand red, green, "
               "blue from left to right. This gives the triangle the benefit of the doubt: the pages read don't say that sharpening cleans its upright edges, only that it does not "
               "clean the others. The small difference in height on the new panel is left out."),
    from_other("In the older QD-OLED triangle green sits above red and blue. A minority of monitors have their row the other way round, blue first.",
               "PC Monitors, QD-OLED and WOLED fringing issues", "https://pcmonitors.info/articles/qd-oled-and-woled-fringing-issues/", "2026-12-31"),
    illustrative("Which of red and blue is on the left in the triangle. The twin draws red there. It makes no difference to the count."),
    illustrative("The letters, their strokes of 2 pixels, and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellAlienware34QDOLED.md, and why.
CHANGES = [
    "The spec's second step rests on an inference: that sharpening cleans the upright edges on a triangle. No page read confirms it. The twin keeps the step, says that it favours the "
    "older panel, and rests the idea on the 52 level edges, which two pages do confirm.",
    "One page says that the new lamps are not all of the same height. The twin counts them as equal, because two reviews of this monitor see no coloured lines, and says so.",
    "The spec wanted each of the letter's edges in its real colour. The map has five colours with fixed meanings, so orange stands for a coloured line above or below the letter and yellow "
    "for one beside it. The names of the real colours are in the text.",
    "The spec's scaled E is a reading in millimetres, since a page can't know how large it is shown.",
    "The spec asked whether every 34-inch model has this panel. Only the AW3426DW was read; the AW3426DWM was not.",
    "No picture is compared: Dell shows none of the lamps.",
]
