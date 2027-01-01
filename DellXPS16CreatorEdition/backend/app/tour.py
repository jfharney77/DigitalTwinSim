"""The XPS 16 Creator Edition's tour: the same work in two kinds of laptop."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-memory-for-everybody"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through two laptops, to see what it means when everything inside has to share one memory.",
            standard="Seven stops: the same 77 GB of work in a laptop with two memories, and in one with a single memory of three sizes.", expert="Unified memory against VRAM plus RAM, 77 GB working set."),
    beats=[
        beat("lid-off", "One chip, one memory", "One chip and one memory", ["laptop", "chip", "memory"], dict(
            novice="On the right you look into a laptop from above. The grid in its middle is its memory, one square for each gigabyte. The chip over it holds two workers, the processor and the graphics part, and both use this one grid.",
            standard="On the right, the laptop without its cover. One chip holds processor and graphics, and both use the memory below it. One square is 1 GB.",
            expert="N1X and its shared memory, 1 GB a cell."), ms=20_000),
        beat("the-other-kind", "Two chips, two memories", "The other kind, and the work", ["ordinary", "card-memory", "ram", "work"], dict(
            novice="On the left is the usual way to build a fast laptop. The card has twelve quick gigabytes of its own, and everything else lives in the other memory. In the middle is the work, 77 gigabytes. We will pour it into both.",
            standard="The usual kind on the left has 12 GB on its card and 32 GB for the rest. The work in the middle takes 77 GB: a language model in yellow and Windows in blue.",
            expert="Left: 12 + 32 GB. Middle: 63 GB of weights, 14 GB of OS."), whole=True, ms=24_000),
        beat("the-card-is-full", "The quick memory is soon full", "The ordinary laptop", ["card-memory", "ram", "work"], dict(
            novice="The card takes twelve yellow squares and is full. Some more of the model goes into the other memory, in orange, where the card can't work on it quickly. The black squares have no room anywhere.",
            standard="12 GB of the model lie with the card. 18 GB lie in the other memory, out of its quick reach. 33 GB have no room.",
            expert="12 resident, 18 offloaded, 33 GB short."), whole=True),
        beat("the-small-one", "The cheapest one is worse off", "This one with 32 GB", ["memory", "work", "share"], dict(
            novice="Now the laptop with one memory, in its smallest size. Only the first two rows of the grid are there. As delivered, twelve gigabytes are kept for graphics, the same as on the card. More of the work has no room than before.",
            standard="The same work in 32 shared GB. Graphics gets 12 of them as delivered, and Windows takes 14 from the same memory. 45 GB have no room, 12 more than in the ordinary laptop.",
            expert="32 GB shared, 12 GB carveout: 45 GB short against 33."), whole=True),
        beat("the-middle-one", "Nearly", "With 64 GB", ["memory", "work"], dict(
            novice="Sixty-four gigabytes come close. The model alone would fit, with one square to spare. But Windows needs its place, and thirteen squares stay black.",
            standard="64 GB would hold the model alone. With Windows beside it, 13 GB are too many.",
            expert="64 GB: 13 GB short with the OS resident."), whole=True, ms=20_000,
             question=question(L, dict(novice="What would let the graphics part work quickly on all 63 gigabytes of the model?", standard="What gives the graphics part all 63 GB of the model?", expert="How do you get 63 GB resident on a laptop GPU?"),
                               [(dict(novice="More ordinary memory in the laptop with the card", standard="More memory for the processor in the ordinary laptop", expert="More system RAM beside a dGPU"), False),
                                (dict(novice="One larger memory, with most of it given to graphics", standard="A larger shared memory with most of it kept for graphics", expert="A bigger unified pool and carveout"), True),
                                (dict(novice="A faster card with the same twelve gigabytes", standard="A faster card with 12 GB", expert="A faster 12 GB dGPU"), False)],
                               dict(novice="Memory beside the processor is out of the card's quick reach, however much there is. Only the memory that graphics itself uses counts, and here that is one memory for both.",
                                    standard="The card works at full speed only on its own memory. Adding to the other one leaves its 12 GB as they are. In a shared memory the graphics part can be given more.",
                                    expert="System RAM is not VRAM. A unified pool can be repartitioned."))),
        beat(SIGNATURE_STEP_ID, "One memory for everybody", "With 128 GB", ["memory", "work", "share", "chip"], dict(
            novice="Here is the largest version, and there are no black squares left. The whole model lies where the graphics part works on it, all 63 yellow squares. Windows sits beside it in blue, and the green squares are still free. "
                   "It is the same chip as in the middle version. Only the memory has grown, and because there is just one, all of the growth can go to the worker who needs it.",
            standard="With 128 GB, 96 of them kept for graphics, the whole model lies in the graphics share. Windows has its place, and 51 GB are free. The chip is the one from the 64 GB version. One memory can be given to "
                     "whichever part needs it, and that is what a card with its own 12 GB cannot do.",
            expert="128 GB, 96 GB carveout: 63 GB resident, 51 GB free. Capacity follows the consumer."), whole=True, ms=38_000),
        beat("decided-in-the-shop", "What it costs", "The owner of the smallest one wants more", ["memory", "share", "speed"], dict(
            novice="The owner of the smallest version can move the line between the two parts, but cannot add a single square. The larger one cost $3,200 more, on one day only. And look at the bar in the middle: this memory is less than half as "
                   "quick as a card's own. For a model that fits into twelve gigabytes, the laptop on the left answers faster.",
            standard="Moving the split makes no room, and memory cannot be added. The $3,200 for 128 GB are paid on the first day or never. The one memory is also slower, 300 GB/s against 672, so for a model of 9 GB the ordinary laptop is the "
                     "better one.",
            expert="No upgrade path; $3,200 up front. At 300 against 672 GB/s, anything under 12 GB belongs on the dGPU."), whole=True, ms=30_000),
    ],
)
