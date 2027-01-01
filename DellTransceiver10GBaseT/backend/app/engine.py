"""24 servers with copper sockets, one fibre switch, and how far a clip-in copper socket reaches.

The ledger sorts the servers by what they can count on: 10 Gb/s, 1 Gb/s, or no
connection. The panel asks the same question for a hall of another length.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CAGES, FAR, FREE_PLACE_M, MODULE_10G_M, MODULE_1G_M, NEAR, PRICE, RACKS, SERVERS, SOCKET_10G_M, WATTS
from .leveling import L

ACT_PHASE = "reach"
ACT_TITLE = "Give every server a cable, and see which ones can count on it"
INTRO = L(
    novice="A network switch is the box that all the computers of a hall are plugged into. This one is made for glass cables. The product here is a small module that clips into the switch and gives it one ordinary "
           "copper network socket, like the one in an office wall. It looks the same and takes the same cable. The difference is how far it reaches.",
    standard="A 10GBASE-T transceiver puts a copper socket into a cage of a fibre switch. Built into a switch, such a socket carries 10 Gb/s over 100 m of good cable. In this module it carries them over 30 m, and nothing "
             "on the plug says so.",
    expert="SFP+ 10GBASE-T: 30 m at 10G on Cat 6A, 100 m at 1G. A native RJ45 port does 100 m at 10G.")


def speed(metres: float, port: str = "module") -> int:
    """What a copper link of this length is promised, in Gb/s. 0 is nothing at all."""
    if port == "fibre":
        return 10
    if metres <= (MODULE_10G_M if port == "module" else SOCKET_10G_M):
        return 10
    return 1 if metres <= MODULE_1G_M else 0


def book(full: int, slow: int, none: int):
    return ledger("What the 24 servers can count on", "servers", [("The full 10 Gb/s", full), ("Only 1 Gb/s is promised", slow), ("Not connected", none)], "Servers with a copper socket", "illustrative")


#: What is in each rack's cables: "" for nothing, "module", or "fibre". One entry per rack, the free place last.
_IDS = [f"rack-{i + 1}" for i in range(len(RACKS))] + ["free-place"]
_COUNTS = [n for _, n in RACKS] + [RACKS[0][1]]
_METRES = [m for m, _ in RACKS] + [FREE_PLACE_M]


def _hall(plugs: list[str], present: list[bool]) -> tuple[list, list, tuple[int, int, int]]:
    """Looks and lines for the racks, and the three figures of the ledger."""
    looks, lines, tally = [], [], {10: 0, 1: 0, None: 0}
    for rid, n, metres, plug, here in zip(_IDS, _COUNTS, _METRES, plugs, present):
        tray = "tray-near" if metres <= MODULE_10G_M else "tray-far"
        got = speed(metres, plug) if plug and here else None
        tone = "off" if got is None else "warn" if got < 10 else "good"
        looks.append(look(rid, "" if not here else f"{got}G" if got else "none", tone=tone, cells=[(tone, n if here else 0)]))
        lines.append(line(tray, rid, tone="second" if tone == "good" and plug == "fibre" else tone, weight=0.25, moving=got is not None))
        if here:
            tally[got] += n
    return looks, lines, (tally[10], tally[1], tally[None])


def _step(label: str, when: str, plugs: list[str], prose: dict[str, str], *, bought: int, moved: bool = False, hold: int = 3) -> dict:
    present = [not moved, *[True] * (len(RACKS) - 1), moved]
    looks, lines, (full, slow, none) = _hall(plugs, present)
    copper = sum(n for n, p, here in zip(_COUNTS, plugs, present) if p == "module" and here)
    glass = sum(n for n, p, here in zip(_COUNTS, plugs, present) if p == "fibre" and here)
    near = bool(plugs[1])
    far = [p for p in plugs[3:6] if p]
    if near:
        lines.append(line("switch", "tray-near", tone="on", weight=0.6))
    if far or slow:
        lines.append(line("tray-near", "tray-far", tone="warn" if slow else "second", weight=0.4))
    lit = ["switch", "modules", "spent", "watts", *(["tray-near"] if near else []), *(["tray-far"] if far or slow else []), *[i for i, h in zip(_IDS, present) if h],
           *(["reach-module"] if copper else [])]
    looks += [
        look("switch", f"{copper + glass} in use" if copper else "no copper", tone="on" if copper else "off", cells=[("on", copper - slow), ("warn", slow), ("second", glass), ("off", CAGES - copper - glass)]),
        look("modules", str(bought), tone="on" if bought else "off"),
        look("spent", f"${bought * PRICE:,}", tone="warn" if bought > copper else "on" if bought else "off"),
        look("watts", f"{copper * WATTS:.0f} W", tone="on" if copper else "off"),
    ]
    if copper:
        looks.append(look("reach-module", f"{MODULE_10G_M} m", tone="on", fill=REACH_FILL[MODULE_10G_M]))
    if slow:
        lit += ["reach-slow", "reach-socket"]
        looks += [look("reach-slow", f"{MODULE_1G_M} m", tone="warn", fill=1.0), look("reach-socket", f"{SOCKET_10G_M} m", tone="good", fill=1.0)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(full, slow, none),
                readouts=[readout("copper modules bought", str(bought)), readout("spent on them", f"${bought * PRICE:,}")])


#: The share of a reach bar that 30 of its 100 metres fill, with the small gap between the trays counted in.
REACH_FILL = {MODULE_10G_M: 23.4 / 81, SOCKET_10G_M: 1.0}


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A switch without a copper socket", dict(
            novice=f"On the left is the switch. It has {CAGES} small openings, called cages, and each takes a module for one cable. All the modules that came with it are for glass cables, which carry light. "
                   "None of them has the socket that an ordinary network plug clicks into.",
            standard=f"A fibre switch with {CAGES} SFP+ cages. A cage has no plug of its own. The module that goes into it decides whether glass or copper can be connected.",
            expert=f"{CAGES} × SFP+ switch, optics only so far."),
             when="Monday, 09:00", lit=["switch"], looks=[look("switch", "cages only", tone="on", cells=[("off", CAGES)])]),
        step(L, SETUP, "24 servers that know only copper", dict(
            novice=f"Along the hall stand six racks with {SERVERS} servers. Each has an ordinary copper network socket, and a copper cable already runs from it to the switch. The number on each rack is the length of "
                   "that cable. At the switch's end the cables have nothing to click into.",
            standard=f"{SERVERS} servers with 10GBASE-T ports in six racks, on 7 to 72 m of Cat 6A. The cables are in the tray and end in front of the switch. The hall is drawn to scale from left to right.",
            expert=f"{SERVERS} 10GBASE-T hosts on 7 to 72 m of Cat 6A, unterminated at the switch side."),
             when="Monday, 09:10", lit=["tray-near", "tray-far", *_IDS[:-1]], looks=[look(i, tone="off", cells=[("off", n)]) for i, n in zip(_IDS[:-1], _COUNTS)],
             lines=[line("tray-near" if m <= MODULE_10G_M else "tray-far", i, tone="off", weight=0.25, moving=False) for i, m in zip(_IDS, _METRES)]),
        _step("Nothing fits yet", "Monday, 10:00", [""] * 7, dict(
            novice="Not one server is connected. One way out is to buy a second switch with copper sockets. The other is to buy modules.",
            standard="No server is connected. The choice is a second switch with copper sockets, or a module for each server.",
            expert="0 of 24 up. Second switch or transceivers."), bought=0),
        _step("A copper socket for the near ones", "Wednesday", ["module"] * 3 + [""] * 4, dict(
            novice=f"{NEAR} modules arrive and click into {NEAR} cages. Now the switch has {NEAR} ordinary sockets. The servers of the first three racks are plugged in, the lamps turn green, and nobody had to buy a second switch.",
            standard=f"{NEAR} modules serve the three racks within 30 m. {NEAR} servers run at 10 Gb/s on a switch that has no copper socket of its own. The modules cost ${NEAR * PRICE:,}.",
            expert=f"{NEAR} modules, all links ≤ 23 m, 10G. ${NEAR * PRICE:,}."), bought=NEAR),
        _step("The same module for the far ones", "the week after", ["module"] * 6 + [""], dict(
            novice=f"It went so well that ten more are ordered for the other racks. The plugs click in just as before. But at full speed this module is made for {MODULE_10G_M} metres of cable, and these are 44 to 72 metres long. "
                   f"For that length Dell promises only a tenth of the speed. A socket built into a switch would have carried the full speed for {SOCKET_10G_M} metres.",
            standard=f"Ten more modules go in for the racks at 44, 58 and 72 m. Every plug fits. At 10 Gb/s the module is specified for {MODULE_10G_M} m, and beyond that Dell's sheet promises 1 Gb/s, up to {MODULE_1G_M} m. "
                     f"${FAR * PRICE:,} have bought ten connections that can't be counted on at full speed.",
            expert=f"Ten links at 44 to 72 m: out of spec at 10G, 1G only. ${FAR * PRICE:,} for that."), bought=SERVERS, hold=5),
        _step("Glass for the far ones", "a month later", ["module"] * 3 + ["fibre"] * 3 + [""], dict(
            novice="The ten far servers get network cards for glass, and glass cables are laid to them. Glass has no trouble with such a distance. All 24 now have the full speed. Ten of the copper modules lie in a drawer.",
            standard=f"The ten far servers get fibre cards and fibre cables, in blue. All 24 run at 10 Gb/s. The ten copper modules that were taken out are spare, and they cost ${FAR * PRICE:,}.",
            expert="Far hosts moved to SR optics. 24 at 10G, ten copper modules idle."), bought=SERVERS, hold=4),
        _step("A rack moves, and four connections get worse", "in spring", ["module"] * 3 + ["fibre"] * 3 + ["module"], dict(
            novice=f"The first rack is needed elsewhere, so its four servers move to the free place at the far end. They keep their sockets and get a longer cable, {FREE_PLACE_M} metres. Nobody has changed anything in the "
                   "network, and yet these four can no longer count on the full speed.",
            standard=f"The rack at 7 m moves to the free place at {FREE_PLACE_M} m, with the same modules and a longer cable. Four servers drop out of the module's range at 10 Gb/s. Write the length on the list of modules, because the "
                     "socket won't show it.",
            expert=f"Rack relocated from 7 to {FREE_PLACE_M} m on the same modules: four links out of spec."), bought=SERVERS, moved=True, hold=4),
    ])


def cables(longest: int | None) -> list[float]:
    """The length of each server's cable: the six racks of the story, or 24 servers spaced evenly up to ``longest``."""
    if longest is None:
        return [m for m, n in RACKS for _ in range(n)]
    return [longest * (i + 1) / SERVERS for i in range(SERVERS)]


