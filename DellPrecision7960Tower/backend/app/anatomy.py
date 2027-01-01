"""The 7960 Tower from the side: the safe outside on the left, the front bays, and the machine behind them."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import BAYS, FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_PROJECT = dict(
    novice="A drive with half of the project on it. It is about as long as a finger and sits on a tray with a handle. Press the handle, and it slides out.",
    standard="An NVMe drive of 4 TB with half of the project. Its carrier has a handle and slides out of the front.",
    expert="M.2 NVMe in a front carrier: project volume.")

_PLACE = dict(
    novice="A place in the safe for one drive. It is drawn level with the bay that the drive comes from.",
    standard="Room for one drive in the safe, level with the bay it comes from.", expert="Storage slot for one carrier.")

REGIONS = [
    _r("safe", "outside", "The safe", (2, 2, 17, 36), dict(
        novice="A steel safe somewhere in the office. It isn't a part of the computer. Green is a drive that lies in it.",
        standard="The firm's own safe, not a part of the workstation. Each place in it is level with the bay it belongs to.", expert="Third-party safe. Places line up with the bays.")),
    *[_r(f"place-{n}", "outside", f"Place {n}", (3.5, 5.4 + 8.1 * (n - 1), 14, 7.2), _PLACE, parent="safe") for n in range(1, BAYS + 1)],
    _r("front", "front", "Behind the front", (25, 2, 25, 36), dict(
        novice="The front of the computer. Behind it are four bays, and each can hold one drive on a tray.",
        standard="The front bays, here ordered for four NVMe drives. Dell sells other fronts too, for larger drives.", expert="Front FlexBay, 4 × NVMe configuration.")),
    _r("bay-1", "drive", "Bay 1: system drive", (26.5, 5.4, 22, 7.2), dict(
        novice="The drive with Windows and the programs. The computer starts from it. It slides out just like the others, and that is easy to forget.",
        standard="The drive the machine starts from, with Windows and the programs. In this build it sits in the front as well.", expert="Boot NVMe, front carrier."), parent="front"),
    _r("bay-2", "drive", "Bay 2: project", (26.5, 13.5, 22, 7.2), _PROJECT, parent="front"),
    _r("bay-3", "drive", "Bay 3: project", (26.5, 21.6, 22, 7.2), _PROJECT, parent="front"),
    _r("bay-4", "drive", "Bay 4", (26.5, 29.7, 22, 7.2), dict(
        novice="A fourth place for a drive. It isn't used in this story.", standard="A fourth bay, not used here.", expert="Spare front carrier."), parent="front"),
    _r("processor", "cpu", "Processor", (56, 2, 17, 16.5), dict(
        novice="The part that does the thinking. This computer has one, and it can have up to 60 cores, which means that it can do 60 things at a time.",
        standard="One Intel Xeon processor with 12 to 60 cores.", expert="Single Xeon W, up to 60 cores.")),
    _r("memory", "memory", "Memory", (56, 21.5, 17, 16.5), dict(
        novice="Where the parts of the project lie that are being worked on. It forgets everything when the power goes off.",
        standard="16 slots for up to 4 TB. Its content is gone when the power is off, except for what Windows has moved to the page file on the system drive.", expert="16 × DDR5 RDIMM, 8 channels, up to 4 TB.")),
    _r("graphics", "gpu", "Graphics cards", (79, 2, 19, 22), dict(
        novice="Cards that draw the pictures and do much of the heavy work with film. There is room for four. Two are fitted here.",
        standard="Room for four graphics cards of up to 300 W. Two are fitted in this story.", expert="Up to 4 × 300 W GPUs; 2 here."), grid=[1, 4]),
    _r("screens", "outside", "The screens", (79, 29, 19, 9), dict(
        novice="The screens on the desk. When the computer is off, they show nothing, and they keep nothing.",
        standard="The monitors on the desk, not a part of the workstation. They keep no picture.", expert="Displays. No storage.")),
    _r("left", "count", "Left on the desk", (2, 44, 21, 9), dict(
        novice="Not a part. It says what is still in the computer after the project has gone to the safe.",
        standard="Drawn here, not a part: how much is still in the workstation once the project drives are in the safe. The sizes are made up.", expert="Residual data on the workstation, illustrative.")),
    _r("lock", "lock", "Lock on the front", (27, 44, 21, 9), dict(
        novice="A front cover with a lock. It costs extra. It keeps somebody from taking a drive as they walk past, and it doesn't replace a safe.",
        standard="An optional bezel with a lock in front of the bays. It stops a quick theft by day, and it doesn't replace the safe.", expert="Optional lockable front bezel.")),
    _r("rear-bays", "drive", "Four bays at the back", (52, 44, 14, 9), dict(
        novice="Room for four more drives at the back. They are not ordered here.", standard="An option for four more drives at the back, with a lock of its own. Not ordered here.", expert="Rear FlexBay, optional.")),
    _r("fans", "fan", "Fans", (68, 44, 14, 9), dict(
        novice="Fans that keep the computer cool under heavy work.", standard="Fans that move air through the case, with separate ones for the memory.", expert="System, rear and DIMM fans.")),
    _r("supply", "psu", "Power supply", (84, 44, 14, 9), dict(
        novice="It feeds the computer from the wall socket. The largest one gives its full power only at more than an American office socket has.",
        standard="Up to 2,200 W at 220 V. On 115 V the same supply is rated at 1,500 W and wants a 20 A circuit.", expert="1,500 / 2,200 W Platinum or 1,100 / 1,400 W Gold.")),
]

ANATOMY = IdeaAnatomy(
    id="precision7960", name="Precision 7960 Tower", tagline="A workstation whose drives slide out of the front",
    height=55, left_caption="Outside, and the front", right_caption="Inside the workstation",
    kind_labels={"outside": "not part of the workstation", "front": "the front", "drive": "drives and bays", "cpu": "processor", "memory": "memory", "gpu": "graphics", "count": "a count, not a part", "lock": "lock",
                 "fan": "fans", "psu": "power supply"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a powerful desk computer for people who make films, buildings or machines. Some of them have signed that their work never stays in the office overnight. One answer is to keep the work on a "
               "computer in another building and only look at it from the desk. This computer allows a different one. Its drives sit at the front and slide out. By day the project is inside, as close to the "
               "processor as it can be. In the evening the computer is switched off, and the drives go in a safe. The thing to watch is the one drive that nobody carries to the safe.",
        plain="A powerful computer whose drives slide out at the front. By day the project is inside, and at night its drives lie in a safe. Copies that the programs made may still be on the drive that stays.",
        standard="The Precision 7960 Tower is a workstation with one Xeon processor, up to four graphics cards and bays for drives behind its front. A project that may not stay overnight lives on two of those drives, "
                 "at full speed by day and in a safe by night. A thin client reaches the same end by keeping the work in a data center. Here it is on the desk all day, and so programs leave copies on the system drive.",
        technical="Single-socket Xeon tower with 4 front M.2 NVMe carriers. Project volumes come out nightly after a clean shutdown. Residue on the boot carrier: media cache at its default path, temp, page file. Pull that carrier too for zero.",
        expert="Removable front NVMe as physical data control. Mind the boot drive."),
    stats=[Stat(label="Drives behind the front", value="up to 4 NVMe, 4 TB each"), Stat(label="Processor", value="one Xeon, up to 60 cores"), Stat(label="Memory", value="up to 4 TB, 16 slots"),
           Stat(label="Graphics cards", value="up to 4"), Stat(label="Power supply", value="up to 2,200 W"), Stat(label="Lock on the front", value="optional"), Stat(label="Fastest network port", value="10 Gb/s")],
)
