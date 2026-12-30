"""The Precision 7875 Tower's tour: fill it, swap the processor, and count."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "same-slots-eight-times-the-cores"
_ALL_SLOTS = [f"slot-{i}" for i in range(1, 7)]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk around the inside of a big computer, to see whether a small processor leaves some of its slots asleep.",
            standard="Seven stops around the 7875's board: fill it on 12 cores, then change to 96.", expert="7875: lane budget against SKU."),
    beats=[
        beat("the-board", "One board, one processor", "One processor in the middle", ["board", "cpu", "memory-a", "memory-b"], dict(
            novice="This is the main board of a large desktop computer. The processor is in the middle. It is drawn with room for 96 cores, and only 12 are lit, because we start with the smallest one.",
            standard="The board of the Precision 7875 Tower with its one processor. Of 96 squares, 12 are lit: this is the smallest processor Dell offers for it.", expert="7875 board, 7945WX fitted."), ms=20_000),
        beat("six-slots", "Slots as long as their lanes", "Wires to every slot", [*_ALL_SLOTS, "cpu"], dict(
            novice="On the right are six slots for cards. Each is joined to the processor by fine wires, called lanes, and drawn as long as it has lanes. More lanes mean a faster path.",
            standard="Six slots with 60 lanes between them, and four places for drives with 16 more. All 76 run straight to the processor.", expert="60 slot lanes plus 16 for NVMe."), whole=True, ms=21_000),
        beat("two-big-cards", "Two graphics cards", "Two graphics cards", ["slot-2", "slot-5", "cpu", "lane-count"], dict(
            novice="Two graphics cards go into the long slots. The yellow squares on the right count their lanes, thirty-two of them. Each card is thick and hides the slot beside it.",
            standard="A graphics card in each x16 slot, 32 lanes in yellow. Being two slots thick, they cover slots 3 and 6.", expert="2 × x16, dual-slot. Slots 3 and 6 blocked."), whole=True, ms=20_000),
        beat("a-full-machine", "A full machine", "Three more drives", [*_ALL_SLOTS, "drives-inside", "drives-front", "lane-count"], dict(
            novice="Add a card for video, a card for the network and four drives, and the machine is full. The processor still has 12 cores. Now somebody offers to swap it for the largest one.",
            standard="With capture, network and four drives, 64 of the 76 lanes are at work, on 12 cores. Next, the processor is changed for the one with 96.", expert="64 of 76 lanes on 12 cores. Next: 7995WX."),
             whole=True, ms=25_000,
             question=question(L, dict(novice="The 12-core processor is swapped for the 96-core one. How many more slots wake up?", standard="The 12-core is changed for the 96-core. How many more slots come to life?",
                                       expert="7945WX to 7995WX: slots gained?"),
                               [(dict(novice="None, because they were all awake before", standard="None", expert="0"), True),
                                (dict(novice="Two, because it has more wires", standard="Two", expert="2"), False),
                                (dict(novice="Four, because it is eight times as big", standard="Four", expert="4"), False)],
                               dict(novice="All six were awake from the start. Both processors have the same 128 lanes.", standard="None. Both have 128 lanes, and all six slots were live on the 12-core.",
                                    expert="None: 128 lanes on both."))),
        beat(SIGNATURE_STEP_ID, "Eight times the cores, the same slots", "Eight times the cores, the same slots", ["cpu", "lane-count", "price", *_ALL_SLOTS], dict(
            novice="The processor is full of yellow squares now, 96 of them. Look to the right. The lanes are exactly as they were: 48 for the cards, 16 for the drives, and 12 under the covered slots. "
                   "The machine costs $10,460 more, and no card noticed. If cards are what you need, the small processor was enough.",
            standard="Eight times the cores, and the lanes on the right haven't moved: 48, 16 and 12. The swap cost $10,460 and brought no slot to life, because none was dead. Whoever buys this tower for its "
                     "cards can stay with 12 cores.",
            expert="96 cores, +$10,460, identical lane map. For I/O alone, the 7945WX suffices."), whole=True, ms=36_000),
        beat("what-it-buys", "What the money does buy", "What the money does buy", ["cpu", "memory-a", "memory-b"], dict(
            novice="The large processor is worth it when the processor does the work, like drawing film frames all night. It gets more than four times as much done. It also reaches the memory faster. If that is your work, "
                   "pay for it.",
            standard="Where a job keeps every core busy, the 96-core does about 4.3 times the work, by Dell's starting clocks. It has six times the cache and reaches more of the memory's speed. Whoever renders on "
                     "the processor should buy it.",
            expert="≈ 4.3× all-core at base, 6.3× cache, more memory bandwidth. CPU rendering: buy the cores."), whole=True, ms=25_000),
    ],
)
