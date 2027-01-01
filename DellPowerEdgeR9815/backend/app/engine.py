"""Sixteen slots, two kinds of module: how long one pass over the work takes with each.

The ledger splits the job's data into what is in memory and what stays on the
drives. The seconds are size divided by speed and nothing else.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import (BIG_GB, BIG_MTS, BYTES_PER_TRANSFER, DATA_TB, DRIVES_GBPS, FAST_GB, FAST_MTS, FAST_SMALL_GB, OFTEN_TB, SLOTS)
from .leveling import L

ACT_PHASE = "choose"
ACT_TITLE = "Fill sixteen slots, and time one pass over the work"
INTRO = L(
    novice="A server keeps the data it is working on in memory, because memory is far quicker than the drives where data is stored. This server has sixteen slots for "
           "memory modules, and two kinds of module fit. One kind is big and one kind is fast. Watch how long the same work takes with each. The fast kind is "
           "quicker while the work fits into it. When the work doesn't fit, it is much slower.",
    standard="The R9815 has one processor and sixteen memory slots. They take 4 TB of ordinary modules, or 2 TB of modules that are 1.6 times as fast, and never "
             "both. Which one is quicker depends on whether the work fits into 2 TB.",
    expert="16 × 1DPC: 4 TB RDIMM-8000 or 2 TB MRDIMM-12800, no mixing. Crossover sits just above a 2 TB working set.")

#: Each cell of the data strip on the map.
CELL_TB = 0.25


def capacity_tb(module_gb: int) -> float:
    return SLOTS * module_gb / 1024


def peak_gbps(mts: int) -> float:
    return SLOTS * BYTES_PER_TRANSFER * mts / 1000


def in_memory(data_tb: float, capacity: float) -> float:
    return min(data_tb, capacity)


def pass_seconds(work_tb: float, capacity: float, gbps: float, drives_gbps: float = DRIVES_GBPS) -> float:
    """Seconds to read the work once: what fits comes from memory, the rest from the drives."""
    inside = in_memory(work_tb, capacity)
    return inside * 1000 / gbps + (work_tb - inside) * 1000 / drives_gbps


def crossover_tb(drives_gbps: float = DRIVES_GBPS) -> float:
    """The size of work at which the big modules catch up with the fast ones."""
    cap, fast, big = capacity_tb(FAST_GB), peak_gbps(FAST_MTS), peak_gbps(BIG_MTS)
    # cap/fast + (w - cap)/drives = w/big
    return (cap / drives_gbps - cap / fast) / (1 / drives_gbps - 1 / big)


def book(data_tb: float, capacity: float):
    held = in_memory(data_tb, capacity)
    return ledger("Where the job's data is", "TB", [("In memory", held), ("Left on the drives", round(data_tb - held, 4))], "All the job's data", "illustrative")


def _tb(v: float) -> str:
    return f"{v:g} TB"


def _bank(kind: str) -> tuple[str, str, int, int]:
    """Tone, reading, GB and speed of a kind of module."""
    return ("on", f"8 × {BIG_GB} GB", BIG_GB, BIG_MTS) if kind == "big" else ("second", f"8 × {FAST_GB} GB", FAST_GB, FAST_MTS)


def _step(label: str, when: str, kind: str, work_tb: float, prose: dict[str, str], hold: int = 3) -> dict:
    tone, reading, gb, mts = _bank(kind)
    cap, gbps = capacity_tb(gb), peak_gbps(mts)
    seconds = pass_seconds(work_tb, cap, gbps)
    held = in_memory(DATA_TB, cap)
    needed_in, needed_out = in_memory(work_tb, cap), work_tb - in_memory(work_tb, cap)
    cells = [("good", needed_in), ("off", held - needed_in), ("warn", needed_out), ("off", DATA_TB - held - needed_out)]
    waits = needed_out > 0
    away = f"{_tb(held)} in memory, {_tb(DATA_TB - held)} on drives" if DATA_TB > held else "all in memory"
    if work_tb < DATA_TB:
        away = f"{_tb(work_tb)} in use, all in memory"
    looks = [
        look("slots-a", reading, tone=tone, cells=[(tone, 8)]), look("slots-b", reading, tone=tone, cells=[(tone, 8)]),
        look("processor", "waits" if waits else f"{gbps:,.0f} GB/s", tone="warn" if waits else tone),
        look("job-data", away, tone="warn" if waits else "good", cells=[(t, round(v / CELL_TB)) for t, v in cells]),
        look("pass-clock", f"{seconds:.1f} s", tone="warn" if waits else "good", fill=min(1.0, seconds / 12)),
        look("drives", f"{DRIVES_GBPS} GB/s" if waits else "idle", tone="warn" if waits else "off", cells=[("warn", 16)] if waits else []),
    ]
    lines = [line("slots-a", "processor", tone=tone, weight=gbps / 2000), line("slots-b", "processor", tone=tone, weight=gbps / 2000)]
    if waits:
        lines.append(line("drives", "processor", tone="warn", weight=0.12, label=_tb(needed_out)))
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, looks=looks, lines=lines, book=book(DATA_TB, cap),
                lit=["slots-a", "slots-b", "processor", "job-data", "pass-clock", *(["drives"] if waits else [])],
                readouts=[readout("one pass over the work", f"{seconds:.1f} s"), readout("memory fitted", _tb(cap)), readout("memory speed at best", f"{gbps:,.0f} GB/s")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One processor in the middle", dict(
            novice="This is a server seen from above with its lid off. The drives are at the front, on the left. Fans pull air across the machine. In the middle sits one "
                   "large processor, which does all the work.",
            standard="A 2U server from above, front on the left. One processor with up to 256 cores does all the work. The drives in front hold the data for good.",
            expert="2U, one EPYC 9006 up to 256 cores, E3.S front."),
             when="power on", lit=["processor", "drives", "fans-a", "fans-b", "supply-1", "supply-2"],
             looks=[look("processor", "up to 256 cores"), look("drives", "up to 16", cells=[("on", 16)])]),
        step(L, SETUP, "Sixteen slots, and no spare ones", dict(
            novice="Eight memory slots stand on each side of the processor. Every slot has a road of its own to the processor, and there are no other slots. All sixteen "
                   "must hold exactly the same module, so the kind is chosen once for the whole machine.",
            standard="Sixteen slots, each on a memory channel of its own. Dell's manual says that all of them must hold the exact same module. So the machine has one "
                     "kind of memory, and there is no empty slot to add to later.",
            expert="16 channels, 1DPC, identical DIMMs only."),
             when="lid off", lit=["slots-a", "slots-b", "processor"],
             looks=[look("slots-a", "8 slots"), look("slots-b", "8 slots")],
             lines=[line("slots-a", "processor", moving=False), line("slots-b", "processor", moving=False)]),
        step(L, SETUP, "The job: three terabytes", dict(
            novice="Here is the work. A program has 3 terabytes of data, and it reads all of it from beginning to end, over and over. A terabyte is a thousand "
                   "gigabytes. The strip at the bottom shows the data in quarters of a terabyte. For now it is all on the drives.",
            standard="The job has 3 TB of data and reads all of it again and again. The strip shows it in quarters of a terabyte. How long one full pass takes "
                     "will be the measure.",
            expert="3 TB dataset, full sequential scans. Metric: seconds a pass."),
             when="the order form", lit=["job-data", "drives", "pass-clock"],
             looks=[look("job-data", "3 TB, all on the drives", tone="off", cells=[("off", round(DATA_TB / CELL_TB))]),
                    look("drives", "holds it all", tone="good", cells=[("good", 16)]), look("pass-clock", "not yet", tone="off", fill=0)]),
        _step("Sixteen big modules", "first order", "big", DATA_TB, dict(
            novice="The buyer takes the big kind, 256 gigabytes in every slot. That is 4 terabytes, so all the data fits, with room to spare. The program reads "
                   "everything from memory. One pass takes 2.9 seconds, and the drives have nothing to do.",
            standard="16 × 256 GB is 4 TB, and all 3 TB of the data fits. Memory delivers up to 1,024 GB/s, so one pass takes 2.9 seconds.",
            expert="4 TB RDIMM-8000, 1,024 GB/s peak: 3 TB in 2.9 s.")),
        _step("Sixteen fast modules, same job", "second order", "fast", DATA_TB, dict(
            novice="Now the fast kind, 128 gigabytes in every slot. The memory is 1.6 times as fast, and there is half as much. One terabyte of the data stays outside, "
                   "in orange, and has to be fetched from the drives on every pass. The drives are sixteen times slower than this memory. One pass now takes 11.2 "
                   "seconds. Ten of them are spent waiting for the drives.",
            standard="16 × 128 GB is 2 TB at up to 1,638 GB/s. The first 2 TB take 1.2 seconds. The third is fetched from the drives at 100 GB/s and takes 10 more. "
                     "One pass is 11.2 seconds, almost four times as long as with the slower modules.",
            expert="2 TB MRDIMM-12800: 1.2 s + 1 TB at 100 GB/s = 11.2 s, 3.8× worse."), hold=5),
        _step("Another job, on the fast ones", "third order", "fast", OFTEN_TB, dict(
            novice="Take a different program with the same 3 terabytes. It works on half of its data all day and looks at the rest once a night. The busy half fits into "
                   "the fast memory. One pass over it takes 0.9 seconds. The grey squares are data that nobody is asking for.",
            standard="Another program with the same 3 TB, which reads only 1.5 TB of it again and again and the rest once a day. The busy half fits, and one pass "
                     "takes 0.9 seconds.",
            expert="1.5 TB working set on MRDIMM: 0.9 s.")),
        _step("That job on the big ones", "fourth order", "big", OFTEN_TB, dict(
            novice="The same half day's work on the big, slower modules. Everything fits here too, and one pass takes 1.5 seconds. For this program the fast modules "
                   "are the better buy, and the extra room in the big ones stands unused.",
            standard="The same 1.5 TB from the big modules takes 1.5 seconds. Here the fast ones win by the whole difference in speed, 1.6 times.",
            expert="1.5 TB working set on RDIMM: 1.5 s, 1.6× slower.")),
        step(L, ACT_PHASE, "Changing your mind", dict(
            novice="A year later the program has grown, and the buyer wants the other kind. No slot is free and the kinds can't be mixed. So all sixteen modules come "
                   "out, the server stands still, and sixteen new ones are bought. None of the old ones can go back in.",
            standard="The buyer wants the other kind after all. There is no empty slot and no mixing, so all sixteen modules come out and not one is used "
                     "again in this server. That is the price of a wrong guess about how much data the work touches.",
            expert="Switching kinds is a full 16-DIMM replacement; nothing carries over."),
             when="a year later", hold=4, lit=["slots-a", "slots-b", "job-data"], book=book(DATA_TB, 0.0),
             looks=[look("slots-a", "8 taken out", tone="warn", cells=[("off", 8)]), look("slots-b", "8 taken out", tone="warn", cells=[("off", 8)]),
                    look("processor", "off", tone="off"), look("job-data", "3 TB, all on the drives", tone="off", cells=[("off", round(DATA_TB / CELL_TB))]),
                    look("pass-clock", "no pass", tone="off", fill=0), look("drives", "holds it all", tone="good", cells=[("good", 16)])],
             readouts=[readout("modules used again", f"0 of {SLOTS}")]),
    ])


def _answer(work_tb: float, module: tuple[int, int], drives_gbps: int):
    gb, mts = module
    cap = capacity_tb(gb)
    seconds = pass_seconds(work_tb, cap, peak_gbps(mts), drives_gbps)
    big = pass_seconds(work_tb, capacity_tb(BIG_GB), peak_gbps(BIG_MTS), drives_gbps)
    outside = work_tb - in_memory(work_tb, cap)
    said = f"One pass takes {seconds:.2f} seconds"
    said += f", and {outside * 1000 / drives_gbps:.2f} of them are spent waiting for the drives." if outside else ", all of it from memory."
    if gb == BIG_GB:
        fast = pass_seconds(work_tb, capacity_tb(FAST_GB), peak_gbps(FAST_MTS), drives_gbps)
        other, name = fast, "2 TB of fast modules"
    else:
        other, name = big, "4 TB of big modules"
    said += f" With {name} it would be {other:.2f}."
    return book(work_tb, cap), said, "good" if seconds <= other else "warn"


WHAT_IF = what_if(
    "Choose for your own work",
    L(novice="Choose how much data the work reads again and again, which modules are in the sixteen slots, and how fast the drives are. Look for the amount of work "
             "at which the big modules begin to win.",
      standard="Choose how much data the work keeps reading, the modules, and the speed of the drives. With drives of 100 GB/s the big modules start to win just "
               "above 2 TB, at about 2.08.",
      expert="Working set, DIMM, drive bandwidth. At 100 GB/s the crossover is 2.08 TB."),
    [("work", "Data read again and again", [(_tb(v), v) for v in (1.0, 1.5, 2.0, 2.05, 2.1, 2.5, 3.0, 4.0)], 6),
     ("modules", "Sixteen modules of", [("256 GB, big: 4 TB", (BIG_GB, BIG_MTS)), ("128 GB, big kind: 2 TB", (128, BIG_MTS)),
                                        ("128 GB, fast: 2 TB", (FAST_GB, FAST_MTS)), ("64 GB, fast: 1 TB", (FAST_SMALL_GB, FAST_MTS))], 2),
     ("drives", "Drives together give", [(f"{v} GB/s", v) for v in (50, 100, 200)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The big modules",
    second="The fast modules",
    good="In memory, or drives that hold it all",
    warn="Waiting, on the drives or taken out",
    ledger={"In memory": "good", "Left on the drives": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
