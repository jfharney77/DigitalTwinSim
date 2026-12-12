"""Component catalog for the PowerEdge XE8640: what can be ordered, mapped to
anatomy regions. Dell vocabulary (HGX, SXM, LAAC) is spelled out on first use.
Which document each option comes from is stated where the two disagree."""

from __future__ import annotations

from .engine import GPU_REGIONS, PUMP_REGIONS
from .leveling import L
from .models import CatalogCategory, CatalogOption


def _option(id_: str, name: str, summary: str, details: str) -> CatalogOption:
    return CatalogOption(id=id_, name=name, summary=summary, details=details)


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform", name="Chassis",
        blurb=L(
            standard="One 4U chassis that goes into an air-cooled room as it is.",
            novice="There is one box, four rack units tall, that fits a normal rack in a normal computer room.",
            expert="4U, air-cooled room.",
        ),
        limits="One four-GPU HGX board per chassis",
        region_ids=["radiator", "front-fans", "mid-fans"],
        options=[_option(
            "xe8640-4u", "PowerEdge XE8640, 4U",
            "Four H100 GPUs with liquid-assisted air cooling and no facility water.",
            L(
                standard=(
                    "A rack server 174.3 mm high, 481.91 mm wide and 865.54 mm "
                    "deep, up to 61.4 kg. LAAC (liquid-assisted air cooling) "
                    "means sealed liquid loops inside and air to the room."
                ),
                novice=(
                    "A rack server about the depth of an arm, weighing up to "
                    "61 kilograms. Its cooling uses liquid inside the box and "
                    "air outside it, so no water pipes are needed."
                ),
                expert="4U, 865.54 mm deep, 61.4 kg, LAAC.",
            ),
        )],
    ),
    CatalogCategory(
        id="gpus", name="GPUs",
        blurb=L(
            standard="An HGX board: NVIDIA's ready-made four-GPU baseboard, bought as one unit.",
            novice="The four graphics chips come ready-mounted on one board from NVIDIA.",
            expert="HGX H100 4-GPU.",
        ),
        limits="Four SXM modules, fixed",
        region_ids=list(GPU_REGIONS),
        options=[_option(
            "hgx-h100-4", "NVIDIA HGX H100 4-GPU, 80 GB, 700 W SXM",
            "Four H100s joined directly by NVLink, 700 W each.",
            L(
                standard=(
                    "SXM is the bolted-down GPU module; NVLink is NVIDIA's "
                    "GPU-to-GPU link. Four GPUs connect point to point, so no "
                    "NVSwitch chip is fitted. The product page says SXM5; the "
                    "technical guide's slot table labels the board SXM4."
                ),
                novice=(
                    "Each chip can use 700 watts. Fast links run straight from "
                    "every chip to every other one. Dell's two documents give "
                    "the module type a different name, which we report rather "
                    "than choose between."
                ),
                expert="4 x 700 W; direct NVLink; SXM5 (page) vs SXM4 label (guide).",
            ),
        )],
    ),
    CatalogCategory(
        id="processors", name="Processors",
        blurb=L(
            standard="Two Xeons run the operating system and feed the GPUs; air cools them.",
            novice="Two ordinary main processors run the server. Fans cool them.",
            expert="2 x Xeon, air.",
        ),
        limits="Two sockets, up to 350 W each",
        region_ids=["host-cpus"],
        options=[
            _option(
                "xeon-4th", "4th Gen Xeon Scalable, up to 56 cores",
                "The generation both Dell documents list.",
                L(
                    standard="Sapphire Rapids parts from 185 to 350 W.",
                    novice="The processors that both of Dell's documents list for this server.",
                    expert="SPR, 185-350 W.",
                ),
            ),
            _option(
                "xeon-5th", "5th Gen Xeon Scalable, up to 64 cores",
                "Listed by the technical guide Rev. A05, not by the product page.",
                L(
                    standard="Check availability with Dell: the two documents differ.",
                    novice="Dell's later guide lists these newer processors but its web page does not.",
                    expert="EMR: guide only.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory", name="Memory",
        blurb=L(
            standard="32 DDR5 slots; Dell's documents disagree on the maximum.",
            novice="There are 32 places for memory. Dell's documents do not agree on the most that fits.",
            expert="32 slots; max disputed.",
        ),
        limits="32 RDIMM slots; maximum 4 TB (page) or 6 TB (guide, 4th Gen)",
        region_ids=["dimms"],
        options=[_option(
            "ddr5-rdimm", "DDR5 RDIMM, up to 4800 MT/s",
            "Registered server memory across 32 slots.",
            L(
                standard="The guide Rev. A05 gives 6 TB with 4th Gen and 4 TB with 5th Gen.",
                novice="Server memory. How much fits depends on which of Dell's documents you read.",
                expert="6 TB (4th), 4 TB (5th) per A05; page: 4 TB.",
            ),
        )],
    ),
    CatalogCategory(
        id="storage", name="Storage",
        blurb=L(
            standard="Front NVMe drives for staging data next to the GPUs.",
            novice="Fast drives at the front keep information close to the chips.",
            expert="Front NVMe.",
        ),
        limits="Up to 8 x 2.5-inch NVMe (122.88 TB)",
        region_ids=["drive-bay"],
        options=[_option(
            "nvme-u2", "2.5-inch NVMe U.2 drives",
            "Up to eight hot-swap drives.",
            L(
                standard="NVMe is flash storage attached straight to PCIe.",
                novice="Fast storage drives that can be swapped while the server runs.",
                expert="8 x U.2.",
            ),
        )],
    ),
    CatalogCategory(
        id="networking", name="Network cards",
        blurb=L(
            standard="Four PCIe slots carry traffic to other servers: one per GPU if filled.",
            novice="Four slots for network cards, which link this server to others.",
            expert="4 x Gen5 x16.",
        ),
        limits="Up to 4 x PCIe Gen5 x16 full-height half-length",
        region_ids=["pcie-nics"],
        options=[_option(
            "nic-400", "400 Gb/s network card",
            "A card for joining several servers into one training job.",
            L(
                standard="Speed and card choice are illustrative here; check Dell's support list.",
                novice="An example of a very fast network card. Dell's list says which cards are allowed.",
                expert="Illustrative; check support matrix.",
            ),
        )],
    ),
    CatalogCategory(
        id="power", name="Power supplies",
        blurb=L(
            standard="Four supplies: three carry the server, one is spare.",
            novice="Four power supplies, so that one can fail and nothing stops.",
            expert="3+1 or 2+2.",
        ),
        limits="Four bays; 200 to 240 V (3,200 W units also 277 V or 336 V DC)",
        region_ids=["psu-bank"],
        options=[
            _option(
                "psu-2800", "2,800 W Titanium (3+1: 8,400 W usable)",
                "The supply both Dell documents list.",
                L(
                    standard="The 54 V unit needs a C21-to-C20 cord to the rack's power strip.",
                    novice="The usual supply. It needs a particular kind of power cord.",
                    expert="54 V; C21-C20.",
                ),
            ),
            _option(
                "psu-3200", "3,200 W Titanium",
                "Listed by the technical guide Rev. A05 for 277 VAC or 336 VDC.",
                L(
                    standard="For data centres that distribute the higher voltages.",
                    novice="A bigger supply for buildings that hand out higher-voltage power.",
                    expert="277 VAC/336 VDC.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling", name="Cooling",
        blurb=L(
            standard="Sealed loops for the GPUs, fans for everything.",
            novice="Liquid for the graphics chips, fans for the whole box.",
            expert="LAAC plus fans.",
        ),
        limits="No facility water; inlet 35 °C to 900 m, then 1 °C lower per 300 m",
        region_ids=["radiator", *PUMP_REGIONS, "front-fans", "mid-fans"],
        options=[_option(
            "laac", "Liquid-assisted air cooling (LAAC)",
            "Closed liquid loops from the GPUs to a radiator in the chassis.",
            L(
                standard=(
                    "Dell's acoustics table calls it close liquid cooling. It "
                    "tolerates one failed fan or pump; a detected leak or a "
                    "second failed pump shuts the server down."
                ),
                novice=(
                    "Liquid goes round inside the server and never leaves it. "
                    "One fan or pump can fail safely. A leak, or a second "
                    "stopped pump, turns the server off."
                ),
                expert="N+1 fan/pump; leak or second pump: shutdown.",
            ),
        )],
    ),
]
