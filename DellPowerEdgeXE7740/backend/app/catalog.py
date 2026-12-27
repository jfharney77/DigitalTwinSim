"""The XE7740's configuration menu, as data.

Every option is something Dell's Installation and Service Manual or product
page names for this server (read on ``CHECKED_ON``; URLs in ``sources.json``).
Accelerator availability changes, so the card list carries that date. Nothing
here is a price or a performance figure: Dell publishes neither on the pages
read.
"""

from __future__ import annotations

from .engine import (
    BASEBOARD_WATTS,
    CPU_TDP_WATTS,
    DW_CAP_WATTS,
    DW_SLOTS,
    GPU_FAN_WATTS,
    MAX_INLET_C,
    NIC_WATTS,
    PSU_HIGH_LINE_WATTS,
    PSU_LOW_LINE_WATTS,
    SW_CAP_WATTS,
    budget,
)
from .leveling import L
from .models import CatalogCategory, CatalogOption

#: The day the accelerator list and every other option was read on dell.com.
CHECKED_ON = "2026-12-05"

_CAGE = [f"slot-{n}" for n in DW_SLOTS]
_GPU_PSUS = [f"psu-{n}" for n in range(3, 9)]
_ALL_PSUS = ["psu-1", "psu-2", *_GPU_PSUS]


