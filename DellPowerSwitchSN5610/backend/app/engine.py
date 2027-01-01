"""One buffer for 64 ports: how much a jammed port may hold, and how that shrinks as others jam.

The ledger splits 160 MB into what the first jammed port holds, what the others
hold and what is free. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ALPHA, BUFFER_MB, PILE_MB_PER_MS
from .leveling import L

ACT_PHASE = "lend"
ACT_TITLE = "Jam one port, then more, and watch what each may hold"
HALF_MB = BUFFER_MB / 2
INTRO = L(
    novice="A network switch passes parcels of data along. When too many arrive for the same way out, they wait in a store inside the switch, called the buffer. This "
           "switch has one store for all of its 64 ways out. Watch how much of it a single jammed port is lent, and what happens to that loan when others jam as well.",
    standard="The SN5610 has one buffer of 160 MB for all 64 ports. A port that jams on its own is lent half of it. With every further port that jams, that loan shrinks, "
             "and at some point a buffer with a wall down the middle would have served the first port better.",
    expert="160 MB monolithic buffer, dynamic threshold. One hot port gets α/(1+α) of the pool; at α = 1 a split buffer wins from four hot ports on.")


def share(jammed: int, alpha: float = ALPHA, pool: float = BUFFER_MB) -> float:
    """MB each of ``jammed`` equal ports settles at when a port may hold ``alpha`` times what is free."""
    return pool * alpha / (1 + jammed * alpha)


def lasts_ms(mb: float) -> float:
    """How long a share takes to fill with two senders on one port."""
    return mb / PILE_MB_PER_MS


def book(first: float, others: float):
    first, others = round(first, 2), round(others, 2)
    return ledger("Who holds the buffer", "MB", [("The first jammed port", first), ("Other jammed ports", others), ("Free", round(BUFFER_MB - first - others, 2))],
                  "The whole buffer", "illustrative")


def _step(label: str, when: str, jammed: int, prose: dict[str, str], hold: int = 3) -> dict:
    first = share(jammed) if jammed else 0.0
    others = first * max(0, jammed - 1)
    walled = share(1, pool=HALF_MB) if jammed else 0.0
    behind = (jammed - 1) * share(jammed - 1, pool=HALF_MB) if jammed > 1 else 0.0
    ms = lasts_ms(first)
    tone = "good" if not jammed else "warn" if first < walled else "good" if first > walled else "on"
    looks = [
        look("sender-1", "sending"),
        look("sender-2", "sending" if jammed else "quiet", tone="on" if jammed else "off"),
        look("receiver", "full speed"),
        look("cages", f"{jammed} jammed" if jammed else "none jammed", tone="warn" if jammed else "good", cells=[("on", min(jammed, 1)), ("second", max(0, jammed - 1))]),
        look("buffer", f"first port {first:.0f} MB, others {others:.0f} MB, free {BUFFER_MB - first - others:.0f} MB" if jammed else "160 MB free", tone=tone,
             cells=[("on", round(first)), ("second", round(others))]),
        look("walled-first", f"{walled:.0f} MB", tone="on" if jammed else "off", cells=[("on", round(walled))]),
        look("walled-others", f"{behind:.0f} MB", tone="second" if behind else "off", cells=[("second", round(behind))]),
        look("time-left", f"{ms:.1f} ms" if jammed else "no jam", tone=tone if jammed else "off", fill=ms / lasts_ms(BUFFER_MB)),
    ]
    lines = [line("sender-1", "cages", "800G"), line("cages", "receiver", "800G")]
    if jammed:
        lines += [line("sender-2", "cages", "800G"), line("cages", "chip", tone="on", weight=0.35 + first / BUFFER_MB / 2)]
    if jammed > 1:
        lines.append(line("cages", "chip", tone="second", weight=0.35 + others / BUFFER_MB / 2))
    lit = ["sender-1", "receiver", "cages", "chip", "buffer", *(["sender-2", "walled", "walled-first", "time-left"] if jammed else []),
           *(["walled-others"] if jammed > 1 else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(first, others),
                readouts=[readout("the first port may hold", f"{first:.0f} MB"), readout("with a wall it would be", f"{walled:.0f} MB"),
                          readout("its share fills in", f"{ms:.1f} ms" if jammed else "no jam")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Power and air first", dict(
            novice="Four power supplies and five fans at the back come on. The switch keeps going with two supplies gone or with one fan gone. All of this "
                   "exists to feed and cool one chip and the cables plugged in around it.",
            standard="Four supplies start, of which two may fail, and five fans, of which one may. With copper cables the switch draws about 900 W, and with 64 optical "
                     "modules about 2.08 kW.",
            expert="2+2 PSUs, 200 to 240 V, 4+1 fans. 900 W with copper, 2.08 kW with optics."),
             when="power on", lit=["supplies", "fans"], looks=[look("supplies", "2 + 2", tone="good", cells=[("good", 4)]), look("fans", "4 + 1", tone="good", cells=[("good", 5)])]),
        step(L, SETUP, "One chip, and one store inside it", dict(
            novice="The 64 sockets on the front, called cages, all lead to one chip. Inside the chip is a store where data waits when its way out is busy. That store is the "
                   "buffer. Each small square drawn here is one megabyte of it, and it belongs to no port in particular.",
            standard="All 64 cages lead to one chip, and the chip has one packet buffer of 160 MB. It isn't divided among the ports. One square on the map is 1 MB.",
            expert="Spectrum-4, 160 MB monolithic shared buffer. One cell per MB."),
             when="ten minutes later", lit=["cages", "chip", "buffer", "control-board"],
             looks=[look("cages", "64 × 800G", tone="good"), look("buffer", "160 MB, all free", tone="good")]),
        _step("Nothing is waiting", "one sender", 0, dict(
            novice="One server sends to another at 800 gigabits a second. The data comes in at one cage and leaves at the same speed by the next. Nothing has to wait, and the "
                   "whole buffer is free.",
            standard="One sender at 800 Gb/s, one receiver at 800 Gb/s. What comes in goes out, and all 160 MB are free.",
            expert="1:1 at line rate. Queue empty.")),
        _step("One port jams on its own", "a second sender joins", 1, dict(
            novice="A second server starts sending to the same receiver. Twice as much arrives as can leave, so half of it has to wait. The rule is that a port may hold as "
                   "much as is still free. It fills up until those two are equal: 80 megabytes held, 80 free. That covers a pile-up of 0.8 thousandths of a "
                   "second, which is long for a switch.",
            standard="Two senders aim at one port, and 100 MB pile up every millisecond. A port may hold as much as is left free, so it stops at 80 MB. A fair 64th would be "
                     "2.5 MB, and a buffer with a wall down the middle would give it 40.",
            expert="2:1 incast. Q = α(B − Q) at α = 1: 80 MB, 0.8 ms at 800G excess. Split buffer: 40."), hold=5),
        _step("Two more ports jam", "three at once", 3, dict(
            novice="Two more ports get into the same trouble, drawn in blue. The free part is now smaller, so what each may hold is smaller too. All three settle at 40 megabytes, "
                   "and 40 stay free. The first port has done nothing different, and its loan has been cut in half.",
            standard="Three jammed ports settle at 40 MB each with 40 free. The first port's share has halved because others jammed. With the wall it would have the same "
                     "40, so here the two designs are level.",
            expert="n = 3: 40 MB each, 0.4 ms. Break-even against a split buffer.")),
        _step("Seven ports are jammed", "a bad moment", 7, dict(
            novice="Now seven ports are jammed. Each may hold 20 megabytes, a quarter of what the first had when it was alone, and that is full in 0.2 thousandths of a second. "
                   "On the right is a switch with a wall in its store. There the other six fill their own side, and the first port still has its 40.",
            standard="With seven jammed, each holds 20 MB and lasts 0.2 ms. This is the price of one pool. Behind a wall, with the other six on the far side, the first port would "
                     "still have 40 MB.",
            expert="n = 7: 20 MB each, 0.2 ms. The split buffer isolates the first queue at 40."), hold=4),
        _step("Six clear, and the loan is back", "a moment later", 1, dict(
            novice="The other six ports clear. Nobody has to change a setting: the space they gave back is free, and the first port may hold 80 megabytes again. A lone jam is "
                   "well looked after here. Many jams at once are not, and then the senders have to be told to slow down.",
            standard="Six ports clear and the first is back at 80 MB with no one touching a setting. The pool is good for jams that come one at a time. For many at once, "
                     "the senders have to be slowed.",
            expert="Back to n = 1: 80 MB. Shared buffer absorbs isolated bursts; for wide incast rely on ECN and PFC.")),
    ])


def _answer(jammed: int, alpha: float, wall: str):
    one = share(jammed, alpha)
    if wall == "none":
        first, others = one, one * (jammed - 1)
    elif wall == "far":
        first = share(1, alpha, HALF_MB)
        others = (jammed - 1) * share(jammed - 1, alpha, HALF_MB) if jammed > 1 else 0.0
    else:
        first = share(jammed, alpha, HALF_MB)
        others = first * (jammed - 1)
    rival = share(1, alpha, HALF_MB)
    time = f"{first:.1f} MB, which fills in {lasts_ms(first):.2f} ms"
    if wall == "none":
        if abs(first - rival) < 1e-9:
            said, tone = f"The first port may hold {time}. A wall with the others behind it would give it exactly the same.", "on"
        elif first > rival:
            said, tone = f"The first port may hold {time}. A wall with the others behind it would give it only {rival:.1f} MB.", "good"
        else:
            said, tone = f"The first port may hold {time}. A wall with the others behind it would give it more: {rival:.1f} MB.", "warn"
    else:
        better = "more" if first > one + 1e-9 else "less" if first < one - 1e-9 else "the same"
        than = "as in one pool" if better == "the same" else f"than the {one:.1f} MB of one pool"
        said, tone = f"The first port may hold {time}. That is {better} {than}.", {"more": "good", "less": "warn", "the same": "on"}[better]
    return book(first, others), said, tone


WHAT_IF = what_if(
    "Jam it your way",
    L(novice="Choose how many ports are jammed, how generous the switch is, and whether its store has a wall down the middle. Look for the number of jammed ports at "
             "which the wall starts to serve the first port better.",
      standard="Choose how many ports jam, how much of the free space each may take, and whether there is a wall. When each may take as much as is free, one pool wins up to two "
               "jammed ports, three is level, and from four on the wall wins.",
      expert="Hot-port count, α and a split buffer. Break-even at n = 2 + 1/α."),
    [("jammed", "Ports jammed at once", [(str(n), n) for n in (1, 2, 3, 4, 7, 16, 32, 64)], 0),
     ("alpha", "Each may hold", [("a quarter of what is free", 0.25), ("half of what is free", 0.5), ("as much as is free", 1.0), ("twice what is free", 2.0),
                                 ("eight times what is free", 8.0)], 2),
     ("wall", "Inside the store", [("one pool", "none"), ("a wall, others behind it", "far"), ("a wall, others on this side", "near")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The first jammed port, and the traffic",
    second="The other jammed ports",
    good="Free, or none jammed",
    warn="Jammed, or nearly full",
    ledger={"The first jammed port": "on", "Other jammed ports": "second", "Free": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
