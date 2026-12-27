"""Server-anatomy data: the Dell PowerEdge R760xd2 as a block map.

A plan view with the front at the LEFT, so the air runs left to right in the
order it meets the parts: the front row of twelve 3.5-inch disks, the middle
row of twelve, the fan assembly, the two processors with their memory, then
the rear: the rear drive module, the PCIe riser, the BOSS-N1 module and the
two power supplies. That order is the lesson, and the tests pin it: both
drive rows lie wholly in front of the processors, and the rear module lies
behind them.

Placement is a logical drawing, not millimetres. Dell's "Inside the system"
figures name the parts (rear drive module, DIMM slots, processor heat sinks,
cooling fan assembly, PSU, BOSS-N1 module, PCIe slots) but their positions
were not read from the drawings; that the fans sit behind the middle row and
the rear module behind the processors is the twin's reading, and the README
says so.
"""

from __future__ import annotations

from .engine import FANS, FRONT_DRIVES, HDD_BUSY_W, HDD_IDLE_W, HDD_LIMIT_C, MIDDLE_DRIVES
from .leveling import L
from .models import ServerAnatomy, ServerRegion, SourceLink, Stat
from .rules import (
    AIR_URL,
    DRIVES_URL,
    ENV_URL,
    FAN_URL,
    INSIDE_URL,
    MATRIX_URL,
    MAX_TDP_W,
    PRODUCT_URL,
    PSU_URL,
)

__all__ = ["ANATOMY", "AIRFLOW_INTRO", "AIRFLOW_INTRO_TITLE"]

DRIVE_SPEC_URL = "https://docs.oracle.com/en/servers/options/hdd-ssd/hdd-specifications/twentytwo-tb-sas-hdd-spec/index.html"  # noqa: E501


def _cpu(n: int, y: float) -> ServerRegion:
    return ServerRegion(
        id=f"cpu{n}", kind="cpu", label=f"Processor {n}", x=44, y=y, w=13, h=11,
        description=L(
            novice=(
                f"Processor {n}, an Intel Xeon chip under a large metal heat sink. It turns "
                f"its electricity into heat, and the heat sink hands that heat to the air "
                f"blowing through its fins. In this server the air it gets is not fresh "
                f"room air: it has already passed 24 hard disks. That is why Dell lets "
                f"this server take processors of at most {MAX_TDP_W} watts, and none that "
                f"big in a 45 °C room."
            ),
            standard=(
                f"Processor {n}: a 4th or 5th Gen Xeon Scalable under a 2U standard heat "
                f"sink. Table 3 lists 125, 150, 165 and {MAX_TDP_W} W rows only, NA above "
                f"150 W in configuration 1, and the A4 list bars {MAX_TDP_W} W. It breathes "
                f"the wake of both drive rows."
            ),
            expert=f"CPU {n}: Xeon (4th/5th Gen), 2U STD HSK, {MAX_TDP_W} W max; inlet = drive-row wake.",
        ),
    )


def _dimms(n: int, y: float) -> ServerRegion:
    return ServerRegion(
        id=f"dimms{n}", kind="dimm", label=f"DIMMs {n}", x=59, y=y, w=7, h=11,
        description=L(
            novice=(
                f"The memory beside processor {n}: eight slots for DDR5 memory sticks. "
                f"The whole server holds sixteen. The 96 GB sticks run warm enough that "
                f"Dell only allows them in a room of 30 °C or less."
            ),
            standard=(
                f"Processor {n}'s eight of the 16 DDR5 RDIMM slots (up to 1.5 TB in all). 5600 MT/s DIMMs "
                f"run at 4800 MT/s here, the processor's limit (product page). The 96 GB "
                f"DIMMs need a 30 °C ambient in every configuration (matrix notes)."
            ),
            expert=f"CPU {n}: 8 of 16 DDR5 RDIMM slots; 96 GB DIMMs capped at 30 °C.",
        ),
    )


