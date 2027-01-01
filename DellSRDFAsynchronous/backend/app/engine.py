"""One minute of bookings, copied to a far site in whole sets: what is safe there, and when.

A set is filled for one cycle, then sent, and is safe when all of it has arrived.
The ledger splits the minute's 6,000 bookings into safe, made but not safe, and
not made yet.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CYCLE_S, DISTANCE_KM, FIRE_AT_S, MINUTE_S, PER_SECOND, ROUND_TRIP_MS
from .leveling import L

ACT_PHASE = "cycle"
ACT_TITLE = "Send a parcel every fifteen seconds, and lose the sender"
INTRO = L(
    novice="A bank keeps a second copy of its books two thousand kilometers away, in case the first building burns down. The bookings travel there in parcels, one every "
           "fifteen seconds. Watch one minute of it, and see what the far building does with a parcel of which only a part has arrived.",
    standard="SRDF/A copies one storage array to another that is too far away to wait for. Writes are collected in sets and sent as a whole. When the first site is "
             "lost, a set that has only partly arrived is thrown away.",
    expert="Asynchronous SRDF: dependent-write consistent delta sets, all or nothing at R2.")


def arrivals(cycle: float, transfer: float, until: float) -> list[float]:
    """When each finished set has arrived whole. A set waits for the one before it."""
    out: list[float] = []
    n = 1
    while n * cycle <= until:
        out.append(max(out[-1] if out else 0.0, n * cycle) + transfer)
        n += 1
    return out


def state(t: float, cycle: float = CYCLE_S, transfer: float | None = None) -> dict[str, float]:
    """Seconds' worth of bookings at time ``t``: safe, arrived in part, still on the road or waiting, still being collected."""
    transfer = cycle if transfer is None else transfer
    ends = arrivals(cycle, transfer, t)
    whole = sum(1 for e in ends if e <= t)
    part = 0.0
    if whole < len(ends):
        started = ends[whole] - transfer
        part = max(0.0, min(1.0, (t - started) / transfer)) * cycle
    finished = len(ends) * cycle
    return {"safe": whole * cycle, "part": part, "road": finished - whole * cycle - part, "open": t - finished}


def book(t: float):
    safe = round(state(t)["safe"] * PER_SECOND)
    made = round(t * PER_SECOND)
    return ledger("One minute of bookings", "bookings", [("Safe at the far site", safe), ("Made, and not safe there", made - safe),
                                                         ("Not made yet", MINUTE_S * PER_SECOND - made)], "All of the minute", "arithmetic")


