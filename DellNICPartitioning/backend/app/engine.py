"""One port of 10 Gb/s, four kinds of traffic, and rules that hold in one direction only.

The ledger splits the 10 Gb/s of one direction into the move of a guest, the three
other kinds, and what stays unused. The same rule shares out every case: whoever has
a greater weight gets more, nobody gets more than it wants or may have, and what is
left over goes to the rest.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import MOVE_STREAMS, PARTITIONS, PORT_GBPS, SHARES_ADD_TO, SMALL_WANT, SWITCH_LIMIT, TIGHT_LIMIT
from .leveling import L

ACT_PHASE = "four-lanes"
ACT_TITLE = "One cable, four lanes, and only one way"
KINDS = ("move", "disks", "guests", "care")
#: One square of the road on the map.
SQUARE_GBPS = 0.5
OUT, IN = "out", "in"

INTRO = L(
    novice="A server sends many things through one cable. Some of them are large and pushy, others small and urgent. So the card at the end of the cable can be divided into four, with a share for each. Watch that work well for "
           "everything the server sends. Then watch the same large thing come from the other side.",
    standard="NIC partitioning divides one network port into four, each with a guaranteed share and an upper limit. Both are rules for sending. What another server sends here has already left when it arrives, and the rules have no "
             "say in it.",
    expert="NPAR shapes TX only. Inbound vMotion still starves storage unless the switch or the sender limits it.")

#: What is set on a card: (guaranteed shares in percent, upper limits in percent), or None for an undivided port.
UNDIVIDED = None
HELD_TIGHT = ((25, 25, 25, 25), (TIGHT_LIMIT,) * PARTITIONS)
OPEN_TOP = ((25, 25, 25, 25), (100,) * PARTITIONS)


def settings(shares: tuple[int, ...], limits: tuple[int, ...]):
    """Dell's rule: every partition has a share of at least 1, and together they make 100."""
    if len(shares) != PARTITIONS or min(shares) < 1 or sum(shares) != SHARES_ADD_TO:
        raise ValueError(f"{shares}: the guaranteed shares have to be at least 1 each and add to {SHARES_ADD_TO}")
    return tuple(shares), tuple(limits)


def share_out(wants: tuple[float, ...], weights: tuple[float, ...], capacity: float = PORT_GBPS) -> list[float]:
    """Each gets capacity by weight and no more than it wants; what one leaves over goes to the rest."""
    got, open_, left = [0.0] * len(wants), set(range(len(wants))), capacity
    while open_:
        whole = sum(weights[i] for i in open_)
        full = {i for i in open_ if wants[i] <= left * weights[i] / whole}
        if not full:
            for i in open_:
                got[i] = left * weights[i] / whole
            break
        for i in full:
            got[i] = wants[i]
        left -= sum(wants[i] for i in full)
        open_ -= full
    return [round(g, 4) for g in got]


def traffic(direction: str, card, wants: tuple[float, ...], switch_limit: int = 100, capacity: float = PORT_GBPS) -> list[float]:
    """Gb/s for the move, the disks, the guests and the care. The card counts for sending, the limit at the switch for what comes in."""
    streams = (MOVE_STREAMS, 1, 1, 1)
    if direction == IN:
        return share_out((min(wants[0], capacity * switch_limit / 100), *wants[1:]), streams, capacity)
    if card is None:
        return share_out(wants, streams, capacity)
    shares, limits = card
    return share_out(tuple(min(w, capacity * m / 100) for w, m in zip(wants, limits)), shares, capacity)


ORDINARY = (PORT_GBPS, SMALL_WANT, SMALL_WANT, SMALL_WANT)
ALL_GREEDY = (PORT_GBPS,) * PARTITIONS


def book(got: list[float]):
    move, others = round(got[0], 2), round(sum(got[1:]), 2)
    return ledger("One direction of the cable", "Gb/s", [("The move", move), ("The three others", others), ("Unused", round(PORT_GBPS - move - others, 2))], "What one direction carries", "arithmetic")


