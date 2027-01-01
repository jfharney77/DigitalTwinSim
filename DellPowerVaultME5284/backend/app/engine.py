"""Eighty-four disks in two drawers: how many go on working while one is changed, and for how long that is safe.

The ledger counts the disks: shut in and working, out in the open and working,
failed or being changed. The clock is a second small sum, the seconds a drawer is open.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DISKS, FORGOTTEN_S, LIMIT_S, OPEN_S, PER_DRAWER, SHUT_S, STOP_S, SWAP_S
from .leveling import L

ACT_PHASE = "drawer"
ACT_TITLE = "Change one disk, with 41 others out in the open and working"
INTRO = L(
    novice="This box keeps data for a company on 84 disks. They stand close together in two big drawers. When one disk breaks, somebody pulls out a drawer with 42 disks in it. Watch what the healthy ones do, and "
           "watch the clock.",
    standard="The ME5284 holds 84 disks in two drawers. To change one, you pull out 42, and the healthy ones go on working on cables that move with the drawer. The limit is time: two minutes, because "
             "an open drawer spoils the cooling.",
    expert="5U84, 2 × 42 drives. Drawer out, I/O continues; 2-minute limit for airflow.")

#: The place of the disk that fails, counted along the rows of the upper drawer from 0.
BAD = 20


def count(drawer_out: bool, bad: int = 0) -> tuple[int, int, int]:
    """Disks shut in and working, out in the open and working, and failed or being changed."""
    out = PER_DRAWER - bad if drawer_out else 0
    return DISKS - bad - out, out, bad


def open_seconds(disks: int = 1, fetch: int = 0, together: bool = False) -> int:
    """How long the drawer is open to change ``disks``. Released together, they stop turning in the same half minute."""
    waits = 1 if together else disks
    return OPEN_S + fetch + waits * STOP_S + disks * SWAP_S + SHUT_S


def clock(seconds: int) -> str:
    return f"{seconds // 60}:{seconds % 60:02d}"


def book(drawer_out: bool, bad: int = 0):
    shut, out, gone = count(drawer_out, bad)
    return ledger("What the 84 disks are doing", "disks", [("Working, shut in", shut), ("Working, out in the open", out), ("Failed or being changed", gone)], "Disks in the box", "arithmetic")


def _cells(tone: str, one: str | None):
    return [(tone, BAD), (one, 1), (tone, PER_DRAWER - BAD - 1)] if one else [(tone, PER_DRAWER)]


def _step(label: str, when: str, prose: dict[str, str], *, out: bool = False, one: str | None = None, seconds: int = 0, data: tuple[str, str] = ("nothing to do", "off"),
          old: tuple[str, str] = ("none", "off"), new: tuple[str, str] = ("not needed", "off"), lit: list[str], swap: bool = False, hold: int = 3) -> dict:
    bad = 1 if one else 0
    late = seconds > LIMIT_S
    shut_in, in_open, _ = count(out, bad)
    looks = [
        look("top-drawer", "pulled out" if out else f"{PER_DRAWER - bad} working", tone="off" if out else "second", cells=[("off", PER_DRAWER)] if out else _cells("second", one)),
        look("bottom-drawer", f"{PER_DRAWER} working", tone="second", cells=[("second", PER_DRAWER)]),
        look("drawer-out", f"{in_open} working" if out else "nothing is out", tone="on" if out else "off", cells=_cells("on", one) if out else [("off", PER_DRAWER)]),
        look("old-disk", *old), look("new-disk", *new), look("data", *data),
        look("clock", f"{clock(seconds)}, too long" if late else f"{clock(seconds)} of {clock(LIMIT_S)}" if seconds else "not open", tone="off" if not seconds else "warn" if late else "on" if out else "good", fill=min(1.0, seconds / LIMIT_S) if seconds else None),
        look("fans", "too little air" if late else "some air is lost" if out else "all is cooled", tone="warn" if late else "on" if out else "good"),
        look("servers", "work on", tone="good"),
    ]
    lines = [line("bottom-drawer", "controllers", tone="second", weight=0.5), line("top-drawer", "controllers", tone="on" if out else "second", weight=0.5), line("controllers", "servers", tone="good", weight=0.5)]
    if out:
        lines.insert(0, line("drawer-out", "top-drawer", "cables", tone="on", weight=0.5))
    if swap:
        lines += [line("drawer-out", "old-disk", tone="warn", weight=0.3), line("new-disk", "drawer-out", tone="good", weight=0.3)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(out, bad),
                readouts=[readout("disks working", str(shut_in + in_open)), readout("drawer open for", f"{clock(seconds)} of {clock(LIMIT_S)}" if seconds else "not open")])


SAFE = ("safe again", "good")


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Eighty-four disks in two drawers", dict(
            novice="This box is about 22 cm high and sits in a rack. If all its disks faced the front, there would be room for about thirty. So they stand upright in two drawers, like files in a filing "
                   "cabinet: 42 in the upper one and 42 in the lower one. In this picture you look down into the drawers.",
            standard="The box is 22 cm high and holds 84 disks. They stand upright in two drawers, three rows of 14 in each. The map shows both drawers from above, one below the other.",
            expert="5U84: two drawers, 3 × 14 each, top-loaded."),
             when="before anything happens", lit=["top-drawer", "bottom-drawer"],
             looks=[look("top-drawer", "42 disks", tone="second", cells=[("second", PER_DRAWER)]), look("bottom-drawer", "42 disks", tone="second", cells=[("second", PER_DRAWER)])]),
        step(L, SETUP, "Two controllers, wired to both drawers", dict(
            novice="Two small computers at the back, called controllers, decide where data goes. Cables join them to the drawers. The company's servers talk only to the controllers. If one of the two fails, the other does "
                   "all the work.",
            standard="Two controllers at the back run the store, and one can carry on alone. Cables lead from there to the drawers. Air is drawn from the front, over the disks, to the fans at the back.",
            expert="Dual-active controllers, cabled to each drawer. Front-to-back airflow."),
             when="before anything happens", lit=["controllers", "controller-a", "controller-b", "servers", "fans", "power"],
             looks=[look("servers", "read and write", tone="second"), look("fans", "all is cooled", tone="good")],
             lines=[line("top-drawer", "controllers", tone="second"), line("bottom-drawer", "controllers", tone="second"), line("controllers", "servers", tone="second")]),
        _step("Both drawers shut", "Tuesday, 09:00", dict(
            novice="This is how the box spends almost all of its life. Both drawers are shut, all 84 disks work, and the air goes where it should. Blue is a disk at work inside the box.",
            standard="84 disks at work, both drawers shut, cooling as planned.", expert="84 of 84 up, drawers closed."), lit=["top-drawer", "bottom-drawer", "controllers"]),
        _step("One disk fails", "Tuesday, 14:00", dict(
            novice="A disk in the upper drawer breaks. It is the orange one, and an orange light comes on at the front of the drawer. The other 83 don't wait for a new one. Each has kept a little room "
                   "free, and together they write the lost data there again. Servers keep working.",
            standard="One disk in the upper drawer fails, and a light on the drawer's front shows it. With ADAPT the others start at once to write its data again, on free room that every disk "
                     "has kept. Nobody has to be there for that.",
            expert="Drive fault in the top drawer. ADAPT rebuilds into distributed spare at once."),
              one="warn", data=("being written again", "on"), old=("dead in its slot", "warn"), lit=["top-drawer", "data", "old-disk"]),
        _step("The drawer comes out, and nothing stops", "Wednesday, 10:00", dict(
            novice="By now the data is safe again. A technician puts the new disk within reach and pulls the drawer. Forty-two disks roll forward, about 35 kg of them. The cables at the back move along. "
                   "So the 41 healthy disks go on turning and working out there, drawn in yellow, and no server has to wait. A clock has started, though.",
            standard="The upper drawer slides out with 42 disks, about 35 kg. The cables move with it, so 41 disks go on working in the open and the servers don't notice. Only the dead one is out of use, as "
                     "it was before. The clock has started.",
            expert="Top drawer out: 41 drives live on moving cables, I/O unaffected. Two-minute timer running."),
              out=True, one="warn", seconds=OPEN_S, data=SAFE, old=("dead in its slot", "warn"), new=("ready beside you", "good"), lit=["drawer-out", "bottom-drawer", "clock", "servers"], hold=5),
        _step("Wait half a minute, then swap", "50 seconds later", dict(
            novice="The technician lets the dead disk loose and then waits. It may still be turning, and it needs 30 seconds to stop. After that it is lifted out and the new one goes into the same place, drawn in "
                   "green. The drawer has been open for one minute, and half of that was waiting.",
            standard="A released disk gets 30 seconds to stop turning before it is lifted out. Then the new one goes into the same slot. One minute is gone, and half of it was spent waiting.",
            expert="Unlatch, 30 s spin-down, pull, insert. T+60 s."),
              out=True, one="good", seconds=open_seconds() - SHUT_S, data=SAFE, old=("lifted out", "warn"), new=("in the same slot", "good"), swap=True, lit=["drawer-out", "old-disk", "new-disk", "clock"], hold=4),
        _step("Shut again, with time to spare", "10 seconds later", dict(
            novice="The drawer is pushed back. It was open for one minute and ten seconds, and two minutes are allowed. The box takes the new disk in by itself. All 84 work.",
            standard="The drawer is shut after 1:10 of the 2:00 allowed. The box takes the new disk in by itself, because it is in the same slot. 84 disks at work.",
            expert="Closed at T+70 s. New drive auto-joined, 84 of 84."),
              seconds=open_seconds(), data=SAFE, old=("out of the box", "off"), new=("at work", "good"), lit=["top-drawer", "clock", "fans"]),
        _step("Another day the drawer stays open", "a month later", dict(
            novice="On another day somebody opens the drawer to look at something, and the phone rings. After five minutes all 84 disks are still working, so nothing seems wrong. But the cooling air "
                   "no longer goes where it should. If the box gets too hot, it may switch itself off. Then all 84 stop at the same moment.",
            standard="The drawer has been open for five minutes. The count is still 84, and that is the trap. With the drawer out, the cooling suffers. Dell's manual says a box that overheats may shut down or "
                     "restart by itself, and that would stop all 84 at once.",
            expert="T+5 min, 84 still up, airflow compromised. Over-temperature shutdown takes the lot."),
              out=True, seconds=FORGOTTEN_S, data=("nothing to do", "off"), lit=["drawer-out", "clock", "fans"], hold=4),
    ])


def _answer(disks: int, fetch: int, together: bool):
    waits = 1 if together else disks
    total = open_seconds(disks, fetch, together)
    made = book(True, disks)
    it = "disk" if disks == 1 else "disks"
    parts = (f" It takes {OPEN_S + SHUT_S} seconds to open and shut it, {waits * STOP_S} for the old {it} to stop turning" + (f", {disks * SWAP_S} to change the {it} and {fetch} to fetch the new {it}." if fetch else f" and {disks * SWAP_S} to change the {it}."))
    if total > LIMIT_S:
        why = " Have the new disk in your hand before you open." if fetch and disks == 1 else " Have the new disks beside you before you open." if fetch else " Shut the drawer in between."
        return made, f"Too long: the drawer is open for {clock(total)}, and {clock(LIMIT_S)} are allowed.{why}{parts}", "warn"
    if total == LIMIT_S:
        return made, f"Just possible: the drawer is open for {clock(total)}, with not a second to spare.{parts}", "on"
    return made, f"Done in time: the drawer is open for {clock(total)} of the {clock(LIMIT_S)} allowed.{parts}", "good"


WHAT_IF = what_if(
    "Beat the clock",
    L(novice="Choose how many disks to change in one go, where the new ones are when you open the drawer, and how you wait for the old ones to stop. Dell gives the two minutes and the 30 seconds. The other times are "
             "guesses. Letting several disks loose together is this page's own idea, so ask Dell first. The ledger counts the disks while the drawer is open.",
      standard="How long is the drawer open? The two minutes and the 30 seconds are Dell's. The other times are the twin's guesses, and releasing several disks together is its own assumption. The ledger counts the disks while the drawer is open.",
      expert="Drawer-open budget: Dell's 120 s limit and 30 s spin-down, other times assumed."),
    [("disks", "Disks to change", [(str(n), n) for n in (1, 2, 3, 4)], 0),
     ("fetch", "The new disk is", [("beside you", 0), ("still in its box", 60), ("in another room", 300)], 0),
     ("together", "How you wait", [("for one after the other", False), ("for all together", True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Working, out in the open",
    second="Working, shut in",
    good="Safe and cool, or the new disk",
    warn="Failed, or open for too long",
    off="Nothing here, or not needed",
    ledger={"Working, shut in": "second", "Working, out in the open": "on", "Failed or being changed": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
