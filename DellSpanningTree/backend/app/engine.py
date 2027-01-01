"""Three switches in a triangle: which cables carry traffic, which one is held back, and who decides.

The switch with the lowest number is the head. Every other switch keeps its
shortest way to the head, and a cable on nobody's way is held back.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CABLE_GBPS, CABLES, NUMBERS, TOTAL_GBPS
from .leveling import L

ACT_PHASE = "barrier"
ACT_TITLE = "Three cables, and one of them has to stand still"
INTRO = L(
    novice="A network switch is a box that computers plug into so that they can talk to each other. Here three switches are joined in a ring, so that one broken cable does no harm. But a ring has an illness: a message can go round "
           "in it for ever. So the switches agree to leave one good cable unused. See which one they choose, what it is kept for, and how a forgotten old box can change the choice.",
    standard="Three switches are joined in a triangle, which gives a spare way and also a ring in which messages circle for ever. A spanning tree breaks the ring by holding one good cable back. Which one depends on who is elected "
             "head, and unless somebody decides, the lowest factory number wins.",
    expert="Spanning tree on a switch triangle: root election, one blocked link, failover, rogue root, per-VLAN roots.")

OLD_LINK = ("C", "old")


def election(present: list[str]) -> str:
    """The head when nobody has set a priority: the switch with the lowest number."""
    return min(present, key=NUMBERS.__getitem__)


def tree(head: str, links: list[tuple[str, str]]) -> dict[str, str]:
    """Each switch's next hop on its shortest way to the head; of two equal ways the lower number wins."""
    hop, edge = {head: head}, [head]
    while edge:
        found: dict[str, str] = {}
        for here in sorted(edge, key=NUMBERS.__getitem__):
            for a, b in links:
                for near, far in ((a, b), (b, a)):
                    if near == here and far not in hop:
                        found.setdefault(far, here)
        hop |= found
        edge = list(found)
    return hop


def hops(x: str, y: str, hop: dict[str, str]) -> int:
    """Cables between two switches inside one tree."""
    def up(s: str) -> list[str]:
        way = [s]
        while hop[way[-1]] != way[-1]:
            way.append(hop[way[-1]])
        return way
    a, b = up(x), up(y)
    return min(a.index(m) + b.index(m) for m in set(a) & set(b))


def plan(rule: str, broken: str | None = None, old: bool = False) -> dict:
    """What each cable does, who is head, and how many cables lie between A and B, for each tree."""
    links = [CABLES[c] for c in CABLES if c != broken] + ([OLD_LINK] if old else [])
    present = ["A", "B", "C", *(["old"] if old else [])]
    if rule == "none" and broken is None:
        return dict(cables={c: "flooded" for c in CABLES}, heads=[], ways=[], trees=[])
    heads = {"none": ["A"], "one": [election(present)], "chosen": ["A"], "two": ["A", "C"]}[rule]
    trees = [tree(h, links) for h in heads]
    carries = {c: [i for i, t in enumerate(trees) if t.get(x) == y or t.get(y) == x] for c, (x, y) in CABLES.items()}
    cables = {c: "torn" if c == broken else "carries" if carries[c] else "held back" for c in CABLES}
    return dict(cables=cables, heads=[] if rule == "none" else heads, ways=[hops("A", "B", t) for t in trees], trees=carries)


def book(cables: dict[str, str]):
    states = list(cables.values())
    return ledger("Three cables that were paid for", "Gb/s",
                  [("Carrying traffic", CABLE_GBPS * states.count("carries")), ("Held back", CABLE_GBPS * states.count("held back")),
                   ("Torn or flooded", CABLE_GBPS * (states.count("torn") + states.count("flooded")))], "All three cables", "arithmetic")


TONE = {"carries": "on", "held back": "second", "torn": "warn", "flooded": "warn"}
BOXES = {"A": "switch-a", "B": "switch-b", "C": "switch-c", "old": "old-switch"}
HALVES = {(0,): "first half", (1,): "second half", (0, 1): "both halves"}


def count(n: int, thing: str) -> str:
    return f"{n} {thing}{'' if n == 1 else 's'}"


def between(ways: list[int]) -> str:
    return "no way" if not ways else count(ways[0], "cable") if len(set(ways)) == 1 else f"{min(ways)} or {max(ways)} cables"


