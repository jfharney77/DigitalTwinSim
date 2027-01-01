"""The way of a repair from its maker to a PC, with the calendar under it, drawn as blocks."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("makers", "maker", "Twelve makers", (2, 2, 18, 24), dict(
        novice="The companies that make the parts of the laptop: the wireless card, the graphics chip, the touchpad and so on. One square is one of them. Yellow means that its repair for this "
               "month is finished. Orange is the one with the hole.",
        standard="One square for each maker with a repair this month. Yellow is finished, orange is the one with the open hole, green has reached the PC.",
        expert="Component vendors with a fix this cycle: ready (yellow), vulnerable (orange), delivered (green)."), grid=[3, 4]),
    _r("test", "test", "Tried on each model", (2, 32, 18, 22), dict(
        novice="Before a repair goes anywhere, it is tried on the kinds of PC it is meant for. How many hours that takes, Dell doesn't say.",
        standard="Dell checks updates against each model of PC. How long that takes isn't published.",
        expert="Validation against hardware models. Hours not published.")),
    _r("drawer", "drawer", "The drawer", (26, 2, 15, 24), dict(
        novice="Not a real drawer. It stands for the time between the day a repair is finished and the day it may go out. The fuller it is, the more is waiting.",
        standard="Drawn here, not a part. It stands for finished repairs that wait for the date. Dell doesn't publish how many wait, or how long.",
        expert="Fixes ready and held for the release date. Inferred, not published."), gauge="up"),
    _r("side-door", "door", "The side door", (26, 32, 15, 22), dict(
        novice="The way out for a repair that can't wait. Somebody at Dell has to decide that the danger is great enough.",
        standard="Dell may release an update at any time when an issue is a serious risk. How often it does so isn't published.",
        expert="Out-of-band release for significant risk.")),
    _r("site", "site", "Dell's support site", (47, 2, 14, 24), dict(
        novice="Dell's website, where anybody can fetch new versions by hand. They appear on the second Tuesday.",
        standard="New versions appear here on the second Tuesday of each month. Whoever is in a hurry fetches them by hand.",
        expert="Support site, second Tuesday.")),
    _r("program", "program", "Update program", (67, 2, 12, 24), dict(
        novice="A program on the laptop that looks for new versions by itself and puts them in. It generally hears of them on the Friday of that week.",
        standard="Dell's programs on the PC, such as Dell Command | Update. New versions generally show there on the second Friday.",
        expert="Dell Command | Update and its kin, generally second Friday.")),
    _r("pc", "pc", "One laptop", (85, 2, 13, 11), dict(
        novice="The laptop that this story is about. It either has the hole or it doesn't.",
        standard="One of the PCs. The reading says whether the hole in its wireless driver is still open.",
        expert="Endpoint exposure state.")),
    _r("restarts", "restart", "Restarts", (85, 15, 13, 11), dict(
        novice="How many times the laptop has asked for a restart in this story. Each one is a chance to press \"later\".",
        standard="Restarts asked of the person at the laptop. The calendar exists to keep this number at one.",
        expert="Reboots per cycle.")),
    _r("calendar", "calendar", "The days, one row for each week", (47, 32, 51, 22), dict(
        novice="A calendar that begins on the last date, a second Tuesday, so every row begins on a Tuesday. Blue days are quiet. Orange days have an open hole. Green days have it closed again. The fifth row begins with "
               "the next date.",
        standard="One square for a day, seven to a row, beginning on January 12, 2027, a second Tuesday. Blue has no known hole, orange has it open, green has it closed. The fifth row "
                 "begins on February 9, the next date.",
        expert="Day grid from one release date: clean (blue), exposed (orange), patched (green). Row five starts on the next release."), grid=[7, 5]),
]

ANATOMY = IdeaAnatomy(
    id="trusted-update-experience", name="Dell Trusted Update Experience", tagline="One date a month for all updates of a PC below and beside Windows",
    height=56, left_caption="Where repairs are made", right_caption="Where they are needed",
    kind_labels={"maker": "makers of parts", "test": "test", "drawer": "waiting time, not a part", "door": "way out in an emergency", "site": "website", "program": "program on the PC",
                 "pc": "the PC", "restart": "count of restarts", "calendar": "calendar"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A laptop has many parts, and each part's program needs a repair now and then. Dell doesn't send each one when it is finished. It collects them and hands all of them out on one day, "
               "the second Tuesday of each month. So there is one restart and not twelve, and a company knows the day a year ahead. The other side is that a repair can be finished and still "
               "have to wait for weeks, with the hole it closes standing open. When a hole is very dangerous, Dell lets the repair out early.",
        plain="Dell hands out all updates for a PC together, once a month, on the second Tuesday. That means one restart and a date you can plan for. A repair that is finished early waits, "
              "unless the danger is great.",
        standard="Dell releases drivers, BIOS and firmware for its PCs on a fixed date: the support site on the second Tuesday, the update programs generally on that Friday. In this story twelve "
                 "repairs cost one restart, and a hole that became known on day 10 is open until day 31, although its repair was finished on day 14. For a serious risk Dell releases at once.",
        technical="Fixed monthly release train with per-model validation. Site on the second Tuesday, tools three days later, company catalog on the fourth Tuesday. Batching cuts reboots; the "
                  "price is up to a full cycle of exposure. Out-of-band releases are the exception.",
        expert="Monthly train, second Tuesday. Reboots divided by twelve, exposure bounded by cycle length plus three days. OOB for significant risk."),
    stats=[Stat(label="Support site", value="second Tuesday of the month"), Stat(label="Update programs", value="generally the second Friday"),
           Stat(label="Catalog for companies", value="generally the fourth Tuesday"), Stat(label="Emergencies", value="any day"),
           Stat(label="For which PCs", value="all that Dell still supports"), Stat(label="From date to date", value="28 or 35 days")],
)
