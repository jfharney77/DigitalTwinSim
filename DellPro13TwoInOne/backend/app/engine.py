"""Five years of a laptop whose memory was chosen on the first day.

The ledger splits 32 GB into what the programs want and find in memory, what they want
and are sent to the drive for, what was bought and is spare, and what was never bought
and isn't missed. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import LAPTOP_PRICE, LARGEST, MARKET_GROWTH, NEED, SIZES, TALLY, YEARS
from .leveling import L

ACT_PHASE = "years"
ACT_TITLE = "Keep the laptop for five years, and watch the memory fill"
INTRO = L(
    novice="A laptop's memory is where it keeps what it is working on. In this thin laptop the memory is soldered down, so what you order is what you have for good. Sixteen gigabytes come with it, "
           "and today they are plenty. Watch what five years do to that.",
    standard="The Dell Pro 7 13 2-in-1 has its memory soldered to the main board. The choice between 16, 32 and 64 GB is made on the order form and can't be changed later. This twin plays through five "
             "years with 16.",
    expert="Soldered LPDDR5X: capacity is a purchase-time forecast. 16 GB against a rising working set over five years.")


def split(need: float, bought: float, total: float) -> tuple[float, float, float, float]:
    """GB found in memory, sent to the drive, bought and spare, and neither bought nor missed."""
    inside = min(need, bought)
    return round(inside, 1), round(need - inside, 1), round(bought - inside, 1), round(total - max(need, bought), 1)


def _gb(x: float) -> str:
    return f"{x:.1f}".rstrip("0").rstrip(".") + " GB"


def book(need: float, bought: float, total: float = TALLY):
    inside, drive, spare, rest = split(need, bought, total)
    return ledger("What the programs want", "GB", [("Wanted, and in memory", inside), ("Wanted, and sent to the drive", drive), ("Bought, and still spare", spare), ("Not bought, and not missed", rest)],
                  f"Counted up to {total:.0f} GB", "illustrative")


def _calendar(year: int, bought: int) -> list:
    """Five leaves. The years already lived through show what was wanted; the rest are blank."""
    out = []
    for y in YEARS:
        if y > year:
            out.append(look(f"year-{y}", "not yet", tone="off"))
        else:
            out.append(look(f"year-{y}", _gb(NEED[y]), tone="warn" if NEED[y] > bought else "good", fill=NEED[y] / TALLY))
    return out


def _step(label: str, when: str, prose: dict[str, str], year: int, bought: int, helps: str, helps_tone: str, *, opened: bool = False, lit=(), hold: int = 3) -> dict:
    need = NEED[year]
    inside, drive, *_ = split(need, bought, TALLY)
    short = drive > 0
    looks = [
        *_calendar(year, bought),
        look("memory", f"{bought} GB, no screws" if opened else f"{bought} GB, all in use" if inside == bought else f"{bought} GB, {bought - inside:.0f} spare", tone="warn" if opened or short else "on",
             cells=[("on", int(inside)), ("good", int(bought - inside)), ("off", TALLY - bought)]),
        look("drive", f"{drive:.0f} GB parked" if short else "files only", tone="warn" if short else "second", cells=[("warn", int(drive)), ("second", 8 - int(drive))]),
        look("processor", "waits" if short else "works", tone="warn" if short else "on"),
        look("usb", "screwed on" if opened else "", tone="good" if opened else "second"),
        *[look(f"order-{n}", "chosen" if n == bought else f"+${SIZES[n]:,}" if SIZES[n] else "included", tone="on" if n == bought else "off") for n in SIZES],
        look("technician", "case open" if opened else "not called", tone="second" if opened else "off"),
        look("way-out", helps, tone=helps_tone),
    ]
    lines = [line("memory", "processor", weight=0.6)]
    if short:
        lines.append(line("drive", "memory", tone="warn", weight=0.5))
    if opened:
        lines += [line("technician", "usb", tone="good"), line("technician", "memory", tone="warn", weight=0.7, moving=False), line("technician", "drive", tone="good")]
    return step(L, ACT_PHASE, label, prose, when=when, looks=looks, lines=lines, hold=hold, book=book(need, bought),
                lit=[f"year-{year}", "memory", "processor", "drive", f"order-{bought}", "way-out", *(["technician", "usb"] if opened else []), *lit],
                readouts=[readout("the programs want", _gb(need)), readout("the laptop has", f"{bought} GB")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One line on the order form", dict(
            novice="Someone is ordering a thin laptop whose lid folds all the way round. On the form is a line about memory. Sixteen gigabytes are included. Thirty-two cost 540 dollars more. The buyer "
                   "looks at the line for a second and goes on.",
            standard="The order form offers 16 GB at no extra cost, 32 GB for $540 more and 64 GB for $1,610 more, on a laptop that starts at $2,301.",
            expert="16 GB base, +$540 for 32, +$1,610 for 64, from $2,301."),
             when="the first day", lit=[f"order-{n}" for n in SIZES], looks=[look("order-16", "included"), look("order-32", "+$540", tone="second"), look("order-64", "+$1,610", tone="second")]),
        step(L, SETUP, "What is under the cover", dict(
            novice="With the bottom cover off you can see the main board. The memory sits right beside the processor and is melted onto the board, which is quick and thin and final. The USB-C sockets at the "
                   "edge are held by screws. The drive, which keeps the files, comes out too.",
            standard="The memory is soldered to the main board next to the processor. The drive and the USB-C ports can be taken out and replaced. The memory can't.",
            expert="LPDDR5X on board. M.2 SSD and modular USB-C are serviceable."),
             when="the same day", lit=["memory", "processor", "usb", "drive"],
             looks=[look("memory", "soldered", tone="warn", cells=[("on", 16), ("off", 16)]), look("usb", "screwed on", tone="good"), look("drive", "comes out", tone="good")],
             lines=[line("memory", "processor", weight=0.6)]),
        _step("Year 1, and plenty to spare", "year 1", dict(
            novice="Each square is one gigabyte. The programs fill twelve of them, in yellow. Four are spare, in green. The dark squares are the memory that wasn't ordered. Nobody misses it.",
            standard="The programs want 12 GB and the laptop has 16. Four are spare. The dark half of the grid is the memory that wasn't bought.",
            expert="12 of 16 GB. No pressure."), 1, 16, "nothing needed", "good"),
        _step("Year 3, and just enough", "year 3", dict(
            novice="Programs have become larger, as they do, and people keep more of them open. All sixteen squares are yellow. It is still fast. No warning appears, and no one would think of a new laptop.",
            standard="In the story the programs now want 16 GB, and all of it is there. Nothing is slow yet, and nothing gives a warning.",
            expert="16 of 16 GB. Zero headroom, no symptoms."), 3, 16, "nothing needed", "good"),
        _step("Year 4, and four are missing", "year 4", dict(
            novice="The programs want twenty gigabytes, and there are sixteen. The laptop helps itself: it moves four of them to the drive and fetches them back when needed. The drive is much slower than "
                   "memory. Now and then everything stands still for a moment. Nothing in the laptop is broken.",
            standard="The programs want 20 GB. Four go to the drive and back, again and again, and the processor waits for them. Nothing is defective. There is just too little of one thing.",
            expert="20 GB on 16: 4 GB paged. Latency spikes, no fault."), 4, 16, f"${LAPTOP_PRICE:,}, a new one", "warn"),
        _step("The case is open, and there is nothing to add", "year 5", dict(
            novice="It is eight gigabytes now, so a technician opens the laptop to put in more memory. There is no socket for it and no screw. The memory is part of the board. The USB-C sockets could be "
                   "changed in the same sitting, and the drive too. What is short can't be.",
            standard="Eight GB are missing, and a technician opens the case to add memory. There is no socket. The ports and the drive could be changed on the spot. The memory is part of the board.",
            expert="24 GB on 16, 8 paged. No SODIMM, no LPCAMM2: soldered."), 5, 16, f"${LAPTOP_PRICE:,}, a new one", "warn", opened=True, hold=5),
        _step("The same year, ordered with 32", "year 5, another laptop", dict(
            novice="On the next desk is the same laptop, ordered with 32 gigabytes. It is as old, and it runs like on the first day. Its owner paid 540 dollars more, five years ago. That was a bet. If the "
                   "programs hadn't grown, the money would have bought nothing. Microsoft itself says that eight gigabytes are enough for many people.",
            standard="The same laptop with 32 GB has everything in memory and 8 to spare. It cost $540 on the first day. That pays only if the need really grows, and nobody can promise it: Microsoft "
                     "wrote in November 2026 that 8 GB suit many people.",
            expert="24 of 32 GB, nothing paged. $540 up front; break-even at a 23.5% chance of early replacement."), 5, 32, "$540, in year 1", "good", hold=4),
    ])


def needs(first: float, growth: str) -> dict[int, float]:
    """What the programs want in each year, from a first year and a way of growing."""
    if growth == "none":
        return {y: first for y in YEARS}
    if growth == "market":
        return {y: round(first * (1 + MARKET_GROWTH) ** (y - 1), 1) for y in YEARS}
    return {y: round(first * NEED[y] / NEED[1], 1) for y in YEARS}


def short_from(bought: float, wanted: dict[int, float]) -> int | None:
    """The first year in which the memory isn't enough."""
    return next((y for y in YEARS if wanted[y] > bought), None)


