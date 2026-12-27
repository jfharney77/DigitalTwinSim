"""The side-by-side view's counterfactual map (future_enhancements/12)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.counterfactual import COUNTERFACTUAL, TREE_LOOKUPS
from app.engine import KEY, simulate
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


def test_the_two_designs_share_the_key_and_differ_in_lookups():
    """Same input, different quantity: on every step that resolves the
    trace's key, the flat table takes one lookup and the tree takes the
    count the counterfactual's title states, which is the key's depth."""
    resolving = [s for s in simulate() if s.lookups_per_key]
    assert resolving
    for state in resolving:
        assert state.lookups_per_key == 1
        assert state.tree_lookups_per_key == TREE_LOOKUPS
    assert TREE_LOOKUPS == KEY.count("/") + 1 > 1
    assert str(TREE_LOOKUPS) in COUNTERFACTUAL.title
    assert f"it is {TREE_LOOKUPS}" in COUNTERFACTUAL.note


def test_no_hop_on_the_other_map_ends_at_a_part_it_does_not_have():
    ghosts = {r.id for r in COUNTERFACTUAL.anatomy.regions if r.kind == "ghost"}
    assert ghosts == {"namespace"}
    for link in COUNTERFACTUAL.anatomy.links:
        assert link.a not in ghosts and link.b not in ghosts


def test_the_endpoint_serves_it_and_the_trace_is_untouched():
    client = TestClient(app)
    body = client.get("/api/counterfactual").json()
    assert body["title"] and body["baseTitle"] and body["note"]
    assert len(body["captions"]) == 2
    assert [r["id"] for r in body["anatomy"]["regions"]] == [r.id for r in ANATOMY.regions]
    assert client.get("/api/counterfactual?level=1").status_code == 200
    assert "counterfactual" not in client.get("/api/anatomy").json()


def test_the_counterfactual_module_is_pure():
    import app.counterfactual as module
    from twinkit.testing import assert_engine_is_pure

    assert_engine_is_pure(module)
