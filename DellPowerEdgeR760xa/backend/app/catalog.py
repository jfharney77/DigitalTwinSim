"""The configuration menu of the R760xa, with card lists as the manual gives them."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption


def _opt(option_id: str, name: str, summary: str, details: str) -> CatalogOption:
    return CatalogOption(id=option_id, name=name, summary=summary, details=details)


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="dw-risers",
        name="Double-width riser configuration",
        blurb=L(
            novice="Two front card holders, one for each processor, each taking two wide graphics cards.",
            standard="Configuration 0-1: front risers RF1A (slots 36, 38, processor 1) and RF2A (slots 31, 33, processor 2), with rear risers R1V and R4T.",
            expert="RC 0: RF1A/RF2A front, R1V/R4T rear.",
        ),
        limits="4 double-width cards; slots are not hot-swappable; do not mix GPU models",
        region_ids=["gpu-31", "gpu-33", "gpu-36", "gpu-38"],
        options=[
            _opt("dw-gpu", "H100, A100, A40, A30 or MI210 class", "Up to 4 cards.", L(
                standard="The manual lists up to four, filled in the order 31, 36, 33, 38 without a GPU bridge. It prints no wattage for these; the twin assumes 350 W.",
                novice="The big, wide graphics cards used for artificial intelligence work. The server takes up to four of them at the front. The maker's manual does not say how much power they draw, so this twin assumes 350 watts each.",
                expert="Max 4; priority 31,36,33,38. Watts not printed; 350 assumed.",
            )),
            _opt("dw-pvc", "Intel PVC, 64 GB, 300 W", "Up to 4 cards.", L(
                standard="The one double-width card the manual's table gives a wattage for: 300 W.",
                novice="An Intel graphics card with 64 gigabytes of its own memory. The manual gives its power draw, 300 watts, and allows four.",
                expert="Max 4, 300 W per the manual.",
            )),
            _opt("dw-bridge", "GPU bridge", "Joins the two cards on one riser.", L(
                standard="Fitting a bridge changes the fill order to 31, 33, 36, 38, so the second card goes beside the first on the same processor. A bridge does not reach from one riser to the other.",
                novice="A small connector between two neighbouring cards that lets them share data directly. With it, the second card is put next to the first, not on the other side of the case.",
                expert="Order becomes 31,33,36,38; intra-riser only.",
            )),
            _opt("dw-small", "A2 or L4 (up to 8), A16 or L40 (up to 4)", "Smaller cards in the same risers.", L(
                standard="The same configuration also takes up to eight A2 or L4 cards across front and rear slots, or four A16 or L40. The manual lists no bridge for them.",
                novice="The same card holders can also take smaller cards: eight of the smallest kinds, using the back slots too, or four of two other kinds.",
                expert="RC 0 also: A2/L4 x8, A16/L40 x4; no bridge.",
            )),
        ],
    ),
    CatalogCategory(
        id="sw-risers",
        name="Single-width riser configuration",
        blurb=L(
            novice="A different pair of front card holders for thin cards, four on each side, plus four more at the back.",
            standard="Configuration 1: front risers RF1B (slots 35 to 38, processor 1) and RF2B (slots 31 to 34, processor 2), x8 lanes each, with R1V and R4T.",
            expert="RC 1: RF1B/RF2B x8, R1V/R4T rear.",
        ),
        limits="12 single-width A2: 8 in front, 4 in the rear",
        region_ids=["gpu-31", "gpu-33", "gpu-36", "gpu-38"],
        options=[
            _opt("sw-a2", "NVIDIA A2, 16 GB", "Up to 12 cards.", L(
                standard="Filled in the order 31, 35, 32, 36, 33, 37, 34, 38, then 8, 2, 7, 1. Only the eight front cards warm the processors' air.",
                novice="Twelve thin graphics cards, eight at the front and four at the back. Only the front ones warm the air that reaches the main processors.",
                expert="Max 12 (8 front, 4 rear); front eight set the rise.",
            )),
        ],
    ),
    CatalogCategory(
        id="processors",
        name="Processors",
        blurb=L(
            novice="The two main chips. Each owns half the card positions.",
            standard="Up to two 4th or 5th generation Intel Xeon Scalable processors, up to 64 cores each.",
            expert="2S Sapphire/Emerald Rapids.",
        ),
        limits="2 sockets; the 8470Q and 6458Q need liquid cooling",
        region_ids=["cpu1", "cpu2"],
        options=[
            _opt("cpu-225", "Xeon Scalable around 225 W", "The twin's default.", L(
                standard="225 W is a column of Dell's thermal matrix, not a particular part. It runs with standard fans at 35 degrees C.",
                novice="A processor that turns about 225 watts into heat. The twin uses this figure as a middle choice; Dell allows it in a room of up to 35 degrees.",
                expert="225 W matrix column.",
            )),
            _opt("cpu-350-liquid", "Xeon 8470Q or 6458Q, 350 W", "Liquid cooled only.", L(
                standard="Dell's note: every processor is supported in air at 35 degrees C except these two, which require liquid cooling.",
                novice="Two particular processors that are too hot for fans here. They need liquid piped to them.",
                expert="Liquid only.",
            )),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=L(
            novice="Memory sticks beside each processor.",
            standard="32 DDR5 RDIMM slots.",
            expert="32 DDR5 RDIMM.",
        ),
        limits="96 GB modules carry their own room-temperature limit; none above A2",
        region_ids=["dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"],
        options=[
            _opt("rdimm", "DDR5 RDIMM below 96 GB", "No extra room limit.", L(
                standard="The ordinary choice; the room limit comes from the processors and cards.",
                novice="Ordinary-sized memory sticks. They do not change how warm the room may be.",
                expert="No DIMM-specific limit.",
            )),
            _opt("rdimm-96", "96 GB RDIMM", "30 or 35 degrees C.", L(
                standard="Dell's note: two per channel up to 30 degrees C with a GPU of 250 W or lower; one per channel up to 35 degrees C with a GPU above 250 W.",
                novice="Very large memory sticks. With them the room may have to be cooler, depending on how many are fitted and which cards sit in front.",
                expert="2DPC 30 C (GPU <= 250 W); 1DPC 35 C (GPU > 250 W).",
            )),
        ],
    ),
    CatalogCategory(
        id="drives",
        name="Front drives",
        blurb=L(
            novice="The drive slots between the two sets of cards.",
            standard="The front cage between the GPU risers.",
            expert="Front cage.",
        ),
        limits="one cage",
        region_ids=["backplane"],
        options=[
            _opt("drv-8", "8 x 2.5-inch SAS, SATA or NVMe", "The cage Dell's matrix row covers.", L(
                standard="The only cage whose thermal row the twin read.",
                novice="Eight small drives. This is the version whose temperature rules the twin checked.",
                expert="8x2.5; matrix row read.",
            )),
            _opt("drv-6", "6 x 2.5-inch NVMe or 6 x E3.S", "Fewer, faster drives.", L(
                standard="Offered on the spec sheet; their thermal rows were not read.",
                novice="Six faster drives instead. The twin did not check their temperature rules.",
                expert="6x2.5 NVMe or 6xE3.S; limits not read.",
            )),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power supplies",
        blurb=L(
            novice="Two supplies, either of which can be swapped while the server runs.",
            standard="Two hot-swap supplies of one rating.",
            expert="2x hot-swap.",
        ),
        limits="2 supplies; the 2800 W and 3200 W units have no 120 V rating",
        region_ids=["psu1", "psu2"],
        options=[
            _opt("psu-2800", "2800 W Titanium", "200 to 240 V.", L(
                standard="One unit carries the twin's largest build, so a pair is redundant.",
                novice="Big enough that one can run the whole server if the other fails. Needs the higher mains voltage.",
                expert="200-240 V only.",
            )),
            _opt("psu-2400", "2400 W Platinum", "1400 W on 100 to 120 V.", L(
                standard="On low line each unit is rated 1400 W, less than four 350 W cards and two processors draw together.",
                novice="On ordinary North American wall voltage each one gives only 1400 watts, not enough for one to carry a fully loaded server alone.",
                expert="1400 W at low line.",
            )),
            _opt("psu-3200", "3200 W Titanium", "277 V or 336 V DC.", L(
                standard="Listed by the manual and the spec sheet for 277 V AC or 336 V DC.",
                novice="The largest supply, for special data centre voltages.",
                expert="277 VAC / 336 HVDC.",
            )),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb=L(
            novice="Fans, and an optional liquid version.",
            standard="Air cooling with six standard fans; optional direct liquid cooling for the processors.",
            expert="6x STD fan; DLC optional.",
        ),
        limits="six fans, one type",
        region_ids=[f"fan-{i}" for i in range(6)],
        options=[
            _opt("fan-std", "Standard fans (6)", "The only type.", L(
                standard="Dell supports one fan type in this server and requires all six.",
                novice="There is only one kind of fan for this server, and all six places must be filled.",
                expert="STD only.",
            )),
            _opt("dlc", "Direct liquid cooling", "Needs a manifold and a CDU.", L(
                standard="A rack-level option: manifolds and a coolant distribution unit. This twin models the air-cooled server only.",
                novice="Water pipes to the processors. It needs extra equipment in the rack, and this twin does not model it.",
                expert="Rack DLC; not modelled.",
            )),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb=L(
            novice="The always-on helper computer.",
            standard="iDRAC9 and the OpenManage tools.",
            expert="iDRAC9.",
        ),
        limits="one per server",
        region_ids=["idrac"],
        options=[
            _opt("idrac9", "iDRAC9", "Remote management.", L(
                standard="Powers up on standby and can be reached with the host off.",
                novice="Lets staff check and restart the server from elsewhere.",
                expert="BMC.",
            )),
        ],
    ),
]
