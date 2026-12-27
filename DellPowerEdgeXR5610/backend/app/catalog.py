"""The PowerEdge XR5610 as a menu: both chassis, the supplies, and the parts
whose lines move with the chassis. Every ceiling quoted is read from
``rules.py`` so a card cannot disagree with the trace."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption
from .rules import CPUS, part_ceiling


def _c(part: str) -> str:
    f, r = part_ceiling(part, "front"), part_ceiling(part, "rear")
    show = lambda v: "no row" if v is None else f"{v:g} °C"  # noqa: E731
    return f"front accessed {show(f)}, rear accessed {show(r)}"


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="chassis",
        name="Chassis",
        blurb=L(
            novice="Pick where the cables and service access go: the front or the back. You cannot change it later.",
            standard="Front accessed or rear accessed. Dell says the two cannot be converted and their supplies are keyed.",
            expert="Front or rear accessed; not convertible; PSUs keyed.",
        ),
        limits="Chosen once, at order. The same part can have a different ceiling in each.",
        region_ids=["psu-1", "psu-2", "ocp", "bezel-filter"],
        options=[
            CatalogOption(id="front-accessed", name="Front accessed", summary="Cables, supplies and service at the front; 472.7 mm deep without bezel.",
                          details="For a cabinet open only at the front, or a wall-mounted rack. Its bezel's pressure sensor reports when the dust filter needs replacing. A2 and L4 to 50 °C."),
            CatalogOption(id="rear-accessed", name="Rear accessed", summary="Cables, supplies and service at the back; 463 mm deep without bezel.",
                          details="The conventional data-centre orientation. A2 and L4 to 40 °C; OCP cards and BOSS-N1 to 35 °C."),
        ],
    ),
    CatalogCategory(
        id="accelerator",
        name="Accelerators",
        blurb="Up to two 75 W single-width, full-height, half-length cards.",
        limits="The part whose line moves most with the chassis.",
        region_ids=["gpu-1", "gpu-2"],
        options=[
            CatalogOption(id="nvidia-l4", name="NVIDIA L4", summary=_c("nvidia-l4") + ".",
                          details="Dell's Tables 3 and 6: supported to Edge1 front accessed and to A3 rear accessed."),
            CatalogOption(id="nvidia-a2", name="NVIDIA A2", summary=_c("nvidia-a2") + ".",
                          details="The same lines as the L4 in Dell's tables."),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb="One Xeon Scalable processor, up to 32 cores; the heat sink follows the class.",
        limits="Dell's tables name a STD or HPR heat sink per processor per class; the 4514Y is not supported at Edge2 rear accessed.",
        region_ids=["cpu"],
        options=[
            CatalogOption(id=f"cpu-{p.id.lower()}", name=f"{p.name}, {p.watts} W",
                          summary=_c(p.id) + ".",
                          details=(p.note + ". " if p.note else "") + "Heat sink by class from Dell's Tables 1 and 4.")
            for p in CPUS.values()
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb="Eight DDR5 RDIMM slots, up to 4,800 MT/s, 1 TB.",
        limits="96 and 128 GB modules hold the whole build to 35 °C in either chassis.",
        region_ids=["dimms-1", "dimms-2"],
        options=[
            CatalogOption(id=f"rdimm-{gb}", name=f"{gb} GB RDIMM", summary=_c(f"rdimm-{gb}") + ".",
                          details="Dell's Tables 2 and 5, identical front and rear.")
            for gb in (16, 32, 64, 96, 128)
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Storage",
        blurb="Up to four 2.5-inch SSDs and a BOSS-N1.",
        limits="NVMe holds any build to 35 °C, SAS to 45 °C. SATA has no row in the tables read.",
        region_ids=["drive-bays", "boss"],
        options=[
            CatalogOption(id="sas-25", name="2.5-inch SAS SSD", summary=_c("sas-25") + ".",
                          details="The rear table's A3 and A4 cells were ambiguous in the summary read; the twin uses the front's 45 °C."),
            CatalogOption(id="nvme-25", name="2.5-inch NVMe SSD", summary=_c("nvme-25") + ".",
                          details="A2 only in both chassis."),
            CatalogOption(id="boss-n1", name="BOSS-N1 (M.2 NVMe)", summary=_c("boss-n1") + ".",
                          details="Rear accessed: A2 only for every listed M.2 drive. The front tables read have no row."),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power supplies",
        blurb="AC, 240 V DC, or -48 V DC for telecom plants.",
        limits="Above 50 °C Dell requires a redundant pair. Front and rear supplies are keyed and not interchangeable.",
        region_ids=["psu-1", "psu-2"],
        options=[
            CatalogOption(id="psu-48v-1100", name="1,100 W -48 V DC", summary="Telecom DC plant feed; NAF or -20 °C RAF versions.",
                          details="Dell lists 1100W -48VDC 60mm NAF and 1100W -48VDC 60mm -20C RAF."),
            CatalogOption(id="psu-48v-800", name="800 W -48 V DC", summary="NAF or RAF versions.",
                          details="Dell lists 800W -48Vdc 60mm NAF and RAF."),
            CatalogOption(id="psu-ac", name="800 to 1,800 W AC or 240 V DC", summary="Platinum or Titanium.",
                          details="Dell lists 1800 W Titanium RAF, 1400 W Platinum NAF and RAF, 1100 W Titanium NAF and 800 W Platinum NAF."),
        ],
    ),
]
