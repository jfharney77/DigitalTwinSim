"""The Precision 7875 Tower's system board, with every slot as long as its lanes.

The processor is drawn between the drives and the slots so that each lane can be
followed; on the real board the drives sit at the right edge. Outlines were
traced by eye on Dell's picture of the board on 2026-12-30.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, LivePicture, Stat, outline, sources_of

from .facts import FACTS, SLOTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


#: What Dell prints beside each slot, and what the twin says of it.
_SLOT_NOTES = {
    "slot-1": ("Gen5, 8 lanes", "A shorter slot at the top. The capture card goes here.", "Gen5 x8, the top slot. Open at the end, so a longer card fits too."),
    "slot-2": ("Gen5, 16 lanes", "The best slot, for the first graphics card.", "Gen5 x16, the fastest slot on the board, for the first graphics card."),
    "slot-3": ("Gen4, 8 lanes", "A shorter slot that disappears under the first graphics card.", "Gen4 x8. A graphics card two slots thick in slot 2 covers it."),
    "slot-4": ("Gen4, 8 lanes", "A shorter slot. The network card goes here.", "Gen4 x8, still free with two wide graphics cards."),
    "slot-5": ("Gen4, 16 lanes", "The other long slot, for a second graphics card. It is a generation older, so it is half as fast as slot 2.",
               "Gen4 x16 for the second graphics card. A generation older than slot 2, so the path is half as fast."),
    "slot-6": ("Gen4, 4 lanes", "The slot with the fewest lanes. It disappears under the second graphics card.",
               "A Gen4 x8 slot drawn with four lanes. Dell says one of slots 3, 4 and 6 is wired that way and not which one."),
}


def _slot(i: int) -> IdeaRegion:
    s = f"slot-{i}"
    short, novice, standard = _SLOT_NOTES[s]
    return _r(s, "slot", f"Slot {i}: {SLOTS[s]} lanes", (44, 6 + 8 * (i - 1), max(16, 2 * SLOTS[s]), 6.4), dict(novice=novice, standard=standard, expert=f"Slot {i}, {short}."), parent="board")


REGIONS = [
    _r("board", "board", "System board", (2, 2, 76, 53), dict(
        novice="The main board. Everything else is plugged into it.", standard="The system board, with one processor socket, eight memory slots, six card slots and places for four M.2 drives.",
        expert="Single sTR5 board.")),
    _r("drives-inside", "drive", "Inside", (4, 11, 11, 18), dict(
        novice="Two places for drives inside the case, on the board itself.", standard="Two M.2 sockets on the board, four lanes each.", expert="2 × M.2 2230/2280, Gen4 x4."), grid=[1, 2], parent="board"),
    _r("drives-front", "drive", "Front bays", (4, 33, 11, 18), dict(
        novice="Two more drives in bays at the front of the case, so they can be taken out without opening it. The board has a connector for each.",
        standard="Two M.2 drives in bays at the front, cabled to two connectors on the board. Four lanes each.", expert="2 × NVMe flex bays, Gen4 x4."), grid=[1, 2], parent="board"),
    _r("memory-a", "memory", "Memory slots", (21, 6, 16, 8), dict(
        novice="Four of the eight places for memory. The others are on the other side of the processor.", standard="Four of the eight memory slots, one to a channel. Every processor for this board has all eight channels.",
        expert="DIMMs on 4 of 8 channels."), parent="board"),
    _r("cpu", "processor", "Processor", (21, 18, 16, 24), dict(
        novice="The processor. Each square is a place for a core, a small worker of its own. The smallest one Dell sells here has 12 and the largest has 96. The wires to the slots are the same for both.",
        standard="One Threadripper PRO, from 12 to 96 cores, all rated 350 W. Each square is a core. Every model brings 128 lanes and eight memory channels.",
        expert="sTR5 socket. 12 to 96 cores, 128 lanes, 8 channels on every SKU."), grid=[8, 12], parent="board"),
    _r("memory-b", "memory", "More memory slots", (21, 45.5, 16, 8), dict(
        novice="The other four places for memory.", standard="The other four memory slots. Up to 2 TB in all eight.", expert="DIMMs on the other 4 channels."), parent="board"),
    *[_slot(i) for i in range(1, 7)],
    _r("lane-count", "ledger", "76 lanes", (82, 2, 16, 35), dict(
        novice="Drawn here, not a part. Each square is one lane, a set of fine wires between the processor and a slot or a drive. Yellow ones lead to cards, blue ones to drives, and empty ones aren't being used.",
        standard="Not a part. One square for each lane Dell brings out to slots and drives: yellow for cards, blue for drives, empty for not in use.", expert="Routed lanes by consumer, 76 of the CPU's 128."),
       grid=[4, 19]),
    _r("price", "ledger", "Processor adds", (82, 40, 16, 7), dict(
        novice="Drawn here, not a part. How much more the machine costs because of its processor.", standard="Not a part. Dell's surcharge over the 12-core, on a page of 2026-12-27.",
        expert="SKU delta over the 7945WX.")),
    _r("supply", "supply", "Power supply", (82, 49.5, 16, 5.5), dict(
        novice="It feeds everything. With two large graphics cards it has to be the bigger one.", standard="1,000 or 1,350 W. Two 300 W cards and a 350 W processor call for the larger.",
        expert="1,000 W C14 or 1,350 W C20.")),
]

#: When the picture was last looked at, and its edges on that screen.
PICTURES_SEEN = "2026-12-30"
_FRAME = (192, 0, 1249, 813)

LIVE_PICTURES = [
    LivePicture(
        id="system-board", label="System board",
        image_url="https://dl.dell.com/content/guides/public/Html/precision_7875_tower_om/images/GUID-893A565B-E8C3-4167-8920-1F784163316C-low.jpg",
        page_url="https://www.dell.com/support/manuals/en-us/precision-t7875-workstation/precision_7875_tower_om/system-board-callouts?guid=guid-8c8bf2ff-d799-49db-855a-e1afc7a9f4c3&lang=en-us",
        page_label="System board callouts, Precision 7875 Tower Owner's Manual", width=1470, height=1130, front="angled", credit="Dell Technologies, shown from dell.com",
        caption="The board of the 7875, with the sockets for the outside world on the left. All six slots are there whichever processor is fitted.",
        hotspots=[outline("cpu", (498, 213, 649, 435), _FRAME, 5, "CPU0_SKT"),
                  outline("memory-a", (424, 184, 490, 448), _FRAME, 31, "DIMM1 to DIMM8", "One of the two groups of four."),
                  outline("memory-b", (659, 184, 725, 448), _FRAME, 31, "DIMM1 to DIMM8", "The other group of four."),
                  outline("slot-1", (414, 480, 525, 506), _FRAME, 29, "SLOT1 PCIe5 x8"),
                  outline("slot-2", (415, 516, 617, 544), _FRAME, 28, "SLOT2 PCIe5 x16"),
                  outline("slot-3", (414, 555, 525, 581), _FRAME, 27, "SLOT3 PCIe4 x8"),
                  outline("slot-4", (414, 592, 525, 618), _FRAME, 26, "SLOT4 PCIe4 x8"),
                  outline("slot-5", (415, 628, 617, 656), _FRAME, 25, "SLOT5 PCIe4 x16"),
                  outline("slot-6", (414, 667, 525, 693), _FRAME, 24, "SLOT6 PCIe4 x8"),
                  outline("drives-inside", (770, 499, 871, 646), _FRAME, 22, "M.2 PCIe SSD-0, M.2 PCIe SSD-1")]),
]

ANATOMY = IdeaAnatomy(
    id="p7875", name="Precision 7875 Tower", tagline="A workstation that takes processors from 12 cores to 96",
    height=57, left_caption="Drives", right_caption="Counts and power",
    kind_labels={"board": "system board", "drive": "places for drives", "memory": "memory", "processor": "processor", "slot": "slots for cards", "ledger": "a count, not a part", "supply": "power supply"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS), live_pictures=LIVE_PICTURES,
    overview=L(
        novice="This is a large desktop computer for professional work. Cards for graphics, video and networks plug into slots inside it, and every slot is wired to the processor. In many computers a small processor has "
               "fewer of these wires, and some slots stay dead. Not here. The smallest processor wakes up every slot that the largest one does. So somebody who needs many cards and not much computing doesn't have to "
               "pay for the big processor.",
        plain="A big desktop computer with six card slots. Its smallest processor runs all of them, just as the largest does. The dear processor adds computing power and no slots.",
        standard="The Precision 7875 Tower takes Threadripper PRO processors from 12 cores to 96. Every one has the same 128 lanes and eight memory channels, so all six slots and four drives work with the 12-core. The "
                 "96-core costs $10,460 more and adds cores, cache and memory speed, and not one lane.",
        technical="Single-socket Threadripper PRO workstation: 76 lanes routed to six slots and four M.2 drives, none dependent on the SKU. Choose the processor for cores, cache and memory bandwidth, and never for I/O.",
        expert="TR PRO tower, 128 lanes and 8 channels on every SKU. I/O is SKU-invariant; cores, cache and CCD bandwidth are not."),
    stats=[Stat(label="Processors", value="12 to 96 cores, 350 W each"), Stat(label="Slots", value="6, with 60 lanes"), Stat(label="M.2 drives", value="4, with 16 lanes"),
           Stat(label="Memory", value="8 slots, up to 2 TB"), Stat(label="Graphics cards", value="two of 300 W or one of 500 W"), Stat(label="Power supply", value="1,000 or 1,350 W"),
           Stat(label="Price", value="$4,958 with 12 cores, page of 2026-12-27")],
)
