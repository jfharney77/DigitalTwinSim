"""Eight possible links, two for each of four servers, and what one plug does to them.

The ledger splits the eight into those that work, those that are broken or pulled and
those that were never cabled. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import COPPER_PRICE, END_GBPS, ENDS, POSSIBLE
from .leveling import L

ACT_PHASE = "plug"
ACT_TITLE = "Pull a thin plug, then the thick one"
INTRO = L(
    novice="Many servers in a rack are joined to one box, the switch. This cable has one thick plug for the switch and four thin ones for four servers. It saves plugs and money. "
           "Watch what happens when one of its four wires is damaged.",
    standard="One 100 Gb/s port becomes four links of 25 Gb/s for four servers. Each looks like a port of its own, and all four leave the switch through one plug. When one wire is "
             "damaged, that plug has to come out.",
    expert="QSFP28 to 4 x SFP28. Four independent logical ports, one shared field-replaceable unit.")

#: What a link can be. Only "works" carries anything; "none" was never cabled.
WORKS, NONE = "works", "none"
Links = tuple[str, ...]
WHOLE: Links = (WORKS,) * ENDS
EMPTY: Links = (NONE,) * ENDS


def thin_pulled(links: Links, server: int, why: str = "loose") -> Links:
    """One thin end is out: one link changes."""
    return tuple(why if i == server - 1 and s != NONE else s for i, s in enumerate(links))


def thick_pulled(links: Links) -> Links:
    """The thick plug is out: every link of the cable is gone, whatever state it was in."""
    return tuple("pulled" if s == WORKS else s for s in links)


def tally(a: Links, b: Links) -> tuple[int, int, int]:
    """Links that work, links that are broken or pulled, links never cabled."""
    both = a + b
    working, none = both.count(WORKS), both.count(NONE)
    return working, len(both) - working - none, none


def online(a: Links, b: Links) -> list[bool]:
    return [WORKS in pair for pair in zip(a, b)]


def blameless(a: Links, b: Links, faulty: int | None) -> int:
    """Servers off the network whose own wire had nothing wrong with it."""
    return sum(1 for i, up in enumerate(online(a, b)) if not up and i + 1 != faulty)


def book(a: Links, b: Links):
    _, out, none = tally(a, b)
    return ledger("Two possible links for each of four servers", "links",
                  [("First links, working", a.count(WORKS)), ("Second links, working", b.count(WORKS)), ("Broken or pulled", out), ("Not cabled", none)], "Possible links", "arithmetic")


_SAYS = {WORKS: f"{END_GBPS} Gb/s", "loose": "loose", "damaged": "broken", "pulled": "pulled"}


def _side(name: str, links: Links, tone: str) -> tuple[list, list]:
    """Looks and lines of one cable: switch to plug, plug to wires, wires to servers."""
    if set(links) == {NONE}:
        return [look(f"switch-{name}", "not there", tone="off"), look(f"plug-{name}", "none", tone="off"),
                *(look(f"wire-{name}{i + 1}", "none", tone="off") for i in range(ENDS))], []
    out = WORKS not in links
    looks = [look(f"switch-{name}", "port empty" if out else "port in use", tone="warn" if out else tone), look(f"plug-{name}", "out" if out else "in", tone="warn" if out else tone)]
    lines = [line(f"switch-{name}", f"plug-{name}", tone="warn" if out else tone, weight=0.1 if out else 0.9, moving=not out)]
    for i, s in enumerate(links):
        up = s == WORKS
        looks.append(look(f"wire-{name}{i + 1}", _SAYS[s], tone=tone if up else "warn"))
        lines += [line(f"plug-{name}", f"wire-{name}{i + 1}", tone=tone if up else "warn", weight=0.25, moving=up),
                  line(f"wire-{name}{i + 1}", f"server-{i + 1}", tone=tone if up else "warn", weight=0.25, moving=up)]
    return looks, lines


def _step(label: str, when: str, a: Links, b: Links, faulty: int | None, shelf: str, prose: dict[str, str], hold: int = 3) -> dict:
    up = online(a, b)
    clean = blameless(a, b, faulty)
    looks_a, lines_a = _side("a", a, "on")
    looks_b, lines_b = _side("b", b, "second")
    lit = [k.region_id for k in looks_a + looks_b if k.tone != "off"] + [f"server-{i + 1}" for i in range(ENDS)] + ["online", *(["blameless"] if clean else [])]
    return step(
        L, ACT_PHASE, label, prose, when=when, hold=hold, book=book(a, b), lit=lit,
        looks=[*looks_a, *looks_b, *(look(f"server-{i + 1}", "on" if ok else "off", tone="good" if ok else "warn") for i, ok in enumerate(up)),
               look("online", f"{sum(up)} of {ENDS}", tone="good" if all(up) else "warn", fill=sum(up) / ENDS),
               look("blameless", f"{clean} servers" if clean else "none", tone="warn" if clean else "off"),
               look("shelf", shelf, tone="off")],
        lines=lines_a + lines_b,
        readouts=[readout("servers on the network", f"{sum(up)} of {ENDS}"), readout("off with nothing wrong", str(clean))])


DAMAGED = 2
_LOOSE = thin_pulled(WHOLE, DAMAGED)
_REPAIR = thick_pulled(thin_pulled(WHOLE, DAMAGED, "damaged"))


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A port too big for one server", dict(
            novice="On the left is a network switch, the box that joins the servers to one another. Its sockets are called ports. This one can carry 100 gigabits every second. The servers in "
                   "the middle can take 25 each. One server on such a port would leave three quarters of it unused.",
            standard="The switch on the left has a port of 100 Gb/s. Each of the four servers has a network card of 25 Gb/s. One server alone would waste three quarters of the port.",
            expert="100G switch port, 25G host NICs: a 4:1 mismatch."),
             when="before cabling", lit=["switch-a", *(f"server-{i + 1}" for i in range(ENDS))],
             looks=[look("switch-a", "100 Gb/s"), *(look(f"server-{i + 1}", "25 Gb/s", tone="good") for i in range(ENDS))]),
        step(L, SETUP, "One plug, four ends", dict(
            novice="So there is a cable that is thick at one end and has four thin ends at the other. The switch is told to treat its big port as four small ones. Each has a name "
                   "of its own and carries 25 gigabits. The servers can't tell that they share anything.",
            standard="The breakout cable has one thick plug for the switch and four thin ones for the servers. The switch is set to split the port, and each part gets its own name and its own "
                     "settings. Four times 25 is 100: no speed is lost.",
            expert="QSFP28 to 4 x SFP28. Port mode 4x25G, interfaces Eth1/x/1 to /4."),
             when="before cabling", lit=["switch-a", "plug-a", *(f"wire-a{i + 1}" for i in range(ENDS))],
             looks=[look("switch-a", "4 × 25"), look("plug-a", "1 plug"), *(look(f"wire-a{i + 1}", "25 Gb/s") for i in range(ENDS))]),
        _step("One cable, four servers", "Monday", WHOLE, EMPTY, None, "one spare", dict(
            novice="The thick plug goes into the switch and the thin ones into the servers. All four are on the network. One port, one cable, four servers. The right half of the "
                   "picture is a second switch that isn't there yet.",
            standard="One cable joins all four servers to switch A: four links work, and the four to a second switch aren't cabled. It took one port and one plug.",
            expert="4 of 8 possible links up, single-homed on switch A.")),
        _step("A thin plug comes loose", "Wednesday", _LOOSE, EMPTY, DAMAGED, "one spare", dict(
            novice="Someone works behind the servers and catches the wire at server 2. It drops off the network. The other three notice nothing. So far, each wire is on its own.",
            standard="The thin plug at server 2 comes loose. One link is gone and one server is off. The other three carry on, as they would with cables of their own.",
            expert="One SFP28 end out: one link down, blast radius one.")),
        _step("The whole cable has to come out", "Wednesday, an hour later", _REPAIR, EMPTY, DAMAGED, "spare in hand", dict(
            novice="The wire is damaged. The four thin wires are fixed to the thick plug and can't be changed one by one. So the thick plug has to come out of the switch, and with it go all "
                   "four links. Three servers are off the network with nothing wrong with them.",
            standard="The wire itself is damaged, and wires and plugs are one piece. To repair one link the thick plug has to be pulled, and four links go. Servers 1, 3 and 4 had nothing "
                     "wrong with them.",
            expert="Damaged strand means replacing the assembly: QSFP28 out, four links down, three of them healthy."), hold=5),
        _step("A new cable, and one to a second switch", "the next week", WHOLE, WHOLE, None, "one spare", dict(
            novice="The new cable is in. The firm has learned something, and it adds a second switch on the right and a second cable, in blue. Each server now has two links. That is twice as many "
                   "as it needs on a good day.",
            standard="A new cable is in, and a second one leads to switch B, in blue. All eight links work. On a normal day half of them are more than anyone needs.",
            expert="Dual-homed: 8 of 8 up, 2N on links, plugs and switches.")),
        _step("The first cable comes out again", "a month later", thick_pulled(WHOLE), WHOLE, None, "spare in hand", dict(
            novice="Now the first cable is changed once more. Again four links go at one stroke. This time every server goes on over the blue cable, and nobody phones. It cost a second "
                   "cable, a second switch port and a second socket in every server.",
            standard="The cable at switch A is changed again, and four links go. Every server stays on through switch B. The price is a second cable at $459, a port on a second switch and a "
                     "second socket in each server.",
            expert="Plug A out: 4 of 8 links down, no host lost. Cost: second cable, second 100G port, dual-port NICs."), hold=4),
    ])


def links_after(second: str, event: str, breakout: bool) -> tuple[Links, Links]:
    """Both sets of links after one event. ``second`` is where a second cable goes: "no", "same" or "other"."""
    a, b = WHOLE, EMPTY if second == "no" else WHOLE
    if event == "loose":
        a = thin_pulled(a, DAMAGED)
    elif event == "change":
        a = thick_pulled(a) if breakout else thin_pulled(a, DAMAGED, "pulled")
    else:
        a = thick_pulled(a)
        b = thick_pulled(b) if second == "same" else b
    return a, b


def after(second: str, event: str, breakout: bool) -> tuple[tuple[int, int, int], int]:
    """Links counted, and servers still on the network."""
    a, b = links_after(second, event, breakout)
    return tally(a, b), sum(online(a, b))


def _answer(second: str, event: str, breakout: bool):
    counts, up = after(second, event, breakout)
    page = book(*links_after(second, event, breakout))
    gone = counts[1]
    links = "1 link goes" if gone == 1 else f"{gone} links go"
    off = ENDS - up
    if off == 0:
        return page, f"{links}, and all {ENDS} servers stay on the network.", "good"
    return page, f"{links}, and {off} server{'s are' if off > 1 else ' is'} off the network.", "warn"


WHAT_IF = what_if(
    "Pull something out",
    L(novice="Choose what goes wrong, whether there is a second cable, and whether the links are one cable or four separate ones. Look for the ways in which no server is lost.",
      standard="Choose the trouble, where a second cable leads and what kind of cable it is. Four separate cables lose less in a repair, and take four ports of the switch.",
      expert="Failure event by homing and cable type."),
    [("event", "What happens", [("a thin plug comes loose", "loose"), ("a damaged wire is replaced", "change"), ("switch A is restarted", "switch")], 1),
     ("second", "A second cable", [("none", "no"), ("to the same switch", "same"), ("to another switch", "other")], 0),
     ("breakout", "The links to each switch are", [("one breakout cable", True), ("four separate cables", False)], 0)],
    lambda event, second, breakout: _answer(second, event, breakout))


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Switch A, its cable and the first links",
    second="Switch B, its cable and the second links",
    good="A server on the network",
    warn="Broken, pulled, or off the network",
    off="Not cabled, or nothing there",
    ledger={"First links, working": "on", "Second links, working": "second", "Broken or pulled": "warn", "Not cabled": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert POSSIBLE == 8 and COPPER_PRICE == 459
