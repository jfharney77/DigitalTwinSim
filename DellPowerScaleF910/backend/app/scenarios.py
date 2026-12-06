"""The traces this twin can play: the expansion, and its one-node
counterfactual. Pure data; ``main.py`` resolves the id and the level."""

from __future__ import annotations

from .leveling import L
from .models import ScenarioInfo

DEFAULT_ID = "three-nodes"
SINGLE_NODE_ID = "single-node"

DEFAULT = ScenarioInfo(
    id=DEFAULT_ID,
    title="Three F910 nodes",
    summary=L(
        novice=(
            "Three new nodes are added. Three is enough to form a pool, so "
            "they become a second pool, and a rule moves the training data "
            "onto them."
        ),
        standard=(
            "Three F910s join, form a second node pool, and take "
            "/ifs/ai/training by policy."
        ),
        expert="Three F910s: second pool, policy move.",
    ),
    is_default=True,
)

SINGLE_NODE = ScenarioInfo(
    id=SINGLE_NODE_ID,
    title="One F910 node",
    summary=L(
        novice=(
            "Only one new node is added. It cannot join the old pool and "
            "cannot form a pool alone, so it sits in the cluster and adds no "
            "space."
        ),
        standard=(
            "One F910 joins, cannot form a pool alone, and stays "
            "unprovisioned: no capacity gained."
        ),
        expert="One F910: unprovisioned, no capacity.",
    ),
)

SCENARIOS = [DEFAULT, SINGLE_NODE]
