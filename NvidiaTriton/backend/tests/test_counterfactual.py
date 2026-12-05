"""The side-by-side view's counterfactual map (future_enhancements/12)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.counterfactual import COUNTERFACTUAL, GHOST_KIND
from app.engine import simulate
from app.main import app
from app.overflow import simulate_overflow
from twinkit.compare import counterfactual_problems


def test_the_counterfactual_map_lines_up_with_the_twins_own():
    for trace in (simulate(), simulate_overflow()):
        assert counterfactual_problems(
            ANATOMY, COUNTERFACTUAL.anatomy, COUNTERFACTUAL.lit_with,
            trace=trace, ghost_kind=GHOST_KIND,
        ) == []


def test_the_two_lanes_swap_roles_and_nothing_else_changes():
    base = {r.id: r for r in ANATOMY.regions}
    other = {r.id: r for r in COUNTERFACTUAL.anatomy.regions}
    promoted = {i for i in base if base[i].kind == GHOST_KIND != other[i].kind}
    demoted = {i for i in base if base[i].kind != GHOST_KIND == other[i].kind}
    assert promoted == {"single-queue", "single-instance"}
    assert demoted == {"queue", "batcher", "instance"}
    assert (other["single-queue"].kind, other["single-instance"].kind) == ("queue", "instance")
    for i in set(base) - promoted - demoted:
        assert base[i] == other[i], i


def test_every_promoted_part_is_lit_by_the_trace_itself_and_not_on_the_first_step():
    """The right pane changes with the cursor without any lit_with entry:
    the trace already lights the unbatched lane."""
    assert COUNTERFACTUAL.lit_with == {}
    trace = simulate()
    for region_id in ("single-queue", "single-instance"):
        lit = [region_id in s.active_regions for s in trace]
        assert not lit[0] and any(lit), region_id


def test_the_endpoint_serves_it_and_the_trace_is_untouched():
    client = TestClient(app)
    body = client.get("/api/counterfactual").json()
    assert body["title"] == "Batching off" and body["baseTitle"] == "Dynamic batching"
    assert body["note"] and body["ghostKind"] == "baseline"
    assert [r["id"] for r in body["anatomy"]["regions"]] == [r.id for r in ANATOMY.regions]
    assert client.get("/api/counterfactual?level=1").status_code == 200
    assert "counterfactual" not in client.get("/api/anatomy").json()
    assert "ghostKind" not in client.get("/api/batch").json()
