"""The Pro Precision 9 T4 from the side, and above it the model laid across whatever holds it.

One colour for each place: yellow on the first card, blue on the second, orange
in ordinary memory. Outlines were traced by eye on Dell's exploded picture on
2026-12-30.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, LivePicture, Stat, outline, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("model", "ledger", "The model, one GB to a square: yellow on the first card, blue on the second, orange in ordinary memory", (2, 2, 96, 11), dict(
        novice="Drawn here, not a part. It is the AI model, a file of 129.3 gigabytes, with one square for each. The colour says where that piece is just now. Orange is the slow place.",
        standard="Not a part. The 129.3 GB of the model, coloured by where they lie: first card, second card, or ordinary memory.", expert="Weights by location, 1 GB per cell."), grid=[43, 3]),
    _r("tower", "chassis", "The tower, from the side", (2, 16, 70, 42), dict(
        novice="A large, heavy desktop computer for professional work. It stands under a desk and has room inside for two big cards.", standard="The Dell Pro Precision 9 T4, a tower with one Xeon processor, 16 memory slots and six card slots.",
        expert="PW9T4260: Xeon 600, 16 DIMMs, 6 slots, 1,500 or 2,400 W.")),
    _r("fans", "fan", "Fans", (4, 20, 8, 36), dict(
        novice="They pull air over the cards and the processor.", standard="System fans at the front, back and bottom, with shrouds that lead the air over the cards.", expert="Front, rear and bottom fans, two shrouds."), parent="tower"),
    _r("memory", "dimm", "Ordinary memory", (15, 20, 17, 20), dict(
        novice="The computer's own memory. There is a great deal of it, and it is many times slower than the memory on a graphics card. What doesn't fit on a card has to wait here.",
        standard="16 slots, up to 4 TB; the machine tested had 256 GB in eight of them. By the twin's arithmetic a GB here takes about eight times as long as a GB on a card.",
        expert="8 channels DDR5-6400, 16 DIMMs. 256 GB as tested."), gauge="up", parent="tower"),
    _r("processor", "cpu", "Processor", (15, 46, 17, 10), dict(
        novice="The main processor. It works through the part of the model that didn't fit on a card.", standard="One Xeon of up to 86 cores. The part of the model left in memory is its to work through.",
        expert="Xeon 698X as tested, 86 cores."), parent="tower"),
    _r("card-1", "gpu", "First graphics card", (38, 20, 32, 9), dict(
        novice="A graphics card with 96 gigabytes of very fast memory of its own. What lies in that memory can be worked through quickly.",
        standard="An RTX PRO 6000 Max-Q: 96 GB of its own memory, 300 W, in a Gen5 x16 slot.", expert="RTX PRO 6000 Blackwell Max-Q, 96 GB, 300 W."), gauge="right", parent="tower"),
    _r("card-2", "gpu", "Second graphics card", (38, 34, 32, 9), dict(
        novice="A second card of the same kind. It is no quicker than the first. What it brings is room.",
        standard="The same card again, in the other Gen5 x16 slot. Its use here is its 96 GB.", expert="Second RTX PRO 6000 Max-Q, second x16 slot."), gauge="right", parent="tower"),
    _r("drive", "drive", "Drive", (38, 47, 14, 9), dict(
        novice="Where the model lies when the computer is off.", standard="The drive the model is read from, up to four on the board and more in the front bay.", expert="NVMe, Gen5."), parent="tower"),
    _r("supply", "supply", "Power supply", (56, 47, 14, 9), dict(
        novice="It has to feed both cards and the processor.", standard="1,500 or 2,400 W. The machine tested had the larger.", expert="1,500 W or 2,400 W."), parent="tower"),
    _r("speed", "ledger", "Tokens for one person", (76, 16, 22, 11), dict(
        novice="Drawn here, not a part. How many words, or pieces of words, the machine writes in a second.", standard="Not a part. The speed measured in a published test, for one user.", expert="Single-user output, tok/s, as published."),
       gauge="right"),
    _r("first-word", "ledger", "Wait for the first", (76, 30, 22, 10), dict(
        novice="Drawn here, not a part. How long you look at an empty screen after asking.", standard="Not a part. Seconds until the first token, from the same test.", expert="TTFT.")),
    _r("token-time", "ledger", "One token, 1 ms a square", (76, 43, 22, 15), dict(
        novice="Drawn here, not a part. How long one word takes, with a square for each thousandth of a second. Orange squares go on the part that waits in ordinary memory.",
        standard="Not a part. The time for one token. The total is measured; the split by colour is the twin's own arithmetic.", expert="Per-token latency, split by a linear per-GB estimate."), grid=[11, 3]),
]

#: When the picture was last looked at, and its edges on that screen.
PICTURES_SEEN = "2026-12-30"
_FRAME = (390, 0, 1050, 813)

LIVE_PICTURES = [
    LivePicture(
        id="major-components", label="All parts",
        image_url="https://dl.dell.com/content/guides/public/Html/dell-pro-precision-9tower-t4-pw9t4260_sm/images/GUID-94CDCD67-36DD-41F0-88BC-66FD14932655-low.jpg",
        page_url="https://www.dell.com/support/manuals/en-us/dell-pro-precision-xl-pw9t4260-desktop/dell-pro-precision-9tower-t4-pw9t4260_sm/major-components-of-dell-pro-precision-9-t4-pw9t4260?guid=guid-b3969941-b83a-409c-9ff9-0d71c0f704ce&lang=en-us",
        page_label="Major components, Dell Pro Precision 9 T4 service manual", width=1950, height=2400, front="angled", credit="Dell Technologies, shown from dell.com",
        caption="The tower taken apart. The picture shows one graphics card; the second one of the story goes into the other long slot.",
        hotspots=[outline("tower", (580, 490, 858, 711), _FRAME, 8, "Computer chassis"),
                  outline("card-1", (507, 602, 614, 676), _FRAME, 15, "Graphics card"),
                  outline("drive", (507, 527, 536, 546), _FRAME, 17, "Solid state drive"),
                  outline("memory", (507, 469, 545, 502), _FRAME, 19, "Memory module", "One module; there are 16 slots."),
                  outline("processor", (518, 342, 564, 375), _FRAME, 23, "Processor"),
                  outline("supply", (618, 146, 700, 239), _FRAME, 27, "Power supply unit"),
                  outline("fans", (507, 73, 582, 191), _FRAME, 28, "Rear system fan", "One of several.")]),
]

ANATOMY = IdeaAnatomy(
    id="t4", name="Dell Pro Precision 9 T4", tagline="A workstation tower with room for two cards of 96 GB",
    height=60, left_caption="The tower", right_caption="What one person sees",
    kind_labels={"ledger": "a count, not a part", "chassis": "the case", "fan": "fans", "dimm": "ordinary memory", "cpu": "processor", "gpu": "graphics cards", "drive": "drive", "supply": "power supply"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS), live_pictures=LIVE_PICTURES,
    overview=L(
        novice="This is a large desktop computer that can run a big AI model for the people in one office, without sending anything out of the house. The model in this story is too big for one graphics card. The part that "
               "doesn't fit has to wait in ordinary memory, and that part slows down every word. A second card gives the waiting part a place, and the machine writes nearly three times as fast. For a model that "
               "fits on one card, the second does almost nothing for one person.",
        plain="A workstation that can hold two big graphics cards. With a model too large for one card, the second makes it nearly three times as fast. With a smaller model it hardly helps one person.",
        standard="The Dell Pro Precision 9 T4 takes two graphics cards of 96 GB. In a published test a model of 129.3 GB ran at 30.3 tokens a second on one card, with a quarter of it in ordinary memory, and at 83.7 on two. The second "
                 "card brought room and not speed. A model that fits on one card gained 2%.",
        technical="Xeon 600 tower with 2 × RTX PRO 6000 Max-Q. 129.3 GB model: 30.3 tok/s with 33.3 GB offloaded, 83.7 fully resident. 60.9 GB model: 166.9 against 170.6. Size the GPU memory to the model first.",
        expert="2.76× single-user from offload elimination; 1.02× when the model already fits. Capacity, then throughput."),
    stats=[Stat(label="Graphics cards", value="up to two of 96 GB, 300 W each"), Stat(label="Processor tested", value="Xeon 698X, 86 cores"), Stat(label="Memory", value="16 slots, up to 4 TB"),
           Stat(label="Power supply", value="1,500 or 2,400 W"), Stat(label="Price", value="from $5,902, page of 2026-12-28"), Stat(label="Second card adds", value="$15,550")],
)