def _g(v: float) -> str:
    return f"{v:.1f}".removesuffix(".0")


def _step(label: str, when: str, direction: str, card, wants: tuple[float, ...], prose: dict[str, str], *, switch_limit: int = 100, hold: int = 3) -> dict:
    got = traffic(direction, card, wants, switch_limit)
    unused = round(PORT_GBPS - sum(got), 2)
    out = direction == OUT
    road, half = ("road-out", "switch-in") if out else ("road-in", "switch-out")
    squares = [round(v / SQUARE_GBPS) for v in (got[0], sum(got[1:]))]
    looks = [look(road, f"{_g(unused)} unused" if unused else "full", tone="off" if unused else "on",
                  cells=[("on", squares[0]), ("second", squares[1]), ("off", round(PORT_GBPS / SQUARE_GBPS) - sum(squares))]),
             look("other-server", "sends" if not out else "takes it in", tone="on")]
    lines = []
    for i, kind in enumerate(KINDS):
        short = i > 0 and got[i] < min(wants[i], SMALL_WANT)
        tone = "on" if i == 0 else "warn" if short else "second"
        looks.append(look(kind, _g(got[i]), tone=tone))
        gate = f"gate-{i + 1}"
        if card is None:
            looks.append(look(gate, "not set", tone="off"))
        elif out:
            looks.append(look(gate, f"{card[0][i]}% or more" if card[1][i] > card[0][i] else f"{card[0][i]}%, no more", tone="good"))
        else:
            looks.append(look(gate, "no say", tone="off"))
        weight = got[i] / PORT_GBPS
        lines += [line(kind, gate, tone=tone, weight=weight), line(gate, "plug", tone=tone, weight=weight)] if out else [line("plug", gate, tone=tone, weight=weight), line(gate, kind, tone=tone, weight=weight)]
    if out:
        looks.append(look("switch-in", "takes it all", tone="on"))
        lines += [line("plug", "road-out", tone="on", weight=got[0] / PORT_GBPS), line("road-out", "switch-in", tone="on", weight=got[0] / PORT_GBPS), line("switch-in", "other-server", tone="on", weight=got[0] / PORT_GBPS)]
    else:
        limited = switch_limit < 100
        looks.append(look("switch-out", f"a move: {switch_limit}% at most" if limited else "no rule set", tone="good" if limited else "warn"))
        lines += [line("other-server", "switch-out", tone="on", weight=got[0] / PORT_GBPS), line("switch-out", "road-in", tone="on", weight=got[0] / PORT_GBPS),
                  line("road-in", "plug", tone="on", weight=got[0] / PORT_GBPS)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=[road, half, "other-server", "plug", *KINDS, *[f"gate-{i + 1}" for i in range(PARTITIONS)]], looks=looks, lines=lines, hold=hold, book=book(got),
                readouts=[readout("direction", "out of our server" if out else "into our server"), readout("the disks get", f"{_g(got[1])} Gb/s")])