ANATOMY = ServerAnatomy(
    id="poweredge-r760xd2",
    name="Dell PowerEdge R760xd2",
    vendor="Dell Technologies",
    form_factor="2U two-socket storage server",
    generation="16th generation PowerEdge",
    year=2023,
    width=100,
    height=38,
    regions=[
        ServerRegion(
            id="drives-front", kind="storage", label="Front row: 12 disks", x=1, y=1, w=15, h=36,
            description=L(
                novice=(
                    f"The front row: twelve large 3.5-inch hard disks, the first thing the "
                    f"room air touches. A busy disk uses about {HDD_BUSY_W:g} watts and an "
                    f"idle one about {HDD_IDLE_W:g}, and the disk maker allows it to run "
                    f"at up to {HDD_LIMIT_C:g} °C. These disks get the coolest air in the box."
                ),
                standard=(
                    f"Twelve 3.5-inch SAS/SATA bays (up to 264 TB on the product page). The "
                    f"twin's disk is a 22 TB 7,200 rpm SAS drive: {HDD_BUSY_W:g} W at maximum "
                    f"workload, {HDD_IDLE_W:g} W idle, {HDD_LIMIT_C:g} °C maximum sustained "
                    f"(Oracle's specification, standing in for every maker)."
                ),
                expert=f"12 x 3.5-inch SAS/SATA; {HDD_BUSY_W:g} W busy, {HDD_LIMIT_C:g} °C max.",
            ),
        ),
        ServerRegion(
            id="drives-mid", kind="storage", label="Middle row: 12 disks", x=18, y=1, w=15, h=36,
            description=L(
                novice=(
                    "The middle row: twelve more disks, sitting right behind the front row. "
                    "They never get room air. They get the air the front row has already "
                    "warmed, so they always run a little hotter than the same disk in front."
                ),
                standard=(
                    "The mid bay: twelve more 3.5-inch SAS/SATA drives (up to 264 TB). Its "
                    "inlet is the front row's outlet, so the same disk runs hotter here, and "
                    "the two rows together are a wall the fans must pull air through."
                ),
                expert="Mid bay 12 x 3.5-inch; inlet = front-row outlet; adds impedance.",
            ),
        ),
        ServerRegion(
            id="fans", kind="cooling", label="Fans", x=35, y=1, w=6, h=36,
            description=L(
                novice=(
                    f"The fans: up to {FANS} of them, all of the standard kind, that can be "
                    f"swapped while the server runs. They pull air through both rows of "
                    f"disks and push it over the processors. They speed up only as much as "
                    f"the neediest part requires, and in this server that part is often a disk."
                ),
                standard=(
                    f"Up to {FANS} hot-swappable standard (STD) fans, the only type listed "
                    f"(ISM, Table 1). The twin's controller runs them at the lowest duty that "
                    f"holds every processor and disk under its limit, and says which part set it."
                ),
                expert=f"{FANS} x STD fan; duty = min over parts' limits; reports the setter.",
            ),
        ),
        _cpu(1, 1),
        _dimms(1, 1),
        _cpu(2, 26),
        _dimms(2, 26),
        ServerRegion(
            id="drives-rear", kind="storage", label="Rear drives", x=69, y=1, w=13, h=12,
            description=L(
                novice=(
                    "The rear drive module: up to four more drives at the back. They sit in "
                    "the hottest air in the server, the air the processors have just warmed. "
                    "Dell does not allow this module at all in a room above 35 °C."
                ),
                standard=(
                    "Rear module: 4 x 3.5-inch SAS/SATA, 4 x 2.5-inch NVMe in carriers, "
                    "2 x 2.5-inch NVMe, or 4 x E3.S. Not supported in fresh-air, A3 or A4 "
                    "rooms. The twin places it in the processors' exhaust."
                ),
                expert="Rear: 4 x 3.5 / 4 x 2.5 NVMe / 2 x 2.5 NVMe; barred A3/A4.",
            ),
        ),
        ServerRegion(
            id="riser", kind="riser", label="PCIe / GPU", x=69, y=15, w=13, h=10,
            description=L(
                novice=(
                    "The expansion slots, where extra cards plug in, including an optional "
                    "small graphics card. Dell allows a graphics card only in one layout of "
                    "this server, and only in a room of 30 °C or less."
                ),
                standard=(
                    "Five PCIe Gen 4 slots, slot 5 for the internal PERC. Accelerators up to "
                    "2 x 75 W, 75 W + 150 W or 1 x 180 W (product page); the matrix supports "
                    "GPUs only in configuration 3, at 30 °C."
                ),
                expert="PCIe Gen4 x5; GPU only cfg 3, 30 °C (Table 4).",
            ),
        ),
        ServerRegion(
            id="boss", kind="boot", label="BOSS-N1", x=69, y=27, w=13, h=10,
            description=L(
                novice=(
                    "A small card that holds two tiny drives for the operating system, so the "
                    "big disks are left for data. Dell does not allow it in rooms above 35 °C, "
                    "and the 960 GB version needs 30 °C in two of the layouts."
                ),
                standard=(
                    "BOSS-N1 (M.2) boot module: not supported in fresh-air, A3 or A4 rooms; "
                    "the 960 GB module needs a 30 °C ambient in configurations 2 and 3."
                ),
                expert="BOSS-N1: barred A3/A4; 960 GB at 30 °C in cfg 2/3.",
            ),
        ),
        ServerRegion(
            id="psus", kind="power", label="PSUs", x=84, y=1, w=15, h=36,
            description=L(
                novice=(
                    "Two power supplies. In a warm room Dell wants both fitted and sharing "
                    "the load, and does not support the server if one of them fails there. "
                    "The 1,100 and 1,400 watt supplies give only 1,050 watts on a 110-volt "
                    "outlet."
                ),
                standard=(
                    "700 W to 1,800 W AC supplies and an 1,100 W -48 V DC unit; the 1,100 W and "
                    "1,400 W mixed-mode units give 1,050 W at 100 to 120 V. Two PSUs in "
                    "redundant mode are required in fresh-air, A3 and A4 rooms."
                ),
                expert="PSU 700-1800 W; 1100/1400 W derate to 1050 W low line; 2 PSUs at A3/A4.",
            ),
        ),
    ],
    stats=[
        Stat(label="Form factor", value="2U, 86.8 mm tall, 481.6 mm wide, 837 mm deep; up to 46.3 kg"),
        Stat(label="Processors", value=f"Up to two 4th or 5th Gen Intel Xeon Scalable; {MAX_TDP_W} W at most (ISM matrix notes)"),
        Stat(label="Memory", value="16 DDR5 RDIMM slots, up to 1.5 TB; 5600 MT/s DIMMs run at 4800 MT/s"),
        Stat(label="Drives", value=f"{FRONT_DRIVES} front + {MIDDLE_DRIVES} middle 3.5-inch SAS/SATA, plus a rear module of up to 4"),
        Stat(label="Cooling", value=f"Up to {FANS} standard hot-swappable fans; 2U standard heat sinks"),
        Stat(label="Room", value="A2 10 to 35 °C, A3 5 to 40 °C, A4 5 to 45 °C; less 1 °C per 300, 175 or 125 m above 900 m"),
        Stat(label="The twin's disk", value=f"22 TB 7,200 rpm SAS: {HDD_BUSY_W:g} W busy, {HDD_IDLE_W:g} W idle, {HDD_LIMIT_C:g} °C maximum (Oracle)"),
        Stat(label="Estimates", value="Fan airflow, drive-wall impedance, wake, heat-sink resistance and the 86 °C processor target are the twin's"),
        Stat(label="Availability", value="Dell US product page, 2026-12-10: Contact Sales, no list price"),
    ],
    sources=[
        SourceLink(label="Dell US product page: PowerEdge R760xd2 (specifications)", url=PRODUCT_URL),
        SourceLink(label="R760xd2 Installation and Service Manual: thermal restriction matrix (Tables 3 and 4, notes)", url=MATRIX_URL),
        SourceLink(label="R760xd2 Installation and Service Manual: thermal air restrictions", url=AIR_URL),
        SourceLink(label="R760xd2 Installation and Service Manual: environmental specifications", url=ENV_URL),
        SourceLink(label="R760xd2 Installation and Service Manual: PSU specifications", url=PSU_URL),
        SourceLink(label="R760xd2 Installation and Service Manual: cooling fan specifications", url=FAN_URL),
        SourceLink(label="R760xd2 Installation and Service Manual: drives", url=DRIVES_URL),
        SourceLink(label="R760xd2 Installation and Service Manual: inside the system", url=INSIDE_URL),
        SourceLink(label="Oracle: 22TB LFF SAS-3 hard disk drive specification (power, temperature)", url=DRIVE_SPEC_URL),
    ],
    overview=L(
        novice=(
            "The Dell PowerEdge R760xd2 is a server built to hold a lot of data. In a "
            "box about 9 centimetres tall it carries 24 large hard disks in two rows, "
            "one behind the other, plus a few more at the back. The processors sit "
            "behind all those disks. Air comes in at the front and has to pass every "
            "disk before it reaches them. That changes what you can build: Dell lets "
            f"it take processors of at most {MAX_TDP_W} watts, none that big in a very "
            "hot room, and no drives at the back in a room above 35 °C. In this twin "
            "you can pick a build and a room and see which part the fans are really "
            "working for. Often it is a disk."
        ),
        standard=(
            "A 2U, two-socket storage server for file and object storage, video and "
            "content delivery: twelve 3.5-inch drives at the front, twelve in a middle "
            "row behind them, and a rear module, on two Xeon Scalable sockets. The "
            "air crosses both drive rows before it reaches the processors, and Dell's "
            f"rules say so in numbers: {MAX_TDP_W} W at most, 150 W at most in "
            "configuration 1, no 185 W at A4, GPUs only in configuration 3 at 30 °C, "
            "and no rear module above A2. The twin follows the air through the box "
            "and names the part the fans are working for."
        ),
        expert=(
            f"2U 2S storage server: 12 + 12 x 3.5-inch in series ahead of the CPUs, "
            f"rear module behind. {MAX_TDP_W} W cap, A4 bars 185 W, rear barred A3/A4. "
            "Twin: zone balances and a min-duty controller."
        ),
    ),
)


