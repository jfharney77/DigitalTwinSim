"""The PowerStore 500T's tour: four slots that one array can't use, and why the smaller one can."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "all-twenty-five"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past two boxes of drives, to find out why the smaller one has more room at the front.",
            standard="Seven stops at two fronts of 25 slots, to see why the smallest PowerStore holds four more data drives.", expert="PowerStore 500T against 1200T: slots, write cache, upgrade path."),
    beats=[
        beat("two-fronts", "Two fronts of the same width", "Two arrays, 25 slots each", ["big-front", "big-reserved", "small-front"], dict(
            novice="These are two storage arrays, boxes of drives that many servers share. The larger model is at the top and the smallest of the family is at the bottom. Count the slots: "
                   "25 in each.",
            standard="Two arrays, the PowerStore 1200T at the top and the 500T at the bottom. Both have 25 slots at the front.", expert="1200T and 500T, 25 front slots each."), ms=20_000),
        beat("a-safe-place", "A new write needs a safe place", "Why a new write needs a safe place", ["big-host", "big-nodes", "big-reserved"], dict(
            novice="When a server saves something, it wants to hear \"done\" quickly. Until the data are in their final place, a power cut must not hurt them. The larger array has special "
                   "drives for that, in the blue slots on the right.",
            standard="The 1200T copies each new write to special drives before it says \"done\". They keep it through a power cut, and slots 21 to 24 are reserved for them.",
            expert="1200T acks once the write is in NVRAM, slots 21 to 24."), whole=True, ms=24_000),
        beat("full-at-21", "Full at 21", "The 1200T filled up", ["big-front", "big-reserved", "big-sum"], dict(
            novice="Two years later the larger array is full. It holds 21 drives with data. The four slots on the right are never used for that.",
            standard="The 1200T's front is full with 21 data drives. Four of its 25 slots hold no data.", expert="Full at 21 data drives."), whole=True, ms=18_000),
        beat("the-same-twelve", "The same twelve drives in the small one", "The 500T with the same 12 drives", ["small-front", "small-sum"], dict(
            novice="Now the smallest model, with twelve drives to begin with. It has no blue slots at all, and that is odd. It also has to keep new writes safe.",
            standard="The 500T starts with twelve drives and no reserved slot. It gives servers the same promise about new writes.", expert="500T, 12 drives, nothing reserved, same ack guarantee."), whole=True, ms=26_000,
             question=question(L, dict(novice="Why can the smallest PowerStore take four more drives with data at the front than the next larger one?",
                                       standard="Why can the smallest PowerStore take four more data drives at the front than the larger one?", expert="Why +4 data slots on the 500T?"),
                               [(dict(novice="Its drives are narrower, so more of them fit", standard="Its drives are narrower", expert="Narrower drives"), False),
                                (dict(novice="It doesn't use drives at the front for the newest writes", standard="It keeps no slots for write-cache drives", expert="No NVRAM slots"), True),
                                (dict(novice="It keeps no second copy of new writes, because it is the cheap one", standard="It doesn't protect new writes twice", expert="Unmirrored cache"), False)],
                               dict(novice="It keeps two copies like the others. They lie in memory and not in drives at the front.",
                                    standard="The newest writes are kept twice, in the memory of both nodes, so no slot has to be reserved.", expert="Mirrored DRAM in place of NVRAM drives."))),
        beat(SIGNATURE_STEP_ID, "All twenty-five", "The 500T filled up", ["small-front", "memory-a", "memory-b", "small-host"], dict(
            novice="Every slot is yellow. A new write goes into the memory of one node, and then into the memory of the other, and only then does the server hear \"done\". "
                   "That is two copies, and neither takes a slot at the front. The last four slots, which the larger array has to keep back, hold data here.",
            standard="All 25 slots hold data. A new write lies in the memory of both nodes before the server hears \"done\". That gives 384 TB at the front where the larger array "
                     "stops at 322.56 TB.",
            expert="25 of 25. Write cache is mirrored DRAM; 384 against 322.56 TB raw."), whole=True, ms=36_000),
        beat("the-battery", "What makes memory safe", "The power fails", ["battery-a", "module-a", "memory-a", "battery-b", "module-b", "memory-b"], dict(
            novice="Memory forgets when the power goes, so there is a battery in each node. It lasts just long enough to save the newest writes to a small module inside.",
            standard="Memory is only safe with a battery behind it. Each node stays up long enough to save its newest writes to an internal module, and then switches off.",
            expert="BBU, vault to M.2, power off."), whole=True, ms=22_000),
        beat("the-price", "It stays what it is", "More speed is needed", ["bigger-nodes", "big-nodes", "shelves"], dict(
            novice="The price comes when the array gets too slow. The larger model can get new computers and keep its drives where they are. For the 500T no such change is listed. "
                   "If you expect to need more speed, buy the next model up and live with the four slots.",
            standard="The 1200T can be given larger nodes with its drives in place. For the 500T Dell's paper lists no such path, only more shelves. A buyer who expects to need more speed "
                     "should take the 1200T.",
            expert="DIP path from the 1200T, none listed for the 500T. Size for speed first."), whole=True, ms=26_000),
    ],
)
