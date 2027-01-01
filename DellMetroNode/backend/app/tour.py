"""The metro node's tour: up to noon on Tuesday, and what stays behind afterwards."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-old-array-leaves-at-noon"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short story about replacing a big box of drives while everybody goes on working.",
            standard="Seven stops with the metro node, up to the moment when an old array is carried out at noon.", expert="Metro node: non-disruptive array refresh."),
    beats=[
        beat("old-and-tired", "An array that has to go", "Servers, and the box with their data", ["servers", "old-array"], dict(
            novice="On the left are three servers, on the right the box of drives with all their data. The box is old. A new one is on its way, and everything has to move.",
            standard="Three servers and their 100 TB on an array at the end of its years. The successor may come from another maker.",
            expert="100 TB on a legacy array, heterogeneous successor."), ms=20_000),
        beat("the-pair", "Two machines for the middle", "The machines that go in between", ["metro-node", "virtual-disk", "machine-a", "machine-b"], dict(
            novice="This is the metro node, two machines that go in the middle. The servers will be shown its disk, and only it will know which box the data are in.",
            standard="The metro node, two machines in 6U. It shows the servers a disk of its own and can point that disk at any array behind it.",
            expert="mn-216 pair, virtual volumes in front of any array."), ms=22_000),
        beat("known-by-name", "The servers know it by name", "Straight to the old array", ["servers", "old-array"], dict(
            novice="For now the servers still go straight to the old box. Its name is written into each of them. Take it away, and they stand still.",
            standard="The servers address the array directly. That is why an ordinary renewal means a weekend without service.",
            expert="Direct LUN access ties hosts to the array."), whole=True, ms=20_000),
        beat("both-equal", "Until both hold everything", "Both arrays hold everything", ["leg-old", "leg-new", "old-array", "new-array"], dict(
            novice="The metro node now stands in between, and it has copied everything to the new box. All squares are green, which means they lie on both sides.",
            standard="With the metro node in between, the data have been mirrored onto the new array. All 100 TB are on both.",
            expert="Mirror in sync, 100 TB on both legs."), whole=True, ms=26_000,
             question=question(L, dict(novice="At noon the old box is unplugged and carried away. What do the servers have to do?",
                                       standard="At noon the old array is let go and carried out. What happens on the servers?", expert="Source array removed at commit: what do the hosts do?"),
                               [(dict(novice="Stop for a moment and look for the new box of drives", standard="They stop briefly and connect to the new array", expert="Rescan for the new array's LUNs"), False),
                                (dict(novice="Nothing at all; they just go on working", standard="Nothing; they go on working", expert="Nothing"), True),
                                (dict(novice="Wait until everything has been copied back", standard="They wait for the data to be copied once more", expert="Quiesce for a final resync"), False)],
                               dict(novice="They only ever knew the disk that the metro node shows them, and that one is still there.",
                                    standard="The servers know only the metro node's disk. Its name and size are the same before and after.", expert="They are logged in to the virtual volume, whose identity persists."))),
        beat(SIGNATURE_STEP_ID, "The old array leaves at noon", "At noon the old array is let go", ["servers", "virtual-disk", "leg-old", "old-array", "new-array"], dict(
            novice="It is Tuesday, twelve o'clock. The link to the old box is cut, and two people roll it out of the room. On the left nothing moves. The servers go on reading and writing on the same disk with the same name. They don't know that the "
                   "drives beneath it are different ones.",
            standard="At noon on a working day the old array is let go and carried out. The servers go on working on the same disk. Its name and size are unchanged, and only the metro node knows that the drives behind it are others.",
            expert="Commit, source leg detached, array decommissioned at noon. Virtual volume identity unchanged."), whole=True, ms=36_000),
        beat("the-counter-stays", "What it cost", "The day after, the counter stays", ["metro-node", "stops-with", "stops-without"], dict(
            novice="Look at the two counters at the top. One interruption with the metro node, and one without. After a single swap nothing has been gained. The interruption only came earlier, on the evening when the metro node was put in.",
            standard="Both counters show one. The interruption has only moved to the front, to the evening the metro node went in. The second renewal is the first that is free.",
            expert="Outages: 1 against 1. Break-even at the first refresh."), whole=True, ms=26_000),
        beat("for-good", "And from now on", "The day after, the counter stays", ["servers", "metro-node", "new-array"], dict(
            novice="And the two machines stay. Everything the servers read and write goes through them, every day. If you swap a box once in ten years, you don't need that. In the panel on the first page you can try how many swaps it takes.",
            standard="From now on every request goes through these two machines, and they need power, updates and a contract. For one renewal it isn't worth it. Try your own number of renewals in the panel on the first page.",
            expert="Permanent in-band hop and lifecycle. Justify it with repeated or heterogeneous refreshes."), whole=True, ms=22_000),
    ],
)