def _step(label: str, when: str, prose: dict[str, str], rule: str, broken: str | None = None, old: bool = False, hold: int = 3) -> dict:
    p = plan(rule, broken, old)
    cables, heads = p["cables"], p["heads"]
    states = [cables[c] for c in CABLES]
    cells = [(TONE[s], CABLE_GBPS // 10) for s in sorted(states, key=["carries", "held back", "torn", "flooded"].index)]
    flooded = "flooded" in states
    looks = [look(f"cable-{c.lower()}", HALVES[tuple(p["trees"][c])] if len(heads) == 2 and cables[c] == "carries" else cables[c], tone=TONE[cables[c]]) for c in CABLES]
    for s, box in BOXES.items():
        if s == "old" and not old:
            looks.append(look(box, "in storage", tone="off"))
        elif s in heads:
            looks.append(look(box, "set as head" if rule == "chosen" else f"head, no. {NUMBERS[s]}" if len(heads) == 1 else f"head, {('first', 'second')[heads.index(s)]} half", tone="good"))
        else:
            looks.append(look(box, f"no. {NUMBERS[s]}", tone="warn" if flooded else "on"))
    usable = CABLE_GBPS * states.count("carries")
    looks += [
        look("paid", f"{usable} of {TOTAL_GBPS} in use", tone="warn" if flooded else "on", cells=cells),
        look("way", between(p["ways"]), tone="warn" if flooded else "on"),
        look("question", "never ends" if flooded else "heard once", tone="warn" if flooded else "on"),
    ]
    lines = []
    for c, (x, y) in CABLES.items():
        mid = f"cable-{c.lower()}"
        moving = cables[c] in ("carries", "flooded")
        lines += [line(a, b, tone=TONE[cables[c]], moving=moving, weight=0.5) for a, b in ((BOXES[x], mid), (mid, BOXES[y]))]
    if old:
        lines.append(line("old-switch", "switch-c", weight=0.3))
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, lines=lines, looks=looks, book=book(cables),
                lit=[*(f"cable-{c.lower()}" for c in CABLES), "switch-a", "switch-b", "switch-c", *(["old-switch"] if old else []), "paid", "way", "question"],
                readouts=[readout("cables between A and B", between(p["ways"])), readout("head", " and ".join(h if h != "old" else "the old switch" for h in heads) or "none")])


def simulate() -> list[IdeaState]:
    ring = [n for c, (x, y) in CABLES.items() for n in (line(BOXES[x], f"cable-{c.lower()}", moving=False), line(f"cable-{c.lower()}", BOXES[y], moving=False))]
    trio = ["switch-a", "switch-b", "switch-c"]
    return number([
        step(L, SETUP, "Three switches, each joined to both others", dict(
            novice="These are three switches. Computers all over a building plug into them. Each is joined to both of the others by a thick cable. If one cable breaks, there is still a way round through the third switch. That is why "
                   "somebody paid for three cables, although two would be enough to join three boxes.",
            standard="Three switches in a triangle, with a cable of 100 Gb/s on each side. Two cables would join them. The third is there so that any one may break.",
            expert="Three switches, full mesh, 3 × 100G."),
             when="the plan", lit=[*trio, "cable-ab", "cable-bc", "cable-ac"], lines=ring, looks=[look("old-switch", "in storage", tone="off")]),
        step(L, SETUP, "Every switch has a number", dict(
            novice="Every switch has a number that it got in the factory, and nobody looks at it. In front of it stands a second number, the priority, which a person can change. Here nobody has, so it is the same on all, and the "
                   "factory's number will decide. The real ones are long. Here they are shortened to 20, 40 and 30.",
            standard="Each switch has a priority, 32768 unless somebody changes it, followed by its own address from the factory. All priorities are alike here, so the address counts. They are shortened to 20, 40 and 30.",
            expert="Bridge ID = priority (default 32768) + MAC. Equal priorities here; MACs abbreviated to 20, 40, 30."),
             when="the same day", lit=trio, looks=[look("switch-a", "no. 20"), look("switch-b", "no. 40"), look("switch-c", "no. 30"), look("old-switch", "no. 10", tone="off")]),
        _step("No tree, and somebody asks a question", "five seconds later", dict(
            novice="A computer on switch B asks something that everybody should hear. The switch passes it on by every other cable. So does the next one, and the next. The question comes back to B from both sides, and B passes it on "
                   "again. Nothing in it ever grows old and dies. Each new question adds two more that circle, until the cables carry nothing else.",
            standard="Without a tree, a message to everybody goes round the triangle both ways and never stops. Each new one adds two more, and soon the three cables are full of copies. 300 Gb/s are of no use to anybody.",
            expert="No STP: broadcast frames loop both ways without TTL. Storm; 0 of 300 Gb/s usable."), "none", hold=4),
        _step("One tree, and one cable is held back", "with the tree turned on", dict(
            novice="Now the switches talk to each other first. A has the lowest number and becomes the head. B and C each keep their shortest way to A. The cable between B and C is on nobody's way, so it is held back. It is "
                   "plugged in, its lights are on, and it would work at once. Nothing may cross it. That is what makes the ring safe.",
            standard="A has the lowest number and is elected head. B and C keep their direct cables to A. The cable from B to C is on neither way, so it is held back. It is whole and lit, and it carries nothing. 200 of 300 Gb/s are in "
                     "use, and no message can circle.",
            expert="A is root. AB and AC forward, BC blocks on one end: 200 of 300 Gb/s, loop-free."), "one", hold=5),
        _step("The cable from A to C is torn", "a Tuesday in spring", dict(
            novice="Somebody tears out the cable from A to C. C has lost its way to the head, and the cable that stood still is opened. In Dell's guide this takes milliseconds when a cable plainly fails, and up to 6 seconds otherwise. "
                   "The useless cable is now the most important one in the building. This is what it was kept for.",
            standard="The cable from A to C fails, and the one between B and C is opened. C now reaches A through B. Still 200 Gb/s, and everybody hears everybody. Dell's guide gives milliseconds for a clear failure and up to 6 seconds "
                     "for other changes.",
            expert="AC down; BC goes forwarding in ms (RSTP), at most 6 s. Path C to B to A."), "one", broken="AC"),
        _step("An old switch is plugged in", "the week after", dict(
            novice="The torn cable is mended. Then somebody plugs an old switch from the storeroom into C, to try something out. Its number is 10, lower than all the others, so it becomes the head of the whole network. Now everybody wants "
                   "the shortest way to it. The cable between A and B is on nobody's way and is held back. The figures look the same as before, but everything from A to B now takes the long way, through C. Nobody gets a warning.",
            standard="The cable is mended, and an old switch with the number 10 is plugged into C. It has the lowest number, so it is elected head. The held cable is now the one between A and B, and their traffic goes through C: two cables "
                     "where there was one. The sum is still 200 in use and 100 held back.",
            expert="Rogue root behind C: AB blocks, A to B traffic transits C. Same 200/100 split, worse topology."), "one", old=True, hold=4),
        _step("A head is chosen by hand", "an hour later", dict(
            novice="Somebody notices, and gives A a lower priority by hand. Priority counts before the factory's number, so A is the head again, and the cable between B and C stands still as before. The old switch may stay. It doesn't "
                   "decide anything any more.",
            standard="A gets a lower priority by hand. That counts before the factory's number, so A is head again and the direct cable from A to B is open. The old switch is now an ordinary member.",
            expert="Priority lowered on A: deterministic root. Root guard on access ports would have stopped the takeover as well."), "chosen", old=True),
        _step("Two trees for two halves", "a month later", dict(
            novice="The building's network is divided into numbered parts, called VLANs. Each can have a tree of its own. Half of them keep A as head, and for the other half C is chosen. The first half leaves B to C unused, and the second "
                   "half leaves A to B unused. So every cable carries something. But no single part has more than two of the three, and in the second half A and B talk through C.",
            standard="OS10 builds a tree for each VLAN, a numbered part of the network. Half keep A as head, the other half get C. Each tree holds back another cable, so all 300 Gb/s carry something. Each single VLAN still has two cables of "
                     "three, and for the second half A to B goes through C.",
            expert="RPVST+ with roots split across A and C: all links forward for some VLANs, each VLAN still uses two."), "two", old=True, hold=4),
    ])


NAMES = {"AB": "A to B", "BC": "B to C", "AC": "A to C"}


def _answer(rule: str, broken: str | None, old: bool):
    p = plan(rule, broken, old)
    states = p["cables"]
    held = [NAMES[c] for c in CABLES if states[c] == "held back"]
    way = between(p["ways"])
    if "flooded" in states.values():
        return book(states), "All three cables drown in messages that go round and round, because nothing breaks the ring.", "warn"
    if rule == "none":
        return book(states), f"It works, because the torn cable has broken the ring. Once it is mended, the messages circle. A and B are {way} apart.", "warn"
    heads = " and ".join("the old switch" if h == "old" else h for h in p["heads"])
    who = f"{heads[0].upper()}{heads[1:]} {'is head' if len(p['heads']) == 1 else 'are heads'}"
    if held:
        return book(states), f"{who}, and the cable from {held[0]} is held back. A and B are {way} apart.", "second" if p["ways"][0] > 1 else "good"
    if broken:
        return book(states), f"{who}, and both cables that are left are in use. A and B are {way} apart.", "good"
    return book(states), f"{who}, each for half of the VLANs, and every cable carries something. A and B are {way} apart.", "good"


WHAT_IF = what_if(
    "Pull a cable, plug in the old switch",
    L(novice="Choose who decides about the head, pull out a cable if you like, and plug in the old switch. Look at the distance from A to B, and find out when the old switch has any say.",
      standard="Choose the rule for the head, a torn cable and whether the old switch is there. It takes over only where nobody has chosen a head by hand.",
      expert="Root policy, link failure, rogue low-MAC switch. The rogue wins only with default priorities."),
    [("rule", "Who is the head", [("no tree at all", "none"), ("the lowest number", "one"), ("A, chosen by hand", "chosen"), ("A for half, C for half", "two")], 1),
     ("broken", "Torn cable", [("none", None), *((NAMES[c], c) for c in CABLES)], 0),
     ("old", "The old switch is", [("in storage", False), ("plugged into C", True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Carrying traffic",
    second="Whole, plugged in and held back",
    good="Head of the network",
    warn="Flooded or torn",
    ledger={"Carrying traffic": "on", "Held back": "second", "Torn or flooded": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
