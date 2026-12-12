"""The Dell PowerEdge R7725xd, drawn as a block map.

A logical map, not a photograph. Front at the bottom: the 24 U.2 drives in
one row across the whole width, the fans directly behind them with nothing in
between, then the two processors with their DIMM slots, then the rear: power
supplies, the two network cards, the other slots. **How the drives attach to
the processors is not drawn**: the renderer shows it as a dashed, labelled
open question, because the lane count does not close (``lanes.py``).

Sources, with how each was read:

* Dell's product page and technical guide Rev. A03: read through a summariser
  on 2026-12-10 for DCI-177; both refused (HTTP 403) on 2026-12-11.
* StorageReview's review and first look: read through a summariser on
  2026-12-11.
* AMD's two-socket lane figure: seen only in a search excerpt; amd.com did not
  answer.
"""

from __future__ import annotations

from .engine import DRIVES, DRIVE_TB, NIC_GBE, PER_DRIVE_GBPS
from .leveling import L
from .models import ServerAnatomy, ServerRegion, SourceLink, Stat

PRODUCT_URL = "https://www.dell.com/en-us/shop/ipovw/poweredge-r7725xd"
GUIDE_URL = "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r7725xd-technical-guide.pdf"
REVIEW_URL = "https://www.storagereview.com/review/300-gb-s-in-2u-the-dell-poweredge-r7725xd-resets-expectations-for-storage-performance"
FIRST_LOOK_URL = "https://www.storagereview.com/news/dell-poweredge-r7725xd-first-look-dells-fastest-storage-server-yet"
AMD_URL = "https://www.amd.com/content/dam/amd/en/documents/epyc-business-docs/datasheets/amd-epyc-9005-series-processor-datasheet.pdf"
EXASCALE_URL = "https://www.dell.com/en-us/blog/dell-ai-data-platform-introduces-only-4-in-1-storage-for-ai/"


def _region(id_, kind, label, x, y, w, h, description) -> ServerRegion:
    return ServerRegion(id=id_, kind=kind, label=label, x=x, y=y, w=w, h=h,
                        description=description)


_BAY = L(
    novice=(
        "One of the 24 drives across the front of the server. Each one is fast "
        "flash storage, and each can be pulled out and replaced while the "
        "server runs."
    ),
    standard=(
        "A front 2.5-inch U.2 Gen5 NVMe bay. The twin fills each with a "
        "15.36 TB drive rated at 14 GB/s sequential read (Micron 9550 PRO, the "
        "model in StorageReview's unit), on its own x4 link in that account."
    ),
    expert="U.2 Gen5 x4; 15.36 TB, 14 GB/s rated read.",
)

_BAYS = [
    _region(f"u2-bay-{i}", "storage", f"U.2 {i}", 2 + i * 4.0, 47, 3.7, 12, _BAY)
    for i in range(DRIVES)
]

_REGIONS = [
    _region("psu-1", "power", "PSU 1", 2, 2, 12, 11, L(
        novice="One of two power supplies. Either can run the server if the other fails.",
        standard="One of two hot-plug Titanium supplies: 1500, 1800, 2400 or 3200 W.",
    )),
    _region("nic-1", "network", "400 GbE NIC", 16, 2, 18, 11, L(
        novice=(
            "A network card. It sends data out of the server, and it and its "
            "twin together set how fast the server can hand data to others."
        ),
        standard=(
            "A 400 GbE card in an x16 slot (illustrative). Two of them make "
            "the 800 GbE a node that Dell quotes: 100 GB/s, the narrowest "
            "place on the data's path."
        ),
        expert="400 GbE, x16 Gen5 (63 GB/s slot, 50 GB/s wire). Illustrative.",
    )),
    _region("pcie-slots", "riser", "Other x16 slots", 36, 2, 20, 11, L(
        novice="More card slots. How many can be used together with all 24 drives is not clear.",
        standard=(
            "Dell's product page says up to five x16 slots while listing six "
            "(2, 3, 4, 7, 8, 9); StorageReview describes four rear slots. The "
            "twin does not pick one."
        ),
    )),
    _region("nic-2", "network", "400 GbE NIC", 58, 2, 18, 11, L(
        novice="The second network card.",
        standard="The second 400 GbE card (illustrative).",
    )),
    _region("ocp-nic", "network", "OCP", 78, 2, 8, 3.4, L(
        novice="A small network card for running the server, not for the data.",
        standard="The OCP NIC 3.0 slot, used here for the management network.",
    )),
    _region("boss", "boot", "BOSS", 78, 5.8, 8, 3.4, L(
        novice="A small card with its own drives that hold the operating system.",
        standard="BOSS-N1 DC-MHS boot device. There is no PERC RAID controller: the drives are handed to software.",
    )),
    _region("idrac", "management", "iDRAC", 78, 9.6, 8, 3.4, L(
        novice="A small computer that lets an administrator manage the server from afar.",
        standard="iDRAC, the baseboard management controller.",
    )),
    _region("psu-2", "power", "PSU 2", 88, 2, 10, 11, L(
        novice="The second power supply.",
        standard="The second hot-plug supply.",
    )),
    _region("dimms-cpu1", "dimm", "12 DDR5 slots", 4, 16, 42, 5, L(
        novice="Memory sticks beside the first processor.",
        standard="Twelve of the 24 DDR5 RDIMM slots; up to 6400 MT/s, 3 TB in all.",
    )),
    _region("dimms-cpu2", "dimm", "12 DDR5 slots", 54, 16, 42, 5, L(
        novice="Memory sticks beside the second processor.",
        standard="The other twelve DDR5 RDIMM slots.",
    )),
    _region("epyc-cpu1", "cpu", "EPYC 9005 · CPU 1", 4, 22, 42, 9, L(
        novice=(
            "The first of two processors. It runs the storage software that "
            "decides where data goes and remakes it when a drive breaks."
        ),
        standard=(
            "AMD EPYC 9005, up to 192 cores; processors from 200 W to 500 W, "
            "the 500 W parts needing a special air shroud and heat sink."
        ),
    )),
    _region("epyc-cpu2", "cpu", "EPYC 9005 · CPU 2", 54, 22, 42, 9, L(
        novice="The second processor.",
        standard="The second EPYC 9005.",
    )),
    _region("fans", "cooling", "Six fan modules", 2, 40, 96, 5, L(
        novice="Fans directly behind the drives, pulling cool air across them.",
        standard=(
            "Six fan modules, which the technical guide says a two-processor "
            "24-drive build at 35 °C requires."
        ),
    )),
    *_BAYS,
]

