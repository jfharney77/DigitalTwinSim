"""What the U3226Q twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: From Dell's user guide.
SCHEDULE_HOURS = 200
WARM_UP_MIN = 20
EXPRESS_MIN = 6
COMPREHENSIVE_MIN = 30
MOST_TRIES = 3
PRICE = 2599.99

#: The studio in the story. None of this is a measurement.
SCREENS = 12
DRIFTED_ONE_IN = 6
HOURS_PER_SCREEN = 1
MORNING_HOURS = 4
WORK_HOURS_A_DAY = 8
WORK_DAYS_A_YEAR = 250

#: The shortest session in which a screen both measures and corrects itself.
SESSION_MIN = WARM_UP_MIN + EXPRESS_MIN
ROUNDS_A_YEAR = WORK_DAYS_A_YEAR * WORK_HOURS_A_DAY // SCHEDULE_HOURS

_SHOP = ("Dell shop page, UltraSharp 32 4K QD-OLED Monitor U3226Q", "https://www.dell.com/en-us/shop/monitors/apd/dell-ultrasharp-32-4k-qd-oled-monitor-u3226q/u3226q/-")
_GUIDE = ("Dell U3226Q user's guide, a copy on a shop's site",
          "https://itworkshop.lv/documents/catalog/2404214/other-digital-assets-e776935cf604516271721ad9a6da48a6.pdf")
_EXPERT = ("Expert Reviews, Dell UltraSharp U3226Q review", "https://www.expertreviews.co.uk/technology/monitors/dell-ultrasharp-u3226q-review")
_ITPRO = ("ITPro, Dell UltraSharp U3226Q monitor review", "https://www.itpro.com/uk/hardware/monitors/dell-ultrasharp-u3226q-monitor-review-qd-oled-goes-pro")
_PCWORLD = ("PCWorld, Dell UltraSharp 32 U3226Q review", "https://www.pcworld.com/article/3100082/dell-ultrasharp-32-u3226q-review.html")

FACTS = [
    from_dell("$2,599.99, with a built-in colorimeter. Dell Color Management software lets a company calibrate many of these monitors from one place.", *_SHOP, "2026-12-30"),
    from_dell("300 nits of brightness, 1,000 at the peak. Thunderbolt 4, two HDMI 2.1, one DisplayPort 1.4, a network port and USB.", *_SHOP, "2026-12-30"),
    from_other("The schedule is \"Every 200 Hours\" or daily, weekly, monthly or quarterly. It can start by itself when the monitor goes into standby.", *_GUIDE, "2026-12-30"),
    from_other("The meter warms up for 20 or 30 minutes. A calibration takes about 6 minutes in Express and about 30 in Comprehensive.", *_GUIDE, "2026-12-30"),
    from_other("With Auto Recalibrate on, the monitor corrects itself when the color error (Delta E 2000) is above 2, and warns if it is still off \"after 3 recalibration "
               "attempts\".", *_GUIDE, "2026-12-30"),
    from_other("\"Calibration in Portrait Mode is not supported.\" The meter has a Default and a Correlated profile.", *_GUIDE, "2026-12-30"),
    from_other("The meter pivots out of the lower edge and measures one point near the bottom of the panel. No computer has to be connected. With Dell's software it can be compared "
               "with a better meter from another maker.", *_EXPERT, "2026-12-30"),
    from_other("\"The colorimeter is measuring only one tiny spot on the bottom of the panel.\"", *_ITPRO, "2026-12-30"),
    from_other("This reviewer found no more than 1.5% difference in brightness across the whole panel of one monitor.", *_EXPERT, "2026-12-30"),
    from_other("How good the built-in meter is \"will only reveal themselves after months or years of use\", says a reviewer of its strengths and flaws.", *_PCWORLD, "2026-12-30"),
    worked_out("The shortest session that corrects anything is 26 minutes: 20 to warm up and 6 to calibrate. The guide gives no time for a check alone."),
    worked_out("200 hours are 25 working days of eight hours, so ten rounds a year at 250 working days."),
    illustrative("Twelve screens, one in six of them off after 200 hours, and an hour of a person's time for each screen. No figure for how fast such a panel drifts was found."),
]

#: What was built differently from product_specs/DellUltraSharp32QDOLED.md, and why.
CHANGES = [
    "The spec asked who checks the meter. A review says Dell's software can compare it with a better one from another maker, and the guide's Correlated profile fits that. A sixth step "
    "shows it, in place of the spec's claim that nobody ever checks the meter.",
    "Dell's labelled front view is only in a PDF, so the page has no picture to compare with.",
    "One review puts the meter in the top edge. Three other reviews have it at the bottom, and so does the map.",
]