def _answer(bought: int, first: int, growth: str):
    wanted = needs(first, growth)
    year = short_from(bought, wanted)
    # Counted like the story, up to 32 GB, unless more is wanted or bought.
    made = book(wanted[5], bought, TALLY if max(wanted[5], bought) <= TALLY else LARGEST)
    paid = f"for ${SIZES[bought]:,} more on the first day" if SIZES[bought] else "at no extra cost"
    if year:
        return made, f"Too little from year {year} on. In year 5 the programs want {_gb(wanted[5])}, and {_gb(wanted[5] - bought)} of that go to the drive.", "warn"
    smaller = [n for n in SIZES if n < bought and short_from(n, wanted) is None]
    if smaller:
        return made, f"Enough for five years, {paid}. {smaller[0]} GB would have been enough too, so {_dollars(SIZES[bought] - SIZES[smaller[0]])} were spent for nothing.", "second"
    return made, f"Enough for five years, {paid}, and no smaller size would have done.", "good"


def _dollars(n: int) -> str:
    return f"{n:,} dollars"


WHAT_IF = what_if(
    "Fill in the order form",
    L(novice="Choose the memory you order, what your programs want in the first year, and how fast that grows. The bars show year 5. Look for the smallest size that lasts.",
      standard="Choose the memory, the need in year 1 and its growth. The ledger shows year 5. The market figure is TrendForce's 12% a year for laptops sold.",
      expert="Capacity against a five-year working-set forecast."),
    [("bought", "Memory you order", [(f"{n} GB", n) for n in SIZES], 0),
     ("first", "Wanted in year 1", [(f"{n} GB", n) for n in (6, 8, 12, 16, 24)], 2),
     ("growth", "How the need grows", [("Not at all", "none"), ("12% a year, like the market", "market"), ("As in the story", "story")], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="In memory, and at work",
    second="What can still be changed",
    good="Enough, or bought and still spare",
    warn="Too little memory, and what that costs",
    off="Not bought, or not yet",
    ledger={"Wanted, and in memory": "on", "Wanted, and sent to the drive": "warn", "Bought, and still spare": "good", "Not bought, and not missed": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
