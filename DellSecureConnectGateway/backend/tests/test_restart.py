"""drive-fails-during-gateway-restart (restart.py)."""

from __future__ import annotations

import itertools

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

from app import restart
from app.anatomy import ANATOMY
from app.engine import simulate
from app.main import app as api
from app.restart import RETRY_WINDOW_S, SCENARIO_ID, TRANSPORTS, simulate_restart

client = TestClient(api)
OUTAGES = (1, 30, 31, 89, 90, 91, 480, 86400)


@pytest.mark.parametrize("transport,outage", list(itertools.product(TRANSPORTS, OUTAGES)))
def test_every_run_holds_the_invariants(transport, outage):
    trace = simulate_restart(transport, outage)
    phases = ["watch", "alert", "forward"]
    if trace[-1].alerts_received:
        phases.append("case")
    assert_trace_invariants(trace, TraceProfile(phases=phases, anatomy=ANATOMY))
    for s in trace:
        assert s.alerts_sent == s.alerts_received + s.alerts_lost, s.step
        assert s.inbound_connections_from_dell == 0
        assert s.inbound_firewall_ports_opened == 0
    assert trace[-1].alerts_sent == 1


def test_determinism_and_purity():
    assert_deterministic(lambda: simulate_restart("redfish", 45))
    assert_engine_is_pure(restart, also_ban=("random",))


def test_the_redfish_window_is_ninety_seconds_and_one_more_loses_it():
    assert RETRY_WINDOW_S == 90
    for outage in (1, 30, 89, RETRY_WINDOW_S):
        last = simulate_restart("redfish", outage)[-1]
        assert (last.alerts_received, last.alerts_lost) == (1, 0), outage
        assert last.case_status == "open"
    last = simulate_restart("redfish", RETRY_WINDOW_S + 1)[-1]
    assert (last.alerts_received, last.alerts_lost) == (0, 1)
    assert last.case_status == "none"


def test_any_overlap_loses_a_trap():
    for outage in OUTAGES:
        last = simulate_restart("trap", outage)[-1]
        assert last.alerts_lost == 1 and last.alerts_forwarded == 0
        assert last.case_status == "none" and last.part_status == "none"


def test_a_restarting_gateway_holds_no_connection():
    trace = simulate_restart("trap", 480)
    assert any(s.gateway_restarting for s in trace)
    for s in trace:
        if s.gateway_restarting:
            assert s.outbound_connections_open == 0
            assert not any(r.startswith("gw-") for r in s.active_regions)


def test_the_routes():
    base = f"/api/support?scenario={SCENARIO_ID}"
    assert [s["id"] for s in client.get("/api/scenarios").json()] == [SCENARIO_ID]
    body = client.get(f"{base}&transport=redfish&outage=90").json()
    assert body["trace"][-1]["alertsReceived"] == 1
    assert_viz(body)
    assert client.get(base).json()["transport"] == "trap"
    assert client.get("/api/support?scenario=nope").status_code == 404
    assert client.get(f"{base}&transport=pigeon").status_code == 404
    assert client.get(f"{base}&outage=0").status_code == 422
    assert client.get(f"{base}&coverage=office").status_code == 422
    assert client.get("/api/support?transport=trap").status_code == 422


def test_the_usual_trace_carries_none_of_the_new_fields():
    body = client.get("/api/support").json()
    assert set(body) == {"trace", "viz", "introTitle", "intro"}
    assert "alertsSent" not in body["trace"][0]
    assert len(body["trace"]) == len(simulate())


def test_the_prose_is_levelled_at_every_level():
    base = f"/api/support?scenario={SCENARIO_ID}&transport=redfish&outage=480"
    texts = {client.get(f"{base}&level={n}").json()["trace"][2]["description"] for n in range(1, 6)}
    assert len(texts) == 5