def _step(label: str, when: str, t: int, prose: dict[str, str], *, fire: str = "", hold: int = 3) -> dict:
    """``fire`` is empty, "burning" on the step of the loss, "over" once the far side has
    decided, and "open" when it has counted what is missing."""
    now = state(t)
    safe, part, road, open_ = (round(now[k]) for k in ("safe", "part", "road", "open"))
    lost = t - safe
    run = "warn" if fire else "on"
    left = round(open_ / CYCLE_S, 4)
    decided = fire in ("over", "open")
    arrived = 0 if decided else part
    looks = [
        look("bookings", "burned down" if fire else f"{t * PER_SECOND:,} so far", tone=run),
        look("open-set", "burned" if fire else f"{open_ * PER_SECOND:,}" if open_ else "new set", tone=run, cells=[(run, open_), ("off", CYCLE_S - open_)]),
        look("clock", f"{open_} of {CYCLE_S} s" if not fire else "stopped", tone="on" if not fire else "off", fill=left),
        look("road", f"{road * PER_SECOND:,} lost" if fire else f"{road * PER_SECOND:,}", tone=run, cells=[(run, road), ("off", CYCLE_S - road)]),
        look("gate", f"{arrived * PER_SECOND:,} of 1,500" if arrived else "empty", tone="on" if arrived else "off", cells=[("on", arrived), ("off", CYCLE_S - arrived)]),
        look("book", f"{safe * PER_SECOND:,}" if safe else "empty", tone="good" if safe else "off", cells=[("good", safe), ("off", MINUTE_S - safe)]),
        look("age", f"{lost} seconds", tone="warn" if fire else "good"),
        look("bin", f"{part * PER_SECOND:,}" if decided else "empty", tone="warn" if decided else "off"),
        look("lost", f"{lost * PER_SECOND:,} bookings" if fire == "open" else "not counted yet" if fire else "none", tone="warn" if fire == "open" else "off"),
    ]
    lines = []
    if not fire:
        lines.append(line("bookings", "open-set", weight=0.4))
        if open_ == 0:
            lines.append(line("open-set", "road", weight=0.6))
            if safe:
                lines.append(line("gate", "book", tone="good", weight=0.6))
    elif fire == "over":
        lines.append(line("gate", "bin", tone="warn", weight=0.4))
    elif fire == "burning":
        lines.append(line("road", "gate", "cut off", tone="warn", weight=0.2, moving=False))
    lit = ["bookings", "open-set", "road", "gate", "book", "age", *(["bin"] if decided else []), *(["lost"] if fire == "open" else []), *(["clock"] if not fire else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(t),
                readouts=[readout("the far book is behind by", f"{lost} s"), readout("sets in the far book", str(safe // CYCLE_S))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Two buildings, one set of books", dict(
            novice="On the left is a bank's data center. On the right, two thousand kilometers away, stands a second one with a copy of the books. If the left one "
                   "burns down, the right one opens instead. Each small square in this picture is one second of bookings, a hundred of them.",
            standard="A storage array on the left takes a bank's bookings, 100 a second. A second array, 2,000 km away on the right, holds a copy, and can take "
                     "over. One square is one second of bookings.",
            expert="R1 left, R2 right, 2,000 km. One cell is 100 writes."),
             when="any day", lit=["bookings", "book"], looks=[look("bookings", "100 a second"), look("book", "a copy", tone="good")]),
        step(L, SETUP, "Too far away to wait for", dict(
            novice="The safest way would be to wait: a booking only counts once the far building has answered. Even light needs a fiftieth of a second for that "
                   "journey there and back, and every single booking would have to wait for it. That is fine across town. Over this distance it is too slow.",
            standard=f"There is a mode that waits for the far array at every write. Over {DISTANCE_KM:,} km the round trip takes at least {ROUND_TRIP_MS:.0f} milliseconds, "
                     "and each write pays it. Dell means that mode for sites less than 200 km apart.",
            expert=f"SRDF/S: ≥ {ROUND_TRIP_MS:.0f} ms RTT per write at 2,000 km. Dell's limit is 200 km."),
             when="any day", lit=["bookings", "waiting-mode", "book"], looks=[look("waiting-mode", f"at least {ROUND_TRIP_MS:.0f} ms for each booking", tone="second")],
             lines=[line("bookings", "waiting-mode", tone="second", weight=0.2), line("waiting-mode", "book", tone="second", weight=0.2)]),
        step(L, SETUP, "So they travel in sets", dict(
            novice="Bookings are collected in a box for fifteen seconds. Then the box is closed and sent, and a new one is opened. Nobody at the counter waits. At the "
                   "other end a box may only be entered in the book when all of it is there.",
            standard="Writes are collected for 15 seconds into a set. The set is closed, sent, and entered at the far side only when it is complete. The customer at "
                     "the counter has an answer long before that.",
            expert="Capture, transmit, receive, apply. 15 s default cycle; commit per set."),
             when="any day", lit=["open-set", "clock", "road", "gate"], looks=[look("open-set", "fills up"), look("clock", "15 s"), look("road", "sent"), look("gate", "all there?")],
             lines=[line("open-set", "road", weight=0.4), line("road", "gate", weight=0.4), line("gate", "book", tone="good", weight=0.4)]),
        _step("The first set leaves", "second 15", 15, dict(
            novice="The first fifteen seconds are in the box, and it leaves. A new box is opened. In the far book there is nothing yet.",
            standard="1,500 bookings are on the way. None is in the far book yet, so it is 15 seconds behind.",
            expert="First cycle switch: 1,500 in transmit.")),
        _step("It is all there, and goes into the book", "second 30", 30, dict(
            novice="The first box has arrived with everything in it, and is entered in the far book. The second box leaves. From now on this goes round and round.",
            standard="The first set has arrived whole and is entered: 1,500 bookings are safe. The second set leaves at the same moment.",
            expert="Set 1 committed at R2, set 2 in transmit.")),
        _step("The far book is always a little old", "second 45", 45, dict(
            novice="Two boxes are in the book, the third leaves. The far book is fifteen seconds behind now, and will be nearly thirty just before the next box is in. It never "
                   "gets fresher than that, and nobody at the counter notices.",
            standard="3,000 bookings are safe and the third set leaves. The far book swings between 15 and 30 seconds behind, which is one to two cycles.",
            expert="Lag oscillates between one and two cycles.")),
        _step("The first building burns", "second 50", FIRE_AT_S, dict(
            novice="Five seconds later the bank's building burns down. A third of the third box has arrived. The rest of it was on the road, and the "
                   "newest five seconds had not even left. At the far side lie 500 bookings, newer than anything in the book.",
            standard="The first site is lost at second 50. Of the third set 500 bookings have arrived and 1,000 have not, and 500 more were still being collected. "
                     "What the far side holds is newer than its book, and incomplete.",
            expert="R1 lost at t = 50: set 3 one third received, 500 writes in capture."), fire="burning", hold=4),
        _step("The part that came is thrown away", "a few minutes later", FIRE_AT_S, dict(
            novice="The far side throws those 500 away. In a box that is not complete, money may have reached one account without having left the other, and nobody can tell "
                   "where. The book stays at the last whole box: twenty seconds old, and right to the cent.",
            standard="The partial set is discarded, although it is newer. In part of a set a sum may have been added to one account and not yet taken from the "
                     "other. The far copy stays at the last whole set: 3,000 bookings that belong together.",
            expert="Partial receive set discarded. R2 stays dependent-write consistent at set 2."), fire="over", hold=5),
        _step("The far building opens", "an hour later", FIRE_AT_S, dict(
            novice="The bank goes on working from the second building, with the old book. Two thousand people hold a receipt for a booking it no longer knows. That is the "
                   "price of the distance, and somebody has to find them.",
            standard="Work goes on from the far site. 2,000 bookings that were confirmed to customers are missing: 500 thrown away, 1,000 on the road and 500 never sent. "
                     "With a line that keeps up, the loss is never more than two cycles, here 30 seconds.",
            expert="R2 read/write. 2,000 acknowledged writes lost, 20 s; ceiling 30 s."), fire="open", hold=4),
    ])


def _answer(cycle: int, share: float, t: int):
    now = state(t, cycle, cycle / share)
    safe, part = round(now["safe"] * PER_SECOND), round(now["part"] * PER_SECOND)
    made = t * PER_SECOND
    lost = made - safe
    behind = round(lost / PER_SECOND)
    result = ledger("Bookings made before the fire", "bookings", [("Safe at the far site", safe), ("Arrived in part, and thrown away", part),
                                                                ("Never arrived", made - safe - part)], "All made before the fire", "arithmetic")
    if share < 1 and behind >= 2 * cycle:
        return result, f"{lost:,} bookings are lost, {behind} seconds' worth. The line is too thin, so finished sets wait in a queue and the loss grows with time.", "warn"
    return result, f"{lost:,} bookings are lost, {behind} seconds' worth. Two cycles would be {2 * cycle} seconds.", "good" if behind < 30 else "on"


WHAT_IF = what_if(
    "Choose the cycle, the line and the moment",
    L(novice="Choose how long a box stays open, how much of the traffic the line can carry, and when the fire breaks out. With a good line it hardly matters when the fire "
             "comes. Look at what happens with a line that is too thin.",
      standard="Set the cycle, the line and the time of the loss. While the line keeps up, never more than two cycles are lost, however long it has been running. On a "
               "thin line the loss grows with every minute.",
      expert="Loss bounded by two cycles while transmit keeps pace; unbounded queue otherwise."),
    [("cycle", "A set is collected for", [("15 seconds", 15), ("30 seconds", 30), ("60 seconds", 60)], 0),
     ("line", "The line carries", [("all that is booked", 1.0), ("three quarters of it", 0.75), ("half of it", 0.5)], 0),
     ("moment", "The fire comes after", [("50 seconds", 50), ("2 minutes 10", 130), ("5 minutes 10", 310), ("10 minutes 10", 610)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Made, and still on its way",
    second="The other way to do it",
    good="Safe at the far site",
    warn="Burned, lost or thrown away",
    ledger={"Safe at the far site": "good", "Made, and not safe there": "on", "Not made yet": "rest", "Arrived in part, and thrown away": "warn", "Never arrived": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
