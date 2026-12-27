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
    return TestClient(api).get("/api/poweron").json()


def test_viz_declarations_hold_on_every_step():
    assert_viz(_response())


def test_each_hero_counter_holds_its_expected_value_or_the_trace_says_why():
    """A hero counter is declared with the value it exists to hold. It holds
    it on the first step of the trace, so the reader meets the expected state
    before anything can move it."""
    response = _response()
    for hero in response["viz"]["heroCounters"]:
        assert response["trace"][0][hero["field"]] == hero["expected"], hero["field"]


FIXTURE = Path(__file__).resolve().parents[3] / "packages/twin-ui/test/fixtures/ledger-DellPowerEdgeXE9685L.json"


def test_the_frontend_layout_test_replays_this_trace():
    """packages/twin-ui/test/ledgerflow.test.ts lays these ledgers out step by
    step and asserts the two sides balance. The fixture is this trace's own
    numbers; set VIZ_WRITE_FIXTURES=1 to rewrite it after an engine change."""
    want = json.dumps(ledger_fixture(_response()), indent=1, sort_keys=True) + "\n"
    if os.environ.get("VIZ_WRITE_FIXTURES"):
        FIXTURE.write_text(want)
    assert FIXTURE.read_text() == want
