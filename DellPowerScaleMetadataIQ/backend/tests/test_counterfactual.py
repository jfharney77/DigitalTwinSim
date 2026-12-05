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
        assert not lit[0] and any(lit) and not all(lit), region.id


def test_the_endpoint_serves_it_and_the_trace_is_untouched():
    client = TestClient(app)
    body = client.get("/api/counterfactual").json()
    assert body["title"] and body["baseTitle"] and body["note"]
    assert len(body["captions"]) == 2
    assert [r["id"] for r in body["anatomy"]["regions"]] == [r.id for r in ANATOMY.regions]
    assert client.get("/api/counterfactual?level=1").status_code == 200
    assert "counterfactual" not in client.get("/api/anatomy").json()
    want = [state.model_dump(by_alias=True, mode="json") for state in simulate()]
    assert client.get("/api/index").json()["trace"] == want


def test_the_two_designs_share_inputs_and_differ_in_directories_walked():
    """Same clusters, same question. The indexed trace walks no directory;
    the other design opens every one, and the note quotes the engine's own
    figure for it."""
    from app.engine import tree_walk_dirs_k

    trace = simulate()
    assert all(state.directories_walked_by_query == 0 for state in trace)
    assert trace[-1].tree_walk_avoided_dirs_k == tree_walk_dirs_k() > 0
    assert f"{tree_walk_dirs_k() // 1000:,} million" in COUNTERFACTUAL.note


def test_the_parts_the_other_design_lacks_are_dashed_there():
    kinds = {r.id: r.kind for r in COUNTERFACTUAL.anatomy.regions}
    assert kinds["index"] == kinds["kibana"] == kinds["snap-c1"] == "ghost"
    assert kinds["fs-c1"] == "namespace" and kinds["client"] == "client"
