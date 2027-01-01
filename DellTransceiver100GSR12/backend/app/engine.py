"""Twelve fibres in a wall, and how many links they carry with one kind of transceiver or the other.

The ledger splits the twelve fibres into those that carry data, those that are
dark and can't be used, and those that are free for the next link.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FIBRES, LINK_GBPS, PRICE_USD, REACH_M, SR4_LIT, SR12_LIT
from .leveling import L

ACT_PHASE = "glass"
ACT_TITLE = "Get more out of the glass that is already there"
INTRO = L(
    novice="Two rooms in an old building are joined by twelve thin glass fibres in the wall. Data goes through them as light. The company needs more links between the rooms and doesn't want to "
           "open the ceiling. Watch how many links fit into the same twelve fibres.",
    standard="A bundle of twelve fibres joins two rooms. The usual 100 Gb/s transceiver takes the whole bundle for one link. The SR1.2 sends light both ways through each fibre and needs only "
             "two of them.",
    expert="One 12-fibre MMF trunk: one 100G-SR4, or six 100G-SR1.2 over duplex LC.")

SR4, SR12, BIDI = "SR4", "SR1.2", "BiDi"
PORTS = range(1, FIBRES // SR12_LIT + 1)


def glass(kind: str, links: int, broken: int = 0) -> tuple[int, int, int]:
    """Fibres that carry data, that are dark and blocked, and that are free, with ``links`` transceivers at each end.

    ``broken`` pairs have two transceivers of different kinds. They hold their fibres and carry nothing.
    """
    if kind == SR4:
        return (SR4_LIT, FIBRES - SR4_LIT, 0) if links else (0, 0, FIBRES)
    working = links - broken
    return working * SR12_LIT, broken * SR12_LIT, FIBRES - links * SR12_LIT


def fits(kind: str) -> int:
    """How many links of this kind one bundle carries."""
    return 1 if kind == SR4 else FIBRES // SR12_LIT


def reaches(kind: str, fibre: str, meters: int) -> bool:
    return meters <= REACH_M[kind].get(fibre, 0)


def book(lit: int, blocked: int, free: int):
    return ledger("The fibres in the wall", "fibres", [("Carry data", lit), ("Dark, and blocked", blocked), ("Free for the next link", free)], "The bundle", "arithmetic")


def _rows(kind: str, links: int, broken: int = 0) -> list[tuple[str, int]]:
    """Two squares to a fibre. Yellow is light to the right, blue is light to the left."""
    if kind == SR4:
        half = SR4_LIT // 2
        return [("on", 2 * half), ("warn", 2 * (FIBRES - SR4_LIT)), ("second", 2 * half)]
    out: list[tuple[str, int]] = []
    for link in PORTS:
        if link <= links - broken:
            out += [("on", 1), ("second", 1)] * SR12_LIT
        else:
            out.append(("warn" if link <= links else "off", 2 * SR12_LIT))
    return out


def _step(label: str, when: str, kind: str, links: int, prose: dict[str, str], *, wanted: int = 0, broken: int = 0, spare: tuple[str, str] = ("not needed", "off"),
          ceiling: tuple[str, str] = ("not needed", "off"), extra: tuple[str, ...] = (), hold: int = 3) -> dict:
    lit, blocked, free = glass(kind, links, broken)
    running = links - broken
    looks = [
        look("fibres", f"{blocked} blocked" if blocked else f"{free} free" if free else "all in use", tone="warn" if blocked else "good", cells=_rows(kind, links, broken)),
        *[look(f"panel-{s}", "one broad plug" if kind == SR4 else "six pairs", tone="warn" if kind == SR4 else "good") for s in "ab"],
        look("links", f"{running} link{'' if running == 1 else 's'}, {running * LINK_GBPS} Gb/s", tone="warn" if broken else "good", fill=running / len(PORTS)),
        look("spare", spare[0], tone=spare[1]), look("ceiling", ceiling[0], tone=ceiling[1]),
    ]
    lines = [line("panel-a", "fibres", weight=0.3), line("fibres", "panel-b", weight=0.3),
             line("fibres", "panel-a", tone="second", weight=0.3), line("panel-b", "fibres", tone="second", weight=0.3)]
    for i in PORTS:
        for s in "ab":
            port = f"port-{s}{i}"
            if i <= running:
                looks.append(look(port, kind, tone="good"))
            elif i <= links:
                looks.append(look(port, BIDI if s == "a" else kind, tone="warn"))
            elif i <= wanted:
                looks.append(look(port, "no room", tone="warn"))
            else:
                looks.append(look(port, "", tone="off"))
        if i <= links:
            ok = i <= running
            lines += [line(f"port-a{i}", "panel-a", tone="good" if ok else "warn", weight=0.15, moving=ok),
                      line("panel-b", f"port-b{i}", tone="good" if ok else "warn", weight=0.15, moving=ok)]
    lit_ids = ["fibres", "panel-a", "panel-b", "links", *[f"port-{s}{i}" for i in range(1, max(links, wanted) + 1) for s in "ab"], *extra]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit_ids, looks=looks, lines=lines, hold=hold, book=book(lit, blocked, free),
                readouts=[readout("links between the rooms", str(running)), readout("transceiver", kind)])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Glass in the wall", dict(
            novice="In each of two rooms stands a network switch, a box that many computers are plugged into. Between the rooms runs a bundle of twelve glass fibres, each as thin as a hair. Each row "
                   "in the middle is one of them. They were laid years ago, and laying new ones means opening the ceiling.",
            standard="Two rooms with a network switch in each, and a bundle of twelve glass fibres between them. One row is one fibre. The bundle was laid years ago, and a new one means opening "
                     "ceilings.",
            expert="One OM4 12-fibre trunk between two rooms. One row per fibre."),
             when="an old building", lit=["switch-a", "switch-b", "fibres", "ceiling"], looks=[look("fibres", "12 fibres", cells=[("off", 2 * FIBRES)]), look("ceiling", "costly")]),
        step(L, SETUP, "A link has to go both ways", dict(
            novice="A small module called a transceiver sits in the port of the switch and turns data into light. There is one at each end. Both rooms have to talk and to listen, so every link needs "
                   "light in both directions. Here light to the right is yellow, and light to the left is blue.",
            standard="A transceiver in the port of each switch turns data into light and back. A link needs light in both directions. On this map yellow runs to the right and blue to the left.",
            expert="Tx yellow, Rx blue, seen from room A."),
             when="an old building", lit=["port-a1", "port-b1", "panel-a", "panel-b", "fibres"], looks=[look("port-a1", "sends"), look("port-b1", "answers", tone="second")],
             lines=[line("panel-a", "fibres", weight=0.3), line("fibres", "panel-b", weight=0.3), line("fibres", "panel-a", tone="second", weight=0.3),
                    line("panel-b", "fibres", tone="second", weight=0.3)]),
        _step("One link, the usual way", "year 1", SR4, 1, dict(
            novice="The usual transceiver for short distances is called SR4. It sends through four fibres and listens on four others. That is eight. Its plug is broad and takes hold of all twelve, so the "
                   "four in the middle, in orange, are dark and nobody else can use them.",
            standard="An SR4 at each end sends on four fibres and receives on four. Its broad plug takes the whole bundle, so the other four stay dark and can't be used for anything else.",
            expert="100G-SR4 on MPO-12: 8 lit, 4 stranded.")),
        _step("A second link is wanted", "year 3", SR4, 1, dict(
            novice="Two years later one link isn't enough. The switches have free ports. The wall hasn't got a free plug. Four fibres lie there unused, and they are under the plug of the first link.",
            standard="A second link is needed. Both switches have ports to spare, but the bundle has only one broad plug at each end and it is taken. The way out that everybody knows is a new cable "
                     "through the ceiling.",
            expert="Second SR4 link needs a second trunk. The four dark fibres are unreachable."), wanted=2, ceiling=("the usual way", "warn"), extra=("ceiling",)),
        _step("The same link through two fibres", "year 3, a week later", SR12, 1, dict(
            novice="They try the SR1.2. It sends light both ways through the same fibre, in two slightly different colours, so that the two don't disturb each other. Such a link needs two fibres and not "
                   "eight. A panel at each end splits the bundle into six pairs. Look at the first two rows: yellow and blue in one fibre.",
            standard="The SR1.2 sends 850 and 908 nanometres in opposite directions through the same fibre, and needs two fibres in all. A panel at each end opens the bundle out into six pairs. Ten "
                     "fibres are free.",
            expert="100G-SR1.2, duplex LC through MPO-LC cassettes: 2 lit, 10 free."), hold=4),
        _step("Six links in the same wall", "year 3, by the end", SR12, 6, dict(
            novice="Now five more pairs of transceivers are plugged in. Every fibre is busy in both directions, and there are six links where there was one. Nobody has touched the wall.",
            standard="Five more pairs go in. All twelve fibres carry light both ways: six links, 600 Gb/s, through the glass that carried 100 before.",
            expert="6 × 100G over the same 12 fibres."), hold=5),
        _step("The wrong spare", "year 5", SR12, 6, dict(
            novice="One transceiver dies. In the drawer lies a spare. It is the same size, takes the same plug and is made for the same job. It is called BiDi, and it speaks another dialect. It goes in, "
                   "the plug clicks, and nothing happens. Two fibres are dark.",
            standard="One transceiver fails, and the spare from the drawer is a BiDi. It fits the port and takes the same plug, and it doesn't understand the SR1.2 at the other end. The link stays dark "
                     "and holds two fibres. The right spare costs $1,782, and somebody has to have ordered it.",
            expert="100G-BiDi against SR1.2: same LC, no interop. One link down until the right part comes."),
              broken=1, spare=("a BiDi", "warn"), extra=("spare",), hold=4),
    ])


_LINKS = [(f"{n}", n) for n in (1, 2, 3, 4, 6, 8, 12)]
_WAYS = [("60 m on OM3", ("OM3", 60)), ("90 m on OM3", ("OM3", 90)), ("90 m on OM4", ("OM4", 90)), ("130 m on OM5", ("OM5", 130))]


def _count(n: int, one: str) -> str:
    return f"{n} {one}{'' if n == 1 else 's'}"


def _answer(wanted: int, kind: str, way: tuple[str, int]):
    fibre, meters = way
    if not reaches(kind, fibre, meters):
        far = REACH_M[kind].get(fibre)
        why = f"it reaches {far} m on {fibre}" if far else f"the sheet gives no reach on {fibre} for it"
        return book(*glass(kind, 0)), f"The {kind} isn't for this distance: {why}. Don't plan a link here.", "warn"
    here = min(wanted, fits(kind))
    parts = book(*glass(kind, here))
    cost = f"The transceivers cost ${2 * here * PRICE_USD[kind]:,}."
    if here < wanted:
        more = -(-wanted // fits(kind)) - 1
        return parts, f"Only {here} of {_count(wanted, 'link')} fit into this bundle, and the rest need {_count(more, 'more bundle')}. {cost}", "warn"
    return parts, f"{_count(here, 'link')} {'fits' if here == 1 else 'fit'} into the bundle. {cost}", "good"


WHAT_IF = what_if(
    "Plan your own wall",
    L(novice="Choose how many links you need, which transceiver, and how far it is. Look for the case where the usual kind is the better buy.",
      standard="Choose the number of links, the transceiver, and the distance with its class of fibre. For a single link that isn't far the SR4 is $564 cheaper.",
      expert="Links × optic × reach. SR4 wins at one link per trunk; SR1.2 from two on, or beyond 100 m on OM5."),
    [("links", "Links wanted", _LINKS, 4), ("kind", "Transceiver", [("the usual SR4", SR4), ("the SR1.2", SR12)], 0), ("way", "Distance and fibre", _WAYS, 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Light to the right, or the glass it runs in",
    second="Light to the left",
    good="A link that works, or room for one",
    warn="Dark and blocked, or no way through",
    off="Free, or not needed",
    ledger={"Carry data": "on", "Dark, and blocked": "warn", "Free for the next link": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
