"""4,915 TB behind one lid: how long until every piece has two homes again?

The time comes from the amount that lost a home and from the slowest of three
things: reading the pieces that are left, the network, and writing the new ones.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BOX_TB, COPY_NETWORK_GBIT, DRIVES, READ_GBPS, SMALL_BOXES, WORKDAY_H, WRITE_GBPS
from .leveling import L

ACT_PHASE = "rebuild"
ACT_TITLE = "One box dies, and the others copy"
INTRO = L(
    novice="This server is as flat as a pizza box and can hold almost five million gigabytes. That saves a great deal of room. Watch the other side of it: what happens on the day such a box breaks down, how long the other boxes need to make everything safe again, "
           "and what decides it.",
    standard="Twenty drives of 245.76 TB give the R8815 4.9 petabytes in one rack unit. When such a box dies, the rest of the cluster has to make new second copies of all of it. At 400 Gb/s that takes 27.3 hours.",
    expert="1U, 20 × 245.76 TB E3.L. Re-protection time after a node loss, at 400 Gb/s of rebuild traffic, against twenty small nodes.")


class Pace(NamedTuple):
    tb_an_hour: float
    limit: str


def pace(network_gbit: int = COPY_NETWORK_GBIT, drives: int = DRIVES) -> Pace:
    """The slowest of reading, network and writing, and which one it is."""
    gbps = {"reading": drives * READ_GBPS, "network": network_gbit / 8, "writing": drives * WRITE_GBPS}
    limit = min(gbps, key=gbps.get)
    return Pace(gbps[limit] * 3600 / 1000, limit)


def lost(boxes: int = 1) -> int:
    """TB that lose one of their two homes when one of ``boxes`` equal boxes dies."""
    return round(BOX_TB / boxes)


def hours(tb: float, p: Pace) -> float:
    return tb / p.tb_an_hour


def two_homes(boxes: int, after_h: float, p: Pace) -> int:
    """TB with two homes some hours after one box died."""
    gone = lost(boxes)
    return BOX_TB - gone + min(gone, round(after_h * p.tb_an_hour))


def book(safe: int):
    return ledger("The 4,915 TB of one full box", "TB", [("With two homes", safe), ("With one home", BOX_TB - safe)], "Data in the story", "arithmetic")


#: The grids have 200 squares for 4,915 TB: a tenth of a drive each.
SQUARES = 200


def _sq(tb: float) -> int:
    return round(SQUARES * tb / BOX_TB)


_PACE = pace()
_DONE = hours(BOX_TB, _PACE)
_SMALL_DONE = hours(lost(SMALL_BOXES), _PACE)


def _step(label: str, when: str, safe: int, prose: dict[str, str], *, clock: str, done: str, drives, fresh: int = 0, copying: bool = False, small=None, lit: tuple[str, ...] = (), lines=(), hold: int = 3) -> dict:
    risky = BOX_TB - safe
    looks = [drives, look("left", f"{risky:,} TB have one home" if risky else "two homes for all", tone="warn" if risky else "good", cells=[("good", _sq(safe)), ("warn", SQUARES - _sq(safe))]),
             look("fresh", f"{fresh:,} TB copied" if fresh else "room for copies", tone="good" if fresh else "off", cells=[("good", _sq(fresh))]),
             look("cable", f"{COPY_NETWORK_GBIT} Gb/s" if copying else "idle", tone="on" if copying else "off"),
             look("clock", clock, tone="warn" if risky else "on"), look("done", done, tone="on" if done != "none" else "off")]
    if small:
        looks.append(small)
    flow = [line("left", "cable", tone="on", weight=0.2), line("cable", "fresh", tone="on", weight=0.2)] if copying else []
    return step(L, ACT_PHASE, label, prose, when=when, lit=["left", "clock", *lit], looks=looks, lines=[*lines, *flow], book=book(safe), hold=hold,
                readouts=[readout("hours since the fault", clock), readout("with one home", f"{risky / BOX_TB:.0%}"), readout("the slowest part", f"the {_PACE.limit}" if copying else "none")])


_SERVER = ("server", "drives", "fans", "processor", "memory-1", "memory-2", "net-card", "slot-2", "slot-3", "feed-1", "feed-2")


def simulate() -> list[IdeaState]:
    part = two_homes(1, WORKDAY_H, _PACE)
    return number([
        step(L, SETUP, "Twenty long drives in a flat box", dict(
            novice="At the top is the server seen from above, with its front on the left. Twenty drives, each about the size of a phone, fill the front. Each holds 245 thousand gigabytes. Behind them are the fans, one processor with its memory, and the places for cards.",
            standard="The R8815 from above, front on the left: twenty long E3.L drives, then the fans, one processor between its memory, and the cards and supplies at the back. Each row of the grid is one drive of 245.76 TB.",
            expert="1U, 20 × E3.L, single-socket EPYC, 16 DIMMs, 3 Gen6 slots, 1+1 PSU."),
             when="lid off", lit=list(_SERVER), looks=[look("drives", "20 × 245.76 TB", tone="second", cells=[("second", SQUARES)])]),
        step(L, SETUP, "Everything is kept twice", dict(
            novice="No sensible person keeps something important in one place. So this box is one of several, and every piece of data in it is also kept in one of the others. Those others are drawn at the bottom. They also have free room, for a bad day.",
            standard="The box is part of a cluster that keeps every piece in two different boxes. The strip below is the rest of the cluster: the second homes of the same data on its left, and free room on its right.",
            expert="Replication factor 2 across nodes. Lower strip: surviving replicas and spare capacity."),
             when="the same day", lit=["drives", "others", "left", "fresh"], lines=[line("server", "others", tone="on", weight=0.3)],
             looks=[look("drives", "first home", tone="second", cells=[("second", SQUARES)]), look("left", "second home", tone="second", cells=[("second", SQUARES)]), look("fresh", "room for copies", tone="off")]),
        _step("A normal day", "Monday", BOX_TB, dict(
            novice="Green means safe: the piece has two homes. All 4,915 terabytes are green, in the box at the top and in the others below.",
            standard="4,915 TB with two homes each. Green stands for data that has two.",
            expert="4,915 TB, fully replicated."), clock="no fault", done="none", drives=look("drives", "20 full drives", tone="good", cells=[("good", SQUARES)]), lit=_SERVER, lines=[line("server", "others", tone="good", weight=0.3)]),
        _step("The box dies", "Tuesday, 09:00", 0, dict(
            novice="At nine in the morning the box stops. Nothing is lost, because every piece still has its other home. But now that is the only one. All 4,915 terabytes turn orange at once, because they all sat behind the same lid.",
            standard="The box fails, with everything in it. No data is lost. All 4,915 TB now have one home left, and a second fault in the wrong place would cost data.",
            expert="Node loss: 4,915 TB drop to a single replica at once."), clock="0 hours", done=f"{_DONE:.1f} hours", drives=look("drives", "gone", tone="warn", cells=[("off", SQUARES)]), lit=("server", "drives", "done")),
        _step("After a whole working day", "Tuesday, 17:00", part, dict(
            novice="The other boxes began to copy at once, and the network cable between them has been full all day. At five in the afternoon 1,440 terabytes have two homes again. More than two thirds still have one. The drives could read almost five times as fast. The cable is the thin part.",
            standard="Eight hours of copying at 400 Gb/s have moved 1,440 TB. 3,475 TB, or 71%, still have one home. The network sets the pace with 50 GB/s. Twenty drives could write 70 and read 240.",
            expert="8 h at 50 GB/s: 1,440 TB done, 71% still at one replica. Network-bound."), clock=f"{WORKDAY_H} hours", done=f"{_DONE:.1f} hours", drives=look("drives", "gone", tone="warn", cells=[("off", SQUARES)]), fresh=part, copying=True, lit=("server", "cable", "fresh", "others", "done"), hold=5),
        _step("Whole again", "Wednesday, 12:20", BOX_TB, dict(
            novice="A little after noon on the next day the last piece has its second home. It has taken more than twenty-seven hours, and the free room in the other boxes is used up. If a second box had stopped during the night, some data would have been gone.",
            standard="After 27.3 hours everything has two homes again. The free room for 4,915 TB is used up, so the dead box has to be replaced before the cluster could do this again.",
            expert="27.3 h to full replication. Spare consumed."), clock=f"{_DONE:.1f} hours", done=f"{_DONE:.1f} hours", drives=look("drives", "gone", tone="off", cells=[("off", SQUARES)]), fresh=BOX_TB, copying=True, lit=("cable", "fresh", "others", "done")),
        _step("The same data on twenty small boxes", "another company", BOX_TB - lost(SMALL_BOXES), dict(
            novice="Another company keeps as much data in twenty small boxes. One of them dies. Only a twentieth of the squares turn orange, and the same cable has them safe again in an hour and a half. The price: twenty boxes to buy, to power and to find room for, where one was enough.",
            standard="The same 4,915 TB in twenty boxes of 246 TB. One dies, 246 TB are down to one home, and at the same 400 Gb/s they have two again after 1.4 hours. That takes twenty rack units, twenty processors and twenty pairs of supplies where one of each was enough.",
            expert="20 × 246 TB nodes: 5% exposed, 1.4 h at the same rate, 20U and 20 of everything."), clock="0 hours", done=f"{_SMALL_DONE:.1f} hours", drives=look("drives", "not used here", tone="off"),
              small=look("small-boxes", "1 of 20 dead", tone="warn", cells=[("good", SMALL_BOXES - 1), ("warn", 1)]), copying=True, lit=("small-boxes", "cable", "others", "done"), hold=4),
    ])


def _answer(boxes: int, network: int, drives: int):
    p = pace(network, drives)
    tb, h = lost(boxes), hours(lost(boxes), pace(network, drives))
    safe = two_homes(boxes, WORKDAY_H, p)
    said = f"One dead box takes a home from {tb:,} TB. They have two again after {h:.1f} hours, and the {p.limit} sets the pace."
    return book(safe), said, "good" if safe == BOX_TB else "warn"


WHAT_IF = what_if(
    "Eight hours after the fault",
    L(novice="Choose how many boxes hold the data, how much network the copying gets, and how many drives take the copies. The bars show where things stand after a working day. Find out when more network stops helping.",
      standard="Choose the boxes that share the 4,915 TB, the network for the copying, and the drives that take the copies. The bars show the state after eight hours. With twenty drives writing, more than 560 Gb/s brings nothing.",
      expert="Exposure at t = 8 h. Pace is the minimum of read, network and write; 20 drives cap the write side at 70 GB/s."),
    [("boxes", "Boxes that hold the data", [(str(n), n) for n in (1, 2, 5, 10, 20)], 0),
     ("network", "Network for the copying", [(f"{g:,} Gb/s", g) for g in (100, 200, 400, 800, 1600)], 2),
     ("drives", "Drives that take the copies", [("20", 20), ("100", 100)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The copying, and the hours it takes",
    second="Full drives, before anything happens",
    good="Data with two homes",
    warn="Data with one home, or a dead box",
    off="Gone, empty or idle",
    ledger={"With two homes": "good", "With one home": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