def _answer(longest: int | None, port: str, fibre: int):
    """The farthest ``fibre`` servers get glass."""
    got = [speed(m, "fibre" if i >= SERVERS - fibre else port) for i, m in enumerate(cables(longest))]
    full, slow, none = got.count(10), got.count(1), got.count(0)
    copper = SERVERS - fibre
    price = f" The {copper} modules cost ${copper * PRICE:,}." if port == "module" and copper else ""
    if full == SERVERS:
        said, tone = f"All {SERVERS} servers can count on 10 Gb/s.{price}", "good"
    elif none:
        said, tone = f"{full} servers can count on 10 Gb/s, {slow} on 1 Gb/s, and for {none} the cable is too long for copper at any speed.{price}", "warn"
    else:
        said, tone = f"{full} servers can count on 10 Gb/s. For the other {slow} the cable is too long, and only 1 Gb/s is promised.{price}", "warn"
    return book(full, slow, none), said, tone


WHAT_IF = what_if(
    "Your hall",
    L(novice="Take the six racks from above, or say how long your longest cable is. Then the 24 servers are spread evenly up to there. Choose the kind of copper socket, and how many of the farthest servers get glass. Look for the length at which the module "
             "stops being enough.",
      standard="The first choice is the hall above. With the others the 24 servers are spread evenly up to the longest cable. Up to 30 m the module does for all of them. At 60 m it does for half, and glass for the farthest twelve puts it right.",
      expert="The story's racks, or uniform cable lengths up to the maximum. Module against native port, with fibre for the tail."),
    [("longest", "Longest cable", [("as above, 72 m", None), *[(f"{m} m", m) for m in (20, 30, 40, 60, 80, 100, 120)]], 4),
     ("port", "Copper sockets", [("this module", "module"), ("built into a switch", "socket")], 0),
     ("fibre", "Farthest servers on glass", [("none", 0), ("6", 6), ("10", 10), ("12", 12), ("18", 18)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Copper modules, and how far they reach",
    second="Glass fibre",
    good="The full 10 Gb/s",
    warn="Only 1 Gb/s is promised, or money idle",
    off="Not connected, or not in use",
    ledger={"The full 10 Gb/s": "good", "Only 1 Gb/s is promised": "warn", "Not connected": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert (NEAR, FAR, SERVERS) == (14, 10, 24)
