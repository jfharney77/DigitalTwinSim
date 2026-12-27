"""The R7725xd as a menu. Figures are from Dell's product page and technical
guide as read for DCI-177 unless a line says otherwise."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="drives",
        name="Front drives",
        blurb=L(
            standard="All the storage is in front, on NVMe, with no RAID controller between the drives and the software.",
            novice="All the drives are at the front. There is no special card managing them; the storage software does that itself.",
        ),
        limits="The technical guide's storage section lists only the 24-drive U.2 build. No PERC is offered.",
        region_ids=[f"u2-bay-{i}" for i in range(24)],
        options=[
            CatalogOption(id="u2-24", name="24 x 2.5-inch U.2 Gen5 NVMe",
                          summary="The default build, and the one this twin draws.",
                          details="Twenty-four hot-plug bays. The product page quotes up to 2,928 TB. With 14 GB/s drives the row reads 336 GB/s."),
            CatalogOption(id="e3s-40", name="40 x E3.S/L Gen5 NVMe",
                          summary="Listed on Dell's product page; not in the guide's storage section.",
                          details="The product page offers it beside the U.2 build. At x4 each its links could carry 630 GB/s, and where the 160 lanes would come from is not explained, so the twin does not model it beyond that figure."),
        ],
    ),
    CatalogCategory(
        id="network",
        name="Network",
        blurb=L(
            standard="The network cards set what a storage node can serve. Dell quotes up to 800 GbE a node.",
            novice="The network cards decide how fast this server can send data to others.",
        ),
        limits="Lanes for the slots compete with lanes for the drives, and the count does not close (see the trace page).",
        region_ids=["nic-1", "nic-2", "pcie-slots", "ocp-nic"],
        options=[
            CatalogOption(id="two-400g", name="Two 400 GbE cards",
                          summary="800 GbE, 100 GB/s. Illustrative choice of cards.",
                          details="Each card needs an x16 Gen5 slot; the slot carries 63 GB/s and the port 50."),
            CatalogOption(id="ocp", name="OCP NIC 3.0",
                          summary="A small card for management traffic.",
                          details="Fed from spare lanes; StorageReview's unit used it for two 10 GbE ports."),
        ],
    ),
    CatalogCategory(
        id="compute",
        name="Processors and memory",
        blurb=L(
            standard="Two EPYC 9005 and 24 DIMM slots. The storage software, its checksums and its rebuild arithmetic run here.",
            novice="Two processors and their memory run the storage software.",
        ),
        limits="The guide's thermal tables: no processors over 240 W at 40 °C (A3), none over 195 W at 45 °C (A4).",
        region_ids=["epyc-cpu1", "epyc-cpu2", "dimms-cpu1", "dimms-cpu2"],
        options=[
            CatalogOption(id="epyc-9005", name="AMD EPYC 9005",
                          summary="Up to 192 cores a socket, 200 to 500 W.",
                          details="From the 9255 and 9335 at 200 W to the 9965 and 9755 at 500 W; the 500 W parts take the T-wing shroud and heat sink."),
            CatalogOption(id="rdimm", name="DDR5 RDIMM",
                          summary="24 slots, up to 6400 MT/s, 3 TB maximum.",
                          details="Twelve slots a processor."),
        ],
    ),
    CatalogCategory(
        id="platform",
        name="Boot, management and power",
        blurb=L(
            standard="The parts every PowerEdge has.",
            novice="The parts every server like this has.",
        ),
        limits="Two supplies; six fan modules for two processors.",
        region_ids=["boss", "idrac", "psu-1", "psu-2", "fans"],
        options=[
            CatalogOption(id="boss", name="BOSS-N1", summary="Boot device apart from the data drives.",
                          details="Keeps the operating system off the 24 data drives."),
            CatalogOption(id="psu", name="Titanium power supplies", summary="1500, 1800, 2400 or 3200 W.",
                          details="Two hot-plug supplies."),
        ],
    ),
]
