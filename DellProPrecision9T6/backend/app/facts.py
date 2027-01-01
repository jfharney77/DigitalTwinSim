"""What the Dell Pro Precision 9 T6 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Dell's table for the one supply: lowest volts of each range, and the watts it gives there.
RANGES = ((200, 2400), (115, 1500), (90, 1200))
RATED_W = 2400
#: What fits: watts of a card, and how many of that kind.
FITS = {600: 2, 300: 5, 50: 7}
CARD_W = 300
#: The computer without cards.
PROCESSOR_W = 350
SMALL_PROCESSOR_W = 200
REST_W = 150
#: Watts given out for each watt taken from the wall.
EFFICIENCY = 0.92

_POWER = ("Dell Pro Precision 9 T6 Setup and Specifications, power ratings",
          "https://www.dell.com/support/manuals/en-us/dell-pro-precision-xl-pw9t6260-desktop/dell-pro-precision-9-tower-t6-pw9t6260_ss/power-ratings?guid=guid-e5fb9ee0-0654-4bd8-ae15-2302bc5307aa&lang=en-us")
_HEAT = ("Dell Pro Precision 9 T6 Setup and Specifications, thermal solution matrix",
         "https://www.dell.com/support/manuals/en-us/dell-pro-precision-xl-pw9t6260-desktop/dell-pro-precision-9-tower-t6-pw9t6260_ss/thermal-solution-configuration-matrix?guid=guid-0a520914-7aac-4069-a149-a69f12a56aad&lang=en-us")
_BROCHURE = ("Dell Pro Max and Precision desktop brochure",
             "https://www.delltechnologies.com/asset/en-nz/products/workstations/briefs-summaries/dell-pro-max-and-precision-desktop-brochure.pdf")
_SHOP = ("Dell Pro Precision 9 T6, Dell shop", "https://www.dell.com/en-us/shop/desktop-computers/spd/dellproprecision9t6pw9t6260")
_UK = ("Dell Pro Precision 9 T6, Dell shop in Britain", "https://www.dell.com/en-gb/shop/workstation/spd/dellproprecision9t6pw9t6260")
_NEWS = ("StorageReview, Dell expands professional workstation portfolio",
         "https://www.storagereview.com/news/dell-expands-professional-workstation-portfolio-with-new-precision-and-pro-max-systems")
_STAR = ("ManualHarbor, Dell Pro Precision 9 T6, from the Energy Star list", "https://manualharbor.com/computers/dell/pro-precision-9-t6-pw9t6260")

FACTS = [
    from_dell("The 2,400 W supply gives 1,200 W at 90 to 114 volts, 1,500 W at 115 to 199 and 2,400 W at 200 to 264. It draws 16 A at most.", *_POWER, "2026-12-30"),
    from_dell("Dell's cooling plan allows 1,500 W of graphics cards and a processor of 350 W. The same page says that at low voltage the power is reduced and that the budget has to take the voltage into account.", *_HEAT, "2026-12-30"),
    from_dell("Room for two cards of 600 W, five of 300 or seven of 50. A 72-litre tower with up to 15 slots.", *_BROCHURE, "2026-12-30"),
    from_dell("From $7,979. The American cord chosen by default is for 250 volts and 20 A. One for 125 volts and 20 A can be had at the same price. The 96 GB card of 300 W is offered up to three at a time.", *_SHOP, "2026-12-30"),
    from_dell("Five cards of 300 W are offered in Britain, with 72 GB each. The cord there is for 250 volts and 13 A.", *_UK, "2026-12-30"),
    from_other("Processors from 18 cores and 200 W to 86 cores and 350 W, 16 memory slots, 31 to 53 kg.", *_NEWS, "2026-12-30"),
    from_other("The supply passes on 92% of what it takes from the wall at half load.", *_STAR, "2026-12-30"),
    worked_out("Without cards the computer wants 350 + 150 = 500 W. At 1,500 W that leaves 1,000, enough for three cards of 300. At 1,200 it leaves 700, enough for two. At 2,400 it leaves 1,900, enough for all five."),
    worked_out("With three cards 1,400 W are asked for, about 1,522 at the wall, or 12.7 A at 120 volts. With five it is 2,000 W, about 2,174 at the wall, and 10.5 A at 208 volts."),
    from_other("Over three hours or more an American circuit of 15 A should carry no more than 12, and one of 20 A no more than 16. That is 80% of what is printed on it, by the electrical code.",
               "HomeServe, How much can you plug into one outlet?", "https://www.homeserve.com/blog/home-improvement/overloaded-outlet/", "2026-12-31"),
    illustrative("110 volts in the panel stands for a weak line in an office. How far the voltage really sinks depends on the building."),
    illustrative("150 W for memory, drives, fans and board, every part at its full power at once, and the journey from Denver to Tokyo and Frankfurt."),
]

#: What was built differently from product_specs/DellProPrecision9T6.md, and why.
CHANGES = [
    "The table of volts and watts is now read from Dell's own manual and not from a news article. The figures agree; the lowest range starts at 90 volts and the highest ends at 264.",
    "The spec let the computer switch off when a fourth card is put in at 120 volts. What the T6 really does then is not published: it may refuse, slow down or switch off. The twin shows 200 W too many and says that this is open. "
    "The ledger counts cards the supply covers, not cards that run.",
    "The spec gave five cards 480 GB of memory. Dell's shop offers the 96 GB card only up to three at a time, so that sum was left out. Five cards of 300 W are offered with 72 GB each.",
    "The circuit matters as well as the voltage. Dell's 125 volt cord is for a 20 A outlet, which has a different socket from the ordinary 15 A one. The twin puts the Denver office on such a circuit.",
]