def simulate() -> list[IdeaState]:
    gates = [f"gate-{i + 1}" for i in range(PARTITIONS)]
    return number([
        step(L, SETUP, "One cable, and four that want to use it", dict(
            novice="On the left is our server. Four kinds of things go through its one network cable. A guest is a whole computer that runs inside the server as a program, and it can be moved to another server while it works. That "
                   "is a very large parcel. The disks are on the network too, and they can't wait. Then there is the guests' own work, and the care of the server itself.",
            standard="Our server has one port of 10 Gb/s for four kinds of traffic: moving guests to another server, its disks, which are on the network, the guests' own work, and its care. The cable has two sides, one for what "
                     "goes out and one for what comes in, and each carries 10 Gb/s.",
            expert="One 10 GbE port: vMotion, storage, VM and management traffic. Full duplex."),
             when="an ordinary server", lit=[*KINDS, "plug", "road-out", "road-in"],
             looks=[look("move", "all it gets", tone="on"), *[look(k, f"wants {SMALL_WANT}", tone="second") for k in KINDS[1:]]]),
        step(L, SETUP, "The card can pretend to be four", dict(
            novice="The network card is the part that the cable is plugged into. It can tell the server that it is four cards. Each of the four gets two numbers. The first says how much it may always have, and the second how much it "
                   "may have at most. Think of four lanes, each with a gate at its start.",
            standard="The card can show itself to the operating system as four cards, called partitions. Each has a guaranteed share of the port and an upper limit. The guaranteed shares have to add to 100%, the upper limits to "
                     "nothing in particular.",
            expert="NPAR: four PCI functions per port, min TX summing to 100%, max TX independent."),
             when="in the server's setup menu", lit=gates, looks=[look(g, "25% sure", tone="good") for g in gates]),
        _step("Undivided, and a guest moves away", "Monday, 10:00", OUT, UNDIVIDED, ORDINARY, dict(
            novice="At first nobody has divided anything. A large guest is moved to the other server, and it goes out in many streams at once. It takes 9 of the 10. The three others want 1 each and get a third of it. The disks wait, and "
                   "everybody on this server notices.",
            standard="The port is undivided, and a guest is moved to the other server. The move runs in many streams and takes 9 of the 10 Gb/s. The three others want 1 each and share the last one. The disks get a third of what "
                     "they need.",
            expert="No NPAR, multi-stream vMotion out: 9 / 1 / 0. Storage at 0.33."), hold=4),
        _step("Four lanes, and nobody may pass 25%", "Tuesday, 10:00", OUT, HELD_TIGHT, ORDINARY, dict(
            novice="Now there are four partitions, and none may have more than a quarter. The disks get all they want, and so do the others. But the move is held to 2.5, although nearly half the road is empty beside it. It takes "
                   "almost four times as long as before.",
            standard="Four partitions, each held to 25% at most, which is how one of Dell's cards came as delivered. The three others get what they want. The move has to stay at 2.5 Gb/s, while 4.5 lie unused next to it.",
            expert="Max 25% each: 2.5 / 3 / 4.5. Isolation at the cost of work conservation.")),
        _step("A quarter for sure, and no upper limit", "Wednesday, 10:00", OUT, OPEN_TOP, ORDINARY, dict(
            novice="The second number is raised to 100, and the first stays at 25. Each of the four can be sure of its quarter, and whatever nobody needs goes to the one who wants more. The disks have their 1, and the move takes "
                   "the 7 that are left. Nothing is wasted.",
            standard="The guaranteed quarter stays, and the upper limit goes to 100%. The three others have their 1 Gb/s each, and the move gets the 7 that nobody else wants.",
            expert="Min 25, max 100: 7 / 3 / 0. Work-conserving.")),
        _step("All four want everything", "Thursday, 10:00", OUT, OPEN_TOP, ALL_GREEDY, dict(
            novice="On a bad day all four want as much as they can get. Now the guarantee shows what it is good for. Each has exactly a quarter, and the pushy one can't take anything from the others. So the port has been divided, "
                   "and everybody is content.",
            standard="Now all four want as much as they can get. Each gets its guaranteed quarter, 2.5 Gb/s. That is the promise, and for everything that goes out it is kept.",
            expert="Full contention: 2.5 each. Guarantee holds on TX.")),
        _step("The same rules, and a guest comes in", "Friday, 10:00", IN, OPEN_TOP, ORDINARY, dict(
            novice="On Friday the other server sends a guest to us. Nothing was changed on our card. But these are rules for sending, and this is arriving. When it reaches our gates, it has already been sent, and the cable is already "
                   "full. The move has 9 of the 10 again, and the disks get a third. It looks exactly like Monday, before there was any rule at all.",
            standard="The other server moves a guest to ours. All four rules are still set, and none of them counts, because they are rules for sending. The incoming side carries 9 Gb/s of the move and 1 of everything else, just like "
                     "the undivided port on Monday.",
            expert="Inbound vMotion: 9 / 1 / 0 with NPAR fully configured. TX shaping has nothing to shape."), hold=6),
        _step("A gate at the other end", "the Monday after", IN, OPEN_TOP, ORDINARY, dict(
            novice="What comes in can be held back only before it is sent. So the rule has to stand where the cable begins for this direction, in the switch. There a move may now have half the cable at most. The disks get what they "
                   "need. The price is that this is another device with another person in charge, and that 2 of the 10 stay unused while the move waits.",
            standard="At the switch, a move on its way to our server is now held to 50%. The others get their 1 Gb/s each. The cost: another device, often another department, and 2 Gb/s that stay unused, since this limit is a "
                     "fixed one. The same limit on the card of the sending server would help as well, as long as every server that might send has it.",
            expert="Egress limit of 50% for vMotion on the ToR port: 5 / 3 / 2. Or max TX on every possible sender."), switch_limit=SWITCH_LIMIT, hold=4),
    ])


