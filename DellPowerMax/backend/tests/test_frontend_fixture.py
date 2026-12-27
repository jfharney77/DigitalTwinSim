"""The frontend's pair-marks tests (DCI-384) run on a fixture, not a backend.

``frontend/test/fixtures/pair.json`` is the anatomy's geometry and the default
trace's phases and lit regions. This test fails when the engine or the anatomy
moves and the fixture has not, so the 13-of-13 count and the layer steps the
frontend tests pin are always the engine's.
"""

from __future__ import annotations

import json
from pathlib import Path

from app.anatomy import ANATOMY
from app.engine import simulate

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "pair.json"


def _suffix_partner(region_id: str) -> str | None:
    stem, _, tail = region_id.rpartition("-")
    if not stem or tail[:1] not in ("a", "b") or not tail[1:].isdigit() and tail[1:]:
        return None
    return f"{stem}-{'b' if tail[0] == 'a' else 'a'}{tail[1:]}"


def test_the_fixture_is_the_engine():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert fixture["regions"] == [
        {"id": r.id, "kind": r.kind, "label": r.label, "x": r.x, "y": r.y, "w": r.w, "h": r.h}
        for r in ANATOMY.regions
    ]
    assert fixture["trace"] == [
        {"phase": s.phase, "activeRegions": s.active_regions} for s in simulate()
    ]


def test_every_powered_step_lights_both_nodes_alike():
    """The seam's "13 of 13", counted here without the frontend's code."""
    powered = [s for s in simulate() if s.active_regions]
    assert len(powered) == 13
    for state in powered:
        lit = set(state.active_regions)
        for region_id in lit:
            partner = _suffix_partner(region_id)
            assert partner is None or partner in lit, (state.step, region_id)


def test_the_layer_steps():
    trace = simulate()
    assert [s.step for s in trace if s.phase == "vault"] == [4]
    assert next(s.step for s in trace if s.phase == "drives") == 8
    assert next(s.step for s in trace if s.phase == "services") == 10


def test_the_enclosure_label_states_48_drives():
    (enclosure,) = [r for r in ANATOMY.regions if r.kind == "storage"]
    assert enclosure.label.startswith("48×")