AIRFLOW_INTRO_TITLE = L(
    novice="Pick a build and a room, and see which part the fans work for",
    standard="Twenty-four disks stand in front of the processors",
    expert="R760xd2: rules, then the air path, then the fan setter",
)

AIRFLOW_INTRO = L(
    novice=(
        "Follow the air through a server packed with hard disks. First Dell's own "
        "tables are checked: is this build allowed in this room? Then the air goes "
        "in at the front, past twelve disks, past twelve more, over the two "
        "processors, past the drives at the back and out. At each stop you can see "
        "how warm it has become. At the end the fans settle at the speed the "
        "neediest part requires, and the twin tells you which part that was."
    ),
    standard=(
        "One build in one room. Dell's tables answer first (refused builds stop "
        "there); then the air is followed through the front row, the middle row, "
        "the processors and the rear module at the fan duty the controller settles "
        "on, and the part that set that duty is named. The default build, two "
        "125 W processors in configuration 1 with four rear 3.5-inch disks at "
        "35 °C, ends with a rear disk setting the fans. Rules are Dell's; the "
        "airflow constants are the twin's estimates."
    ),
    expert=(
        "Rules, front row, middle row, CPUs, rear, settle, exhaust. Default: 2 x "
        "125 W, cfg 1, 4 x 3.5-inch rear, 35 °C; a rear disk sets the fans."
    ),
)
