"""299 portions of work for 20 workers, 100 of them in a single piece.

The ledger sorts the portions into done, in hand and waiting. The total is 299 on
every step, whether the big piece is cut or not.
"""

from __future__ import annotations

import math

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BIG, ORDINARY, PORTION_MB, PORTIONS, THRESHOLD_MB, TIMES_MEDIAN, WORKERS
from .leveling import L

ACT_PHASE = "job"
ACT_TITLE = "Twenty workers, two hundred pieces, and one of them is huge"
INTRO = L(
    novice="A table is too large for one computer, so twenty share it. Each takes a piece, works through it and takes the next. One piece is a hundred times as large as the "
           "others. Watch what the other nineteen do while somebody works through it.",
    standard="The Data Processing Engine cuts a job into pieces and gives them to many workers. Rows of one customer must stay together, so one busy customer makes one huge "
             "piece. The job ends when the last piece does. The cure is to notice the piece and cut it again, at a price.",
    expert="Skewed shuffle partition in a Spark sort-merge join: 199 × 64 MB plus one of 6.4 GB on 20 task slots, with and without skew-join splitting.")

#: The picture of the workers: a row each, a square for every ten seconds.
SQUARE_S, SQUARES = 10, 11


def too_big(portions: int) -> bool:
    """Spark's rule: over 5 times the middle piece and also over 256 MB. The middle piece is one portion."""
    return portions > TIMES_MEDIAN and portions * PORTION_MB > THRESHOLD_MB


def big_starts(workers: int) -> int:
    """The second at which someone opens the big piece, if the ordinary ones are handed out first."""
    return ORDINARY // workers


def lasts(workers: int, big: int, cut: bool) -> int:
    """Seconds until the last piece is done."""
    if cut and too_big(big):
        return math.ceil((ORDINARY + big) / workers)
    return max(math.ceil(ORDINARY / workers), big_starts(workers) + big)


def progress(t: int, cut: bool, workers: int = WORKERS, big: int = BIG) -> tuple[int, int, int]:
    """Portions done, in hand and waiting at second ``t``. Without the last two it is the job on this page."""
    portions = ORDINARY + big
    small = min(ORDINARY, workers * t)
    if cut and too_big(big):
        done = min(portions, workers * t)
        hand = min(workers, portions - done)
    else:
        first = big_starts(workers)
        done = small + min(big, max(0, t - first))
        hand = min(workers, ORDINARY - small + (1 if first <= t < first + big else 0))
    return done, hand, portions - done - hand


def book(done: int, hand: int, waiting: int):
    return ledger("Portions of 64 MB", "portions", [("Done", done), ("In hand", hand), ("Waiting", waiting)], "The whole job", "arithmetic")


def _rows(t: int, cut: bool) -> list[tuple[str, int]]:
    """The workers' picture at second ``t``: yellow for ordinary pieces, blue for the big one, orange for waiting."""
    begun = min(SQUARES, math.ceil(t / SQUARE_S))
    cells: list[tuple[str, int]] = []
    for worker in range(WORKERS):
        if not begun:
            break
        rest = "second" if cut or worker == WORKERS - 1 else "warn"
        # What nobody has reached yet is drawn dark, so that the next row starts at its place.
        cells += [("on", 1), (rest, begun - 1), ("off", SQUARES - begun)]
    return cells


