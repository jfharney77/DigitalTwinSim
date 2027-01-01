"""One database on four processors, and what each eight cores added.

The ledger splits the 32-core's result into the part that was reached and the
part that was not, in percent. Every figure for orders is one of the eight in
the report; nothing in between is made up.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BLOCK, CPUS, IN_MEMORY, MOST_CORES, ON_DRIVES
from .leveling import L

ACT_PHASE = "cores"
ACT_TITLE = "Eight cores more each time, and what they add"
INTRO = L(
    novice="A processor is made of cores, and each core can work on something of its own. More cores cost more, so it is tempting to think that they bring just as much more work. "
           "Here one server ran one database on four processors, and somebody counted. Watch what each extra eight cores add.",
    standard="One server, one database and four processors with 8, 16, 24 and 32 cores. Up to 24 cores, each step is worth having. The last eight cores are a quarter of the "
             "total and bring a tenth of the work, unless the data lives on the drives.",
    expert="R4715, MariaDB TPC-C: 24 of 32 cores reach 89.7% CPU-bound, 81.4% I/O-bound.")

SIZES = tuple(CPUS)


def orders(cores: int, on_drives: bool = False) -> int:
    return (ON_DRIVES if on_drives else IN_MEMORY)[cores]


def reached(cores: int, on_drives: bool = False) -> float:
    """Percent of what the 32-core does on the same work."""
    return round(100 * orders(cores, on_drives) / orders(MOST_CORES, on_drives), 1)


def added(cores: int, on_drives: bool = False) -> int:
    """Orders a minute that the last eight cores of this processor brought."""
    return orders(cores, on_drives) - (orders(cores - BLOCK, on_drives) if cores > BLOCK else 0)


def book(cores: int, on_drives: bool = False):
    r = reached(cores, on_drives)
    return ledger("Of the work the 32-core does", "%", [("Reached", r), ("Not reached", round(100 - r, 1))], "What the 32-core does", "arithmetic")


def _k(n: int) -> str:
    return f"+{round(n, -3):,}"


def _step(label: str, when: str, cores: int, on_drives: bool, prose: dict[str, str], hold: int = 3) -> dict:
    fitted = cores // BLOCK
    _, watts, cache = CPUS[cores]
    weak = cores == MOST_CORES and not on_drives
    looks = [look(f"cores-{i + 1}", _k(added((i + 1) * BLOCK, on_drives)) if i < fitted else "not there",
                  tone="off" if i >= fitted else "warn" if weak and i == fitted - 1 else "on",
                  cells=[("off" if i >= fitted else "warn" if weak and i == fitted - 1 else "on", BLOCK)]) for i in range(4)]
    looks += [look("cache", f"{cache} MB", tone="second", fill=cache / 128),
              look("result", f"{orders(cores, on_drives) / 1e6:.2f} million", tone="on", fill=reached(cores, on_drives) / 100),
              look("drives", "busy" if on_drives else "calm", tone="second" if on_drives else "off", cells=[("second", 8)] if on_drives else []),
              *([] if on_drives else [look("memory-1", tone="second"), look("memory-2", tone="second")])]
    lines = [line("cache", "result", tone="on", weight=reached(cores, on_drives) / 100)]
    if on_drives:
        lines.append(line("drives", "cores-1", tone="second", weight=0.8))
    lit = [*(f"cores-{i + 1}" for i in range(fitted)), "cache", "result", *(["drives"] if on_drives else ["memory-1", "memory-2"])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(cores, on_drives),
                readouts=[readout("orders a minute", f"{orders(cores, on_drives):,}"), readout("added by the last eight cores", f"{added(cores, on_drives):,}"),
                          readout("processor", f"{CPUS[cores][0]}, {watts} W")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A small server with one processor", dict(
            novice="The server is switched on. It is a flat box, as tall as one shelf of a rack. Drives are at the front, fans behind them, and one processor sits in the middle with its "
                   "memory on both sides. Many servers have two processors, and this one doesn't.",
            standard="Two supplies and eight fans start. The R4715 is 1U high and has one socket, between two banks of memory slots.",
            expert="1U, 1S EPYC 9005, 24 DIMM slots, 1+1 PSUs, eight fan modules."),
             when="power on", lit=["psu-1", "psu-2", "fans-1", "fans-2", "memory-1", "memory-2"]),
        step(L, SETUP, "Four processors to choose from", dict(
            novice="Four processors fit this server. They have 8, 16, 24 or 32 cores, and each core can work on something of its own. In the picture the cores come in blocks of eight. "
                   "Beside them is the cache, a very fast store on the processor for whatever it needs again and again.",
            standard="Four processors fit: 8, 16, 24 or 32 cores, drawn as blocks of eight. The two smaller ones have 64 MB of cache and the two larger ones 128. A reviewer runs the same database on "
                     "all four and changes nothing else.",
            expert="EPYC 9015, 9135, 9255, 9335. L3 64, 64, 128, 128 MB. Same MariaDB rig throughout."),
             when="before the test", lit=["processor", "cores-1", "cores-2", "cores-3", "cores-4", "cache"],
             looks=[*(look(f"cores-{i + 1}", tone="on", cells=[("on", BLOCK)]) for i in range(4)), look("cache", "64 or 128 MB", tone="second", fill=0.5)]),
        _step("Eight cores", "first test", 8, False, dict(
            novice="First the smallest processor. The test plays a shop, and it counts how many new orders the database can take in one minute. With eight cores it takes about 481,000. "
                   "The yellow bar on the right shows how far that is from what the largest processor will manage.",
            standard="Eight cores take 480,818 new orders a minute, with the data mostly in memory. That is 42% of what 32 cores will do.",
            expert="8c: 480,818 NOPM, 42.4%.")),
        _step("Sixteen cores", "second test", 16, False, dict(
            novice="Now sixteen cores. That is twice as many, but not twice the work: the second eight add about 257,000 orders to the 481,000 of the first.",
            standard="Sixteen cores take 737,445. Twice the cores bring about one and a half times the work: the second eight add 256,627 orders to the first eight's 480,818.",
            expert="16c: 737,445 NOPM, 1.53× on 2× cores.")),
        _step("Twenty-four cores, and twice the cache", "third test", 24, False, dict(
            novice="The third eight cores add about 280,000 orders, more than the second eight did. Something else changed at this step: the blue cache is now twice as large. That is probably why, "
                   "though the report doesn't say so.",
            standard="Twenty-four cores take 1,017,429. This step adds 279,984 orders and the one before added 256,627, so it gains more and not less. The cache doubles here, from 64 to 128 MB, and "
                     "that is the likely reason. The report does not name one.",
            expert="24c: 1,017,429 NOPM, 89.7%. +280k beats the previous +257k; L3 doubles, causality inferred."), hold=4),
        _step("The last eight cores", "fourth test", 32, False, dict(
            novice="Now the largest processor. The last eight cores are drawn in orange, because they add only about 116,000 orders. That is less than half of what any other eight brought. A third "
                   "more cores have given about a ninth more work.",
            standard="Thirty-two cores take 1,133,714. The last eight are a quarter of the cores and bring a tenth of the work: 116,285 orders, against 279,984 for the eight before them.",
            expert="32c: 1,133,714 NOPM. Last 8 cores: +11.4% on +33% cores."), hold=5),
        _step("The data moves to the drives", "fifth test", 24, True, dict(
            novice="So is the 24-core always the one to buy? Now the same database works mostly from its drives and not from memory. Everything is slower, because drives are slower than memory. "
                   "And 24 cores now reach only 81% of what 32 would. The bar on the right is measured against the 32-core on this same work.",
            standard="The second kind of test leans on the drives. Twenty-four cores take 740,574 orders, and 32 would take 910,321. The 24-core now reaches 81% and not 90. The bar is measured against this "
                     "second result.",
            expert="I/O profile: 24c 740,574 of 910,321 NOPM, 81.4%."), hold=4),
        _step("The last eight cores, once more", "sixth test", 32, True, dict(
            novice="Put the last eight cores back in. This time they add about 170,000 orders, more than when the data was in memory, although the total is smaller. So the answer depends on "
                   "the database: ask first where its data lives.",
            standard="Here the last eight cores add 169,747 orders, 19% of the total and no longer 10. With a database that waits for its drives, the largest processor earns its place.",
            expert="I/O profile: 32c adds 169,747 NOPM, 18.6% of the total against 10.3% CPU-bound."), hold=4),
    ])


def smallest_for(need: int, on_drives: bool) -> int | None:
    """The smallest processor in the report that reached ``need`` orders a minute."""
    return next((c for c in SIZES if orders(c, on_drives) >= need), None)


def _answer(cores: int, on_drives: bool, need: int):
    got, right = orders(cores, on_drives), smallest_for(need, on_drives)
    if right is None:
        said, tone = f"No processor for this server reached {need:,} orders a minute in this test. The 32-core did {orders(MOST_CORES, on_drives):,}.", "off"
    elif cores < right:
        said, tone = f"Too small: {cores} cores do {got:,} orders a minute. It takes {right} cores to pass {need:,}.", "warn"
    elif cores > right:
        said, tone = f"More than needed: {cores} cores do {got:,} orders a minute, and {right} would have passed {need:,} as well.", "second"
    else:
        said, tone = f"This is the smallest that does it: {cores} cores do {got:,} orders a minute.", "good"
    return book(cores, on_drives), said, tone


WHAT_IF = what_if(
    "Pick the processor for your shop",
    L(novice="Say how many orders a minute you need and where the data mostly is. Then look for the smallest processor that is enough. Try 1,000,000 with the data in memory, and then on the drives.",
      standard="Choose a need, a kind of work and a processor. At 900,000 orders a minute, 24 cores are enough with the data in memory, and with the data on the drives it takes all 32.",
      expert="Sizing against the eight measured points; no interpolation."),
    [("cores", "Cores", [(str(c), c) for c in SIZES], 3),
     ("work", "Where the data mostly is", [("in memory", False), ("on the drives", True)], 0),
     ("need", "Orders a minute you need", [(f"{n:,}", n) for n in (250_000, 450_000, 700_000, 900_000, 1_000_000, 1_100_000)], 3)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Cores, and the work they do",
    second="Cache, memory and drives",
    warn="The last eight cores, which bring little",
    ledger={"Reached": "on", "Not reached": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
