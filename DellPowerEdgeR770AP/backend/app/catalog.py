"""The PowerEdge R770AP as a menu: what you choose, what limits it, and why.

Every option is one Dell's R770AP product page lists (read 2026-12-10). The
MRDIMM is deliberately not an option anywhere: Intel lists it for the 6980P
and Dell's page does not, so it appears only as the trace's dashed
counterfactual. Ceilings come from ``memory.py`` so a card cannot disagree
with the trace.
"""

from __future__ import annotations

from .engine import R770_GBPS_PER_CORE, slots_for
from .leveling import L
from .memory import (
    CHANNELS_PER_SOCKET,
    CORES_PER_SOCKET,
    MAX_CAPACITY_GB,
    RDIMM_MTS,
    SLOTS_TOTAL,
    TRACE_DIMM_GB,
    peak_gbps,
    per_core,
)
from .models import CatalogCategory, CatalogOption

_PEAK = peak_gbps(CHANNELS_PER_SOCKET, RDIMM_MTS)
_PC = per_core(CHANNELS_PER_SOCKET, RDIMM_MTS, CORES_PER_SOCKET)

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=L(
            novice=(
                "Memory sticks, one per slot and one slot per path to the "
                "processor. Fill all 24 to use every path."
            ),
            standard=(
                f"{SLOTS_TOTAL} DDR5 RDIMM slots, one per channel, up to "
                f"{RDIMM_MTS:,} MT/s. A full board is {CHANNELS_PER_SOCKET} "
                f"channels a socket and a {_PEAK} GB/s ceiling a socket."
            ),
            expert=f"24 x RDIMM, 1DPC, 6,400 MT/s; {_PEAK} GB/s/socket.",
        ),
        limits=(
            f"RDIMM only; {MAX_CAPACITY_GB // 1024} TB maximum. One slot a "
            f"channel, so capacity grows only with module size, never with "
            f"a second DIMM on a channel. MRDIMM is not listed by Dell."
        ),
        region_ids=slots_for(CHANNELS_PER_SOCKET),
        options=[
            CatalogOption(
                id="rdimm-full",
                name=f"{SLOTS_TOTAL} x {TRACE_DIMM_GB} GB RDIMM",
                summary=f"{SLOTS_TOTAL * TRACE_DIMM_GB:,} GB, every channel used, Dell's 3 TB ceiling.",
                details=(
                    f"The trace's build. Dell's page gives 24 slots and 3 TB, "
                    f"and names no module size; {TRACE_DIMM_GB} GB is what "
                    f"the two imply. Every channel carries one DIMM at up to "
                    f"{RDIMM_MTS:,} MT/s: {_PEAK} GB/s a socket, {_PC:.2f} GB/s a "
                    f"core at 128 cores (the R770 twin: {R770_GBPS_PER_CORE:.2f})."
                ),
            ),
            CatalogOption(
                id="rdimm-half",
                name="16 DIMMs: eight channels a socket",
                summary=f"The R770's channel count on the AP's cores: {peak_gbps(8, RDIMM_MTS)} GB/s a socket.",
                details=(
                    f"Leaving four channels a socket empty gives the R770's "
                    f"ceiling a socket, {peak_gbps(8, RDIMM_MTS)} GB/s, shared "
                    f"by up to 128 cores: {per_core(8, RDIMM_MTS, CORES_PER_SOCKET):.2f} "
                    f"GB/s a core. Dell's population rules for the R770AP "
                    f"were not read, so whether Dell offers this count is "
                    f"not stated here."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processors",
        blurb=L(
            novice="Two processors from Intel's Xeon 6 6900 series, up to 128 cores each.",
            standard=(
                "Two Intel Xeon 6 6900-series P-core processors, up to "
                "128 cores each (Dell). The top part, the 6980P, is 128 "
                "cores at 500 W with twelve channels (Intel)."
            ),
            expert="2x Xeon 6 6900P, to 128C; 6980P 500 W, 12ch.",
        ),
        limits=(
            "Dell's page names no processor model; the twin uses the 128-core "
            "ceiling Dell states, which matches Intel's 6980P. Lower-core "
            "parts would raise bandwidth per core and are not modelled."
        ),
        region_ids=["cpu-1", "cpu-2"],
        options=[
            CatalogOption(
                id="xeon-6-128c",
                name="Xeon 6 6900-series, 128 cores (6980P)",
                summary="128 cores, 2.0 GHz base, 3.2 GHz all-core turbo, 500 W.",
                details=(
                    f"Intel's 6980P page: 128 cores, 504 MB cache, 500 W TDP, "
                    f"12 memory channels, 96 PCIe lanes, two AVX-512 FMA "
                    f"units. On the R770AP's twelve channels it has {_PC:.2f} "
                    f"GB/s of ceiling a core."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb="Up to six hot-swap fans; Dell lists air cooling only.",
        limits=(
            "Two 500 W processors in a 2U air-cooled box. Dell publishes no "
            "R770AP thermal restriction on the pages read, so the twin "
            "states none."
        ),
        region_ids=["fans"],
        options=[
            CatalogOption(
                id="fans-air",
                name="Six hot-swap fans",
                summary="Air only.",
                details="Dell's page: up to 6 hot swappable fans. No liquid option is listed.",
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Storage",
        blurb="Gen5 NVMe at the front, a BOSS-N1 for boot.",
        limits="NVMe only on the page read: no SAS or SATA bays are listed.",
        region_ids=["drive-bays", "boss"],
        options=[
            CatalogOption(id="e3s-32", name="32 x E3.S Gen5 NVMe", summary="Up to 491.52 TB.",
                          details="Up to 32 EDSFF E3.S Gen5 NVMe SSDs, 491.52 TB (Dell)."),
            CatalogOption(id="u2-16", name="16 x 2.5-inch Gen5 NVMe", summary="Up to 245.76 TB.",
                          details="Up to 16 x 2.5-inch Gen5 NVMe SSDs at x4 or x2, 245.76 TB (Dell); PERC H975i Front DC-MHS."),
            CatalogOption(id="boss-n1", name="BOSS-N1 DC-MHS", summary="RAID 1 boot over two M.2 NVMe SSDs.",
                          details="Boot Optimized Storage Subsystem: hardware RAID 1, two M.2 NVMe SSDs (Dell)."),
        ],
    ),
    CatalogCategory(
        id="power-and-expansion",
        name="Power and expansion",
        blurb="Titanium supplies, five Gen5 x16 slots, two OCP 3.0 positions.",
        limits="Dell lists GPU as N/A for this server.",
        region_ids=["psu-1", "psu-2", "pcie-slots", "ocp"],
        options=[
            CatalogOption(id="psu-titanium", name="1,500 to 3,200 W Titanium", summary="Hot-swap redundant pair.",
                          details="Dell lists 1,500 W, 1,800 W, 2,400 W and 3,200 W Titanium supplies, all hot-swap redundant."),
            CatalogOption(id="pcie-gen5-x16", name="PCIe Gen5 x16 slot", summary="Up to five.",
                          details="Slots 2, 3, 5, 7 and 9, x16 Gen5, half length (Dell)."),
            CatalogOption(id="ocp-nic-3", name="OCP NIC 3.0", summary="Up to two.",
                          details="Up to two OCP NIC 3.0 cards, optional (Dell)."),
        ],
    ),
]