def _step(label: str, when: str, t: int, cut: bool, prose: dict[str, str], hold: int = 3) -> dict:
    done, hand, waiting = progress(t, cut)
    small_done = min(ORDINARY, WORKERS * t)
    small_hand = min(WORKERS, ORDINARY - small_done)
    big_done, big_hand = done - small_done, hand - small_hand
    end = lasts(WORKERS, BIG, cut)
    over = t >= end
    idle = 0 if over else WORKERS - hand
    looks = [
        look("ordinary", "all done" if small_done == ORDINARY else "199 pieces", tone="good" if small_done == ORDINARY else "on",
             cells=[("good", small_done), ("on", small_hand)]),
        look("big-piece", "done" if big_done == BIG else ("cut in 100" if cut else "1 piece"), tone="good" if big_done == BIG else "second",
             cells=[("good", big_done), ("on", big_hand)]),
        look("workers", "all finished" if over else (f"{idle} wait, 1 works" if idle else "all 20 work"), tone="good" if over else ("warn" if idle else "on"),
             cells=_rows(t, cut)),
        look("check", "cut it" if cut else "switched off", tone="on" if cut else "off"),
        look("clock", f"second {t}", tone="warn" if t > 15 else "on"),
        look("finished", "open" if over else "shut", tone="good" if over else "off", fill=done / PORTIONS),
        look("other-table", "read 100 times" if cut else "read once", tone="warn" if cut else "second"),
    ]
    lines = []
    if small_hand:
        lines.append(line("ordinary", "workers", tone="on", weight=small_hand / WORKERS))
    if big_hand or (cut and not over):
        lines.append(line("big-piece", "workers", tone="second", weight=max(big_hand, 1) / WORKERS))
    if cut and not over:
        lines.append(line("other-table", "big-piece", tone="warn", weight=0.5))
    if over:
        lines.append(line("workers", "finished", tone="good", weight=0.5))
    lit = ["workers", "clock", *(["ordinary"] if small_hand else []), *(["big-piece"] if big_hand else []), *(["check", "other-table"] if cut else []), *(["finished"] if over else [])]
    paid = WORKERS * t
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(done, hand, waiting),
                readouts=[readout("Worker-seconds worked", f"{done:,}"), readout("Worker-seconds waited", f"{paid - done:,}")])


def simulate() -> list[IdeaState]:
    end, short = lasts(WORKERS, BIG, False), lasts(WORKERS, BIG, True)
    return number([
        step(L, SETUP, "A job is cut into pieces", dict(
            novice="A shop wants to put every sale next to the customer who made it. That is two tables joined into one, and they are too large for a single computer. So "
                   "the engine cuts the work into two hundred pieces. Each small square is 64 megabytes, about a second of work here.",
            standard="The job joins a table of sales to a table of customers. The engine cuts it into 200 pieces, which is Spark's usual number. Most pieces hold about 64 MB, "
                     "one square each.",
            expert="Sort-merge join, 200 shuffle partitions, 64 MB median."),
             when="02:00, the night's job", lit=["ordinary", "other-table"],
             looks=[look("ordinary", "199 pieces", cells=[("on", ORDINARY)]), look("other-table", tone="second")]),
        step(L, SETUP, "One customer, one piece", dict(
            novice="All sales of one customer have to land in the same piece, or they couldn't be matched. Most customers bought a few things. But everyone who pays cash without "
                   "a card is booked on a single account, and that account has a hundred times as many sales as any other piece.",
            standard="Rows with the same customer must stay together. Everyone who pays cash without a loyalty card is booked on one account, so that account's piece comes to 6,400 "
                     "MB: a hundred ordinary ones, drawn to the same scale.",
            expert="One hot key: a 6.4 GB partition, 100× the median."),
             when="02:01", lit=["big-piece", "workers"],
             looks=[look("ordinary", "199 pieces", cells=[("on", ORDINARY)]), look("big-piece", "1 piece", tone="second", cells=[("second", BIG)]), look("workers", "20 workers", tone="on")]),
        _step("All twenty begin", "first run, second 0", 0, False, dict(
            novice="Twenty workers, which are programs on several servers, take a piece each. When one is done it takes the next. In the big picture every worker has a row, and a "
                   "square is ten seconds.",
            standard="Twenty workers take twenty ordinary pieces. In their picture each has a row and each square is ten seconds. For this first run the engine's check for "
                     "oversized pieces is switched off, to see what happens without it.",
            expert="20 task slots, skew-join handling off.")),
        _step("Nineteen have nothing left", "first run, second 10", 10, False, dict(
            novice="After ten seconds two thirds of the work is done. A second ago the last worker opened the big piece. It is one piece, so nobody may help. The other "
                   "nineteen are finished.",
            standard="At second 9 the last ordinary pieces were handed out, and the twentieth worker opened the big one. Now 200 of 299 portions are done. The other 99 can only be "
                     "done by that one worker.",
            expert="200/299 done at t = 10. The remaining 99 sit in one task.")),
        _step("The last pile sets the time", "first run, second 60", 60, False, dict(
            novice="A minute has gone by. Orange squares are workers who wait. They are switched on and paid for, and they have nothing to do. One worker is halfway through its pile. "
                   "Twenty more workers wouldn't help. They would sit in the same row and wait.",
            standard="Nineteen workers have waited for fifty seconds, drawn in orange. One is halfway through the big piece. The job is finished when the last piece is, so more "
                     "workers bring almost nothing: forty would end at second 104 and not 109.",
            expert="Straggler. 19 idle slots; 40 slots finish at 104 s, against 109."), hold=5),
        _step("The job is finished", "first run, second 109", end, False, dict(
            novice="At last the pile is gone and the result can be used. Look at the orange. Of all the time the workers were switched on, six sevenths went by in waiting.",
            standard="The job ends at second 109. The workers were on for 2,180 worker-seconds, worked 299 and waited 1,881. That is 86% waiting.",
            expert="109 s. 2,180 slot-seconds, 299 used: 14%.")),
        _step("The same job, with the big piece cut", "second run, second 10", 10, True, dict(
            novice="The night starts again, this time with the check switched on, as it normally is. The engine measures the pieces, sees that one is far too large and cuts it into a "
                   "hundred slices. At second ten all twenty workers still have something to do.",
            standard="Now the check is on, as Spark has it by default. A piece over 5 times the middle size and over 256 MB is cut. This one passes both limits, so it becomes 100 slices, "
                     "and all 20 workers still have work.",
            expert="Skew join on (default): over 5× median and 256 MB, split to 64 MB."), hold=4),
        _step("Done in fifteen seconds, at a price", "second run, second 15", short, True, dict(
            novice="Fifteen seconds and not a hundred and nine. The price is at the lower left. Every slice has to be compared with the same customer, so that customer's rows from the "
                   "other table were fetched a hundred times and not once. And the engine's guide describes this help for one kind of work only: joining two tables.",
            standard="The job ends at second 15. In return the matching rows of the other table are read again for each of the 100 slices. That is cheap when they are few, as here. "
                     "Spark's guide describes this cure for one kind of join, and other work with a big pile may still wait.",
            expert="15 s. Cost: the build side is replicated across 100 tasks. Documented for sort-merge joins only."), hold=4),
    ])


