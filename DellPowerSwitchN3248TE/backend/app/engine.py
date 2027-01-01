"""Eight switches that act as one: what a cut cable does to a chain, and to a ring.

The ledger counts the eight switches by who is in charge of them. Who is in charge
follows from the cables that still work: every piece that has lost the first boss
gets one of its own.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import MIDDLE, SOCKETS, SWITCHES
from .leveling import L

ACT_PHASE = "stack"
ACT_TITLE = "Cut a cable, with and without the eighth one"
ADDRESS = "10.0.0.5"
INTRO = L(
    novice="A network switch is a box that the computers of an office plug into. Eight of them can be joined with short cables so that they act as one big switch with one name. "
           "Seven cables are enough for that. Watch what the eighth is for.",
    standard="Eight N3248TE-ON switches are joined into one, with one name and one address. Seven cables make a chain. An eighth, from the last back to the first, makes a ring, "
             "and a ring with one cut is still in one piece.",
    expert="8-unit stack. Daisy chain splits on one link failure into two masters with one IP. A ring does not.")


def pieces(n: int, ring: bool, cut: frozenset[int] = frozenset(), dead: frozenset[int] = frozenset()) -> list[set[int]]:
    """Groups of living switches that still reach each other.

    Switches are 1 to ``n``. Cable k joins k and k + 1; cable n, there only in a ring, joins n back to 1.
    """
    alive = [i for i in range(1, n + 1) if i not in dead]
    group = {i: {i} for i in alive}
    for k in range(1, n + (1 if ring else 0)):
        a, b = k, k % n + 1
        if k in cut or a in dead or b in dead or group[a] is group[b]:
            continue
        joined = group[a] | group[b]
        for i in joined:
            group[i] = joined
    out: list[set[int]] = []
    for i in alive:
        if group[i] not in out:
            out.append(group[i])
    return out


def count(n: int, groups: list[set[int]]) -> tuple[int, int, int]:
    """Switches under the first boss (switch 1), under any other boss, and not working."""
    first = sum(len(g) for g in groups if 1 in g)
    other = sum(len(g) for g in groups if 1 not in g)
    return first, other, n - first - other


def book(first: int, other: int, down: int):
    return ledger("Who is in charge of the switches", "", [("Under the first boss", first), ("Under another boss", other), ("Not working", down)], "Switches in the pile", "arithmetic")


def _sw(i: int) -> str:
    return f"switch-{i}"


def _cables(ring: bool, cut: frozenset[int], dead: frozenset[int]) -> list:
    out = []
    for k in range(1, SWITCHES):
        if k in cut:
            out.append(line(_sw(k), _sw(k + 1), "cut", tone="warn", weight=0.5, moving=False))
        elif k in dead or k + 1 in dead:
            out.append(line(_sw(k), _sw(k + 1), tone="off", weight=0.1, moving=False))
        else:
            out.append(line(_sw(k), _sw(k + 1), tone="good", weight=0.1))
    if ring:
        for a, b in ((_sw(SWITCHES), "eighth-cable"), ("eighth-cable", _sw(1))):
            gone = SWITCHES in dead or 1 in dead
            out.append(line(a, b, tone="off" if gone else "good", weight=0.35, moving=not gone))
    return out


def _step(label: str, when: str, ring: bool, prose: dict[str, str], cut: frozenset[int] = frozenset(), dead: frozenset[int] = frozenset(), *,
          upgrade: bool = False, hold: int = 3) -> dict:
    groups = pieces(SWITCHES, ring, cut, dead)
    first, other, down = count(SWITCHES, groups)
    bosses = {1 if 1 in g else max(g) for g in groups}
    looks = []
    for i in range(1, SWITCHES + 1):
        if i in dead:
            looks.append(look(_sw(i), "restarting" if upgrade else "failed", tone="off"))
        else:
            mine = next(g for g in groups if i in g)
            said = "THE BOSS" if i in bosses else "stands ready" if i == SWITCHES else "follows"
            if cut and i in (MIDDLE, MIDDLE + 1):
                said = "cable below is cut" if i == MIDDLE else "cable above is cut"
            looks.append(look(_sw(i), said, tone="on" if 1 in mine else "second"))
    runs: list[tuple] = []
    for i in range(1, SWITCHES + 1):
        tone = "off" if i in dead else "on" if any(1 in g and i in g for g in groups) else "second"
        runs.append((tone, SOCKETS))
    clash = len(bosses) > 1
    looks += [
        look("sockets", cells=runs, tone="off" if down == SWITCHES else "on" if first else "second"),
        look("eighth-cable", "in place" if ring else "missing", tone="good" if ring else "off"),
        look("plate-1", ADDRESS if first else "no answer" if upgrade else "gone", tone="warn" if clash else "on" if first else "off"),
        look("plate-2", ADDRESS if other else "unused", tone="warn" if clash else "second" if other else "off"),
        look("software", "to all eight" if upgrade else "waiting", tone="warn" if upgrade else "off"),
    ]
    lit = [*(_sw(i) for i in range(1, SWITCHES + 1)), "sockets", *(["plate-1"] if first else []), *(["plate-2"] if other else []),
           *(["eighth-cable"] if ring else []), *(["software"] if upgrade else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=_cables(ring, cut, dead), hold=hold, book=book(first, other, down),
                readouts=[readout("switches in charge", str(len(bosses))), readout("cables", str(SWITCHES if ring else SWITCHES - 1)),
                          readout("sockets that work", str((SWITCHES - down) * SOCKETS))])


_ALL = frozenset(range(1, SWITCHES + 1))


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Eight boxes, eight names", dict(
            novice="This is the network cabinet of an office. Each of the eight boxes is a switch with 48 sockets, and cables run from the sockets to the desks. For now each box "
                   "has its own name and password. Anyone who wants to change something does it eight times.",
            standard="Eight switches of 48 ports serve 384 sockets at the desks. Unjoined, they are eight machines: eight names, eight addresses, and every change made eight "
                     "times.",
            expert="8 × 48 × 1GbE, standalone: eight management planes."),
             when="Monday, 09:00", lit=[*(_sw(i) for i in range(1, SWITCHES + 1)), "sockets"],
             looks=[*(look(_sw(i), "on its own", tone="good") for i in range(1, SWITCHES + 1)), look("eighth-cable", "missing", tone="off")]),
        step(L, SETUP, "Seven cables make them one", dict(
            novice="Seven short cables at the back join each switch to the next. Now they act as one switch with 384 sockets. One of them is the boss and runs all eight under one "
                   "name. Another stands ready to take over. The name plate on the right shows the address people type to reach the boss.",
            standard="Seven short cables between the 100 Gb/s ports at the back join the eight into one. Switch 1 is in charge, switch 8 stands ready, and one address reaches "
                     "all of them. The eighth cable is left out.",
            expert="Daisy chain over the rear QSFP28 stacking ports. Master unit 1, standby unit 8, one management IP."),
             when="Monday, 11:00", lit=[*(_sw(i) for i in range(1, SWITCHES + 1)), "plate-1", "sockets"],
             looks=[*(look(_sw(i), "THE BOSS" if i == 1 else "stands ready" if i == SWITCHES else "follows", tone="on") for i in range(1, SWITCHES + 1)),
                    look("plate-1", ADDRESS, tone="on"), look("plate-2", "unused", tone="off"), look("eighth-cable", "missing", tone="off"),
                    look("sockets", tone="on", cells=[("on", SWITCHES * SOCKETS)])],
             lines=_cables(False, frozenset(), frozenset())),
        _step("A cable in the middle fails", "Tuesday, 10:20", False, dict(
            novice="The cable between switch 5 and switch 6 breaks. The pile falls into two pieces. The lower three can't hear the boss any more, so they choose a new one, "
                   "drawn in blue. It uses the same name and the same address as the old one. Two machines now answer to one address, and people reach one or the other by "
                   "chance.",
            standard="One cable fails and the chain falls into pieces of five and three. The three have lost the boss and make their own, with the same address. Dell's guide "
                     "warns of \"multiple masters and ip address conflicts\". What the desks on the cut-off piece notice was not read.",
            expert="Split stack, 5 + 3. Two masters, duplicate management IP."), cut=frozenset({MIDDLE}), hold=4),
        _step("A new cable, and the eighth one too", "Tuesday, 11:00", True, dict(
            novice="The broken cable is replaced and all eight are one again. This time an eighth cable goes in as well, from the last switch back up to the first. It is drawn in "
                   "green on the left. Nothing gets faster and no sockets are added. It looks like a waste of a cable.",
            standard="The cable is replaced and the pile is whole. An eighth cable from switch 8 back to switch 1 closes the ring. At the desks nothing changes.",
            expert="Link restored, ring closed 8 to 1. No visible change.")),
        _step("The same cable fails again", "Thursday, 14:10", True, dict(
            novice="The same cable breaks again. This time nothing happens at the desks. Switch 6 still reaches the boss, the other way round: through 7, 8 and the green "
                   "cable. All eight stay together, and somebody can bring a new cable tomorrow.",
            standard="The same fault as on Tuesday, and the pile stays whole. The lower three reach the boss through the eighth cable. All eight are still under one boss with one "
                     "address.",
            expert="Ring minus one link is a daisy chain of 8. One master, no split."), cut=frozenset({MIDDLE}), hold=5),
        _step("The boss itself fails", "Friday, 08:30", True, dict(
            novice="The cable has been replaced. Now switch 1, the boss, dies. Switch 8 stood ready and takes over the crown, the name and the address. By Dell's guide for an older model the gap is "
                   "at most 50 thousandths of a second. There is a new boss again, but no quarrel, since the old one is gone. The 48 sockets of the dead box are "
                   "dead too.",
            standard="With the cable replaced, switch 1 fails. Switch 8 takes over the seven that are left, with the same address, and the gap is 50 ms at most by the N4000 guide. "
                     "The 48 sockets on switch 1 are out.",
            expert="Master down, standby takes over with the IP, ≤ 50 ms (N4000 guide). 48 ports lost."), dead=frozenset({1})),
        _step("New software, and all restart together", "Sunday, 22:00", True, dict(
            novice="Switch 1 has been replaced. Now new software is due. It is given to the boss once, and the boss passes it on to all. That is easy, but then all eight restart at the same time, and for "
                   "some minutes no socket in the office works. That is the price of being one. Eight separate boxes could have taken turns.",
            standard="With switch 1 replaced, one upload updates all eight. Then all of them restart together, and all 384 sockets are out for some minutes. That was read for the N4000. "
                     "Dell's sheet for this series promises upgrades without time offline and doesn't say how, so ask.",
            expert="Stack-wide image, stack-wide reload: 384 ports down for minutes. N4000 behaviour, confirm for N3200."), dead=_ALL, upgrade=True, hold=4),
    ])


def _middle(n: int) -> int:
    return max(1, round(n * MIDDLE / SWITCHES))


def _answer(n: int, ring: bool, fault: str):
    mid = _middle(n)
    if fault == "one":
        groups = pieces(n, ring, frozenset({mid}))
    elif fault == "two":
        groups = pieces(n, ring, frozenset({mid, max(1, mid // 2)}))
    elif fault == "boss":
        groups = pieces(n, ring, dead=frozenset({1}))
    else:
        groups = []
    first, other, down = count(n, groups)
    if fault == "software":
        said, tone = f"All {n} switches restart together, and all {n * SOCKETS} sockets are out until they are back.", "warn"
    elif fault == "boss":
        said, tone = f"The one that stood ready takes over the other {n - 1}. The {SOCKETS} sockets on the dead switch are out.", "second"
    elif len(groups) == 1:
        said, tone = f"All {n} switches stay under one boss, and all {n * SOCKETS} sockets with them.", "good"
    else:
        said, tone = f"The pile falls into {len(groups)} pieces, and {len(groups)} bosses use one address. {other} of the {n} switches {'has' if other == 1 else 'have'} lost the first boss.", "warn"
    return book(first, other, down), said, tone


WHAT_IF = what_if(
    "Break it your way",
    L(novice="Choose how many switches are joined, whether the last cable is there, and what goes wrong. Find a fault that the last cable catches, and one that it can't.",
      standard="Choose the size of the pile, chain or ring, and the fault. The ring catches any single cut. It can't catch two cuts, and it does nothing for a restart.",
      expert="Units, topology, fault. A ring survives any one link; two links split it."),
    [("size", "Switches in the pile", [(str(n), n) for n in (3, 4, 5, 6, 8, 10, 12)], 4),
     ("cables", "Cables", [("a chain, no last cable", False), ("a ring, with the last cable", True)], 0),
     ("fault", "What goes wrong", [("a cable in the middle", "one"), ("two cables", "two"), ("the boss", "boss"), ("nothing, new software", "software")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Under the first boss",
    second="Under another boss",
    good="In order",
    warn="The same address twice, or a restart",
    ledger={"Under the first boss": "on", "Under another boss": "second", "Not working": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
