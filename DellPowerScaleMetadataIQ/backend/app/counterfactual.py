"""The counterfactual's map for the side-by-side view (future_enhancements/12).

The other design has no index: a question about the files is answered by
mounting each cluster and opening every directory, as ``find`` and ``du``
do. This twin draws that walk dashed and never makes it; the engine computes
its size (``engine.tree_walk_dirs_k``) and the trace carries it as
``treeWalkAvoidedDirsK``.

Built with ``twinkit.compare.swap_roles``: the same regions in the same
places, with the walk promoted to solid and the snapshot, changelist,
transfer, index and dashboard parts demoted to dashed, because a design
without MetadataIQ has none of them. The trace is not touched, and it never
lists the walk, so on the right the walk lights with the client: on the
steps where the question is asked.
"""

from __future__ import annotations

from pydantic import Field

from twinkit.compare import swap_roles
from twinkit.models import CamelModel

from .anatomy import ANATOMY
from .models import IndexAnatomy


class CounterfactualResponse(CamelModel):
    """``GET /api/counterfactual``: the other design, as a map."""

    # Pane headings: this design, and the one it is compared with.
    base_title: str
    title: str
    # What the right-hand drawing is and is not. Shown under the two maps.
    note: str
    # The two orientation captions the map prints under itself.
    captions: list[str] = Field(default_factory=list)
    anatomy: IndexAnatomy
    # A promoted part the trace never lists lights when any of these do.
    lit_with: dict[str, list[str]] = Field(default_factory=dict)

from .engine import tree_walk_dirs_k  # noqa: E402

WALK_DIRS_K = tree_walk_dirs_k()
CLUSTERS = ("c1", "c2", "c3")
NOT_THERE = [
    *(f"{part}-{cluster}" for cluster in CLUSTERS for part in ("snap", "changelist", "transfer")),
    "index",
    "kibana",
]

COUNTERFACTUAL = CounterfactualResponse(
    base_title="MetadataIQ: the question is put to an index",
    title="No index: the question walks every cluster",
    note=(
        "The right-hand map is the same three clusters with no MetadataIQ. "
        "The dashed bar on the left is a real tree walk on the right: "
        f"{WALK_DIRS_K // 1000:,} million directories opened across three "
        "clusters in this example. It lights on the steps where the question "
        "is asked. The snapshot, changelist, transfer, index and dashboard "
        "parts are dashed on the right because that design does not have "
        "them, so on the indexing steps only the clusters and the network "
        "light there. The step labels "
        "and the telemetry beside the maps are the indexed design's. A walk "
        "does see the file system as it is now, which the index never does. "
        "Cluster sizes are illustrative."
    ),
    captions=["← ON THE CLUSTERS: EVERY DIRECTORY IS OPENED", "NOTHING OFF THE CLUSTERS →"],
    anatomy=swap_roles(
        ANATOMY,
        name="The same clusters with no index",
        promote={
            "tree-walk": {
                "kind": "client",
                "label": "Tree walk across every cluster",
                "description": (
                    "The walk a question needs when there is no index. The "
                    "client mounts each cluster and opens every directory to "
                    f"read every entry: {WALK_DIRS_K // 1000:,} million "
                    "directories in this example, over the same network "
                    "links users depend on, and again for the next question."
                ),
            },
        },
        demote={region_id: {} for region_id in NOT_THERE},
    ),
    lit_with={"tree-walk": ["client"]},
)
