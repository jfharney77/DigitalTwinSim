"""Four outlets on the left, the tower in the middle, and what it asks for and gives off on the right.

The supply is drawn as a tank. How full it is shows what it may give at the voltage
of the outlet, against its best, 2,400 W.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _row(i: int) -> tuple[float, float, float, float]:
    return (51, 5.8 + 7.1 * i, 26, 6.1)


_CARD = dict(novice="One of five places for a graphics card that needs 300 watts. Green is at work. Grey is still in its box, with its cable unused. Orange is one card too many for the outlet.",
             standard="One of five cards of 300 W. Green is fed, grey is left out, orange is asked for and not covered.",
             expert="300 W GPU: green covered, grey absent, orange over budget.")

REGIONS = [
    _r("wall", "place", "The outlet", (2, 2, 19, 53.6), dict(
        novice="Outlets are not alike in all countries. The number is the voltage, which is the push behind the electricity. With more push, more power comes through the same cable.",
        standard="Four outlets the same computer meets. Not a part of it. At the same current, twice the voltage carries twice the power.",
        expert="Site supply: 100, 120, 208 and 230 V.")),
    _r("tokyo", "outlet-hole", "Tokyo", (3.2, 5.8, 16.6, 11.4), dict(
        novice="A Japanese outlet, 100 volts.", standard="100 volts, the ordinary outlet in Japan. It lies in the lowest range of Dell's table.", expert="100 V."), parent="wall"),
    _r("denver", "outlet-hole", "Denver", (3.2, 18.2, 16.6, 11.4), dict(
        novice="An American office outlet, 120 volts. Dell's cord for it needs the kind made for 20 amperes, which has a slightly different socket.",
        standard="120 volts, on a circuit of 20 A, which is what Dell's 125 volt cord is made for. If the line sinks below 115 volts, the lower range of the table counts.",
        expert="120 V, 20 A circuit. Sag below 115 V drops to 1,200 W."), parent="wall"),
    _r("new", "outlet-hole", "Denver, new outlet", (3.2, 30.6, 16.6, 11.4), dict(
        novice="An outlet that an electrician has to put in first, 208 volts.",
        standard="208 volts, common in American office buildings and seldom at a desk. Dell's default American cord is made for such an outlet.",
        expert="208 V dedicated circuit."), parent="wall"),
    _r("frankfurt", "outlet-hole", "Frankfurt", (3.2, 43, 16.6, 11.4), dict(
        novice="A European outlet, 230 volts. Every room has one.", standard="230 volts, the ordinary outlet in Europe.", expert="230 V."), parent="wall"),
    _r("tower", "chassis", "The tower", (27, 2, 51.5, 53.6), dict(
        novice="The computer, a heavy case that stands on the floor beside a desk.",
        standard="The Dell Pro Precision 9 T6, a tower of 72 litres and 31 to 53 kg, with one processor and up to 15 slots.",
        expert="PW9T6260, 72 L full tower.")),
    _r("supply", "tank", "Power supply", (28.5, 5.8, 15, 48.7), dict(
        novice="The part that takes electricity from the wall and passes it on to everything inside. It is drawn as a tank. The level shows how much it may give at this outlet. Only from 200 volts up is the tank full.",
        standard="One supply with three ratings: 2,400 W at 200 to 264 volts, 1,500 at 115 to 199, 1,200 at 90 to 114. The level is what it may give here, against 2,400.",
        expert="2,400 W Platinum: 2,400, 1,500 or 1,200 W by input band. 16 A input at most."), parent="tower", gauge="up"),
    _r("processor", "cpu", "Processor", _row(0), dict(
        novice="The main brain of the computer. The largest one takes 350 watts at full work.",
        standard="One Xeon with up to 86 cores and 350 W. The smallest, with 18 cores, takes 200.",
        expert="Xeon 600, 200 to 350 W."), parent="tower"),
    _r("rest", "board", "Memory, drives, fans", _row(1), dict(
        novice="Everything else inside. The 150 watts are an estimate.",
        standard="Memory, drives, fans and board, put at 150 W. This figure is the twin's estimate, and a tower full of drives takes more.",
        expert="Rest of system, 150 W assumed."), parent="tower"),
    *[_r(f"card-{i + 1}", "gpu", f"Card {i + 1}", _row(2 + i), _CARD, parent="tower") for i in range(5)],
    _r("asked", "count", "Asked of the supply", (83, 2, 15, 24), dict(
        novice="How much everything inside wants together, against what the supply may give at this outlet. When the block is full and orange, it is too much.",
        standard="A count, not a part: watts asked for at full load, against what the supply may give at this voltage.",
        expert="Full-load demand against rating."), gauge="up"),
    _r("current", "count", "Current in the wall", (83, 29, 15, 11.8), dict(
        novice="How much electricity runs through the cable in the wall, in amperes. The fuse watches this number.",
        standard="A count, not a part: amperes drawn from the outlet at full load, with 8% lost in the supply. A circuit of 20 A is planned for 16 over many hours.",
        expert="Input current at 92% efficiency.")),
    _r("heat", "count", "Heat into the room", (83, 43.8, 15, 11.8), dict(
        novice="All the electricity ends as warmth in the room. A small fan heater gives about 2,000 watts.",
        standard="A count, not a part: everything taken from the wall ends as heat in the room.",
        expert="Input watts, all rejected to the room.")),
]

ANATOMY = IdeaAnatomy(
    id="t6", name="Dell Pro Precision 9 T6", tagline="A very large workstation with room for five 300 W graphics cards",
    height=57.6, left_caption="The outlet", right_caption="What is asked and what comes out",
    kind_labels={"place": "the building", "outlet-hole": "an outlet", "chassis": "the case", "tank": "power supply", "cpu": "processor", "board": "the rest inside", "gpu": "graphics cards", "count": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a very large computer for people who make films, buildings or artificial intelligence. It has room for five strong graphics cards. Its power supply can feed all of them, but only from an outlet with at least 200 volts. "
               "An American office has 120. There the same supply gives less, and three of the five cards can run. For the other two, an electrician has to come first. It is better to know that before the computer is delivered.",
        plain="A large workstation with room for five graphics cards. On an ordinary American outlet its power supply can feed three of them. All five need an outlet with 200 volts or more, as in Europe.",
        standard="The Dell Pro Precision 9 T6 takes two graphics cards of 600 W, five of 300 or seven of 50. Its supply gives 2,400 W from 200 volts up, 1,500 at 115 to 199 and 1,200 below that. The computer itself wants about 500. So an "
                 "American outlet of 120 volts feeds three of five 300 W cards, a Japanese one two, and a European one all five.",
        technical="2,400 W PSU, derated to 1,500 W at 115 to 199 V and 1,200 W at 90 to 114 V. With a 350 W CPU and 150 W for the rest, that covers five, three or two 300 W cards. 50 W cards always fit.",
        expert="PSU derates at low line: 5, 3 or 2 × 300 W at 200, 115 and 90 V. Plan the circuit first."),
    stats=[Stat(label="Room for cards", value="2 of 600 W, 5 of 300 or 7 of 50"), Stat(label="Supply at 200 V and more", value="2,400 W"), Stat(label="At 115 to 199 V", value="1,500 W"), Stat(label="At 90 to 114 V", value="1,200 W"),
           Stat(label="Processor", value="up to 86 cores, 350 W"), Stat(label="Weight", value="31 to 53 kg"), Stat(label="Price", value="from $7,979, stored page of 2026-12-27")],
)
