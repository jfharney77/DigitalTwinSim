"""The counterfactual's map for the side-by-side view (future_enhancements/12).

The other machine is the same node with its memory in DIMM slots: the
yardstick the trace already carries in its ``cf_*`` fields. Every number
printed here is one of the engine's; this file adds none.

Built with ``twinkit.compare.swap_roles``: the same regions in the same
places, with the dashed "not here" slot outlines promoted to memory and the
four LPDDR5X banks demoted to dashed. The trace is not touched. Both panes
are stepped by the one cursor, and the promoted slots light when the
on-module memory does.
"""

from __future__ import annotations

from pydantic import Field

from twinkit.compare import swap_roles
from twinkit.models import CamelModel

from .anatomy import ANATOMY, CF_SLOTS_PER_CPU
from .engine import (
    BANDWIDTH_GBPS,
    CF_DIMM_GB,
    CF_DIMM_SLOTS,
    CF_NODE_WATTS,
    CF_NODES,
    DDR5_MW_PER_GBPS,
    DDR5_POWER_RATIO,
    MEMORY_GB,
    MEMS,
    NODE_WATTS,
    NODES,
    memory_watts,
)
from .models import NodeAnatomy

CF_MEMORY_WATTS = memory_watts(BANDWIDTH_GBPS, DDR5_MW_PER_GBPS)

# The dashed slot outlines of the twin's own map, promoted on the right.
GHOSTS = ["ghost-ddr5-a", "ghost-ddr5-b"]


class CounterfactualResponse(CamelModel):
    """``GET /api/counterfactual``: the other machine, as a map."""

    # Pane headings: this design, and the one it is compared with.
    base_title: str
    title: str
    # What the right-hand drawing is and is not. Shown under the two maps.
    note: str
    # The line the map prints on the outline around the processors.
    module_caption: str
    anatomy: NodeAnatomy
    # A promoted part the trace never lists lights when any of these do.
    lit_with: dict[str, list[str]] = Field(default_factory=dict)


_SLOTS_DESC = (
    f"{CF_SLOTS_PER_CPU} of the {CF_DIMM_SLOTS} DDR5 DIMM slots the "
    "counterfactual node needs to reach the same memory bandwidth, each "
    f"holding a {CF_DIMM_GB} GB module, {MEMORY_GB} GB in all. At full load "
    f"this memory draws {CF_MEMORY_WATTS} W, which is the on-module memory's "
    f"watts times {DDR5_POWER_RATIO}, the ratio NVIDIA claims. That takes "
    f"the node from {NODE_WATTS} W to {CF_NODE_WATTS} W, and the rack from "
    f"{NODES} nodes to {CF_NODES}. What the slots buy is service and "
    "growth: one failed module is pulled on its own, and larger modules can "
    "be fitted later. The slot count and the watts are this twin's "
    "arithmetic, and the position on the board is illustrative."
)

_BANK_DESC = (
    "Not part of this design. On the Grace module an LPDDR5X bank sits here, "
    "fixed beside the processor. The counterfactual node has no memory on "
    "the processor board: it is in the DIMM slots drawn below."
)

COUNTERFACTUAL = CounterfactualResponse(
    base_title="Memory on the module",
    title="The same node with DIMM slots",
    note=(
        "The right-hand map is the comparison node this twin's trace already "
        "counts, drawn with the same blocks in the same places. The dashed "
        "slot outlines on the left are solid on the right, and the LPDDR5X "
        "banks are dashed there. It is a yardstick computed by this twin, "
        "not a product: the same cores, the same bandwidth and the same rest "
        "of the node, with the memory moved into DIMM slots. Its watts are "
        "the twin's arithmetic on NVIDIA's claim that LPDDR5X needs about "
        "one-fifth the power of conventional DDR5. The trace steps the Grace "
        "node. On the right the slots light when the on-module memory does, "
        "and the rack strip fills to the comparison node's own count, so "
        "both maps always show the same step. Where the slots sit on the "
        "board is this drawing's choice."
    ),
    module_caption="PROCESSORS · memory in DIMM slots below",
    anatomy=swap_roles(
        ANATOMY,
        name="The same node with its memory in DIMM slots",
        promote={
            ghost: {
                "kind": "memory",
                "label": f"{CF_SLOTS_PER_CPU} DDR5 DIMM slots",
                "description": _SLOTS_DESC,
            }
            for ghost in GHOSTS
        },
        demote={
            bank: {
                "label": "LPDDR5X · not here",
                "description": _BANK_DESC,
                "on_module": False,
            }
            for bank in MEMS
        },
    ),
    lit_with={ghost: list(MEMS) for ghost in GHOSTS},
)
