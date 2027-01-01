"""77 GB of work poured into two kinds of laptop: where does each gigabyte end up?

The work is a language model of 63 GB and 14 GB of Windows and programs. The
ledger says how much of the model lies in the memory kept for the graphics
part, how much in the rest, what Windows takes, and what has no room.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BIG_SHARE, CARD_GB, CARD_GBPS, CARD_LAPTOP_GB, DELIVERED_SHARE, LEAVE_TO_WINDOWS_GB, MODEL_GB, POOL_GBPS, SIZES, WINDOWS_GB
from .leveling import L

ACT_PHASE = "one-pool"
ACT_TITLE = "Pour 77 GB of work into each laptop"
INTRO = L(
    novice="A fast laptop usually has two separate memories: a small quick one for the graphics card and a larger one for everything else. This laptop has one memory, and the two share it. "
           "Watch the same work being poured into both kinds. With the largest memory everything fits. With the smallest there is less room than in an ordinary laptop, and no more "
           "can be added later.",
    standard="The XPS 16 Creator Edition has one memory for processor and graphics, and a setting says how much of it graphics gets. The same 77 GB of work, a large language model and Windows, "
             "is poured into an ordinary laptop with a card and into this one with 32, 64 and 128 GB.",
    expert="N1X unified LPDDR5X with an adjustable GPU carveout, against 12 GB of GDDR7 plus 32 GB of DDR5. Working set: 63 GB of weights and 14 GB of OS.")


class Place(NamedTuple):
    graphics: int
    outside: int
    windows: int
    nowhere: int


def place(model: int, windows: int, graphics: int, rest: int) -> Place:
    """Windows goes into the rest first. The model fills the graphics share and then what is left of the rest."""
    win = min(windows, rest)
    inside = min(model, graphics)
    outside = min(model - inside, rest - win)
    return Place(inside, outside, win, model + windows - inside - outside - win)


def pool(size: int, share: int) -> tuple[int, int]:
    """One memory cut in two by a setting: the graphics share and the rest."""
    return share, size - share


def widest_share(size: int) -> int:
    """The largest share for graphics that leaves Windows what NVIDIA advises."""
    return size - LEAVE_TO_WINDOWS_GB


def words_a_second(model: int, gbps: int) -> int:
    """The ceiling for a model that lies in the graphics share whole: it is read once for each word."""
    return gbps // model


def book(p: Place):
    return ledger("Where the work ends up", "GB",
                  [("Model, in graphics memory", p.graphics), ("Model, in the rest of the memory", p.outside), ("Windows and programs", p.windows), ("No room for it", p.nowhere)],
                  "The work", "arithmetic")


def _work(p: Place):
    return look("work", f"{p.nowhere} have no room" if p.nowhere else "all of it fits", tone="warn" if p.nowhere else "good",
                cells=[("on", p.graphics), ("warn", p.outside), ("second", p.windows), ("off", p.nowhere)])


def _speed(gbps: int):
    return look("speed", f"{gbps} GB/s", tone="on", fill=gbps / CARD_GBPS)


def _here(label: str, when: str, size: int, share: int, prose: dict[str, str], hold: int = 3, extra: tuple[str, ...] = ()) -> dict:
    p = place(MODEL_GB, WINDOWS_GB, *pool(size, share))
    free = size - p.graphics - p.outside - p.windows
    lines = [line("work", "memory", tone="on", weight=(MODEL_GB + WINDOWS_GB - p.nowhere) / (MODEL_GB + WINDOWS_GB))]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["laptop", "chip", "memory", "work", "share", "speed", *extra], hold=hold, lines=lines, book=book(p),
                looks=[_work(p), _speed(POOL_GBPS), look("share", f"{share} of {size} GB", tone="on", fill=share / size),
                       look("memory", f"{size} GB fitted, {free} free" if free else f"{size} GB fitted, full", tone="warn" if p.nowhere else "good",
                            cells=[("on", p.graphics), ("warn", p.outside), ("second", p.windows), ("good", free)])],
                readouts=[readout("memory in all", f"{size} GB"), readout("room for graphics", f"{share} GB"), readout("no room for", f"{p.nowhere} GB")])


_CARD = place(MODEL_GB, WINDOWS_GB, CARD_GB, CARD_LAPTOP_GB)


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One chip and one memory", dict(
            novice="On the right is this laptop seen from above without its cover. The two fans sit at the back, the battery in the front half. Between them is one chip that holds both the "
                   "processor and the graphics part, and one memory that both of them use. In the drawing one small square is one gigabyte.",
            standard="On the right, the XPS 16 Creator Edition from above without its cover: two fans at the back, the battery in front, and one chip with processor and graphics in it. Its memory "
                     "is shared by both. One square stands for 1 GB.",
            expert="N1X package: 20 Arm cores, Blackwell GPU, shared LPDDR5X. One cell is 1 GB."),
             when="lid off", lit=["laptop", "chip", "memory", "fan-left", "fan-right", "battery", "drive"],
             looks=[look("memory", "32, 64 or 128 GB", tone="second", cells=[("second", 128)])]),
        step(L, SETUP, "The other kind, and the work", dict(
            novice="On the left is an ordinary fast laptop. Its graphics card has a small quick memory of its own, and the processor has a larger, slower one. In the middle lies the work: a "
                   "language model of 63 gigabytes that is to run on the laptop itself, and Windows with some programs, 14 more. That makes 77 squares.",
            standard="On the left, an ordinary fast laptop: 12 GB on the graphics card and 32 GB for everything else. In the middle, the work of 77 GB: a language model of 63 GB in yellow and Windows with "
                     "its programs, 14 GB, in blue.",
            expert="Left: 12 GB VRAM and 32 GB DDR5. Middle: 63 GB of weights (gpt-oss-120b) and 14 GB of OS and apps."),
             when="side by side", lit=["ordinary", "card", "card-memory", "ram", "processor", "work"],
             looks=[look("work", "77 GB", tone="on", cells=[("on", MODEL_GB), ("second", WINDOWS_GB)]),
                    look("card-memory", "12 GB, quick", tone="second", cells=[("second", CARD_GB)]), look("ram", "32 GB, slower", tone="second", cells=[("second", CARD_LAPTOP_GB)])]),
        step(L, ACT_PHASE, "The ordinary laptop", dict(
            novice="The card's memory takes twelve gigabytes of the model and is full. Windows and a further piece of the model fill the other memory, shown in orange because the graphics card cannot "
                   "read it there quickly. Thirty-three gigabytes have no room at all, so this model does not run.",
            standard="The card takes 12 GB of the model. The other memory takes Windows and 18 GB more of it, in orange, out of the card's quick reach. 33 GB have no room, and the model does not run.",
            expert="12 GB in VRAM, 18 GB offloaded, 33 GB short."),
             when="first laptop", lit=["ordinary", "card", "card-memory", "ram", "processor", "work", "speed"], book=book(_CARD),
             lines=[line("work", "card-memory", tone="on", weight=_CARD.graphics / MODEL_GB), line("work", "ram", tone="warn", weight=(_CARD.outside + _CARD.windows) / MODEL_GB)],
             looks=[_work(_CARD), _speed(CARD_GBPS), look("share", "fixed at 12 GB", tone="off"),
                    look("card-memory", "full", tone="warn", cells=[("on", _CARD.graphics)]),
                    look("ram", "full", tone="warn", cells=[("warn", _CARD.outside), ("second", _CARD.windows)])],
             readouts=[readout("memory in all", f"{CARD_GB + CARD_LAPTOP_GB} GB"), readout("room for graphics", f"{CARD_GB} GB"), readout("no room for", f"{_CARD.nowhere} GB")]),
        _here("This one with 32 GB", "the cheapest, $3,799.99", 32, DELIVERED_SHARE[32], dict(
            novice="Now the laptop on the right, with the smallest memory on sale. It has 32 gigabytes for everybody. As delivered, twelve of them are kept for graphics, the same as on the "
                   "ordinary card. But there is no second memory beside it. Forty-five gigabytes have no room, twelve more than before.",
            standard="With 32 GB in all, the machine keeps 12 GB for graphics as delivered, no more than the ordinary card has, and there is no second memory. 45 GB have no room. The ordinary laptop has 44 GB "
                     "in its two memories and this one has 32.",
            expert="32 GB total, 12 GB carveout: 45 GB short, worse than 12 + 32.")),
        _here("With 64 GB", "the middle one, $4,799.99", 64, DELIVERED_SHARE[64], dict(
            novice="Twice the memory, delivered as two equal halves. Half of the model lies in the graphics half. Taken alone, the model would just fit into 64. But Windows is there as well, and thirteen "
                   "gigabytes are left over.",
            standard="64 GB, delivered as 32 for graphics and 32 for the rest. The model alone would just fit into the whole. Windows is there too, and 13 GB have no room, however the line is drawn.",
            expert="64 GB, 32/32 as shipped. 77 GB does not fit at any split; 13 GB short.")),
        _here("With 128 GB", "the largest, $6,999.99", 128, BIG_SHARE, dict(
            novice="With the largest memory, and a setting that gives 96 of the 128 gigabytes to graphics, the whole model lies in the graphics share. Windows has its place, and 51 gigabytes are still free, in "
                   "green. No graphics card made for a laptop has a memory of this size.",
            standard="128 GB, with the split set to 96 for graphics. The whole model lies in the graphics share, Windows has its 14 GB, and 51 GB are free. NVIDIA's largest GeForce card for laptops has 24 GB.",
            expert="128 GB, 96 GB carveout: 63 GB of weights resident, 51 GB free. GeForce laptop GPUs stop at 24 GB."), hold=5),
        _here("The owner of the smallest one wants more", "a year later", 32, widest_share(32), dict(
            novice="The owner of the 32 gigabyte machine wants to run the same model. The memory is part of the chip's package, so none can be added. The line can be moved, and graphics then gets sixteen "
                   "instead of twelve. The picture shifts a little, and forty-five gigabytes still have no room. The larger memory cost $3,200 more on the day of the purchase, and it cannot be bought now.",
            standard="The memory sits in one package with the chip and cannot be added to. Moving the split to 16 GB for graphics, as far as NVIDIA advises, puts 4 GB more of the model there and makes no room: "
                     "45 GB are still outside. The step to 128 GB was $3,200, and it could be bought only on the first day.",
            expert="On-package memory, no upgrade. A 16/16 split moves 4 GB and adds none: still 45 GB short. $3,200, once."), hold=4),
    ])


_LAPTOPS = [("Ordinary, 32 GB and a 12 GB card", None), *((f"This one, {s} GB", s) for s in SIZES)]


def _answer(size: int | None, wide: bool, model: int):
    if size is None:
        share, rest, gbps = CARD_GB, CARD_LAPTOP_GB, CARD_GBPS
    else:
        share, rest = pool(size, widest_share(size) if wide else DELIVERED_SHARE[size])
        gbps = POOL_GBPS
    p = place(model, WINDOWS_GB, share, rest)
    if p.nowhere:
        said, tone = f"It does not run: {p.nowhere} GB have no room.", "off"
    elif p.outside:
        said, tone = f"It fits, but {p.outside} GB of the model lie outside the {share} GB kept for graphics, so it answers more slowly.", "warn"
    else:
        n = words_a_second(model, gbps)
        said, tone = f"The whole model lies in the {share} GB kept for graphics. Read whole for each word, it writes at most {n} word{'' if n == 1 else 's'} a second.", "good"
    return book(p), said, tone


WHAT_IF = what_if(
    "Try your own model",
    L(novice="Choose a laptop, how its memory is split, and the size of the model. Look for the size at which the ordinary laptop answers faster, and for the size at which only this one answers at all.",
      standard="Choose a laptop, the split and the size of the model. Up to 12 GB the ordinary laptop's card is the quicker one. Above that the one large memory wins. On the ordinary laptop the split is fixed. Models that read only a part of themselves for each word do better than the figure given. The "
               "128 GB machine is taken to come with 64 GB for graphics, as an HP laptop with the same chip did.",
      expert="Resident weights against carveout. Ceiling: bandwidth over model size, 672 against 300 GB/s. The crossover is the card's 12 GB."),
    [("laptop", "The laptop", _LAPTOPS, 0),
     ("split", "Memory kept for graphics", [("As delivered", False), (f"All but {LEAVE_TO_WINDOWS_GB} GB", True)], 0),
     ("model", "Size of the model", [(f"{m} GB", m) for m in (8, 12, 16, 30, 48, MODEL_GB, 90)], 5)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Model in the graphics memory, and its speed",
    second="Windows and programs, or memory as bought",
    good="All of it fits, or memory still free",
    warn="Model outside graphics memory, or memory full",
    off="No room for it, or not in use",
    ledger={"Model, in graphics memory": "on", "Model, in the rest of the memory": "warn", "Windows and programs": "second", "No room for it": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
