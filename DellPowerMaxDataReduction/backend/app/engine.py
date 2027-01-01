"""A hundred terabytes, packed once, twice or not at all, and the room they take.

The ledger sorts the data as the servers see it, so its total never moves. The
room on the drives is worked out from it.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DATA_TB, MOST_OPEN, ONCE, QUIET_DAYS, QUIET_TB, REWRITTEN_TB, TWICE
from .leveling import L

ACT_PHASE = "pack"
ACT_TITLE = "What to pack, and what to leave open"
INTRO = L(
    novice="Think of a wardrobe. Clothes pressed into bags take less room, and it is a nuisance to unpack them each time. So the coat for every day stays on its hanger, and the winter things are pressed as flat as they will go. This storage does the same "
           "with data. Watch where the room goes, and what happens on the day somebody wants the winter things.",
    standard="PowerMax packs data so that it takes less room. It leaves up to a fifth unpacked, the part that is asked for most, because unpacking takes time. What nobody has touched for 30 days it packs a second time. So it gives room away where speed "
             "matters and gets it back where nobody looks.",
    expert="PowerMax data reduction: up to 20% busiest data uncompressed, inline compression for new writes, extended compression after 30 idle days.")


def room(open_tb: float, once_tb: float, twice_tb: float, once: float = ONCE, twice: float = TWICE) -> float:
    """Terabytes on the drives."""
    return open_tb + once_tb / once + twice_tb / twice


def split(busy: float, quiet: float) -> tuple[float, float, float]:
    """Terabytes left open, packed once and packed twice. The open part never passes a fifth, and the quiet part never takes from it."""
    left_open = min(busy, DATA_TB * MOST_OPEN / 100)
    twice = min(quiet, DATA_TB - left_open)
    return left_open, DATA_TB - left_open - twice, twice


def book(open_tb: float, once_tb: float, twice_tb: float):
    return ledger("The data as the servers see it", "TB", [("Not packed", open_tb), ("Packed once", once_tb), ("Packed twice", twice_tb)], "What the servers have stored", "illustrative")


def _tb(value: float) -> str:
    return f"{value:g} TB"


_GROUPS = (("open", "on"), ("once", "second"), ("twice", "good"))


def _step(label: str, when: str, now: tuple[float, float, float], asked: str, prose: dict[str, str], *, untouched: float = 0, strained: bool = False, hold: int = 3) -> dict:
    taken = (now[0], now[1] / ONCE, now[2] / TWICE)
    total = room(*now)
    looks = [
        look("data", _tb(DATA_TB), tone="second", cells=[(tone, round(2 * tb)) for (_, tone), tb in zip(_GROUPS, now)]),
        look("drives", f"{_tb(total)} taken", tone="second", cells=[*[(tone, round(2 * tb)) for (_, tone), tb in zip(_GROUPS, taken)], ("off", round(2 * (DATA_TB - total)))]),
        look("room", _tb(total), tone="warn" if total > DATA_TB / ONCE else "good"),
        look("asked", asked, tone="warn" if strained else "on"),
        look("untouched", _tb(untouched), tone="good" if untouched else "off"),
    ]
    lines = []
    for (name, tone), tb, small in zip(_GROUPS, now, taken):
        looks.append(look(name, f"{tb:g} into {small:g}" if tb else "empty", tone=tone if tb else "off"))
        shade = tone if tb else "off"
        lines += [line("data", name, tone=shade, weight=0.9 * tb / DATA_TB, moving=bool(tb)), line(name, "drives", tone=shade, weight=0.9 * small / DATA_TB, moving=bool(tb))]
    lit = ["data", "drives", "room", "asked", *(["untouched"] if untouched else []), *[n for (n, _), tb in zip(_GROUPS, now) if tb]]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(*now),
                readouts=[readout("room taken", _tb(total)), readout("against packing everything once", f"{total - DATA_TB / ONCE:+g} TB" if total != DATA_TB / ONCE else "the same")])


def simulate() -> list[IdeaState]:
    settled = split(MOST_OPEN, QUIET_TB)
    year_end = (settled[0], settled[1] + REWRITTEN_TB, settled[2] - REWRITTEN_TB)
    return number([
        step(L, SETUP, "A hundred terabytes for many servers", dict(
            novice=f"A PowerMax is a cabinet full of drives that many servers share. The upper field is the data as the servers see it, {DATA_TB} terabytes. Each little square is half a terabyte. For the servers the amount never changes, "
                   "however it is packed.",
            standard=f"The upper field is what the servers have stored on the array: {DATA_TB} TB, half a terabyte to a square. This amount stays the same on every step.", expert=f"{DATA_TB} TB host-visible, 0.5 TB a cell."),
             when="before the first write", lit=["data"], looks=[look("data", _tb(DATA_TB), tone="second", cells=[("second", 2 * DATA_TB)])]),
        step(L, SETUP, "Three ways to keep it", dict(
            novice=f"The array can put data on its drives in three ways. Left open, it takes its full room and is read at once. Packed once, it takes half in this story. Packed twice, with a method that needs more time, it takes a quarter. "
                   "Whatever is packed has to be unpacked each time somebody wants it.",
            standard=f"Three ways: not packed, packed as it arrives, and packed a second time with a stronger method. In this story that is {ONCE} to 1 and {TWICE} to 1. Real figures depend on the data. Every read of packed data means unpacking it.",
            expert=f"Uncompressed, inline-compressed ({ONCE}:1 here), extended compression ({TWICE}:1 here)."),
             when="before the first write", lit=["open", "once", "twice"],
             looks=[look("open", "full room", tone="on"), look("once", "half the room", tone="second"), look("twice", "a quarter", tone="good")]),
        _step("Everything is packed as it comes in", "day 1", split(0, 0), "not known yet", dict(
            novice="The data arrives for the first time. The array packs all of it, because it can't know yet what will be needed often. A hundred terabytes go into fifty.",
            standard="New data is always packed as it is written. The array hasn't seen yet what will be asked for most. 100 TB take 50.", expert="Net new writes: all inline-compressed. 100 into 50 TB.")),
        _step("The busiest fifth stays open", "day 3", split(MOST_OPEN, 0), "today's orders", dict(
            novice="After a few days the array has seen what the servers want again and again: today's orders. It leaves these twenty terabytes open, so that nobody has to wait for the unpacking. They now take twice the room. Ten terabytes more are gone from "
                   "the drives, and the array has done that on purpose.",
            standard=f"The array now knows the busiest data and leaves it unpacked, up to {MOST_OPEN}%. Those 20 TB take 20 TB, and not 10. The room taken grows from 50 to 60 TB. The array spends ten terabytes so that the data most in demand is never unpacked.",
            expert=f"ABR leaves the busiest {MOST_OPEN}% uncompressed: 60 TB, +10 for latency."), hold=5),
        _step("What nobody has touched for a month", f"day {QUIET_DAYS + 3}", settled, "today's orders", dict(
            novice=f"A month later the array finds {QUIET_TB} terabytes that nobody has opened once: last year's books. In quiet hours it takes them out and packs them again, much tighter. They now take ten terabytes. The array is back at fifty, and today's orders are "
                   "still open.",
            standard=f"{QUIET_TB} TB have not been touched for {QUIET_DAYS} days. The array packs them a second time in the background, and they shrink from 20 to 10 TB. The room taken is 50 TB again. The forgotten data has paid for the speed of the busy data.",
            expert=f"EDC on {QUIET_TB} TB idle for {QUIET_DAYS} days: back to 50 TB."), untouched=QUIET_TB),
        _step("The old books are opened", "the year's end", year_end, "the old books", dict(
            novice=f"Then the year ends, and everybody wants the old books. They are the tightest packed of all, so each page has to be unpacked first. {REWRITTEN_TB} terabytes are corrected and written anew, and new data is packed only once. The drives are "
                   "fuller again. And today's orders, for which the room was given away, are hardly wanted that day.",
            standard=f"At the year's end the old books are asked for most, and they are packed the tightest. {REWRITTEN_TB} TB are written anew and come in packed once, so the room grows to 57.5 TB. The open fifth still holds the orders, which nobody needs that day. "
                     "The array bet on tomorrow being like today.",
            expert=f"Workload flips to EDC data; {REWRITTEN_TB} TB rewritten, now inline-compressed only. 57.5 TB, and the uncompressed 20% is the wrong 20%."), strained=True, untouched=settled[2] - REWRITTEN_TB, hold=4),
        _step("The books are closed again", "a month later", settled, "today's orders", dict(
            novice="The books go back on the shelf. After a month without a visit they are packed tight once more, and the array is at fifty. The bet was lost for a few days and won for the rest of the year.",
            standard=f"After {QUIET_DAYS} days without a visit the old books are packed twice again, and the room is back at 50 TB. For most of the year the bet pays. A company that lives on its old data should know that it doesn't pay every day.",
            expert="Idle again, EDC again, 50 TB. Fine if the working set is stable."), untouched=QUIET_TB),
    ])


#: Kinds of data: how small the first and the second packing make them.
_KINDS = {"ordinary": (2, 4), "roomy": (3, 6), "encrypted": (1, 1)}


def _answer(busy: int, quiet: int, kind: str):
    once, twice = _KINDS[kind]
    now = split(busy, quiet)
    total = round(room(*now, once, twice), 1)
    plain = round(DATA_TB / once, 1)
    gap = round(total - plain, 1)
    if kind == "encrypted":
        said, tone = f"This data can't be made smaller, so {DATA_TB} TB take {total:g} TB however they are sorted.", "off"
    elif gap > 0:
        said, tone = f"The data takes {total:g} TB, {gap:g} more than if all of it were packed once. That is what the speed costs.", "warn"
    elif gap < 0:
        said, tone = f"The data takes {total:g} TB, {-gap:g} less than if all of it were packed once. The quiet data saves more than the busy data costs.", "good"
    else:
        said, tone = f"The data takes {total:g} TB, the same as if all of it were packed once. The quiet data pays exactly for the busy data.", "good"
    return book(*now), said, tone


WHAT_IF = what_if(
    "Your own hundred terabytes",
    L(novice="Choose how much of the data is left open, how much has not been touched for a month, and what kind of data it is. Find out how much quiet data it takes to pay for the open part.",
      standard="Choose the open part, the quiet part and the kind of data. With ordinary data two quiet terabytes pay for one open one. With data that is already encrypted nothing helps.",
      expert="Break-even at quiet = 2 × open for 2:1 and 4:1. Pre-encrypted data doesn't reduce."),
    [("busy", "Left open for speed", [(f"{n} TB", n) for n in (0, 5, 10, 15, 20)], 4),
     ("quiet", f"Not touched for {QUIET_DAYS} days", [(f"{n} TB", n) for n in (0, 10, 20, 40, 60, 80)], 0),
     ("kind", "Kind of data", [("ordinary", "ordinary"), ("packs well", "roomy"), ("already encrypted", "encrypted")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Not packed, and quick to reach",
    second="Packed once, or all of it together",
    good="Packed twice, or the room this saves",
    warn="More room taken, or old data asked for",
    off="Free room, or nothing in it",
    ledger={"Not packed": "on", "Packed once": "second", "Packed twice": "good"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert room(*split(MOST_OPEN, QUIET_TB)) == DATA_TB / ONCE
