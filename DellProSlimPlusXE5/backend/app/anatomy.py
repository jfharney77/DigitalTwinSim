"""Five years as one row of months, an ordinary line above it and the analyser below.

One month is 1.6 wide in the long row, and the five ordinary models stand over the
months in which each would be sold.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, LIFE, ORDINARY, UNCHANGED
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


LEFT, MONTH = 2.0, 96 / LIFE

_MODEL = dict(
    novice="One year's model of an ordinary office PC. It is better than the one before, and different. For a maker whose device was tested with the one before, that means "
           "testing again. Orange marks a model that needed a new test.",
    standard="A yearly model of an ordinary PC line, over the months in which it would be sold. It is orange when it brought a new round of tests.",
    expert="Annual model of a mainstream line. Orange: triggered re-verification.")

REGIONS = [
    *[_r(f"model-{i + 1}", "ordinary", f"Ordinary PC, year {i + 1}", (round(LEFT + MONTH * ORDINARY * i, 2), 2, round(MONTH * ORDINARY - 1.4 * (i < 4), 2), 10), _MODEL) for i in range(5)],
    _r("months", "calendar", "This PC, month by month", (2, 16, 96, 11.5), dict(
        novice="Five years, one square for each month. Yellow months have passed. In green months the same PC can still be bought. In blue months the old one and its successor are "
               "both on sale.",
        standard="The 60 months in which the XE5 can be bought at the longest. Yellow has passed, green is still to come and unchanged, blue is the transition.",
        expert="Sales life, 60 months at most. Yellow elapsed, green static, blue overlap."), grid=[60, 1]),
    _r("tests-ordinary", "count", "Tests with ordinary PCs", (2, 32, 20, 10.5), dict(
        novice="How many rounds of tests a maker would have paid for with the PCs in the top row. It is a count and not a part.",
        standard="Rounds of tests so far with the ordinary line: one at the start and one for each new model.",
        expert="Cumulative qualifications, mainstream line."), gauge="right"),
    _r("tests-this", "count", "Tests with this one", (2, 45, 20, 10.5), dict(
        novice="How many rounds of tests it took with this PC. The two bars have the same scale, so they can be compared.",
        standard="Rounds of tests so far with the XE5, on the same scale as the bar above.",
        expert="Cumulative qualifications, XE5."), gauge="right"),
    _r("device", "device", "Blood analyser", (27, 32, 30, 23.5), dict(
        novice="A laboratory machine that examines blood, seen with its door open. It is an example. A ticket machine or a machine tool would do as well.",
        standard="The device that the PC is built into, here a blood analyser. The PC's buyer is its maker, and never the hospital.",
        expert="The OEM's end product.")),
    _r("pc-inside", "pc", "The PC inside", (29, 36, 12.5, 17.5), dict(
        novice="The Dell PC itself: a flat black desktop, 30 centimetres tall and less than 10 wide. It is allowed to stand in rooms of up to 45 degrees Celsius.",
        standard="The Pro Slim Plus XE5: 303.5 x 95 x 293 mm, for rooms of 5 to 45 °C, with a dust filter and a serial port as options.",
        expert="Pro Slim Plus XE5, 5 to 45 °C, optional dust filter and serial."), parent="device"),
    _r("approval", "paper", "Approval", (43.5, 36, 11.5, 17.5), dict(
        novice="The paper that lets hospitals use the machine. It is only good for the machine as it was tested, with that PC.",
        standard="The approval of the analyser. It holds for the parts that were tested.",
        expert="Approval, bound to the tested configuration."), parent="device"),
    _r("newer-chips", "count", "Newer chips since then", (62, 32, 16, 23.5), dict(
        novice="How many newer kinds of processor have come out since this PC was first sold. The PC keeps its old one. That is the price of staying the same.",
        standard="Generations of processors that have appeared since month 0, at about one a year. The PC is sold as new with the first.",
        expert="Generations behind, about one a year."), gauge="up"),
    _r("successor", "pc", "Its successor", (round(LEFT + MONTH * UNCHANGED, 2), 32, round(MONTH * (LIFE - UNCHANGED), 2), 10.5), dict(
        novice="The next PC of the same kind. It stands under the months in which it is sold side by side with the old one.",
        standard="The next XE model, on sale beside this one for the last nine months.",
        expert="Next XE model, nine-month overlap.")),
    _r("notice", "paper", "Notice of the change", (round(LEFT + MONTH * UNCHANGED, 2), 45, round(MONTH * (LIFE - UNCHANGED), 2), 10.5), dict(
        novice="A letter to the maker that says what will change and when. The model before this one promised it six months ahead.",
        standard="Advance word of the change. Six months is what the XE4 promised, and it is assumed here.",
        expert="Change notice, six months, taken from the XE4 sheet.")),
]

ANATOMY = IdeaAnatomy(
    id="xe5", name="Dell Pro Slim Plus XE5", tagline="A desktop PC that stays the same for years, for makers who build it into something else",
    height=57.5, left_caption="Month 0", right_caption="Month 60",
    kind_labels={"ordinary": "ordinary PCs", "calendar": "months", "count": "counts, not parts", "device": "the maker's machine", "pc": "the long-lived PC",
                 "paper": "papers"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a small desktop PC that Dell keeps on sale, unchanged, for up to five years. It is made for firms that put a PC inside a machine of their own, such as one that "
               "examines blood. Such a machine is tested together with its PC, and a different PC means testing again. Ordinary PCs change about every year. With this one the maker "
               "tests once, and then there are years in which nothing happens.",
        plain="A desktop PC that stays the same for up to five years. Firms build it into machines that must be tested again whenever a part changes. With an ordinary PC that would be "
              "about every year.",
        standard="The Pro Slim Plus XE5 can be bought for up to five years, a managed change to its successor included. It is for makers whose device was approved with exactly this PC. "
                 "An ordinary line changes about once a year, which would mean five rounds of tests in that time and not one. In return, the chip sold in the fifth year was new in the first.",
        technical="Long-life OEM desktop: purchase life of up to 60 months including the transition, against about 12 for a mainstream model. The XE4 promised nine months of overlap and "
                  "six of notice; the XE5's sheets name no months.",
        expert="XE-class SFF: up to 60 months on sale, overlap included. Four requalifications avoided, up to four chip generations forgone."),
    stats=[Stat(label="On sale for", value="up to five years"), Stat(label="Transition", value="included; 9 months assumed"), Stat(label="Notice", value="6 months assumed"),
           Stat(label="Processors", value="Core Ultra 5 235 to Ultra 9 285"), Stat(label="Room", value="5 to 45 °C"), Stat(label="Size", value="303.5 x 95 x 293 mm"),
           Stat(label="Options", value="dust filter, cable cover, serial port")],
)
