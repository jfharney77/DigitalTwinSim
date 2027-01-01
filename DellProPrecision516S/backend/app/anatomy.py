"""Two laptops one above the other, their batteries to scale, and the hours above them."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import BIG_WH, FACTS, SMALL_WH
from .leveling import L

#: Map units for a watt-hour, the same for both batteries.
_WIDE = 0.3


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _laptop(who: str, top: float, parts: list[tuple[str, str, str, dict[str, str]]]) -> list[IdeaRegion]:
    """Five parts inside a laptop: two above, three below."""
    boxes = [(38, 3.2, 20.2, 6.8), (58.8, 3.2, 20.2, 6.8), (38, 10.6, 13.2, 6.6), (51.9, 10.6, 13.2, 6.6), (65.8, 10.6, 13.2, 6.6)]
    return [_r(f"{who}-{key}", kind, label, (x, top + y, w, h), desc, parent=f"{who}-laptop")
            for (x, y, w, h), (key, kind, label, desc) in zip(boxes, parts)]


REGIONS = [
    _r("clock", "clock", "Hours on battery: the 16S above, the 7 16 below", (2, 2, 96, 10), dict(
        novice="Not a part of any laptop. Each square is an hour that has begun since the chargers were pulled. The upper row belongs to the 16S, the lower row to its sister. "
               "A row stops growing when its laptop goes dark.",
        standard="Drawn here, not a part. One square for each hour begun, up to 25: the upper row for the 16S, the lower for the 7 16.",
        expert="Runtime in hours, 16S over 7 16. A clock, not hardware."), grid=[25, 2]),
    _r("small-battery", "pack", "Battery of the 16S", (2, 15, SMALL_WH * _WIDE, 18), dict(
        novice="The smaller of the two batteries. Its width shows how much it holds: 70 watt-hours, enough to keep a 7-watt lamp lit for ten hours.",
        standard="70 Wh in three cells, drawn to the same scale as the one below. Some countries also sell the laptop with 57 Wh.",
        expert="3-cell, 70 Wh. 57 Wh in some regions."), gauge="right"),
    _r("big-battery", "pack", "Battery of the 7 16", (2, 36, BIG_WH * _WIDE, 18), dict(
        novice="The larger battery, 96 watt-hours. It holds over a third more than the one above it.",
        standard="96 Wh in six cells, 37% more than the 16S.",
        expert="6-cell, 96 Wh."), gauge="right"),
    _r("small-laptop", "laptop", "Pro Precision 5 16S", (37, 15, 43, 18), dict(
        novice="The laptop this page is about. It is made for technical work and has a 16-inch screen, but the hungriest parts have been left out.",
        standard="Dell's Pro Precision 5 16S, model PW516260: a 16-inch workstation sold only with graphics inside the processor. It starts at 4.20 lb.",
        expert="PW516260. iGPU only, from 4.20 lb.")),
    *_laptop("small", 15, [
        ("screen", "screen", "Plain LCD screen", dict(
            novice="An ordinary screen with a lamp behind it. The tested one shows 2,560 by 1,600 dots.",
            standard="An IPS panel. The tested laptop has 2,560 x 1,600 at 500 nits. Dell also sells simpler ones with 1,920 x 1,200.",
            expert="IPS, QHD+ as tested, FHD+ options.")),
        ("cpu", "cpu", "Processor that also draws", dict(
            novice="The one large chip in this laptop. It does the thinking, and a corner of it draws everything you see on the screen.",
            standard="The tested Core Ultra X9 388H has Arc Pro B390 graphics inside. Several cheaper processors for this laptop have smaller graphics.",
            expert="Core Ultra X9 388H with Arc Pro B390 as tested. x6H parts: Intel Graphics.")),
        ("card", "absent", "No graphics card", dict(
            novice="An empty place, drawn here to compare. Its sister has a separate chip for drawing. This laptop can't be bought with one.",
            standard="Drawn as a gap. Dell sells the 16S without any separate graphics chip, so nothing here draws current.",
            expert="No dGPU option.")),
        ("first", "board", "One drive", dict(
            novice="Where the files are kept. This one is a small card without moving parts.",
            standard="One M.2 solid-state drive, from 256 GB to 2 TB on the data sheet.",
            expert="Single M.2 SSD, up to 2 TB.")),
        ("second", "absent", "No second drive", dict(
            novice="Another gap. Dell's list for this laptop names one drive.",
            standard="Drawn as a gap: the data sheet lists only a single drive.",
            expert="One SSD on the data sheet.")),
    ]),
    _r("big-laptop", "laptop", "Pro Precision 7 16", (37, 36, 43, 18), dict(
        novice="The bigger sister, here for comparison. The same screen size, with nearly everything a designer could ask for.",
        standard="Dell's Pro Precision 7 16 as it was tested: RTX PRO 3000, OLED, two drives, from 4.78 lb. Not every version of it has all of these.",
        expert="Pro Precision 7 16 as reviewed: RTX PRO 3000, tandem OLED, 2 × SSD.")),
    *_laptop("big", 36, [
        ("screen", "screen", "Fast 4K OLED screen", dict(
            novice="A very fine screen in which every dot makes its own light. It can change its picture 120 times a second.",
            standard="A 3,840 x 2,400 OLED at up to 120 pictures a second, 500 nits.",
            expert="UHD+ tandem OLED, 120 Hz VRR.")),
        ("cpu", "cpu", "Processor", dict(
            novice="The main chip. In office work and in plain calculating it is about as fast as the one in the 16S.",
            standard="In the review's processor tests the two laptops are within a few percent of each other.",
            expert="CPU rendering on a par with the 16S.")),
        ("card", "gpu", "Graphics card", dict(
            novice="A second large chip with its own memory, made for drawing. It takes some current even when there is nothing to draw.",
            standard="NVIDIA RTX PRO 3000 with 12 GB of its own memory. It draws a 3D scene 2.7 times as fast as the 16S's processor.",
            expert="RTX PRO 3000 Blackwell, 12 GB GDDR7.")),
        ("first", "board", "First drive", dict(
            novice="One of two storage cards that share the work.",
            standard="One of two 1 TB drives, joined so that they work as one fast drive.",
            expert="1 TB Gen5, half of a RAID 0.")),
        ("second", "board", "Second drive", dict(
            novice="The other storage card. Each wants a little current of its own.",
            standard="The second 1 TB drive of the pair.",
            expert="1 TB Gen5, other half of the RAID 0.")),
    ]),
    _r("small-scene", "scene", "Scene on the 16S", (86, 15, 12, 18), dict(
        novice="Not a part. A picture of a building that has to be worked out by the computer. The block fills up as the picture gets done.",
        standard="Drawn here, not a part: a 3D scene that the 7 16 finishes in ten minutes, and how far the 16S has come with it.",
        expert="Render job, 16S progress. Not hardware."), gauge="up"),
    _r("big-scene", "scene", "Scene on the 7 16", (86, 36, 12, 18), dict(
        novice="The same picture on the other laptop. Not a part either.",
        standard="The same 3D scene on the 7 16. Drawn here, not a part.",
        expert="Same render job, 7 16 progress."), gauge="up"),
]

ANATOMY = IdeaAnatomy(
    id="pro-precision-5-16s", name="Pro Precision 5 16S", tagline="A 16-inch workstation laptop without a graphics card",
    height=56, left_caption="Batteries, to scale", right_caption="The next day's scene",
    kind_labels={"clock": "hours, not a part", "pack": "batteries", "laptop": "the two laptops", "screen": "screens", "cpu": "processors", "gpu": "graphics card",
                 "board": "drives", "absent": "not there", "scene": "a job, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a laptop for engineers and designers. Its battery is smaller than the one in its bigger sister, and yet it ran for a whole day and night in a test, while "
               "the sister was dark after half a day. It has no separate chip for drawing, a simpler screen and only one drive, and its processor is thrifty. The saving has a "
               "price: when a large picture has to be computed, it needs almost three times as long.",
        plain="A work laptop with a small battery that lasts longer than its bigger sister's. It leaves out the hungry parts, and its processor is thrifty. Drawing a large 3D "
              "picture takes it almost three times as long.",
        standard="The Pro Precision 5 16S is a 16-inch workstation with graphics inside the processor only. In the same office test its 70 Wh lasted 24 hours 43 minutes, "
                 "and the 96 Wh of the Pro Precision 7 16 lasted 11 hours 43 minutes. The 7 16 also has to feed a graphics card, a 4K OLED and two drives. A 3D scene "
                 "then takes the 16S 2.7 times as long.",
        technical="70 Wh at a mean 2.83 W against 96 Wh at 8.19 W. No dGPU, IPS panel, one SSD, and an efficient Intel SoC; the AMD 16S draws 4.64 W with no dGPU "
                  "either. GPU rendering runs at 37% of an RTX PRO 3000.",
        expert="iGPU-only 16-inch workstation: 24:43 on 70 Wh against 11:43 on 96 Wh for the RTX PRO 3000 sister, at 0.37× its render rate."),
    stats=[Stat(label="Battery", value="70 Wh, or 57 in some countries"), Stat(label="Office test", value="24 h 43 min as tested"), Stat(label="Average draw", value="2.83 W, worked out"),
           Stat(label="Graphics", value="inside the processor"), Stat(label="Screen", value="16 inches, LCD"), Stat(label="Weight", value="from 4.20 lb (1.9 kg)"),
           Stat(label="Adapter", value="100 W as tested")],
)
