"""The DLm8700 between a mainframe and its disks, and the tape library that is not there.

Dell's drawing of the architecture is shown beside it. Its outlines were
measured on Dell's page on 2026-12-29.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, LivePicture, Stat, outline, sources_of

from .facts import ENGINES, FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_ENGINE = dict(
    novice="A computer that pretends to be 512 tape machines. It answers every order the mainframe gives, winding and rewinding included, and writes the data to disk.",
    standard="A tape engine, which Dell calls a VTE. It answers as up to 512 tape drives and has four channels to the mainframe.",
    expert="VTE: 512 emulated devices, 4 × FICON.")
_SWITCH = dict(
    novice="A network box between the engines and the disks. There are two, so that one can fail.",
    standard="One of two data switches between the tape engines and the storage.",
    expert="10/25 GbE data switch, one of a pair.")

REGIONS = [
    _r("mainframe", "host", "Mainframe", (2, 2, 14, 31), dict(
        novice="A very large computer that runs a company's oldest and most important programs. It believes that it is writing to tape.",
        standard="The customer's mainframe. Its jobs name tape drives, and it finds 3490 or 3590 drives where it looks for them.",
        expert="z/OS host; sees 3490 or 3590 devices.")),
    _r("tape-list", "ledger", "Thrown away, by the tape list", (2, 38, 14, 15), dict(
        novice="The mainframe keeps a list of all its tapes. This is how much of it has been marked as thrown away. It is a line in a list and says nothing about the disks.",
        standard="The tape manager's own count of scratched tapes. It runs on the mainframe and isn't a part of the library.",
        expert="Scratched TB per the tape management catalog, not per the file system.")),
    _r("engines", "engine", "Six tape engines", (25, 2, 22, 31), dict(
        novice="The part of the DLm8700 that plays the tape machines. Together the six pretend to be 3,072 of them.",
        standard="Six tape engines, 3,072 pretend drives in all. Setups of several racks can have up to eight engines.",
        expert="6 VTEs, 3,072 devices. Up to 8 in a multi-rack setup.")),
    *[_r(f"engine-{i + 1}", "engine", f"Engine {i + 1}", (26.2 + 10.1 * (i % 2), 5.2 + 9.2 * (i // 2), 9.5, 8.4), _ENGINE, parent="engines") for i in range(ENGINES)],
    _r("switch-1", "switch", "Data switch 1", (52, 2, 9, 14), _SWITCH),
    _r("switch-2", "switch", "Data switch 2", (52, 19, 9, 14), _SWITCH),
    _r("robot", "ghost", "Tape robot and shelves", (25, 38, 17, 15), dict(
        novice="In a real tape library an arm fetches cartridges from shelves. There is no arm and there are no shelves here. The outline only shows what is missing.",
        standard="Not there. A real library has a robot, shelves and cartridges. They are drawn in outline to show what the mainframe thinks it is talking to.",
        expert="Absent. No robotics, slots or media.")),
    _r("real-drives", "ghost", "Real tape drives", (44, 38, 17, 15), dict(
        novice="The number of real tape machines in the box. It is zero, on every step.",
        standard="Not there either. 3,072 drives are answered for and none is installed.",
        expert="Absent. Physical drives: 0.")),
    _r("storage", "array", "Storage", (66, 2, 32, 51), dict(
        novice="Ordinary storage machines full of disks. Everything the mainframe calls a tape ends up here.",
        standard="The storage behind the engines: by default up to four Data Domain and two PowerScale systems.",
        expert="Backend: up to 4 × Data Domain and 2 × PowerScale by default.")),
    _r("folder", "files", "Tapes, 5 TB to a square", (67.2, 5.2, 29.6, 36), dict(
        novice="All the tapes, which are really files. Blue squares are tapes in use. Yellow squares are tapes that have been thrown away and are still there. Dark squares are free.",
        standard="The tape library as files. Blue is in use, yellow is scratched and still on disk, dark is free. When room is needed, the oldest yellow ones go first.",
        expert="The VOLSER files: active blue, scratched yellow, free dark."), grid=[10, 10], parent="storage"),
    _r("fullness", "ledger", "How full. Erasing starts at 85%", (67.2, 43, 29.6, 8.8), dict(
        novice="A bar drawn for this page, not a part. When it reaches 85%, the library erases the oldest thrown away tapes until it is back at 80%.",
        standard="Drawn here, not a part: the share of the library in use. At 85%, Dell's default, erasing starts and wins back 5%.",
        expert="Utilisation against the 85% space erase policy, 5% recovered per pass."), gauge="right", parent="storage"),
]

_FRAME = (0, 25, 1440, 789)
LIVE_PICTURES = [
    LivePicture(
        id="architecture", label="Dell's drawing",
        image_url="https://dl.dell.com/content/guides/public/Html/dlm_p_user_guide_8700_u_dd_7_0/images/GUID-422D7F30-7B31-4942-984B-1769DED5FF42-low.png",
        page_url="https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/dlm8700-architecture?guid=guid-9fe2cae1-2d7c-4210-932a-eca062e37334&lang=en-us",
        page_label="DLm8700 architecture, Dell DLm8700 User Guide",
        width=1577, height=837, front="left", credit="Dell Technologies, shown from dell.com",
        caption="Dell's drawing of the DLm8700: the customer's mainframe on the left, the tape engines, two data switches, and the storage. It shows eight engines, and this page counts with six.",
        hotspots=[outline("mainframe", (9, 352, 207, 483), _FRAME), outline("engines", (428, 77, 559, 759), _FRAME, None, "VTE", "Dell draws eight engines, numbered 1 to 8 from the bottom."),
                  outline("switch-1", (879, 341, 1011, 406), _FRAME), outline("switch-2", (879, 427, 1011, 492), _FRAME), outline("storage", (1168, 56, 1431, 779), _FRAME)]),
]
#: When the picture was last looked at.
PICTURES_SEEN = "2026-12-29"

ANATOMY = IdeaAnatomy(
    id="dlm8700", name="Disk Library for mainframe DLm8700", tagline="Disk storage that a mainframe takes for a room full of tape drives",
    height=55, left_caption="The mainframe, which believes in tape", right_caption="The disks, where the tapes are files",
    kind_labels={"host": "mainframe", "ledger": "a count, not a part", "engine": "tape engines", "switch": "switches", "ghost": "not there", "array": "storage", "files": "the tapes, as files"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS), live_pictures=LIVE_PICTURES,
    overview=L(
        novice="Many banks still run programs that write to tape, because the programs are old and they work. This product pretends to be thousands of tape machines so that nobody has to "
               "touch the programs. Behind the act, every tape is a file on ordinary disks. That includes the way a tape is thrown away. On a shelf, a tape nobody needs is simply written over one "
               "day. Here the file stays where it is and takes up room, until the disks are nearly full or its time has run out. So the space comes back later than you would think, and a tape thrown "
               "away by mistake can often be saved.",
        plain="The DLm8700 tells a mainframe that it is up to 3,072 tape drives. It has none, and each tape is a file on disk. A tape marked as thrown away keeps its room on the disk until "
              "the library is 85% full or the tape's time is up.",
        standard="The DLm8700 lets a mainframe go on writing to tape when there is no tape. Tape engines answer as up to 512 drives each, and every tape is one file on Data Domain or PowerScale storage. "
                 "Marking a tape as scratch frees nothing. By default the oldest scratched tapes are erased when the library is 85% full, and a time to live can be set as well. Until "
                 "then the tape can come back.",
        technical="Virtual tape library: 512 devices per VTE, one file per VOLSER. Scratched volumes keep their data until the space policy (85%, 5% recovered, oldest first) or a TTL erases them.",
        expert="VTL for z/OS. Scratch is a status, not a delete: reclaim by the 85% space policy or TTL."),
    stats=[Stat(label="Tape drives the mainframe sees", value="up to 3,072 with six engines"), Stat(label="Tape drives inside", value="0"), Stat(label="Erasing starts", value="85% full, by default"),
           Stat(label="Erased each time", value="5%, the oldest first"), Stat(label="To the mainframe", value="32 Gb FICON, four to an engine"),
           Stat(label="Storage behind it", value="up to 4 Data Domain, 2 PowerScale"), Stat(label="Library in this story", value="500 TB")],
)
