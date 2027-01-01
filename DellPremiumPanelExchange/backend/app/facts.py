"""What the Premium Panel Exchange twin rests on, and how each thing is known."""

from __future__ import annotations

from typing import NamedTuple

from twinkit.oneidea import from_dell, illustrative, worked_out


class Allowed(NamedTuple):
    """The most faulty lamps a monitor may have and still be sound: always lit, always dark, and both together."""

    lit: int
    dark: int
    total: int


#: Dell's lists, from its article on pixel faults.
BETTER = Allowed(0, 5, 5)
CHEAPER = Allowed(5, 5, 5)
TWO_LIT = Allowed(2, 5, 5)
LARGE_ALIENWARE = Allowed(0, 12, 12)

#: A 4K screen.
WIDE, TALL, LAMPS_PER_PIXEL = 3840, 2160, 3
LAMPS = WIDE * TALL * LAMPS_PER_PIXEL

_LIST = ("Dell, Display Pixel Guidelines", "https://www.dell.com/support/kbdoc/en-us/000126004")
_SERVICES = ("Dell Monitor Support Services", "https://www.dell.com/support/contents/article/warranty/dell-monitor-support-services")
_FORUM = ("Dell Community, Premium Panel Guarantee", "https://www.dell.com/community/Monitors/Premium-Panel-Guarantee/td-p/2860511")

FACTS = [
    from_dell("Premium Panel Exchange allows no lamp that is always lit, for the whole warranty, a longer one that was bought included.", *_LIST, "2026-12-30"),
    from_dell("Most of these monitors may have up to 5 lamps that are always dark. Two large Alienware models, AW5520QF and AW3926QW, may have up to 12.", *_LIST, "2026-12-30"),
    from_dell("Covered: UltraSharp, Dell Pro P except P1424H and P1425, the Dell S series from 2020 on, the G series and most Alienware monitors.", *_LIST, "2026-12-30"),
    from_dell("Not covered: the SE, IN and Dell Pro E series, where up to 5 lamps may be always lit and up to 5 always dark, 5 in all. In the D series and on the largest screens "
              "5 may be lit and more may be dark.", *_LIST, "2026-12-30"),
    from_dell("Alienware AW2526HL and AW2726DL may have 2 lit lamps, 5 faults in all. The article also lists these two as covered, and AW5520QF as not covered, so ask Dell before "
              "relying on it for one of the three.", *_LIST, "2026-12-30"),
    from_dell("Laptop screens of 1,600 by 900 and up may have no lit lamp and up to 5 dark ones. Screens of 1,366 by 768 or less may have 2 lit ones.", *_LIST, "2026-12-30"),
    from_dell("Partial faults, smaller than half a lamp, aren't counted.", *_LIST, "2026-12-30"),
    from_dell("The exchange is free during the limited hardware warranty and isn't a service sold separately. Under Advanced Exchange a replacement is often sent within one to two "
              "business days. The page doesn't say whether it is new or repaired.", *_SERVICES, "2026-12-30"),
    from_dell("In 2008 a moderator in Dell's forum wrote that the promise didn't hold for monitors whose name begins with S, V or E.", *_FORUM, "2026-12-30"),
    worked_out("3,840 by 2,160 is 8,294,400 pixels. With three lamps in each that is 24,883,200, and five of them are one in about five million."),
    illustrative("Of 100 new monitors one has a lit lamp, four have 2 dark ones and one has 6. How many really have a fault isn't published. The replacements are taken to be "
                 "without a fault. The two customers on the use-case page are made up."),
]

#: What was built differently from product_specs/DellPremiumPanelExchange.md, and why.
CHANGES = [
    "The spec doubted which list the AW5520QF follows. Read again, Dell's article still says both: it names the model among those not covered and gives it a line of 0 lit and 12 "
    "dark in the covered table. The twin shows the line and tells the reader to ask.",
    "The same article is also unclear about AW2526HL and AW2726DL, which it lists as covered and allows 2 lit lamps. The spec didn't have this; the twin offers it as a list of its own.",
    "Whether the replacement is new or repaired stays open. Two of Dell's pages were read and neither says.",
    "The panel asks about one monitor with the reader's own faults, because that is the question a buyer has. That monitor takes a place among the 100 of the story, so both count the same things.",
    "The map has no white, so the white page is drawn in light blue, and the text says so.",
]
