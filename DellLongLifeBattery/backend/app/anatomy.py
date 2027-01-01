"""Two laptops cut open, with a working day between them.

Each pack is a grid of 8 by 7 squares, one watt hour each. The day needs 40, so
the block for it is as tall as the lower five rows and stands beside them.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import DAY_WH, EXTRA_DOLLARS, FACTS, PACK_WH
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_HOURS = dict(novice="How many hours the laptop would run on a full pack today, if it is used as in this story. A working day has eight.",
              standard="Running time on a full pack at 5 watts on average, which is assumed. The working day takes 8 hours.", expert="Runtime at 5 W average.")
_CHARGES = dict(novice="How often the pack has been filled from empty by now. Two half charges count as one.", standard="Full charges so far, 220 a year in this story. Two half charges count as one.",
                expert="Equivalent full cycles.")

REGIONS = [
    _r("ordinary", "laptop", "Laptop with the ordinary pack", (1, 1, 39, 38), dict(
        novice="A business laptop with the battery that is in the price. You can't tell it from the other one.",
        standard="A laptop with the standard battery. Apart from the pack it is the same as the one on the right.", expert="Standard-cycle build.")),
    _r("ordinary-hours", "count", "Hours without a socket", (3, 5, 12, 15), _HOURS, parent="ordinary"),
    _r("ordinary-charges", "count", "Charges so far", (3, 22, 12, 15), _CHARGES, parent="ordinary"),
    _r("ordinary-pack", "pack", "Pack, 1 Wh a square", (18, 5, 20, 32), dict(
        novice="The battery of the left laptop. Yellow squares are used up during the day, green ones are left in the evening, and dark ones are gone for good. Orange squares are gone too, and the day would need them.",
        standard="The ordinary pack. Yellow: used in the day. Green: left over. Dark: lost for good. Orange: lost, and needed by the day. The decline is assumed to be a straight line.",
        expert="Standard pack, 300 cycles to 80 percent. Neither figure is from a Dell page."), parent="ordinary", grid=[8, 7]),
    _r("long", "laptop", "Laptop with the long-life pack", (60, 1, 39, 38), dict(
        novice="The same laptop with the battery that costs 20 dollars more.", standard="The same laptop with the long-life battery.", expert="Long-life-cycle build.")),
    _r("long-pack", "pack", "Pack, 1 Wh a square", (62, 5, 20, 32), dict(
        novice="The battery of the right laptop. It is as large as the other one. With every charge it loses less.",
        standard="The long-life pack. Dell says that it is made for 1,000 charges, and a Dell employee once wrote that 75 percent is left after them. The colours mean the same as on the left.",
        expert="Long Life Cycle pack, 1,000 cycles (Dell) to 75 percent (Dell employee, 2017)."), parent="long", grid=[8, 7]),
    _r("long-hours", "count", "Hours without a socket", (85, 5, 12, 15), {**_HOURS, "standard": "Running time on a full long-life pack at 5 watts on average, which is assumed. The working day takes 8 hours."}, parent="long"),
    _r("long-charges", "count", "Charges so far", (85, 22, 12, 15), {**_CHARGES, "standard": "Full charges of the long-life pack so far. Both laptops are used in the same way."}, parent="long"),
    _r("years", "calendar", "Years gone by", (43, 1, 14, 11), dict(
        novice="A calendar drawn for this page. It says how old the two laptops are.", standard="Drawn here, not a part: the age of both laptops.", expert="Age in years.")),
    _r("working-day", "day", "One working day", (43, 15.2, 14, 18.4), dict(
        novice="What one working day needs away from a socket: 40 watt hours. The block is as tall as five rows of a pack, so you can see at once whether the squares beside it are still there.",
        standard=f"The {DAY_WH:g} Wh that one working day needs. It is drawn as tall as five rows of squares and stands beside them. The figure is assumed.", expert=f"Daily demand, {DAY_WH:g} Wh, to scale.")),
    _r("ordinary-warranty", "paper", "Warranty of the ordinary pack", (1, 43, 27, 11), dict(
        novice="How long Dell stands by the ordinary battery: one year, whatever the laptop itself has.", standard="Most of Dell's laptop batteries have one year of warranty, even in a laptop that has more.",
        expert="1-year limited, separate from the system's.")),
    _r("order-form", "form", "Order form: long-life pack", (33, 43, 34, 11), dict(
        novice="The line on the order form that hardly anybody reads. It costs 20 dollars and can only be chosen when the laptop is bought.",
        standard=f"The option on Dell's order form: ${EXTRA_DOLLARS} more, chosen when the laptop is bought.", expert=f"Order-time option, +${EXTRA_DOLLARS}.")),
    _r("long-warranty", "paper", "Warranty of the long-life pack", (72, 43, 27, 11), dict(
        novice="How long Dell stands by the long-life battery: three years.", standard="Three years of limited warranty come with the long-life pack.", expert="3-year limited.")),
]

ANATOMY = IdeaAnatomy(
    id="long-life-battery", name="Dell Long Life Cycle battery", tagline="A laptop battery of the usual size that declines more slowly",
    height=55, left_caption="The battery in the price", right_caption="The battery for $20 more",
    kind_labels={"laptop": "laptops", "count": "counts, not parts", "pack": "battery packs", "calendar": "calendar", "day": "what a day needs", "paper": "warranty", "form": "order form"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A laptop battery gets smaller over the years. It doesn't shrink on the outside, but every charge takes away a little of what it can hold. For some laptops Dell sells a second kind of battery for 20 "
               "dollars more. When it is new it holds just as much as the ordinary one, so you gain nothing on the first day. But each charge takes less away from it. In this story the ordinary battery is "
               "too small for a working day after two years, and the other still lasts through the day after three. How fast the packs decline is partly a guess, and the list of facts says which part.",
        plain="Dell's long-life battery costs $20 more and holds as much as the ordinary one. It loses less with every charge. For someone who charges every working day, that is the difference between needing a "
              "charger in the third year and not needing one. Not all of the numbers are from Dell.",
        standard="The Long Life Cycle battery is an option at $20 for some business laptops. It has the same watt hours as the ordinary pack and three years of warranty in place of one. Dell says that it is made for "
                 "1,000 charges. For the ordinary pack only a customer and a news site name a number, 300. On those figures, with a full charge every working day, the ordinary pack no longer covers the day "
                 "after two years, and the long-life pack still does after three. The straight decline in between is an assumption.",
        technical="Same 55.8 Wh, 1,000 rated cycles (Dell) to 75 percent (Dell employee) against 300 to 80 percent (secondary). Linear fade at 220 cycles a year gives 46.6 against 31.2 Wh in year three. "
                  "Calendar ageing isn't modelled.",
        expert="Same Wh, slower cycle fade: 46.6 against 31.2 Wh at 660 cycles. Calendar ageing excluded."),
    stats=[Stat(label="Size when new", value=f"{PACK_WH} Wh, both packs"), Stat(label="Extra price", value=f"${EXTRA_DOLLARS}"), Stat(label="Warranty", value="3 years, against 1"),
           Stat(label="Made for, long-life", value="1,000 charges (Dell)"), Stat(label="Made for, ordinary", value="300 charges (not from a Dell page)"),
           Stat(label="Decline over the years", value="a straight line, assumed")],
)
