"""The side-by-side view's counterfactual map (future_enhancements/12)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.counterfactual import COUNTERFACTUAL
from app.engine import simulate
from app.main import app
from twinkit.compare import counterfactual_problems


def test_the_counterfactual_map_lines_up_with_the_twins_own():
    assert counterfactual_problems(
        ANATOMY, COUNTERFACTUAL.anatomy, COUNTERFACTUAL.lit_with, trace=simulate()
    ) == []


def test_every_promoted_part_lights_on_some_step_and_not_on_the_first():
    """The right pane must change with the cursor: each promoted part is dark
    at step 0 and lit somewhere, by the trace or through lit_with."""
    trace = simulate()
    base = {r.id: r for r in ANATOMY.regions}
    for region in COUNTERFACTUAL.anatomy.regions:
        if base[region.id].kind != "ghost":
            continue
        sources = {region.id, *COUNTERFACTUAL.lit_with.get(region.id, [])}
        lit = [bool(sources & set(s.active_regions)) for s in trace]
        assert not lit[0] and any(lit), region.id


def test_the_endpoint_serves_it_and_the_trace_is_untouched():
    client = TestClient(app)
    body = client.get("/api/counterfactual").json()
    assert body["title"] and body["baseTitle"] and body["note"]
    assert len(body["captions"]) == 2
    assert [r["id"] for r in body["anatomy"]["regions"]] == [r.id for r in ANATOMY.regions]
    assert client.get("/api/counterfactual?level=1").status_code == 200
    assert "counterfactual" not in client.get("/api/anatomy").json()
