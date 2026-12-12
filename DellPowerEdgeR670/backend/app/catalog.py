"""The PowerEdge R670 as a menu, seen through its lanes.

Categories map to anatomy regions via ``region_ids``. Product figures are
from Dell's R670 product pages and Intel's ark pages (read 2026-12-10); the
slot-to-processor wiring is a third party's copy of Dell's riser table; lane
sums come from ``engine.order`` so a card cannot disagree with the trace.
"""

from __future__ import annotations

from .engine import DRIVE_LANES, LANES_PER_SOCKET, RISERS, drive_ids, order
from .leveling import L
from .models import CatalogCategory, CatalogOption

_RC5 = order(20, 2, "rc5", 2, 1)
_RC6 = order(20, 2, "rc6", 2, 2)
_E3S16 = order(16, 0, "rc5", 2, 1)


def _riser(rid: str, state) -> CatalogOption:
    return CatalogOption(
        id=rid,
        name=RISERS[rid].name,
        summary=f"With 22 drives: {state.lanes_demand} of {state.lanes_supply} lanes.",
        details=(
            "Slot widths are Dell's riser names. Which processor each slot "
            "rides is a third party's copy of Dell's riser table: "
            + ", ".join(f"{label} on processor {sock}" for _, label, _, sock, _ in RISERS[rid].slots)
            + "."
        ),
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="front",
        name="Front drive chassis",
        blurb=L(
            novice=(
                "The front of the server: how many slim E3.S flash drives it "
                "holds. Every drive needs lanes from a processor."
            ),
            standard=(
                "E3.S NVMe chassis with up to 8, 16 or 20 drives, plus an "
                "option of 2 rear E3.S Gen5 drives; 2.5-inch chassis with up "
                "to 8 or 10 drives (Dell product pages)."
            ),
            expert="E3.S 8/16/20 front (+2 rear) or 2.5-inch 8/10.",
        ),
        limits=f"Lanes per bay are not published; the twin assumes x{DRIVE_LANES}.",
        region_ids=drive_ids(),
        options=[
            CatalogOption(id="e3s-20-2", name="20 x E3.S front + 2 x E3.S rear",
                          summary=f"22 drives, {22 * DRIVE_LANES} lanes at the twin's x{DRIVE_LANES}.",
                          details="Dell: up to 20 front E3.S Gen5 NVMe and \"2xE3.S Rear Direct Drives (NVMe Gen5)\"."),
            CatalogOption(id="e3s-16", name="16 x E3.S front",
                          summary=f"{_E3S16.lanes_demand} lanes with Riser Config 5 and no rear drives.",
                          details="Dell: up to 16 x EDSFF E3.S Gen5 NVMe."),
            CatalogOption(id="sas-10", name="10 x 2.5-inch SATA",
                          summary="SATA drives sit behind a controller, not on lanes of their own.",
                          details="Dell: up to 10 x 2.5-inch SATA. Not modelled in the lane trace."),
        ],
    ),
    CatalogCategory(
        id="riser",
        name="Riser configuration",
        blurb=L(
            novice=(
                "The back of the server: which card slots it has. One choice "
                "adds a second network card slot, wired to the other processor."
            ),
            standard=(
                "Riser Config 5 (default) or 6. RC6 trades the full-height "
                "slots for low-profile ones and adds a second OCP slot."
            ),
            expert="RC5: 2x16 FH + OCP. RC6: 2x16 LP + 2 OCP.",
        ),
        limits="Front-I/O riser configurations exist and exclude the rear ones; not modelled.",
        region_ids=["slot-1", "slot-4", "ocp-a", "ocp-b"],
        options=[_riser("rc5", _RC5), _riser("rc6", _RC6)],
    ),
    CatalogCategory(
        id="processors",
        name="Processors",
        blurb=L(
            novice="Two Intel Xeon 6 chips. Each brings 88 lanes, so two bring 176.",
            standard=f"Two Xeon 6, P-core to 86 cores or E-core to 144. Intel: {LANES_PER_SOCKET} PCIe 5.0 lanes each.",
            expert=f"2x Xeon 6, {LANES_PER_SOCKET} lanes each.",
        ),
        limits="Whether Dell sells a one-processor R670 is not stated in the pages read.",
        region_ids=["cpu-0", "cpu-1", "upi"],
        options=[
            CatalogOption(id="xeon-6787p", name="Xeon 6 6787P (P-core)",
                          summary="86 cores, 350 W, 88 lanes.",
                          details="Dell lists it as the top P-core option; Intel ark: 88 PCIe 5.0 lanes, 2S, 4 UPI links."),
            CatalogOption(id="xeon-6780e", name="Xeon 6 6780E (E-core)",
                          summary="144 cores, 330 W, 88 lanes.",
                          details="Dell lists it as the top E-core option; Intel ark: 88 PCIe 5.0 lanes, 2S, 4 UPI links."),
        ],
    ),
]
