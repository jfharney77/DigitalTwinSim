"""The counterfactual's map for the side-by-side view (future_enhancements/12).

The other machine is a file system holding the same names: the directory
tree this twin draws dashed and never lights. The engine already builds that
tree from the same sample keys (``engine.tree_namespace``) and counts the
lookups each key needs in it; the trace carries the count for the trace's
own key as ``tree_lookups_per_key`` beside ``lookups_per_key``.

Built with ``twinkit.compare.swap_roles``: the same regions in the same
places, the dashed tree promoted to a real part and the flat object table
demoted to dashed. The trace is not touched. Both panes are stepped by the
one cursor, and the tree lights on the steps where the trace lights the
object table: the steps that resolve or list names.
"""

from __future__ import annotations

from pydantic import Field

from twinkit.compare import swap_roles
from twinkit.models import CamelModel

from .anatomy import ANATOMY
from .engine import KEY, NAMESPACE, SAMPLE_KEYS, components, lookups, tree_namespace
from .models import ObjectAnatomy, PathLink


class CounterfactualResponse(CamelModel):
    """``GET /api/counterfactual``: the other machine, as a map."""

    # Pane headings: this design, and the one it is compared with.
    base_title: str
    title: str
    # What the right-hand drawing is and is not. Shown under the two maps.
    note: str
    # The two orientation captions the map prints under itself.
    captions: list[str] = Field(default_factory=list)
    anatomy: ObjectAnatomy
    # A promoted part the trace never lists lights when any of these do.
    lit_with: dict[str, list[str]] = Field(default_factory=dict)


TREE_LOOKUPS = lookups(tree_namespace(SAMPLE_KEYS), KEY)
TREE_LEVELS = len(components(KEY))

# The hops that touch the flat table have no counterpart drawn on the other
# map: a tree walk is inside the tree block, not a line between two blocks.
_LINKS: list[PathLink] = [
    link for link in ANATOMY.links if NAMESPACE not in (link.a, link.b)
]

COUNTERFACTUAL = CounterfactualResponse(
    base_title="ObjectScale: one flat table of keys",
    title=f"A file system: a directory tree, {TREE_LOOKUPS} lookups for this key",
    note=(
        "The right-hand map is the same storage with a file system's "
        "directory tree where the flat table is. The tree lights on the "
        "steps where the left map lights the object table, because those "
        "are the steps that resolve or list names. On the left the trace's "
        f"key is one lookup. On the right it is {TREE_LOOKUPS}, one for each "
        f"of its {TREE_LEVELS} components, counted by the backend in a tree "
        "built from the same sample keys. Everything else on the right is "
        "drawn as it is on the left. The trace does not simulate a file "
        "system's chunking, listing or search, so only the lookup count "
        "differs between the two panes."
    ),
    captions=[
        "A TREE OF DIRECTORIES",
        "ANY NUMBER OF NODES",
    ],
    anatomy=swap_roles(
        ANATOMY,
        name="The same names in a file system",
        links=_LINKS,
        promote={
            "tree": {
                "kind": "namespace",
                "label": "Directory tree",
                "description": (
                    "The namespace of a file system: directories inside "
                    "directories, each one a list that must be opened to "
                    "find the next. Resolving the trace's key here takes "
                    f"{TREE_LOOKUPS} lookups, one per component of the "
                    "name. A rename or a move changes a structure every "
                    "client shares, and keeping that structure correct "
                    "across many servers is what limits how far one file "
                    "namespace can be spread. In return a tree gives "
                    "rename, move and browsing for almost nothing."
                ),
            },
        },
        demote={
            NAMESPACE: {
                "label": "Flat object table: not here",
                "description": (
                    "ObjectScale's one flat map from key to chunk. A file "
                    "system does not have it: names are resolved by "
                    "walking the tree on the right."
                ),
            },
        },
        rewrite={
            "router": {
                "label": "Walk the path",
                "description": (
                    "A file system does not hash the whole name. It splits "
                    "the path at each slash and opens one directory per "
                    "component, starting at the root."
                ),
            },
        },
    ),
    lit_with={"tree": [NAMESPACE]},
)
