"""The X560's tour: up to the step where a third building makes room, and the fire that shows its price."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "a-third-place-makes-room"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk around some buildings full of disks, to see why the same disks hold more in three places than in two.",
            standard="Seven stops with the same 24 nodes, moved from one building to four, and one fire.", expert="ObjectScale: geo overhead by site count, and its price."),
    beats=[
        beat("a-box-of-disks", "24 boxes like this one", "One box of disks", ["node", "disks"], dict(
            novice="At the bottom right is a box of disks. A company has bought 24 of them and has to decide where to put them. On the left are four buildings, still empty.",
            standard="One X560 node, bottom right, with 96 TB of disk. The company has 24. On the left are the buildings they could stand in.", expert="X560 node, 96 TB raw; 24 of them, four candidate sites."),
             ms=20_000),
        beat("a-quarter-for-broken-disks", "A quarter goes on broken disks", "Safe from a broken disk", ["disks", "inside"], dict(
            novice="Every piece of data is cut into twelve parts, and four spare parts are added. Any four can go missing. That uses up a quarter of the disks, wherever they stand, and is drawn in "
                   "green.",
            standard="Twelve pieces of data and four of protection, in green. It takes a quarter of the disk in every plan that follows.", expert="12+4 locally, constant in every plan."),
             whole=True, ms=20_000),
        beat("one-building", "All in one place", "Everything in one building", ["building-a", "your-data"], dict(
            novice="With all the boxes in building A there is room for 1,728 TB of files. One fire, and all of them are gone.",
            standard="One building: 1,728 TB of data, and nothing left after a fire.", expert="One site: 1,728 TB, no site protection."), whole=True, ms=18_000),
        beat("two-buildings", "Two places, everything twice", "Two buildings, everything twice", ["building-a", "building-b", "your-data", "between"], dict(
            novice="Now half of the boxes stand in building B, and each building keeps a copy of the other, in yellow. A fire is no longer the end. But the files that fit have halved, to 864 TB.",
            standard="Two buildings, each with a full copy of the other in yellow. Safe against a fire, and down to 864 TB.", expert="Two sites, full copies: 864 TB."), whole=True, ms=26_000,
             question=question(L, dict(novice="Next, the same 24 boxes are spread over three buildings. Any one of them may still burn. How much will they hold?",
                                       standard="The same nodes go into three buildings, still safe against losing any one. How much data fits?", expert="Same raw, three sites, one-site tolerance: usable?"),
                               [(dict(novice="576 TB, because three buildings need three copies", standard="576 TB", expert="576 TB, three copies"), False),
                                (dict(novice="864 TB, the same as with two", standard="864 TB", expert="864 TB, two copies"), False),
                                (dict(novice="1,152 TB, a third more", standard="1,152 TB", expert="1,152 TB, XOR"), True)],
                               dict(novice="The third building adds the two copies it gets together and keeps only the sum. That takes half of the room.",
                                    standard="Each building keeps the other two's copies mixed into the space of one, so copies take 768 TB and not 1,152.", expert="XOR halves the remote share: overhead 2.00."))),
        beat(SIGNATURE_STEP_ID, "A third place makes room", "A third building makes room", ["building-a", "building-b", "building-c", "your-data"], dict(
            novice="Follow the two arrows into building C. A copy comes from A and one from B. Keeping both would take a lot of room, so C adds them together and keeps only the sum. Say A sent a 5 and B "
                   "sent a 3. C keeps an 8. If A burns, B still has its 3, and 8 minus 3 is 5. The same is done for every building by the other two. The blue bar at the top right has grown to "
                   "1,152 TB, and nobody has bought a disk.",
            standard="C receives a copy from A and one from B, mixes the two and keeps only the mix, in the space of one. If A burns, the mix and B's own data give A's back. All three do this for each "
                     "other. Data grows from 864 to 1,152 TB on the same disks.",
            expert="C stores A xor B and drops both copies. Overhead falls from 2.67 to 2.00: 1,152 TB on the same raw."), whole=True, ms=38_000),
        beat("a-fourth", "A fourth helps less", "A fourth makes a little more", ["building-d", "your-data"], dict(
            novice="A fourth building keeps the sum of the other three. That gives 144 TB more. The third gave 288.",
            standard="A fourth site adds 144 TB, half of what the third did.", expert="Fourth site: +144 TB, 1.77."), whole=True, ms=16_000),
        beat("the-fire", "The bill comes after the fire", "One of the four burns down", ["building-a", "building-b", "building-c", "building-d"], dict(
            novice="Building D burns. Its files can still be had, but each one must be worked out by asking the three others, and that takes longer. There is also too little disk left to be safe "
                   "from a second fire. Try other plans under the map on the first page, and look for the one where a third building makes less room.",
            standard="D is gone. Its data can only be read by asking the other three and undoing the mix, and 864 TB of disk are missing until everything is safe again. Under the map on the first page, "
                     "look for the case where a third building makes less room and not more.",
            expert="Site D lost: decode from three survivors, 864 TB short of re-protection. Try unbalanced ingest in the what-if."), whole=True, ms=28_000),
    ],
)
