"""The side-by-side view's counterfactual map (future_enhancements/12)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.counterfactual import COUNTERFACTUAL
from app.engine import GHOST, cf_crosses, simulate
from app.main import app
from twinkit.compare import counterfactual_problems


def test_the_counterfactual_map_lines_up_with_the_twins_own():
    assert counterfactual_problems(
        ANATOMY, COUNTERFACTUAL.anatomy, COUNTERFACTUAL.lit_with, trace=simulate()
    ) == []


def test_the_second_console_lights_exactly_where_the_two_products_cross():
    """The right pane changes with the cursor, and for the engine's reason:
    the promoted console is lit on a step if and only if the counterfactual
    crosses a seam in that step's phase. It is dark on the first step."""
    trace = simulate()
    lit = [GHOST in state.active_regions for state in trace]
    assert lit == [cf_crosses(state.phase) for state in trace]
    assert not lit[0] and any(lit) and not all(lit)


def test_the_two_designs_share_a_trace_and_differ_in_handoffs():
    """One trace steps both panes. What differs between the designs is the
    stated quantity: manual handoffs stay at 0 here and climb there."""
    trace = simulate()
    assert all(state.manual_handoffs == 0 for state in trace)
    assert trace[-1].cf_handoffs > 0
    assert trace[-1].cf_consoles == 2 and trace[-1].consoles_touched == 1


def test_the_endpoint_serves_it_and_the_trace_is_untouched():
    client = TestClient(app)
    body = client.get("/api/counterfactual").json()
    assert body["title"] and body["baseTitle"] and body["note"]
    assert len(body["captions"]) == 2
    assert [r["id"] for r in body["anatomy"]["regions"]] == [r.id for r in ANATOMY.regions]
    assert client.get("/api/counterfactual?level=1").status_code == 200
    assert "counterfactual" not in client.get("/api/anatomy").json()
    want = [state.model_dump(by_alias=True, mode="json") for state in simulate()]
    assert client.get("/api/policy").json()["trace"] == want
