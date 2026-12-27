"""The counterfactual's map for the side-by-side view (future_enhancements/12).

The other machine is the same fabric built from 256-port switches: a
51.2 Tb/s chip at 200 Gb/s per link (``engine.CF_RADIX``). Past 32,768
endpoints it needs the third tier this twin draws dashed and never builds.
The trace already says when: it lists ``ghost-tier`` in ``active_regions``
on the steps where the counterfactual fabric needs it, and that is the only
thing that lights it here.

Built with ``twinkit.compare.swap_roles``: the same regions in the same
places, with the dashed "not here" parts promoted to solid and the parts the
other design lacks demoted to dashed. The trace is not touched. Both panes
are stepped by the one cursor.
"""

from __future__ import annotations

from pydantic import Field

from twinkit.compare import swap_roles
from twinkit.models import CamelModel

from .anatomy import ANATOMY
from .models import FabricAnatomy


class CounterfactualResponse(CamelModel):
    """``GET /api/counterfactual``: the other machine, as a map."""

    # Pane headings: this design, and the one it is compared with.
    base_title: str
    title: str
    # What the right-hand drawing is and is not. Shown under the two maps.
    note: str
    # The two orientation captions the map prints under itself.
    captions: list[str] = Field(default_factory=list)
    anatomy: FabricAnatomy
    # A promoted part the trace never lists lights when any of these do.
    lit_with: dict[str, list[str]] = Field(default_factory=dict)


from .engine import CF_RADIX, CF_SWITCH_TBPS  # noqa: E402

COUNTERFACTUAL = CounterfactualResponse(
    base_title="512-port switches: two tiers",
    title=f"{CF_RADIX}-port switches: a third tier",
    note=(
        "The right-hand map is the same fabric built from "
        f"{CF_RADIX}-port switches, a {CF_SWITCH_TBPS:g} Tb/s chip at the same "
        "link speed. The dashed row on the left is a real tier on the right. "
        "It lights on the steps where the trace says the lower-radix fabric "
        "needs it, so up to 32,768 endpoints the two maps light alike. The "
        "drawing shows four spines and eight leaves in both panes; the "
        "switch, link and hop counts for each fabric are the trace's, in the "
        "panel beside the maps."
    ),
    captions=[
        "FABRIC ↑ — past 32,768 endpoints: leaf, spine, super-spine, spine, leaf",
        "ONE SWITCH, OPENED ↓",
    ],
    anatomy=swap_roles(
        ANATOMY,
        name=f"The same fabric from {CF_RADIX}-port switches",
        promote={
            "ghost-tier": {
                "kind": "spine",
                "label": "Super-spine tier",
                "description": (
                    f"The third tier. A radix-{CF_RADIX} switch reaches "
                    "32,768 endpoints in two tiers; past that the spines run "
                    "out of ports for new leaves, and the fabric needs this "
                    "row, with the row below it turned into aggregation."
                ),
            },
        },
        rewrite={
            "asic": {
                "label": f"{CF_SWITCH_TBPS:g} Tb/s ASIC",
                "description": (
                    f"The lower-capacity switch chip: {CF_SWITCH_TBPS:g} Tb/s, "
                    f"which at 200 Gb/s per link is {CF_RADIX} ports."
                ),
            },
            "ports": {
                "label": f"{CF_RADIX} × 200G",
                "description": (
                    f"{CF_RADIX} ports of 200 Gb/s: half of them face down "
                    "and half face up in a non-blocking fabric."
                ),
            },
        },
    ),
)
