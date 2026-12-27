"""The counterfactual's map for the side-by-side view (future_enhancements/12).

The other machine is the pluggable switch: the signal crosses the board in
copper to a cage at the faceplate, and a transceiver module there holds the
DSP, the drivers and its own lasers. This twin already draws that trace and
those cages dashed, and the trace lists them in ``active_regions`` on the
steps that count them, which is what lights them here.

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
from .models import SwitchAnatomy


class CounterfactualResponse(CamelModel):
    """``GET /api/counterfactual``: the other machine, as a map."""

    # Pane headings: this design, and the one it is compared with.
    base_title: str
    title: str
    # What the right-hand drawing is and is not. Shown under the two maps.
    note: str
    # The two orientation captions the map prints under itself.
    captions: list[str] = Field(default_factory=list)
    anatomy: SwitchAnatomy
    # A promoted part the trace never lists lights when any of these do.
    lit_with: dict[str, list[str]] = Field(default_factory=dict)


_LEFT = {r.id: r for r in ANATOMY.regions}
_ENGINES = [r.id for r in ANATOMY.regions if r.kind == "engine"]

COUNTERFACTUAL = CounterfactualResponse(
    base_title="Co-packaged optics",
    title="The pluggable switch",
    note=(
        "The right-hand map is the pluggable build the trace already counts "
        "against, drawn with the same blocks in the same places: the board "
        "trace and the cages are solid there, and the optical engines, the "
        "fibre inside the chassis, the fibre connectors and the external "
        "laser bank are dashed, because a pluggable switch has none of them. "
        "The trace follows the co-packaged path; the trace and cages on the "
        "right light on the steps where the trace counts them. The layout is "
        "this drawing's, not a board plan."
    ),
    captions=[
        "ASIC PACKAGE ← bits leave as copper signals",
        "FACEPLATE → bits become light in the modules",
    ],
    anatomy=swap_roles(
        ANATOMY,
        name="The same switch with pluggable transceivers",
        promote={
            "ghost-trace": {
                "kind": "package",
                "label": "Board trace",
                "description": _LEFT["ghost-trace"].description,
            },
            "ghost-cages": {
                "kind": "faceplate",
                "label": "72 cages",
                "description": _LEFT["ghost-cages"].description,
            },
        },
        demote=[*_ENGINES, "data-fiber", "laser-fiber", "mpo", "els-bank"],
    ),
)
