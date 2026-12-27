"""The drawing declarations (app/viz.py) hold against the trace they name.

``assert_viz`` checks that every field the shared chart components are told
to draw exists and is a number on every step, that a ledger node's own total
equals the sum of its bands, and that a stacked chart sums to its total."""

import json
import os
from pathlib import Path

from fastapi.testclient import TestClient

from twinkit.viz import assert_viz, ledger_fixture

from app.main import app as api


def _response() -> dict:
    return TestClient(api).get("/api/simulate").json()


def test_viz_declarations_hold_on_every_step():
    assert_viz(_response(), tolerance=0.011)


def _post(scenario) -> dict:
    return TestClient(api).post("/api/simulate", json=scenario.model_dump(by_alias=True)).json()


def test_the_ledger_closes_while_the_coolant_stores_and_returns_heat():
    """The heat ledger has the coolant inventory in it, so it balances
    during an upset, not only once settled. Each band is rounded to 0.01 kW
    on its own, hence the tolerance."""
    from app.models import CduConfig, Environment, Scenario, SimEvent

    starved = Scenario(
        config=CduConfig(tray_groups=6, pumps=3), duration_s=900,
        events=[SimEvent(at_s=60, action="set-facility-supply", value=40),
                SimEvent(at_s=120, action="set-facility-flow-cap", value=18),
                SimEvent(at_s=600, action="set-facility-flow-cap", value=100)])
    out = _post(starved)
    assert_viz(out, tolerance=0.011)
    assert max(s["storageInKw"] for s in out["trace"]) > 20
    assert max(s["storageOutKw"] for s in out["trace"]) > 20


def test_the_cap_chart_says_off_when_the_policy_is():
    from app.models import CduConfig, Scenario

    labels = lambda r: [lab for c in r["viz"]["charts"] for lab in c["labels"]]
    assert "IRC cap" in labels(_response())
    off = _post(Scenario(config=CduConfig(policy="uncoordinated"), duration_s=30))
    assert "IRC cap: off (policy uncoordinated)" in labels(off)


def test_each_hero_counter_holds_its_expected_value_or_the_trace_says_why():
    """A hero counter is declared with the value it exists to hold. It holds
    it on the first step of the trace, so the reader meets the expected state
    before anything can move it."""
    response = _response()
    for hero in response["viz"]["heroCounters"]:
        assert response["trace"][0][hero["field"]] == hero["expected"], hero["field"]


FIXTURE = Path(__file__).resolve().parents[3] / "packages/twin-ui/test/fixtures/ledger-PhysicsCDU.json"


def test_the_frontend_layout_test_replays_this_trace():
    """packages/twin-ui/test/ledgerflow.test.ts lays these ledgers out step by
    step and asserts the two sides balance. The fixture is this trace's own
    numbers; set VIZ_WRITE_FIXTURES=1 to rewrite it after an engine change."""
    want = json.dumps(ledger_fixture(_response()), indent=1, sort_keys=True) + "\n"
    if os.environ.get("VIZ_WRITE_FIXTURES"):
        FIXTURE.write_text(want)
    # Compared outside the assert: pytest's diff of two large JSON texts
    # takes minutes.
    same = FIXTURE.read_text() == want
    assert same, f"{FIXTURE.name} is stale: rerun with VIZ_WRITE_FIXTURES=1"
