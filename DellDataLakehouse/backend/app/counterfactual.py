"""The counterfactual's map for the side-by-side view (future_enhancements/12).

The other design is extract and load: every table is copied out of every
source into one warehouse on the engine's side of the network before the
first question is asked, and the question is then answered from the copy.
This twin draws that copy dashed and never builds it; the engine computes
its size (``engine.warehouse_copy_gb``) and the trace carries it as
``warehouseCopyAvoidedGb``.

Built with ``twinkit.compare.swap_roles``: the same regions in the same
places. The trace is not touched, and it never lists the copy, so on the
right the copy lights with the workers: on the steps where the federated
engine reads, a warehouse engine reads its copy.
"""

from __future__ import annotations

from pydantic import Field

from twinkit.compare import swap_roles
from twinkit.models import CamelModel

from .anatomy import ANATOMY
from .models import LakehouseAnatomy


class CounterfactualResponse(CamelModel):
    """``GET /api/counterfactual``: the other design, as a map."""

    # Pane headings: this design, and the one it is compared with.
    base_title: str
    title: str
    # What the right-hand drawing is and is not. Shown under the two maps.
    note: str
    # The two orientation captions the map prints under itself.
    captions: list[str] = Field(default_factory=list)
    anatomy: LakehouseAnatomy
    # A promoted part the trace never lists lights when any of these do.
    lit_with: dict[str, list[str]] = Field(default_factory=dict)

from .engine import warehouse_copy_gb  # noqa: E402

COPY_GB = warehouse_copy_gb()
WORKERS = ["worker-w1", "worker-w2", "worker-w3", "worker-w4"]

COUNTERFACTUAL = CounterfactualResponse(
    base_title="Federated: the query travels to the data",
    title="Extract and load: the data travels first",
    note=(
        "The right-hand map is the same question answered the other way: "
        f"all three tables, {COPY_GB:,} GB at rest in this example, are "
        "copied into one warehouse before the question can be asked. The "
        "dashed box on the left is a real store on the right, and it lights "
        "on the steps where the workers read, because there they would read "
        "the copy. The sources still light as the trace plays; in a "
        "warehouse design they were read earlier, by the load, and the "
        "pipelines that keep the copy current read them again. The step "
        "labels and the telemetry beside the maps are the federated "
        "query's. The table sizes are illustrative."
    ),
    captions=["← ENGINE: HOLDS A COPY OF EVERYTHING", "DATA WHERE IT WAS FIRST →"],
    anatomy=swap_roles(
        ANATOMY,
        name="The same question, extract and load",
        promote={
            "warehouse-copy": {
                "kind": "database",
                "label": "Warehouse copy: loaded first",
                "description": (
                    "The copy an extract-and-load design makes. Every table "
                    f"is pulled out of every source, {COPY_GB:,} GB in this "
                    "example, and loaded here before the first question, "
                    "then kept current by pipelines. Queries are answered "
                    "from this copy, so they are fast and they are as fresh "
                    "as the last load."
                ),
            },
        },
        rewrite={
            "network": {
                "label": "Network: crossed by every row",
                "description": (
                    "The same boundary. In this design every row of every "
                    "table crosses it once at load time and again whenever "
                    "it changes, whether or not a question ever needs it."
                ),
            },
        },
    ),
    lit_with={"warehouse-copy": WORKERS},
)
