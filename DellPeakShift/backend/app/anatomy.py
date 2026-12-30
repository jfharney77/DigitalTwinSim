"""One laptop between the wall and its battery, with the day over it and the rest of the office under it."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("clock", "time", "The day in 24 hours, and what an hour of electricity costs", (2, 2, 96, 16), dict(
        novice="A chart, not a thing on the desk. Each column is one hour, from midnight on the left to midnight on the right. Tall columns are dear hours. Orange means that the laptop runs on its battery, yellow that it does not charge, and green that all is as usual.",
        standard="One column for each hour. Its height is an example price, and its colour is what Peak Shift does in that hour: orange on the battery, yellow on the wall without charging, green as usual.",
        expert="24 h: height is an example tariff, colour is the Peak Shift state."), grid=[24, 3]),
    _r("day-so-far", "time", "Time of day", (2, 19.5, 96, 5.5), dict(
        novice="A bar that grows with the day, on the same scale as the chart above it. Where it ends is now.", standard="The time of this step, on the scale of the chart above.", expert="Current time, chart scale."), gauge="right"),
    _r("socket", "power", "Wall socket", (2, 30, 12, 12), dict(
        novice="The socket the laptop is plugged into. The cable stays in all day, whether or not anything flows through it.", standard="The mains. The plug is in it on every step of this page.", expert="AC source, attached throughout.")),
    _r("mains-gate", "gate", "Gate for the mains", (20, 30, 13, 12), dict(
        novice="Think of a small gate in the cable. Peak Shift shuts it in the dear hours. In the real laptop it is a switch in the electronics, and nothing moves.",
        standard="Drawn as a gate, although it is a switch in the laptop's power electronics. Peak Shift shuts it between the start and the end time.", expert="AC path switch, off in the peak window.")),
    _r("laptop", "laptop", "Laptop at work", (39, 30, 14, 12), dict(
        novice="The laptop itself, which needs about 10 watts for office work. It does not care where they come from, and neither does the person using it.", standard="The laptop's own consumption, 10 W in the example.",
        expert="System load, 10 W average.")),
    _r("battery-gate", "gate", "Gate for the battery", (59, 30, 13, 12), dict(
        novice="A second gate, in the lead to the battery. It lets current out in the dear hours, and it lets none in before the time called charge start.", standard="The battery's side of the same electronics. Discharging is allowed in the window, and charging only from charge start.",
        expert="Charge inhibit until charge start.")),
    _r("battery", "pack", "Battery", (78, 28, 9, 29), dict(
        novice="The battery, drawn as a glass. In this example it holds 60 watt-hours, and Peak Shift may drink it down to a fifth and no further.", standard="60 Wh in the example. The lowest level is set to 20% here, and Dell allows 15 to 100.",
        expert="60 Wh pack, 20% floor here, 15 to 100% settable."), gauge="up"),
    _r("person", "people", "Person at the door", (90, 28, 8, 29), dict(
        novice="The person who uses the laptop. They notice Peak Shift only on the day when they want to take it with them.", standard="The user, who bears the cost when the laptop has to travel.", expert="User; holds the downside.")),
    _r("fleet", "people", "All 1,000 laptops, ten to a cell", (2, 45, 35, 12), dict(
        novice="The other laptops in the building. One of them hardly matters. A thousand that do the same thing at the same time can be seen on the building's meter.", standard="The whole office, ten laptops to a cell. Yellow takes current from the wall, blue runs on batteries, and green is charging.",
        expert="Fleet, 10 units a cell: yellow AC, blue battery, green charging."), grid=[25, 4]),
    _r("saved", "tally", "What the office saves", (40, 45, 16, 12), dict(
        novice="A tally, not a part: what a thousand laptops save in a day because night hours are cheaper.", standard="A tally drawn here: 30 kWh moved at 15 cents of difference, before the loss in charging.", expert="Energy arbitrage, whole fleet, gross of losses.")),
    _r("wear", "tally", "What each battery pays", (59, 45, 16, 12), dict(
        novice="A tally, not a part: how many extra full charges each battery goes through in a year. A battery has only several hundred in it.", standard="A tally drawn here: half a charge on each of 250 working days.", expert="Extra equivalent full cycles a year.")),
]

ANATOMY = IdeaAnatomy(
    id="peakshift", name="Peak Shift", tagline="A setting that takes a plugged-in laptop off the mains in the dearest hours",
    height=59, left_caption="The wall", right_caption="The way out",
    kind_labels={"time": "the clock", "power": "wall socket", "gate": "gates (drawn here)", "laptop": "the laptop", "pack": "its battery", "people": "the office", "tally": "a tally, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Peak Shift is not a thing but a setting inside many Dell business laptops. It has three times of day. From the first to the second the laptop runs on its battery, even though it is plugged in. From the second to the third it uses the wall again but does not charge. After the third it charges, at night, "
               "when electricity is cheap. For the building that takes a little load off the worst hours. For the person who leaves at five it means a half-empty battery after a day at the socket.",
        plain="Peak Shift is a setting in the laptop. In the dear hours of the afternoon the laptop uses its battery although it is plugged in, and it charges again only at night. The building needs less power at the worst time, and whoever leaves at five has half a battery.",
        standard="Peak Shift is a BIOS setting with a start, an end and a charge-start time for every day of the week. Between the first two the laptop runs on its battery with the cable in, down to a set level. Until the third it does not charge. In the example that moves a third of the day's 90 Wh out of "
                 "the afternoon and leaves the battery at 50% at five o'clock.",
        technical="BIOS option under Power, off by default: per-day start, end and charge-start times plus a floor of 15 to 100%. Example: 10 W for 3 h moves 30 of 90 Wh; SoC is 50% until 22:00; recharging takes 34 Wh. A fleet of 1,000 sheds 10 kW.",
        expert="BIOS peak window with charge inhibit. 30 Wh a day per unit, 10 kW per 1,000, half a cycle a day. Worth it for demand charges only."),
    stats=[Stat(label="Where it is", value="In the BIOS, under Power; off when new"), Stat(label="Times", value="Start, end and charge start, for each weekday"), Stat(label="Lowest level", value="15 to 100%"),
           Stat(label="For many laptops", value="Dell Command PowerShell Provider"), Stat(label="In the example", value="30 of 90 Wh moved, battery at 50%")],
)