#: The second at which the reader's own job is looked at, as on two steps of the story.
LOOK_AT_S = 10


def _answer(workers: int, big: int, cut: bool):
    end = lasts(workers, big, cut)
    worked = ORDINARY + big
    paid = workers * end
    size = f"{big * PORTION_MB:,} MB"
    if cut and too_big(big):
        said, tone = f"The piece of {size} is cut, and the job ends after {end} seconds.", "good"
    elif too_big(big):
        said, tone = f"The job ends after {end} seconds. The piece of {size} alone takes {big} of them.", "warn"
    elif cut:
        said, tone = f"Nothing is cut, because {size} doesn't pass both limits. The job ends after {end} seconds.", "good"
    else:
        said, tone = f"The largest piece is {size}, which holds nobody up for long. The job ends after {end} seconds.", "good"
    return book(*progress(LOOK_AT_S, cut, workers, big)), f"{said} Of {paid:,} worker-seconds {paid - worked:,} are spent waiting.", tone


WHAT_IF = what_if(
    "Workers, or scissors",
    L(novice="Try more workers first. Then try the scissors. The bars show the job after ten seconds. Look for the size at which a piece is large enough to be cut.",
      standard="Choose the number of workers, the size of the largest piece, and whether the engine may cut it. The ledger shows the job at second 10. More workers never get below the largest piece's own time.",
      expert="Slots against skew. Splitting starts above 5× the median and 256 MB, so 320 MB stays whole."),
    [("workers", "Workers", [(str(n), n) for n in (5, 10, 20, 40, 100)], 2),
     ("big", "The largest piece", [(f"{n * PORTION_MB:,} MB", n) for n in (1, 5, 10, 25, 100)], 4),
     ("cut", "Oversized pieces", [("left whole", False), ("cut", True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Work in hand",
    second="The big piece, and the time it takes",
    good="Done",
    warn="A worker who waits, or the price of cutting",
    off="Switched off, shut, or not reached yet",
    ledger={"Done": "good", "In hand": "on", "Waiting": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
