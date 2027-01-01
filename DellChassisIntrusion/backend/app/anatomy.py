"""A server from the side with its lid and what keeps watch under it, above ten years of openings and coin cells."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, HALVES
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("plug", "outside", "Plug in the wall", (2, 14, 13, 14), dict(
        novice="The server's plug. Somebody who doesn't want to be noticed pulls it out first.",
        standard="Mains power. With it in, the server itself keeps watch over the lid.",
        expert="AC input.")),
    _r("server", "server", "The server, from the side", (19.5, 2, 59, 27.5), dict(
        novice="A server is a computer that stands in a rack and works for many people. Only the parts that matter for the lid are drawn.",
        standard="A PowerEdge server with the lid on top. Four of its parts are drawn: the lid, the power supply, the switch and the coin cell.",
        expert="PowerEdge chassis, reduced to the detection path.")),
    _r("lid", "piece", "Lid", (21, 5.4, 56, 5.4), dict(
        novice="The cover on top. It comes off for repairs. If it isn't put back properly, the alarm goes off as well.",
        standard="The top cover. A cover or bezel that isn't seated flush gives a false alarm.",
        expert="Top cover; a poor fit raises a false positive."), parent="server"),
    _r("supply", "piece", "Power supply", (21, 15, 15, 13), dict(
        novice="It takes the electricity from the wall and passes it on inside. Without the plug it is dark.",
        standard="Feeds the server, the switch included, for as long as the plug is in.",
        expert="PSU, standby rail."), parent="server"),
    _r("switch", "piece", "Switch under the lid", (41, 15, 15, 13), dict(
        novice="A small spring switch. The lid holds it down. It knows only that the lid is off, and nothing about who took it off.",
        standard="The intrusion switch. On some servers it sits on the card riser. It tells open from closed and nothing more.",
        expert="Intrusion switch, on the board or on the riser."), parent="server"),
    _r("cell", "piece", "Coin cell", (62, 15, 15, 13), dict(
        novice="A flat round battery like the one in a kitchen scale. It keeps the clock going and the switch awake while the plug is out. After some years it is flat.",
        standard="A CR2032. While mains power is away it keeps the clock and the detection going. Changing it means switching the server off.",
        expert="CR2032: RTC and intrusion latch on VBAT."), parent="server"),
    _r("who", "outside", "Who it was", (84, 2, 14, 9), dict(
        novice="The log never says this. A list at the door or a camera might.",
        standard="Not a part, and not known. The switch can't tell a technician from a thief.",
        expert="Attribution: none.")),
    _r("notice", "outside", "What the server says of the cell", (84, 14, 14, 14), dict(
        novice="A line in the log about the coin cell. It says that the watch over the lid may not work. It is marked as information, so most people never see it.",
        standard="The entry about a flat cell. It names the detection, and it is marked as information. Older firmware reported a lost clock.",
        expert="BAT0022, informational. Pre-update: UEFI0130 and friends.")),
    _r("log", "record", "Twenty openings of a lid, and what the log says of each", (2, 34, 96, 9.4), dict(
        novice="Twenty openings in ten years, from left to right. Yellow was noted with the plug in, blue was noted with it out, and orange left no trace.",
        standard="20 openings in order of time. Yellow was noted with power on, blue with power off, orange was not noted.",
        expert="20 events: yellow SEC0031, blue SEC0033, orange missed."), grid=[HALVES, 1]),
    _r("years", "record", "The coin cells at that time: half a year a square", (2, 46.6, 96, 9.4), dict(
        novice="How the coin cells were in the half-year of the opening above. Green is good and dark is flat.",
        standard="The state of the cells in the same half-year. Green is good, dark is flat. It isn't drawn anywhere in the real server.",
        expert="Cell state per half-year, aligned with the log."), grid=[HALVES, 1]),
]

ANATOMY = IdeaAnatomy(
    id="chassisintrusion", name="PowerEdge chassis intrusion detection", tagline="A switch under a server's lid that notes when it is opened",
    height=57.5, left_caption="Power from the wall; below, the first year", right_caption="What is said and not said; below, the tenth year",
    kind_labels={"outside": "outside the lid", "server": "the server", "piece": "parts under the lid", "record": "ten years, square by square"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Servers often stand in rooms where many people come and go. So Dell puts a small switch under the lid. When somebody opens it, the server writes that down. Pulling the plug first doesn't help, because a coin cell, a small round battery, "
               "keeps the switch awake. After some years that cell is flat. Then openings with the plug in are still noted, and those with the plug out leave no trace. The server mentions the flat cell, but quietly.",
        plain="A switch that notes when a server's lid is opened, even when the plug is out. It then lives on a coin cell. When the cell is flat, openings without the plug are no longer noted, and hardly anything shows it.",
        standard="A PowerEdge notes every opening of its lid, with one message for power on and another for power off. While the plug is out a coin cell keeps the switch awake. When the cell is flat, only openings with the plug in are noted. The server "
                 "says so in its log, as information. The 14 ordinary openings go on appearing, so the log looks complete while the ones that matter are missing.",
        technical="Lid switch with a latch on the CMOS cell. SEC0031 with AC present, SEC0033 at the next power-up after an AC-off event. With a dead CR2032 the second kind is lost, and BAT0022 says so at informational level.",
        expert="Intrusion latch on VBAT. Dead CR2032 means no SEC0033, with BAT0022 informational only."),
    stats=[Stat(label="Messages", value="opened with power on, opened with power off"), Stat(label="Without the plug", value="kept awake by a CR2032 coin cell"), Stat(label="First warning", value="at about 2.7 volts"),
           Stat(label="A flat cell is filed as", value="information"), Stat(label="Changing the cell", value="needs the server switched off"), Stat(label="Life of a cell", value="not given by Dell; 5 years assumed"),
           Stat(label="Says who it was", value="no")],
)
