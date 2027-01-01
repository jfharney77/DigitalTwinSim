"""64 cages, at most 320 ports: how much of the switch can be lit for each way of cutting it.

The ledger splits 51.2 Tb/s into cages that are cut, cages left whole and cages
that stay dark because the ports have run out. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CAGE_GBPS, CAGES, MAX_PORTS, TOTAL_TBPS
from .leveling import L

ACT_PHASE = "split"
ACT_TITLE = "Cut every cage smaller, and count what stays lit"
INTRO = L(
    novice="A network switch has sockets, called cages, that cables plug into. Each cage here is so fast that it can be shared by several cables with a "
           "cable that splits. Watch what happens as the cables are split finer and finer: at first nothing is lost, and then a third of the switch goes dark.",
    standard="The Z9864F-ON has 64 cages of 800 Gb/s, and each can be split into smaller ports. Two or four to a cage lose nothing. Eight to a cage run into "
             "the limit of 320 ports with 24 cages still empty.",
    expert="64 × 800G, 320-port cap. 2× and 4× breakout are free; 8× strands 24 cages (19.2 Tb/s).")


def plan(split: int, ways: int) -> tuple[int, int, int]:
    """Cages cut, whole and dark when ``split`` cages should be cut ``ways`` ways and the rest left whole."""
    cut = min(split, MAX_PORTS // ways)
    whole = min(CAGES - split, MAX_PORTS - cut * ways)
    return cut, whole, CAGES - cut - whole


def ports(cut: int, whole: int, ways: int) -> int:
    return cut * ways + whole


def tbps(cages: int) -> float:
    return cages * CAGE_GBPS / 1000


def book(cut: int, whole: int, dark: int):
    return ledger("Where the switch's speed is", "Tb/s",
                  [("In cages that are split", tbps(cut)), ("In cages left whole", tbps(whole)), ("In dark cages", tbps(dark))],
                  "What the switch was bought for", "arithmetic")


def _step(label: str, when: str, split: int, ways: int, prose: dict[str, str], servers: str, uplinks: str, hold: int = 3) -> dict:
    cut, whole, dark = plan(split, ways)
    used = ports(cut, whole, ways)
    lit = ["cages", "port-counter", *(["servers"] if cut else []), *(["uplinks"] if whole else [])]
    looks = [
        look("cages", f"{dark} dark" if dark else "all lit", tone="warn" if dark else "good", cells=[("on", cut), ("second", whole), ("off", dark)]),
        look("port-counter", f"{used} of {MAX_PORTS}", tone="warn" if used == MAX_PORTS else "on", fill=used / MAX_PORTS),
        look("servers", servers, tone="on" if cut else "off"),
        look("uplinks", uplinks, tone="second" if whole else "off"),
    ]
    lines = []
    if cut:
        lines.append(line("cages", "servers", tone="on", weight=cut / CAGES))
    if whole:
        lines.append(line("cages", "uplinks", tone="second", weight=whole / CAGES))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(cut, whole, dark),
                readouts=[readout("ports in use", f"{used} of {MAX_PORTS}"), readout("cages that cannot be lit", str(dark))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Power and air first", dict(
            novice="Two power supplies and four fans at the back come on. The switch is a box as tall as two shelves of a rack, and at its busiest it uses about as "
                   "much power as two kettles.",
            standard="Both supplies and all four fans start. The switch draws about 1,500 W with copper cables on every port and up to 2,848 W with hot optics, so "
                     "the two supplies only cover for each other on 200 to 240 V.",
            expert="1+1 PSUs (high line only), 3+1 fans. 1,500 W typical, 2,848 W max."),
             when="power on", lit=["psu-1", "psu-2", "fan-1", "fan-2", "fan-3", "fan-4"]),
        step(L, SETUP, "One chip behind every cage", dict(
            novice="All 64 cages lead to one chip. It takes a parcel of data in at one cage and sends it out at another. How many separate ports it can keep "
                   "track of is a property of this chip, and it will matter in a moment.",
            standard="Every cage is wired to a single switch chip, a Broadcom Tomahawk 5 of 51.2 Tb/s. Dell lets it run at most "
                     "320 ports, however the cages are cut.",
            expert="Single Tomahawk 5, 51.2 Tb/s; Dell caps logical ports at 320."),
             when="ten minutes later", lit=["chip", "control-board", "cages"],
             looks=[look("chip", "51.2 Tb/s"), look("cages", "64 × 800G", tone="second", cells=[("second", CAGES)])]),
        _step("Every cage whole", "first layout", 0, 8, dict(
            novice="Each cage takes one thick cable and carries 800 gigabits every second. Sixty-four cables, sixty-four ports. The counter below has hardly moved.",
            standard="64 cages, 64 ports of 800G. All 51.2 Tb/s is in use, and a fifth of the 320 ports.",
            expert="64 × 800G: full rate, 64 of 320 ports."), "none", "64 at 800G"),
        _step("Cut in two", "second layout", CAGES, 2, dict(
            novice="Now each cage gets a cable that splits in two. Every half is 400 gigabits. Twice as many plugs, and the same speed in all. Nothing is lost.",
            standard="Two ports of 400G to a cage: 128 ports, and still 51.2 Tb/s. Splitting costs nothing yet.",
            expert="128 × 400G: full rate."), "128 at 400G", "none"),
        _step("Cut in four", "third layout", CAGES, 4, dict(
            novice="Four thin cables from every cage, 200 gigabits each. That makes 256 ports. The counter is at four fifths and every cage is still lit.",
            standard="Four ports of 200G to a cage: 256 ports, every cage lit. The port counter is at 80%.",
            expert="256 × 200G: full rate, 80% of the port cap."), "256 at 200G", "none"),
        _step("Cut in eight, and the ports run out", "fourth layout", CAGES, 8, dict(
            novice="Eight cables from every cage should make 512 ports. The switch stops counting at 320. That is used up after forty cages, so the other "
                   "twenty-four stay dark. More than a third of what was paid for cannot be plugged in.",
            standard="Eight ports of 100G to a cage would be 512 ports, and the limit is 320. Forty cages reach it. The other 24 stay dark, and with them 19.2 of the "
                     "51.2 Tb/s: 37.5% of the switch.",
            expert="8 × 100G: 40 cages hit the 320 cap; 24 cages, 19.2 Tb/s, stranded."), "320 at 100G", "none", hold=5),
        _step("Leave some whole", "fifth layout", 36, 8, dict(
            novice="The way out is to leave some cages alone. Cut 36 into eight and leave 28 whole for the thick cables that go up to the next switch. That uses 316 "
                   "ports, and every cage is lit. The price: 288 servers can be plugged in and not 320, and whatever is at the other end of those 28 thick "
                   "cables has to be just as fast.",
            standard="Cut 36 cages in eight for servers and leave 28 whole as uplinks: 316 ports and all 51.2 Tb/s. The cost is 32 server ports, and the switches "
                     "above have to speak 800G.",
            expert="36 × 8 × 100G + 28 × 800G = 316 ports, no cage stranded. 288 hosts, and an 800G spine."), "288 at 100G", "28 at 800G", hold=4),
    ])


def _answer(split: int, ways: int):
    cut, whole, dark = plan(split, ways)
    used = ports(cut, whole, ways)
    kind = CAGE_GBPS // ways
    if dark:
        said, tone = f"{dark} cages stay dark: {cut} cut cages and {whole} whole ones already use {used} of the {MAX_PORTS} ports.", "off"
    else:
        said, tone = f"Every cage is lit, with {cut * ways} ports of {kind}G and {whole} of 800G. That is {used} of {MAX_PORTS} ports.", "good"
    return book(cut, whole, dark), said, tone


WHAT_IF = what_if(
    "Cut it your way",
    L(novice="Choose how many cages to split and how finely. The rest stay whole. Look for the largest number of eight-way cages that leaves nothing dark.",
      standard="Choose how many cages to split and how finely; the rest stay whole for as long as there are ports. The largest eight-way split with nothing dark is 36.",
      expert="Breakout planner under the 320-port cap; the 8× optimum is 36."),
    [("split", "Cages to split", [(str(n), n) for n in (8, 16, 24, 32, 36, 40, 48, 56, 64)], 8),
     ("ways", "Ports from each split cage", [(f"{w} of {CAGE_GBPS // w}G", w) for w in (2, 4, 8)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Split cages and their servers",
    second="Cages left whole",
    good="Every cage lit",
    warn="Ports have run out",
    ledger={"In cages that are split": "on", "In cages left whole": "second", "In dark cages": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert TOTAL_TBPS == 51.2
