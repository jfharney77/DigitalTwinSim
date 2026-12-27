"""The counterfactual's map for the side-by-side view (future_enhancements/12).

The other machine is the same model with batching off: one request per
execution, first come first served. The twin's own map already draws it as a
dashed lane under the batched one, and the trace already serves it on every
step (the ``single_*`` fields and the lane's regions in ``active_regions``).
This file adds no number.

Built with ``twinkit.compare.swap_roles``. The dashed parts on this map are
of kind ``baseline``, not ``ghost``, so the swap is told so: the two dashed
blocks become the solid queue and instance, and the batched lane's queue,
batcher and instance become the dashed ones. Positions never change. Both
panes are stepped by the one cursor.
"""

from __future__ import annotations

from pydantic import Field

from twinkit.compare import swap_roles
from twinkit.models import CamelModel

from .anatomy import ANATOMY
from .models import PipelineAnatomy

#: The kind this map draws dashed: the configuration not being followed.
GHOST_KIND = "baseline"


class CounterfactualResponse(CamelModel):
    """``GET /api/counterfactual``: the other configuration, as a map."""

    base_title: str
    title: str
    # What the right-hand drawing is and is not. Shown under the two maps.
    note: str
    captions: list[str] = Field(default_factory=list)
    anatomy: PipelineAnatomy
    # A promoted part the trace never lists lights when any of these do.
    # Empty here: the trace lights the unbatched lane itself.
    lit_with: dict[str, list[str]] = Field(default_factory=dict)
    # The kind this twin's map uses for parts of the other design.
    ghost_kind: str = GHOST_KIND


COUNTERFACTUAL = CounterfactualResponse(
    base_title="Dynamic batching",
    title="Batching off",
    note=(
        "The right-hand map is the same model with batching off, which this "
        "twin's trace already serves beside the batched one. The blocks are "
        "in the same places: the dashed lane on the left is solid on the "
        "right, and the batched lane's queue, batcher and instance are "
        "dashed there. Each pane lights only its own lane, from the same "
        "step of the same trace, so both were sent the same requests at the "
        "same instants. A real server runs one configuration or the other. "
        "The timings are illustrative."
    ),
    anatomy=swap_roles(
        ANATOMY,
        ghost_kind=GHOST_KIND,
        name="NVIDIA Dynamo-Triton · the same model with batching off",
        promote={
            "single-queue": {
                "kind": "queue",
                "label": "Scheduler queue",
                "description": (
                    "The queue of the model with batching off. Requests "
                    "leave it one at a time, first come first served, as "
                    "soon as the instance is free. Nothing holds a request "
                    "back to wait for others, so a lone request is never "
                    "delayed and a stream faster than 400 a second backs "
                    "up here."
                ),
            },
            "single-instance": {
                "kind": "instance",
                "label": "Model instance",
                "description": (
                    "The same model instance, executing one request at a "
                    "time. In this twin's illustrative cost model each "
                    "execution takes 2.5 ms, so the instance serves at most "
                    "400 requests a second."
                ),
            },
        },
        demote={
            "queue": {"label": "Batched: queue"},
            "batcher": {"label": "Dynamic batcher"},
            "instance": {"label": "Batched: instance"},
        },
    ),
)