ANATOMY = ServerAnatomy(
    id="poweredge-r7725xd",
    name="Dell PowerEdge R7725xd · 2U storage server",
    vendor="Dell Technologies + AMD",
    form_factor="2U rack server, two sockets, 24 front U.2 bays",
    generation="17th-generation PowerEdge, AMD EPYC 9005",
    year=2025,
    width=100,
    height=61,
    regions=_REGIONS,
    overview=L(
        novice=(
            "This is a storage server: a computer whose job is to hold data "
            "and hand it to other computers over a network. Twenty-four fast "
            "drives run across its front. Behind them are fans, then two "
            "processors with their memory, then the network cards at the back. "
            "Added together, the drives can read about three times faster than "
            "the network cards can send. So the network is the narrow part. "
            "The extra drive speed is not wasted: when a drive breaks, the "
            "server uses it to remake the lost data from the other drives, "
            "without taking anything from the network. Dell gives this server "
            "to storage software rather than to a RAID card. One honest gap: "
            "the lanes that connect drives and card slots to the processors "
            "add up to more than Dell's guide says there are, and we do not "
            "know how that is solved, so it is not drawn."
        ),
        standard=(
            "The PowerEdge R7725xd is Dell's storage-dense 2U two-socket AMD "
            "EPYC 9005 server: 24 front 2.5-inch U.2 Gen5 NVMe bays (the "
            "product page also offers 40 E3.S), 24 DDR5 slots to 3 TB, no "
            "PERC, BOSS-N1 boot, and x16 slots for the network. Dell names it "
            "as the first server for its software-defined storage, at up to "
            "800 GbE a node. The one idea: the drives outrun the wire. At 14 "
            "GB/s each, 24 drives read 336 GB/s; 800 GbE carries 100. A "
            "storage node is held back by its network, and the spare drive "
            "bandwidth is what a rebuild or a scrub spends locally. The open "
            "question is lanes: 24 x4 drives and five x16 slots are 176, the "
            "guide says up to 128, and the twin draws no topology until Dell "
            "or AMD settles it."
        ),
        technical=(
            "R7725xd: 2U, 2x EPYC 9005, 24x U.2 Gen5, 800 GbE. Ledger: drives "
            "336 GB/s (rated), x4 links 378, wire 100; ratio 3.36, above 3 for "
            "any drive over 12.5 GB/s. Local EC rebuild puts 0 GB/s on the "
            "wire. Lane ledger 176 vs \"up to 128\": unresolved, not drawn."
        ),
        expert="24x U.2 Gen5 vs 800 GbE: 3.36:1. Lanes 176 vs 128, open.",
    ),
    stats=[
        Stat(label="Front bays", value="24 x 2.5-inch U.2 Gen5 (product page also lists 40 x E3.S/L)"),
        Stat(label="Drive used here", value=f"{DRIVE_TB} TB, {PER_DRIVE_GBPS:.0f} GB/s rated read (review unit)"),
        Stat(label="Processors", value="2 x EPYC 9005, up to 192 cores, 200 to 500 W"),
        Stat(label="Memory", value="24 DDR5 RDIMM slots, up to 6400 MT/s, 3 TB"),
        Stat(label="Network", value=f"up to 800 GbE a node (Dell); drawn as two {NIC_GBE} GbE cards (illustrative)"),
        Stat(label="PCIe slots", value="up to five x16 (the same page lists six)"),
        Stat(label="Power supplies", value="two of 1500, 1800, 2400 or 3200 W Titanium"),
        Stat(label="Size", value="2U, 86.8 x 482.0 x 802.4 mm, up to 26.95 kg"),
        Stat(label="List price", value="none published; contact sales"),
    ],
    sources=[
        SourceLink(label="Dell: PowerEdge R7725xd product page (read 2026-12-10 through a summariser; refused since)", url=PRODUCT_URL),
        SourceLink(label="Dell: PowerEdge R7725xd Technical Guide Rev. A03 (read 2026-12-10 through a summariser, its last part unread; refused since)", url=GUIDE_URL),
        SourceLink(label="Dell: AI Data Platform 4-in-1 storage blog, up to 800 GbE per node (cited as the Exascale twin cites it; not reopened)", url=EXASCALE_URL),
        SourceLink(label="StorageReview: 300 GB/s in 2U, R7725xd review (x4 direct, 160 lanes, Micron 9550 PRO; read through a summariser)", url=REVIEW_URL),
        SourceLink(label="StorageReview: R7725xd first look (read through a summariser)", url=FIRST_LOOK_URL),
        SourceLink(label="AMD: EPYC 9005 datasheet, 160 lanes in two-socket systems (seen in a search excerpt only)", url=AMD_URL),
    ],
)
