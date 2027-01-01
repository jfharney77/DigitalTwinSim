"""The warm-hours book drawn: where the air comes from, the thermometer with its two lines, two bars and a year."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("cooler", "machine", "Cooling machine", (2, 2, 15, 14), dict(
        novice="A machine that cools the air of the hall. It uses a lot of electricity, and it is tempting to leave it off.",
        standard="The hall's mechanical cooling. It keeps the inlet far below both lines, and it has to be paid for.",
        expert="Mechanical cooling plant.")),
    _r("street", "outside", "Air from outside", (2, 19, 15, 14), dict(
        novice="An open window, so to speak. Free, and cool enough for most of the year. The number is the temperature that arrives at the server.",
        standard="Outside air led straight to the servers. The figure is what reaches the inlet, warmed a little on its way.",
        expert="Free-air path. Reading is the resulting inlet temperature.")),
    _r("inlet", "thermometer", "Air at the server's front", (22, 2, 19, 31), dict(
        novice="A small thermometer where the server breathes in. The two borders between its parts are the lines at 42 and 47 degrees.",
        standard="The inlet sensor, drawn as three zones with the lines at 42 and 47 °C between them.",
        expert="System board inlet sensor and its two bands.")),
    _r("air-hot", "zone", "Above 47 °C", (23.5, 5.8, 16, 8), dict(
        novice="Really hot. Not quite four days a year are allowed here, and every hour also counts for the zone below.",
        standard="The upper band: 1% of twelve months, 88 hours. It counts for both allowances.", expert="Critical band, 1%."), parent="inlet"),
    _r("air-warm", "zone", "42 to 47 °C", (23.5, 14.8, 16, 8), dict(
        novice="Warm. One hour in ten is allowed here, if you add up a whole year.",
        standard="The first band. Together with the hours above it, 10% of twelve months may be spent here, 876 hours.", expert="Warning band, 10%."), parent="inlet"),
    _r("air-normal", "zone", "Below 42 °C", (23.5, 23.8, 16, 8), dict(
        novice="Ordinary air. Hours in here aren't counted at all.",
        standard="Below the first line nothing is counted.", expert="No band, no accrual."), parent="inlet"),
    _r("idrac", "chip", "Management chip, the iDRAC", (46, 2, 15, 31), dict(
        novice="A small computer of its own inside the server that looks after it. It writes down the warm hours of the last twelve months and leaves a message when it is getting too much. It never turns the server off for this.",
        standard="It records the inlet temperature, keeps up to seven years of it, and adds up the last twelve months. Reading that history needs an Enterprise licence, and the owner can't wipe it.",
        expert="iDRAC temperature history. Enterprise licence to read; not clearable in the field.")),
    _r("warm-glass", "bar", "Hours above 42 °C, allowed in a year", (66, 2, 32, 14), dict(
        novice="A bar that fills with every hour above 42 degrees. At 701 hours there is a warning, and at 876 it is full.",
        standard="The first allowance: 876 hours in any twelve months. Warning at 701, critical at 876.",
        expert="10% band: events at 8% and 10%."), gauge="right"),
    _r("hot-glass", "bar", "Hours above 47 °C, allowed in a year", (66, 19, 32, 14), dict(
        novice="The same for the really hot hours. It is ten times smaller and fills ten times as fast.",
        standard="The second allowance: 88 hours in any twelve months. Warning at 71, critical at 88.",
        expert="1% band: events at 0.8% and 1%."), gauge="right"),
    _r("year", "calendar", "The last twelve months, one square for every 24 hours", (2, 37, 96, 16), dict(
        novice="A whole year in 365 squares. The hours are sorted and not in the order of the days: yellow and orange for the ones that count, blue for the rest.",
        standard="8,760 hours, 24 to a square, sorted by temperature and not by date. Yellow lies between the lines, orange above the second, blue below both.",
        expert="Rolling 12 months, 24 h per cell, sorted by band."), grid=[73, 5]),
]

ANATOMY = IdeaAnatomy(
    id="idrac-heat-allowance", name="iDRAC inlet temperature history", tagline="A server's own book of the warm hours it has breathed in the last twelve months",
    height=55, left_caption="Where the air comes from", right_caption="What may be used up in a year",
    kind_labels={"machine": "cooling machine", "outside": "outside air", "thermometer": "inlet sensor", "zone": "temperature zones", "chip": "management chip", "bar": "yearly allowances", "calendar": "a count of hours, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A server can stand hot air, but only for some of the year. For air a little over 40 degrees it is about 36 days in all, and for air over 45 degrees not quite four. Somebody who cools a hall with air from outside "
               "lives on these days, and nobody can feel how many are gone. So a small chip in each server adds up the warm hours of the last twelve months. It gives a warning when eight tenths are used. When all of it is used, "
               "it writes that this is critical, and the server simply runs on.",
        plain="A server may spend one hour in ten in warm air and one in a hundred in hot air. A chip inside counts the hours of the last year and writes a warning before the allowance is gone.",
        standard="Dell's iDRAC records the air temperature at a server's inlet and adds up the last twelve months. 10% of them may lie above 42 °C and 1% above 47 °C. It warns at 8% and at 0.8% and writes a critical event at 10% and at "
                 "1%. Nothing stops. The numbers are from the guide to iDRAC8, and the guides to iDRAC9 and iDRAC10 list the same chapter.",
        technical="Inlet history over a rolling 12 months: band 1 above 42 °C (40 + 2 margin), 10%, events at 8 and 10%; band 2 above 47 °C, 1%, events at 0.8 and 1%. Band 2 counts in band 1. Enterprise licence, seven years kept.",
        expert="Rolling 12-month inlet bands, 42 °C at 10% and 47 °C at 1%, warn at 80% of each. Log only."),
    stats=[Stat(label="First line", value="42 °C, 876 hours a year"), Stat(label="Second line", value="47 °C, 88 hours a year"), Stat(label="Warnings", value="at 701 and at 71 hours"), Stat(label="Counts", value="only while the server is on"),
           Stat(label="Kept", value="up to seven years"), Stat(label="To read it", value="Enterprise licence")],
)
