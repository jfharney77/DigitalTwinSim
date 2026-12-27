"""Keeps the trace and map the heat glyph tests read equal to the engine (DCI-221).

Rewrite it with ``WRITE_FIXTURES=1 pytest DellPowerEdgeXE8812``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import ANATOMY, BOARDS
from app.engine import simulate

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "heat.json"


def test_each_drawn_board_has_one_branch_and_four_gpus():
    """So the island rings can be built from the map alone."""
    ids = {r.id: r.kind for r in ANATOMY.regions}
    branches = [i for i, k in ids.items() if i.startswith("branch-") and k == "coldplate"]
    assert branches == [f"branch-{b}" for b in BOARDS]
    for branch in branches:
        board = branch.removeprefix("branch-")
        gpus = [i for i, k in ids.items() if k == "gpu" and i.endswith(f"-{board}")]
        assert len(gpus) == 4, board
        assert ids[f"nic-{board}"] == "network"


def test_the_glyph_fixture_is_the_engines_trace_and_map():
    fields = {"step", "it_watts", "coolant_rise_c", "air_watts", "domains_fused", "fabric_up"}
    want = {
        "trace": [s.model_dump(by_alias=True, include=fields) for s in simulate()],
        "regions": [r.model_dump(by_alias=True, include={"id", "kind", "x", "y", "w", "h"})
                    for r in ANATOMY.regions],
    }
    if os.environ.get("WRITE_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == want
