"""The counterfactual's map for the side-by-side view (future_enhancements/12).

The other machine is today's 54 V rack: 415 V AC and a UPS in the power room,
AC through the hall, power shelves in the rack making 54 V DC for a busbar.
Every stage named here is a row of ``engine.STAGES_54``, the ledger the
trace already carries beside the 800 V one; this file adds no number.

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
from .models import PathAnatomy


class CounterfactualResponse(CamelModel):
    """``GET /api/counterfactual``: the other machine, as a map."""

    # Pane headings: this design, and the one it is compared with.
    base_title: str
    title: str
    # What the right-hand drawing is and is not. Shown under the two maps.
    note: str
    # The two orientation captions the map prints under itself.
    captions: list[str] = Field(default_factory=list)
    anatomy: PathAnatomy
    # A promoted part the trace never lists lights when any of these do.
    lit_with: dict[str, list[str]] = Field(default_factory=dict)


_STAGES = "Stage names follow this twin's 54 V ledger; the efficiencies there are illustrative."

COUNTERFACTUAL = CounterfactualResponse(
    base_title="800 V DC to the rack",
    title="Today's 54 V rack",
    note=(
        "The right-hand map is the 54 V path this twin's ledger already "
        "counts, drawn with the same blocks in the same places: the dashed "
        "parts on the left are solid on the right, and the parts only the "
        "800 V design has are dashed there. The trace energises the 800 V "
        "path; on the right each block lights with its counterpart, so the "
        "two maps always show the same step. The 54 V busbar is drawn to "
        "scale against the 800 V one; everything else about the layout is "
        "this drawing's, not a floor plan."
    ),
    captions=["GRID — AC in", "dashed = the 800 V design, not here · GPU — under one volt"],
    anatomy=swap_roles(
        ANATOMY,
        name="Today's 54 V power architecture",
        promote={
            "ghost-busbar": {
                # "busway", not "busbar": both are conductors, and the map
                # prints a second label under a "busbar" because the 800 V
                # one is too thin to hold its own.
                "kind": "busway",
                "label": "54 V busbar",
                "description": (
                    "The rack busbar at 54 V DC. The same megawatt is about "
                    "18,519 A here, against 1,250 A at 800 V, so at the same "
                    "current density the conductor is 800/54, about 14.8, "
                    "times the cross-section. It is drawn to that scale."
                ),
            },
            "ghost-shelf": {
                "kind": "acdc",
                "label": "Power shelves · AC to 54 V",
                "description": (
                    "The in-rack power shelves: the AC-to-DC conversion that "
                    "the 800 V design moves out to the facility. In this "
                    "design it is inside the rack, which is the one AC-to-DC "
                    "conversion the trace counts there. " + _STAGES
                ),
            },
        },
        demote={
            "protection": {"label": "DC protection"},
            "storage": {"label": "DC storage"},
            "rack-busbar": {"label": "800 V busbar · not here"},
        },
        rewrite={
            "rectifier": {
                "label": "Transformer · UPS",
                "description": (
                    "The power room in the 54 V design: a transformer to "
                    "415 V AC, then a UPS that rectifies and inverts, so AC "
                    "leaves for the hall. " + _STAGES
                ),
            },
            "busway": {
                "label": "415 V AC busway",
                "description": (
                    "The row busway, carrying 415 V AC to the racks rather "
                    "than 800 V DC. " + _STAGES
                ),
            },
            "dcdc": {
                "label": "54 V to 12 V converter",
                "description": (
                    "The intermediate bus converter beside the load, taking "
                    "54 V DC down to 12 V DC. " + _STAGES
                ),
            },
        },
        power_path=[
            "grid", "rectifier", "busway", "rack-feed", "ghost-shelf",
            "ghost-busbar", "dcdc", "vrm", "gpu",
        ],
        flow_paths=[],
    ),
    lit_with={"ghost-shelf": ["rack-feed"], "ghost-busbar": ["rack-busbar"]},
)
