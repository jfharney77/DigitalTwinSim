"""The counterfactual's map for the side-by-side view (future_enhancements/12).

The other arrangement is the same two engines deployed as two products:
PowerProtect Data Manager with its own console, and a Data Domain system
with its own. This twin already draws that second console dashed and never
builds it, and the trace already says when it would be needed: it lists
``second-console`` in ``active_regions`` on every step where the two-product
arrangement crosses from one console to the other (``engine.cf_crosses``).
That is the only thing that lights it here.

Built with ``twinkit.compare.swap_roles``: the same regions in the same
places. The trace is not touched. Both panes are stepped by the one cursor.
"""

from __future__ import annotations

from pydantic import Field

from twinkit.compare import swap_roles
from twinkit.models import CamelModel

from .anatomy import ANATOMY
from .engine import CONTROL, GHOST
from .models import PlatformAnatomy


class CounterfactualResponse(CamelModel):
    """``GET /api/counterfactual``: the other arrangement, as a map."""

    # Pane headings: this design, and the one it is compared with.
    base_title: str
    title: str
    # What the right-hand drawing is and is not. Shown under the two maps.
    note: str
    # The two orientation captions the map prints under itself.
    captions: list[str] = Field(default_factory=list)
    anatomy: PlatformAnatomy
    # A promoted part the trace never lists lights when any of these do.
    lit_with: dict[str, list[str]] = Field(default_factory=dict)


COUNTERFACTUAL = CounterfactualResponse(
    base_title="PowerProtect One: one console",
    title="Data Manager and Data Domain deployed separately: two consoles",
    note=(
        "The right-hand map is the same orchestration and the same protection "
        "storage bought and run as two products. The dashed console on the "
        "left is a real console on the right, and it lights on the steps "
        "where the trace says an administrator would have to carry a setting "
        "from one console to the other. The telemetry beside the maps counts "
        "those crossings as cfHandoffs. The wide bar keeps its place in both "
        "panes so the maps line up; on the right it is Data Manager's "
        "console and manages the orchestration column only."
    ),
    captions=[
        "DECIDES ↑ two consoles, one for each product",
        "WRITES ↓ — through DD Boost",
    ],
    anatomy=swap_roles(
        ANATOMY,
        name="The same engines as two products",
        promote={
            GHOST: {
                "kind": "control",
                "label": "Data Domain console",
                "description": (
                    "Data Domain System Manager, or Data Domain Management "
                    "Center for several systems. The storage administrator "
                    "signs in here to create DD Boost users and storage "
                    "units, enable retention lock, watch capacity and apply "
                    "storage upgrades. Nothing set here is known to Data "
                    "Manager until somebody enters it there."
                ),
            },
        },
        rewrite={
            CONTROL: {
                "label": "Data Manager console",
                "description": (
                    "PowerProtect Data Manager's own console: assets, "
                    "policies, schedules and jobs. In this arrangement it "
                    "does not manage the protection storage. It is given a "
                    "Data Domain's address and a DD Boost credential, and "
                    "everything else about the store is done in the other "
                    "console."
                ),
            },
        },
    ),
)
