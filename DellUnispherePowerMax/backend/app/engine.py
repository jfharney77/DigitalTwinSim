"""An array that can do 400 thousand requests a second, and who gets them.

Without ranks a full array gives everybody the same share of what they ask.
With ranks the lowest rank gives way first, down to a fifth of what it asks:
that is where Dell's longest pause, five times its aim, leaves it.
The ledger splits the 400 into the three groups and what is unused.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import (AIM_MS, ARCHIVE, ARCHIVE_COPYING, ARRAY_KIOPS, BOOKINGS, BOOKINGS_PAYDAY, LONGEST_PAUSE, NIGHT, SHOP, WAIT_CROWDED, WAIT_NIGHT,
                    WAIT_QUIET)
from .leveling import L

ACT_PHASE = "rank"
ACT_TITLE = "Fill the array, then decide who waits"
INTRO = L(
    novice="A bank keeps everything on one big storage machine: the bookings, the web shop and the old mail. On a busy day the machine can't serve them all at once. "
           "Watch what happens to the bookings when nobody has said who comes first, and what changes when somebody has.",
    standard="Unisphere for PowerMax lets you give each group of volumes a rank from Diamond to Bronze. When Diamond comes near its limit, the array lays a pause on "
             "the lower ranks. It can't work any harder, so somebody has to wait.",
    expert="PowerMax service levels: cap reached, lower SLs get injected latency up to ~5× target; Silver and Bronze carry a floor.")


def _whole(shares: list[float]) -> list[int]:
    """Whole numbers with the same rounded sum, the largest remainders rounded up."""
    down = [int(s) for s in shares]
    left = round(sum(shares)) - sum(down)
    for i in sorted(range(len(shares)), key=lambda i: down[i] - shares[i])[:left]:
        down[i] += 1
    return down


def serve(diamond: float, silver: float, bronze: float, ranked: bool) -> tuple[int, int, int]:
    """What each group gets, in thousands of requests a second."""
    asked = [diamond, silver, bronze]
    if sum(asked) <= ARRAY_KIOPS:
        return tuple(_whole(asked))
    if not ranked:
        return tuple(_whole([a * ARRAY_KIOPS / sum(asked) for a in asked]))
    over = sum(asked) - ARRAY_KIOPS
    got = list(asked)
    for i in (2, 1):
        give = min(over, asked[i] - asked[i] / LONGEST_PAUSE)
        got[i] -= give
        over -= give
    got[0] -= over
    return tuple(_whole(got))


def answer_ms(rank: str, asked: float, got: float) -> float:
    """How long a ranked Silver or Bronze group waits: never less than its floor, longer as it gets less done."""
    return round(AIM_MS[rank] * max(1.0, asked / got), 1)


def book(got: tuple[int, int, int]):
    d, s, b = got
    return ledger("Who gets the array's work", "thousand requests a second",
                  [("Bookings, Diamond", d), ("Web shop, Silver", s), ("Old mail, Bronze", b), ("Unused", ARRAY_KIOPS - d - s - b)],
                  "What the array can do", "arithmetic")


def _step(label: str, when: str, asked: tuple[float, float, float], ranked: bool, waits: float, prose: dict[str, str], hold: int = 3) -> dict:
    got = serve(*asked, ranked)
    d, s, b = got
    unused = ARRAY_KIOPS - d - s - b
    held = ranked and b < round(asked[2])
    late = waits > AIM_MS["Diamond"]
    bronze_ms = answer_ms("Bronze", asked[2], b)
    looks = [
        look("bookings", f"wants {asked[0]}", tone="on"), look("shop", f"wants {asked[1]}", tone="second"), look("archive", f"wants {asked[2]}", tone="good"),
        look("unisphere", "ranks given" if ranked else "no ranks", tone="off"),
        look("needle", f"{waits} ms", tone="warn" if late else "on", fill=waits / (2 * AIM_MS["Diamond"])),
        look("gate-silver", f"{answer_ms('Silver', asked[1], s)} ms" if ranked else "open", tone="off",
             fill=answer_ms("Silver", asked[1], s) / (LONGEST_PAUSE * AIM_MS["Silver"]) if ranked else 0),
        look("gate-bronze", f"{bronze_ms:g} ms" if ranked else "open", tone="warn" if ranked else "off",
             fill=bronze_ms / (LONGEST_PAUSE * AIM_MS["Bronze"]) if ranked else 0),
        look("array", f"{unused} unused" if unused else "full", tone="off" if unused else "warn", cells=[("on", d), ("second", s), ("good", b), ("off", unused)]),
    ]
    lines = [line("bookings", "array", tone="on", weight=d / ARRAY_KIOPS),
             line("shop", "gate-silver", tone="second", weight=s / ARRAY_KIOPS), line("gate-silver", "array", tone="second", weight=s / ARRAY_KIOPS),
             line("archive", "gate-bronze", tone="good", weight=b / ARRAY_KIOPS), line("gate-bronze", "array", tone="good", weight=b / ARRAY_KIOPS)]
    if held:
        lines.append(line("needle", "gate-bronze", tone="warn", weight=0.2))
    lit = ["bookings", "shop", "archive", "array", "needle", *(["unisphere", "gate-silver", "gate-bronze"] if ranked else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(got),
                readouts=[readout("bookings answered after", f"{waits} ms"), readout("old mail answered after", f"{bronze_ms:g} ms" if ranked else f"{waits} ms"),
                          readout("old mail gets", f"{b} of the {asked[2]} it asks for")])


CROWDED = (BOOKINGS, SHOP, ARCHIVE_COPYING)
PAYDAY = (BOOKINGS_PAYDAY, SHOP, ARCHIVE_COPYING)


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One machine for three kinds of work", dict(
            novice="A PowerMax is a storage machine as big as a wardrobe. A bank keeps three things on it. The bookings are shown in yellow, the web shop in blue and "
                   "the old mail in green. All three send their requests to the same machine.",
            standard="One PowerMax holds three groups of volumes for a bank: the bookings, the web shop and the old mail. All of them share the same array below.",
            expert="Three storage groups on one PowerMax."),
             when="Monday, 07:00", lit=["bookings", "shop", "archive", "array"],
             looks=[look("bookings", tone="on"), look("shop", tone="second"), look("archive", tone="good")]),
        step(L, SETUP, "The array can do so much and no more", dict(
            novice="The field at the bottom is what the machine can do. Every small square stands for a thousand requests answered in one second, and there are 400 squares. "
                   "Whoever fills a square gets it, and there will never be a square number 401.",
            standard="The array in this story answers 400,000 requests a second at most. Each of the 400 squares is a thousand of them. No setting adds a square.",
            expert="Array ceiling 400k IOPS, one cell per 1k. Illustrative."),
             when="Monday, 07:30", lit=["array"], looks=[look("array", "400 thousand a second", tone="off", cells=[("off", ARRAY_KIOPS)])]),
        _step("A quiet morning", "Monday, 08:00", (BOOKINGS, SHOP, ARCHIVE), False, WAIT_QUIET, dict(
            novice="Everybody gets what they ask for, and a third of the squares stay empty. The bookings are answered in less than half a thousandth of a second. Nobody "
                   "has to think about who comes first.",
            standard="The three groups ask for 260 of the 400 and get it. The bookings wait 0.4 ms. With 140 unused, nobody asks who comes first.",
            expert="260k of 400k used, 0.4 ms. No contention.")),
        _step("A big copy starts, and nobody has a rank", "Monday, 10:00", CROWDED, False, WAIT_CROWDED, dict(
            novice="Somebody starts copying last year's mail, and the green work swells until the machine is full. Now everyone gets three quarters of what they ask. "
                   "The bookings get slower too, although nothing about them has changed. They wait three times as long as before.",
            standard="The archive asks for 333, all three together for 533, and the array has 400. Without ranks each group gets three quarters of what it asks. The "
                     "bookings drop to 90 and wait 1.2 ms, because of somebody else's copy.",
            expert="533k offered, 400k served. No SLs: everyone at 75%, OLTP at 1.2 ms. Noisy neighbour.")),
        _step("The same copy, with ranks", "Monday, 11:00", CROWDED, True, round(AIM_MS["Diamond"], 1), dict(
            novice="In Unisphere the bookings are given the rank Diamond, the shop Silver and the old mail Bronze. The machine doesn't get any faster. It makes every "
                   "green request stand at a gate for a moment. The green work shrinks, and the bookings get their squares back.",
            standard="The bookings become Diamond, the shop Silver, the archive Bronze. The needle comes near Diamond's 0.6 ms, and the array lays a pause on Bronze "
                     "until the needle stops. The archive's answers now take about 12 ms. It drops to 200, and the bookings have their 120 again.",
            expert="Diamond / Silver / Bronze set. Latency injected into Bronze, ~12 ms; Bronze 333k to 200k, Diamond whole at 0.6 ms."), hold=5),
        _step("Payday, and the pause grows", "the 30th, 09:00", PAYDAY, True, round(AIM_MS["Diamond"], 1), dict(
            novice="Salaries come in, and the bookings double. The machine is still the same size, so the green work has to give way further. Its pause is now more than "
                   "twice as long. The bookings never notice. Whoever is copying the mail does.",
            standard="The bookings ask for 240 and get them, still at 0.6 ms. The archive is down to 80, and its answers take about 30 ms. The longest pause Dell's paper "
                     "names is about 36 ms for Bronze, so there is little left to take.",
            expert="Diamond at 240k, still 0.6 ms. Bronze at 80k and ~30 ms, near the 5× ceiling of ~36 ms."), hold=4),
        _step("At night, and Bronze still waits", "the 31st, 03:00", NIGHT, True, WAIT_NIGHT, dict(
            novice="Three in the morning. More than three quarters of the machine is idle. The old mail asks for a little data and still has to stand at its gate, for "
                   "about seven thousandths of a second, with nobody in front of it. That is on purpose. Whoever pays for Bronze should not get used to Diamond.",
            standard="310 of the 400 are unused, and the archive's answers still take 7.2 ms. Silver and Bronze have a floor as well as an aim: on average they are never "
                     "answered faster, however empty the array is. In a firm where nobody pays by rank, that is time given away.",
            expert="78% idle, Bronze still at 7.2 ms: the SL floor. By design for chargeback, waste without it."), hold=4),
    ])


def _answer(diamond: int, bronze: int, ranked: bool):
    asked = (diamond, SHOP, bronze)
    got = serve(*asked, ranked)
    d, s, b = got
    full = sum(asked) > ARRAY_KIOPS
    spare = ARRAY_KIOPS - sum(got) or "nothing"
    if not ranked:
        if full:
            share = round(100 * ARRAY_KIOPS / sum(asked))
            return book(got), f"The array is full, and each group gets {share}% of what it asks for. The bookings get {d} of {diamond}.", "warn"
        return book(got), f"There is room for all, with {spare} unused, and nobody waits for anybody.", "good"
    if not full:
        return (book(got), f"There is room for all, with {spare} unused, and the old mail still waits {AIM_MS['Bronze']} ms for each answer.", "second")
    if d < diamond:
        return (book(got), f"Everybody below Diamond is at the longest pause, and it isn't enough. The bookings get {d} of {diamond}: this array is too small.", "warn")
    ms = answer_ms("Bronze", bronze, b)
    shop = "" if s == SHOP else f" The shop gives way too and gets {s} of {SHOP}."
    return book(got), f"The bookings get all {diamond}. The old mail pays for it: {b} of {bronze}, and about {min(ms, LONGEST_PAUSE * AIM_MS['Bronze']):g} ms for each answer.{shop}", "on"


WHAT_IF = what_if(
    "Fill your own array",
    L(novice="Choose how busy the bookings and the old mail are, and whether anybody has a rank. The shop always asks for 80. Look for the point where even ranks don't "
             "save the bookings.",
      standard="Numbers are thousands of requests a second, and the shop always asks for 80. Ranks protect the bookings until everybody below them is at the longest "
               "pause. After that only a larger array helps.",
      expert="Offered load against 400k, with and without SLs. Protection ends when every lower SL sits at 5×."),
    [("bookings", "The bookings ask for", [(str(n), n) for n in (60, 120, 180, 240, 300, 360)], 1),
     ("archive", "The old mail asks for", [(str(n), n) for n in (60, 140, 200, 333, 500)], 3),
     ("ranks", "Ranks", [("nobody has one", False), ("Diamond, Silver, Bronze", True)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The bookings, with the highest rank",
    second="The web shop",
    good="The old mail",
    warn="Full, too slow, or made to wait",
    off="Unused, or nothing that stands out",
    ledger={"Bookings, Diamond": "on", "Web shop, Silver": "second", "Old mail, Bronze": "good", "Unused": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