def _fits(cards: int, watts: int, population: str = "dw") -> str:
    """One sentence of this twin's arithmetic for a card population."""
    b = budget(population, cards, 230, card_watts=watts)
    return (
        f"At nameplate, {cards} of them budget {b.accel_watts:,} W, and the GPU "
        f"zone {b.gpu_zone_load_watts:,} W with fans, baseboard and network "
        f"cards: {b.gpu_zone_psus_needed} supplies' worth at "
        f"{PSU_HIGH_LINE_WATTS:,} W each (this twin's sum on Dell's figures)."
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="accelerators",
        name="Accelerator cards",
        blurb=L(
            standard=(
                "The choice the rest of the server follows from. The sixteen "
                "GPU slots take double-wide cards in the eight odd-numbered "
                f"slots, up to {DW_CAP_WATTS} W each, or single-wide cards in "
                f"all sixteen, up to {SW_CAP_WATTS} W each. Dell's manual "
                "lists six cards and the quantities each is supported in."
            ),
            novice=(
                "These are the cards that do the AI arithmetic, and choosing "
                "them is the decision everything else in the server follows "
                "from. The server has sixteen slots for them. Thick cards, "
                "called double-wide, each cover two slots, so eight fit, and "
                f"each may use up to {DW_CAP_WATTS} watts. Thin cards, called "
                "single-wide, each cover one slot, so sixteen fit, and each "
                f"may use up to {SW_CAP_WATTS} watts. Dell's manual names six "
                "cards and says how many of each the server supports."
            ),
            expert=(
                f"16 GPU slots: 8 x DW-FHFL at {DW_CAP_WATTS} W or 16 x "
                f"SW-FHFL at {SW_CAP_WATTS} W. Six cards listed, with "
                "supported quantities."
            ),
        ),
        limits=(
            f"8 double-wide or 16 single-wide, not a mix in Dell's tables. "
            f"Card list checked on {CHECKED_ON}; availability changes."
        ),
        region_ids=_CAGE,
        options=[
            CatalogOption(
                id="h200-nvl",
                name="NVIDIA H200 NVL",
                summary="Double-wide, 600 W; listed in 2, 4 or 8, and in 6 in the power matrix.",
                details=(
                    "The card the twin's trace fits in the double-wide "
                    "population. Dell's riser tables list it with and without "
                    "an NVLink four-way bridge; the manual does not describe "
                    "what the bridge does in this chassis, and the twin does "
                    f"not model it. With eight fitted, Dell caps the inlet air "
                    f"at {MAX_INLET_C['dw']} C. " + _fits(8, 600)
                ),
            ),
            CatalogOption(
                id="h100-nvl",
                name="NVIDIA H100 NVL",
                summary="Double-wide, 400 W; supported in 2, 4 or 8.",
                details=(
                    "Listed with and without an NVLink two-way bridge. Inlet "
                    "limit 35 C with eight fitted. " + _fits(8, 400)
                ),
            ),
            CatalogOption(
                id="l40s",
                name="NVIDIA L40S",
                summary="Double-wide, 350 W; supported in 4 or 8.",
                details="Inlet limit 35 C with eight fitted. " + _fits(8, 350),
            ),
            CatalogOption(
                id="rtx-pro-6000",
                name="NVIDIA RTX Pro 6000",
                summary="Double-wide, 600 W; listed in 2, 4 or 8, and in 6 in the power matrix.",
                details=(
                    "Inlet limit 30 C with eight fitted, or 35 C with four in "
                    "the middle slots, per Dell's thermal table. " + _fits(8, 600)
                ),
            ),
            CatalogOption(
                id="gaudi-3",
                name="Intel Gaudi 3",
                summary="Double-wide, 600 W; supported in 4 or 8.",
                details=(
                    "The one 600 W card Dell's thermal table allows at 35 C "
                    "inlet with eight fitted, which is why the inlet limit "
                    "depends on the card model as well as the slot choice. "
                    + _fits(8, 600)
                ),
            ),
            CatalogOption(
                id="l4",
                name="NVIDIA L4",
                summary="Single-wide, 72 W; supported in 8 or 16.",
                details=(
                    "The single-wide card in Dell's manual, and the card the "
                    "twin's trace fits in the sixteen-card population. It "
                    f"draws 72 W, under the {SW_CAP_WATTS} W slot limit the "
                    "trace budgets at. Inlet limit 35 C with sixteen fitted. "
                    + _fits(16, 72, "sw")
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-supplies",
        name="Power supplies",
        blurb=L(
            standard=(
                "Up to eight supplies, two in the CPU zone and six in the GPU "
                "zone, all from one sub-vendor. What a supply delivers "
                "depends on the line voltage, and the GPU zone's guaranteed "
                "power is what three of them deliver."
            ),
            novice=(
                "A power supply turns the building's electricity into the "
                "form the server uses. This server takes up to eight. Two "
                "feed the top layer with the processors, and six feed the "
                "bottom layer with the accelerator cards. How much one supply "
                "can deliver depends on the building's voltage. The bottom "
                "layer is planned around what three supplies can deliver, so "
                "that the other three can be lost."
            ),
            expert=(
                "Up to 8, zoned 2 + 6, single sub-vendor. Rating depends on "
                "line voltage; GPU-zone guarantee is three supplies."
            ),
        ),
        limits="At least one live supply in each zone for standby power.",
        region_ids=_ALL_PSUS,
        options=[
            CatalogOption(
                id="psu-3200-mixed",
                name="3200 W Titanium, mixed mode",
                summary=(
                    f"{PSU_HIGH_LINE_WATTS:,} W on 220.1 to 240 V AC or 240 V DC; "
                    f"{PSU_LOW_LINE_WATTS:,} W on 200 to 220 V AC."
                ),
                details=(
                    "The supply the twin's trace uses. The 300 W difference "
                    "between its two ratings is the derating step: eight "
                    "supplies lose 2,400 W of capacity on a 208 V feed with "
                    "nothing failed. Dell's matrix marks every listed GPU "
                    "configuration as supported on eight of these in all "
                    "three redundancy policies."
                ),
            ),
            CatalogOption(
                id="psu-2400-mixed",
                name="2400 W Titanium, mixed mode",
                summary="2,400 W on 200 to 240 V AC or 240 V DC.",
                details=(
                    "Dell's matrix marks eight 600 W cards as not supported "
                    "on these under the A/B Grid policy. The twin's sum "
                    "agrees: three supplies give 7,200 W and the GPU zone "
                    "budgets 8,160 W. The matrix also marks six 600 W cards "
                    "as not supported there, which the twin's sum (6,960 W) "
                    "does not predict; Dell's rule is stricter than a "
                    "nameplate sum."
                ),
            ),
            CatalogOption(
                id="psu-3200-hvdc",
                name="3200 W Titanium, 277 V AC and HVDC",
                summary="For 277 V AC or 336 V DC feeds.",
                details=(
                    "Listed in Dell's PSU table with its own power cord type. "
                    "The twin does not model it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="redundancy",
        name="Redundancy policy",
        blurb=L(
            standard=(
                "How the eight supplies are meant to cover for one another. "
                "Dell's manual gives three policies and says what happens to "
                "the GPU zone under each when supplies are lost."
            ),
            novice=(
                "This setting decides what the server does when a power "
                "supply stops working. Dell's manual offers three choices. "
                "They differ in how many supplies can be lost before "
                "something has to give, and in whether the server may slow "
                "its accelerator cards down to stay running."
            ),
            expert="Three policies; they differ in tolerated loss and GPU power brake.",
        ),
        limits="The twin's trace uses A/B Grid with all eight supplies (4+4).",
        region_ids=_ALL_PSUS,
        options=[
            CatalogOption(
                id="ab-grid",
                name="A/B Grid",
                summary="Two grids of four supplies, each with its own power source.",
                details=(
                    "One CPU-zone and three GPU-zone supplies on each grid. "
                    "Dell lists the GPU power brake as supported and its "
                    "trigger as four supplies lost within a single grid. The "
                    "twin's guaranteed figure for a zone under this policy is "
                    "what the smaller grid delivers."
                ),
            ),
            CatalogOption(
                id="psu-redundant",
                name="PSU Redundant",
                summary="Seven supplies carry the load and one is spare (7+1).",
                details=(
                    "Five and one in the GPU zone. Dell lists the GPU power "
                    "brake as supported, with a trigger that depends on "
                    "iDRAC's calculation when a supply drops."
                ),
            ),
            CatalogOption(
                id="not-redundant",
                name="Not Redundant",
                summary="All eight supplies carry the load (8+0).",
                details=(
                    "No GPU power brake. Dell's table says the system shuts "
                    "down if the supplies are insufficient."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processors",
        name="Processors",
        blurb=L(
            standard=(
                "Two Intel Xeon 6 processors in the 1U CPU zone. Each serves "
                "half of the GPU slots and half of the rear PCIe slots."
            ),
            novice=(
                "The server has two main processors, both Intel Xeon 6 chips, "
                "in its top layer. They run the operating system and feed "
                "work to the accelerator cards. Each one is wired to eight of "
                "the sixteen card slots."
            ),
            expert="2 x Xeon 6; each socket serves 8 GPU slots and 4 rear PCIe slots.",
        ),
        limits="Two processors. Dell's thermal table lists all three at 35 C inlet.",
        region_ids=["cpu-0", "cpu-1"],
        options=[
            CatalogOption(
                id="xeon-6787p",
                name="Intel Xeon 6787P",
                summary=f"86 cores, {CPU_TDP_WATTS} W thermal design power.",
                details=(
                    "The largest processor in Dell's thermal table and the "
                    "one the twin's CPU-zone figure is taken from."
                ),
            ),
            CatalogOption(
                id="xeon-6767p",
                name="Intel Xeon 6767P",
                summary="64 cores, 350 W thermal design power.",
                details="Listed in Dell's thermal table at 35 C inlet.",
            ),
            CatalogOption(
                id="xeon-6747p",
                name="Intel Xeon 6747P",
                summary="48 cores, 330 W thermal design power.",
                details="Listed in Dell's thermal table at 35 C inlet.",
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=L(
            standard=(
                "32 DDR5 slots, sixteen per processor, registered DIMMs only, "
                "up to 4 TB. Speed depends on how many DIMMs share a channel."
            ),
            novice=(
                "The server has 32 slots for memory modules, sixteen for each "
                "processor, and can hold up to 4 terabytes. Memory runs "
                "fastest when each channel has a single module in it."
            ),
            expert="32 x DDR5 RDIMM, 4 TB maximum; 6400 MT/s at 1DPC, 5200 at 2DPC.",
        ),
        limits="RDIMM only. 6400 MT/s with one DIMM per channel, 5200 MT/s with two.",
        region_ids=["dimms-0", "dimms-1"],
        options=[
            CatalogOption(
                id="rdimm-64",
                name="64 GB RDIMM, 6400 MT/s",
                summary="Dual rank, x4.",
                details="Thirty-two of them make 2 TB. Dell also lists a 32 GB module (x8).",
            ),
            CatalogOption(
                id="rdimm-96",
                name="96 GB RDIMM, 6400 MT/s",
                summary="Dual rank, x4.",
                details="Thirty-two of them make 3 TB.",
            ),
            CatalogOption(
                id="rdimm-128",
                name="128 GB RDIMM, 6400 MT/s",
                summary="Dual rank, x4.",
                details=(
                    "Thirty-two of them make the 4 TB maximum on Dell's "
                    "product page and in the manual. The DCI-037 spec records "
                    "that Dell's May 2025 spec sheet gave 3 TB and promised "
                    "128 GB modules later."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Drives and boot",
        blurb=L(
            standard=(
                "Eight E3.S NVMe bays at the front, attached directly, and a "
                "separate mirrored boot module so no bay is spent on the "
                "operating system."
            ),
            novice=(
                "The server has eight bays at the front for fast solid-state "
                "drives, and a separate small module holding two drives that "
                "it starts up from. Keeping the start-up drives apart leaves "
                "all eight front bays for data."
            ),
            expert="8 x E3.S Gen5 NVMe direct attach; BOSS-N1 for boot.",
        ),
        limits="No PERC RAID controller is supported in any listed configuration.",
        region_ids=["e3s-bay", "boss-n1"],
        options=[
            CatalogOption(
                id="e3s-nvme",
                name="EDSFF E3.S Gen5 NVMe drive",
                summary="Up to eight, 122.88 TB in all at most.",
                details="Direct-attach drives in the front bay of the CPU zone.",
            ),
            CatalogOption(
                id="boss-n1",
                name="BOSS-N1 DC-MHS",
                summary="Two M.2 NVMe drives in hardware RAID 1.",
                details="The boot module, in slot 41 on processor 0.",
            ),
        ],
    ),
    CatalogCategory(
        id="networking",
        name="Network cards",
        blurb=L(
            standard=(
                "Eight rear PCIe Gen5 x16 slots and one OCP 3.0 slot. Dell's "
                f"power matrix budgets {NIC_WATTS:,} W for eight network cards, "
                f"beside {GPU_FAN_WATTS:,} W for the GPU fans and "
                f"{BASEBOARD_WATTS} W for the baseboard."
            ),
            novice=(
                "Network cards connect the server to other machines. There "
                "are eight slots for them at the back of the bottom layer, "
                "and one more slot of a smaller standard shape. Dell sets "
                f"aside {NIC_WATTS:,} watts of the bottom layer's power for "
                "eight network cards, whichever accelerator cards are fitted."
            ),
            expert=(
                f"8 x rear Gen5 x16 slots plus OCP 3.0. {NIC_WATTS:,} W "
                "budgeted for 8 NICs in the GPU zone."
            ),
        ),
        limits="Up to 8 network cards, or up to 4 400 Gb DPUs, plus 1 OCP card.",
        region_ids=["pcie-6-9", "pcie-1-4", "ocp"],
        options=[
            CatalogOption(
                id="nic-400g",
                name="NVIDIA 400 Gb ConnectX-7 network card",
                summary="Up to eight, in the rear PCIe slots.",
                details=(
                    "Dell's slot tables also list 200 Gb and 100 Gb cards "
                    "from Broadcom and Mellanox in the same slots."
                ),
            ),
            CatalogOption(
                id="dpu-400g",
                name="400 Gb two-port DPU",
                summary="Up to four, in slots 9, 1, 7 and 3.",
                details=(
                    "Dell's thermal table restricts the B3220 DPU to a "
                    "direct-attach copper cable and 30 C inlet."
                ),
            ),
            CatalogOption(
                id="ocp-nic",
                name="OCP NIC 3.0 card",
                summary="One, optional, in slot 5.",
                details=(
                    "Cards of 100 Gb and faster need an 85 C optical cable "
                    "or a direct-attach copper cable, per Dell's thermal table."
                ),
            ),
        ],
    ),
]