def _answer(what: tuple[str, tuple[float, ...]], card, switch_limit: int):
    direction, wants = what
    got = traffic(direction, card, wants, switch_limit)
    short = got[1] < SMALL_WANT
    unused = round(PORT_GBPS - sum(got), 2)
    if direction == IN:
        said = "What is set on our card doesn't count for what comes in. " + (
            f"The disks get {_g(got[1])} Gb/s, and only a rule at the switch or at the sender could change that." if short
            else f"The limit at the switch does: the disks get their {SMALL_WANT} Gb/s, and {f'{_g(unused)} Gb/s stay unused' if unused else 'nothing is wasted'}.")
    elif short:
        said = f"Nothing holds the move back, so the disks get {_g(got[1])} of the {SMALL_WANT} Gb/s they need."
    elif unused:
        said = f"The disks get all they want, and {_g(unused)} Gb/s stay unused while the move waits."
    elif wants == ALL_GREEDY:
        said = f"Everybody wants everything, and the disks can still be sure of {_g(got[1])} Gb/s."
    else:
        said = f"The disks get all they want, the move takes the other {_g(got[0])} Gb/s, and nothing is wasted."
    return book(got), said, "warn" if short else "good"


#: The choices for the card. The third keeps more for the disks and less for the move.
CARDS = [("undivided", UNDIVIDED), ("four, 25% at most", HELD_TIGHT), ("four, 25% sure, no upper limit", OPEN_TOP),
         ("four, the disks 70% sure, no upper limit", settings((10, 70, 10, 10), (100,) * PARTITIONS))]

WHAT_IF = what_if(
    "Set the card and the switch yourself",
    L(novice="Choose what happens, what is set on our card and whether the switch has a rule for moves. Then look for the setting on our card that helps the disks when a guest comes in.",
      standard="Choose the direction, the card's setting and the limit at the switch. No setting on the card changes anything when a guest comes in, and no limit at the switch changes anything when one leaves.",
      expert="Direction, NPAR profile and switch egress limit. The two controls never act on the same direction."),
    [("what", "What happens", [("a guest leaves", (OUT, ORDINARY)), ("a guest leaves, and all four want everything", (OUT, ALL_GREEDY)), ("a guest comes in", (IN, ORDINARY))], 2),
     ("card", "On our card", CARDS, 2),
     ("switch", "At the switch, a move may have", [("all of it", 100), ("70%", 70), (f"{SWITCH_LIMIT}%", SWITCH_LIMIT), ("25%", 25)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The guest being moved",
    second="The three others, with what they need",
    good="A rule that works",
    warn="Gets too little, or the rule is missing",
    off="Unused, or has no say here",
    ledger={"The move": "on", "The three others": "second", "Unused": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
