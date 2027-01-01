"""300 things on 100 desks and two kinds of lock: what is held, what has a lock that doesn't fit, and what has none.

A wedge lock holds laptops and docks. A standard lock holds monitors and docks.
The ledger counts things, and a lock that fits nothing lies beside one that is loose.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DESKS, STANDARD_CENTS, TABLETS, THINGS, WEDGE_CENTS
from .leveling import L

ACT_PHASE = "one-lock-for-all"
ACT_TITLE = "Buy locks for 300 things, and see what they hold"
ALL = DESKS * THINGS
INTRO = L(
    novice="A cable lock holds a laptop to the desk, so that nobody walks away with it. It goes into a small hole in the side. The monitor and the dock have such a hole too. They look alike, so an office orders one kind of lock for everything. Watch what "
           "the locks hold.",
    standard="Laptops, docks and monitors all have a slot for a cable lock. Most laptops have a wedge slot and monitors a longer one. An office with 300 things buys 300 locks of one kind, and 100 things stay loose.",
    expert="Wedge (N17) against Kensington K-Slot across laptop, dock and monitor: 300 locks, 200 secured.")


def held(wedge: int, standard: int, tablets: int = 0) -> tuple[int, int, int]:
    """Laptops, docks and monitors held. Each kind goes first to the things that only it can hold, and the rest to the docks."""
    laptops = min(wedge, DESKS - tablets)
    monitors = min(standard, DESKS)
    docks = min(DESKS, (wedge - laptops) + (standard - monitors))
    return laptops, docks, monitors


def idle(wedge: int, standard: int, tablets: int = 0) -> int:
    """Locks that hold nothing."""
    return wedge + standard - sum(held(wedge, standard, tablets))


def count(wedge: int, standard: int, tablets: int = 0) -> tuple[int, int, int]:
    """Things held, loose with a lock lying beside them, and loose with none."""
    fast = sum(held(wedge, standard, tablets))
    beside = min(ALL - fast, idle(wedge, standard, tablets))
    return fast, beside, ALL - fast - beside


def cents(wedge: int, standard: int) -> int:
    return wedge * WEDGE_CENTS + standard * STANDARD_CENTS


def dollars(wedge: int, standard: int) -> str:
    return f"${cents(wedge, standard) // 100:,}"


def book(parts: tuple[int, int, int]):
    return ledger("The 300 things", "things", [("Held", parts[0]), ("Lock lying beside it", parts[1]), ("No lock at all", parts[2])], "Laptops, docks and monitors", "arithmetic")


def _step(label: str, when: str, wedge: int, standard: int, prose: dict[str, str], tablets: int = 0, hold: int = 3) -> dict:
    fast, beside, none = parts = count(wedge, standard, tablets)
    laptops, docks, monitors = held(wedge, standard, tablets)
    spare = idle(wedge, standard, tablets)

    def slot(region: str, n: int, mismatch: int) -> object:
        return look(region, f"{n} held" if n else "doesn't fit" if mismatch else "free", tone="good" if n else "warn" if mismatch else "off")

    loose_laptops = min(beside, DESKS - laptops)
    loose_monitors = beside - loose_laptops
    grid = lambda region, n, lying, word: look(region, f"{n} held" if n == DESKS or not (n or lying) else f"{n} held, {DESKS - n} {word}",  # noqa: E731
                                              tone="good" if n == DESKS else "warn" if lying else "off", cells=[("good", n), ("warn", lying), ("off", DESKS - n - lying)])
    looks = [
        slot("laptop-slot", laptops, 0), slot("dock-wedge", docks, 0), look("dock-standard", "not needed" if docks else "free", tone="off"), slot("monitor-slot", monitors, loose_monitors),
        look("wedge-locks", f"{wedge}", tone="on" if wedge else "off"), look("standard-locks", f"{standard}", tone="second" if standard else "off"),
        look("spare-locks", f"{spare}", tone="warn" if spare else "off"),
        look("bill", dollars(wedge, standard), tone="on" if wedge else "off"),
        look("passer-by", f"can take {ALL - fast}" if fast < ALL else "takes nothing", tone="warn" if fast < ALL else "off"),
        grid("all-laptops", laptops, loose_laptops, "without a slot" if tablets else "loose"), grid("all-docks", docks, 0, "loose"), grid("all-monitors", monitors, loose_monitors, "loose"),
    ]
    lines = []
    if laptops:
        lines.append(line("wedge-locks", "laptop-slot", tone="good"))
    if docks:
        lines.append(line("wedge-locks", "dock-wedge", tone="good"))
    if monitors:
        lines.append(line("standard-locks", "monitor-slot", tone="good"))
    if spare:
        lines.append(line("wedge-locks", "spare-locks", tone="warn", weight=spare / ALL))
    return step(L, ACT_PHASE, label, prose, when=when, looks=looks, lines=lines, hold=hold, book=book(parts),
                lit=["laptop-slot", "dock-wedge", "dock-standard", "monitor-slot", "wedge-locks", "standard-locks", "spare-locks", "bill", "passer-by", "all-laptops", "all-docks", "all-monitors"],
                readouts=[readout("locks bought", str(wedge + standard)), readout("locks that hold nothing", str(spare))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A desk with three things on it", dict(
            novice="On every desk in this office stand a laptop, a monitor and a dock, the small box that joins them. Each has a narrow hole in its side. A lock goes in, and its cable runs round the leg of the desk. Then the thing stays where it is.",
            standard="Each desk has a laptop, a dock and a monitor, and each of them has a slot for a cable lock. The other end of the cable goes round the leg of the desk.",
            expert="Per desk: laptop, dock, monitor, each with a security slot."),
             when="the plan", lit=["laptop", "dock", "monitor", "all-laptops", "all-docks", "all-monitors"]),
        step(L, SETUP, "Two holes that look the same", dict(
            novice="Look at the holes, which are drawn large here. Both are 3.2 millimetres high. The yellow one, a wedge, is 4.8 millimetres wide, and the blue one 6.4. Nobody sees that on a desk. A lock made for one doesn't hold in the other. The laptop has the yellow "
                   "kind, the monitor the blue one, and the dock has both.",
            standard="The slots, drawn to scale with each other. The wedge slot, in yellow, is 4.8 x 3.2 mm and the standard one, in blue, 6.4 x 3.2 mm. A lock for one doesn't fit the other. Laptops mostly have the wedge, monitors the standard slot, and many docks both.",
            expert="Wedge 4.8 x 3.2 mm, K-Slot 6.4 x 3.2 mm, not interchangeable. Docks often carry both."),
             when="with a ruler", lit=["laptop-slot", "dock-wedge", "dock-standard", "monitor-slot"],
             looks=[look("laptop-slot", "wedge"), look("dock-wedge", "wedge"), look("dock-standard", "standard", tone="second"), look("monitor-slot", "standard", tone="second")]),
        _step("The office is new", "first day", 0, 0, dict(
            novice="The office has just opened. 100 desks, 300 things, and nothing is tied to anything. Whoever walks past can take what they like.",
            standard="100 desks with 300 things on them, and no lock anywhere.", expert="300 devices, 0 secured.")),
        _step("100 wedge locks for the laptops", "first week", 100, 0, dict(
            novice="The laptops come first, because they are the easiest to carry off. Somebody looks into the slot, orders 100 wedge locks, and every one of them fits. A third of the things are held.",
            standard="100 wedge locks are ordered for the laptops. All of them fit, and 100 of 300 things are held.", expert="100 N17 locks: laptops done.")),
        _step("As many locks as things", "second week", 300, 0, dict(
            novice="They were good locks, so 200 more of the same are ordered. Now there are 300 locks for 300 things. The docks take theirs. At the monitors it goes wrong: the slot is longer and straight, and the wedge comes out again. Whoever pushes harder gets a "
                   "scratch and still no lock. 100 locks lie beside 100 loose monitors.",
            standard="200 more of the same are ordered. That makes 300 locks for 300 things. The docks have a wedge slot too and take 100. The monitors don't, and 100 locks lie beside them. Forcing one scratches the case and holds nothing.",
            expert="300 N17 for 300 devices: 200 secured, 100 K-Slot monitors not."), hold=5),
        _step("100 of the other kind", "third week", 300, 100, dict(
            novice="So 100 locks of the other kind are bought for the monitors. Now everything is held. But there are 400 locks for 300 things, and a box of 100 that nobody here can use. Counted properly at the start, 200 of one kind and 100 of the other would have done it, "
                   "for about $2,500 less.",
            standard="100 standard locks for the monitors, and all 300 things are held. It took 400 locks, and 100 of them are of no use here. Counted by slots at the start, 200 and 100 would have been enough, for about $2,500 less.",
            expert="+100 K-Slot locks: 300 of 300. 100 N17 left over, $2,499 wasted."), hold=4),
        _step("20 tablets without a slot", "two years later", 300, 100, dict(
            novice="Two years later 20 laptops are replaced by thin tablets. They have no slot at all, and none can be added. So 20 things are loose again, with more than enough locks in the cupboard. The hole comes with the next device, or it doesn't.",
            standard="20 laptops are replaced by tablets that have no slot, and none can be added. 20 things are loose again, although 120 locks are lying about. What fits is decided anew with every device that is bought.",
            expert="20 slotless tablets: 280 of 300, 120 idle locks."), tablets=TABLETS),
    ])


def _answer(wedge: int, standard: int, tablets: int):
    fast, beside, _ = parts = count(wedge, standard, tablets)
    spare = idle(wedge, standard, tablets)
    cost = dollars(wedge, standard)
    if not wedge + standard:
        said, tone = "Nothing is held. Whoever walks past can take any of the 300 things.", "off"
    elif fast == ALL:
        said, tone = f"All 300 things are held, for {cost}. {f'{spare} locks are left over.' if spare else 'No lock is left over.'}", "good"
    elif spare:
        said, tone = f"{fast} things are held, and {spare} locks hold nothing. {ALL - fast} things are loose, and no lock in the cupboard helps them. Spent: {cost}.", "warn"
    else:
        said, tone = f"{fast} things are held and {ALL - fast} are loose. Every lock is in use. Spent: {cost}.", "on"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Order your own locks",
    L(novice="Choose how many locks of each kind you order, and how many desks have a tablet without a slot. Look for the cheapest order that holds everything.",
      standard="Choose the number of locks of each kind and the tablets. Each lock goes first to what only it can hold, and then to a dock. Look for the order that holds all 300 things with none left over.",
      expert="Lock mix against slot mix. 200 N17 and 100 K-Slot, or 100 and 200, cover 300 devices."),
    [("wedge", "Wedge locks", [(str(n), n) for n in (0, 100, 200, 300)], 3),
     ("standard", "Standard locks", [(str(n), n) for n in (0, 50, 100, 200, 300)], 0),
     ("tablets", "Laptops without a slot", [(str(n), n) for n in (0, TABLETS, 50)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The wedge kind",
    second="The standard kind",
    good="Held",
    warn="A lock that holds nothing, or a loose thing",
    off="No lock, or no slot in use",
    ledger={"Held": "good", "Lock lying beside it": "warn", "No lock at all": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
