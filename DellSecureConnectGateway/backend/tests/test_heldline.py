"""What keeps the 8443 line held (DCI-349). The spec's table is pinned from
its stated inputs, and the closed form is checked against a second-by-second
walk of one cycle that shares no code with it. Every gateway figure is an
estimate; the firewall presets are vendor defaults read on 2026-12-19."""

from __future__ import annotations

import hashlib

import pytest
from fastapi.testclient import TestClient

from app import heldline as hl
from app.engine import STANDING_FLOWS, simulate
from app.main import app
from app.usecases import USE_CASES
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)

#: (K, T) -> (dead share %, mean wait s, worst wait s), D = 30 s, R = 3 s.
SPEC_TABLE = {
    (300, 240): (27.9, 13, 93),
    (900, 240): (74.3, 257, 693),
    (900, 350): (62.5, 182, 583),
}
SPEC_HELD = [(60, 240), (60, 350), (60, 3600), (300, 350), (300, 3600), (900, 3600)]


def test_the_module_is_pure():
    assert_engine_is_pure(hl)


def test_the_specs_table_is_reproduced_from_its_inputs():
    assert (hl.DETECT_S, hl.RECONNECT_S) == (30, 3)
    for (k, t), (share, mean, worst) in SPEC_TABLE.items():
        assert round(100 * hl.dead_share(k, t), 1) == share
        assert round(hl.mean_wait(k, t)) == mean
        assert hl.worst_wait(k, t) == worst
    for k, t in SPEC_HELD:
        assert (hl.dead_share(k, t), hl.mean_wait(k, t), hl.worst_wait(k, t)) == (0, 0, 0)


@pytest.mark.parametrize("k", [1, 30, 60, 239, 300, 900, 3599])
@pytest.mark.parametrize("t", [240, 350, 1200, 3600, 7440])
def test_a_keepalive_shorter_than_the_timeout_never_waits(k, t):
    if k < t:
        assert hl.held(k, t)
        assert hl.dead_share(k, t) == 0 and hl.worst_wait(k, t) == 0
    else:
        assert not hl.held(k, t)
        assert 0 < hl.dead_share(k, t) < 1


def _walk(k: int, t: int, d: int, r: int) -> tuple[float, float, float]:
    """One cycle a second at a time: a request arriving in second ``s`` (at
    its midpoint) waits until the reconnect if the firewall has forgotten."""
    period = k + d + r
    waits = [(period - (s + 0.5)) if s >= t else 0.0 for s in range(period)]
    dead = sum(1 for w in waits if w > 0)
    return dead / period, sum(waits) / period, max(waits) + 0.5


@pytest.mark.parametrize("k,t", [(300, 240), (900, 240), (900, 350), (900, 900), (1200, 1200)])
@pytest.mark.parametrize("d", [0, 30])
def test_the_closed_form_matches_a_walk_through_one_cycle(k, t, d):
    share, mean, worst = _walk(k, t, d, hl.RECONNECT_S)
    assert hl.dead_share(k, t, d) == pytest.approx(share, abs=1e-9)
    assert hl.mean_wait(k, t, d) == pytest.approx(mean, abs=1e-6)
    assert hl.worst_wait(k, t, d) == pytest.approx(worst, abs=1e-9)


def test_a_reset_shortens_the_wait_and_does_not_remove_it():
    """What AWS and Azure document: the firewall answers the next packet."""
    row = hl.row(300, "azure")
    assert (row.silent.dead_share, row.silent.worst_wait_s) == (0.2793, 93)
    assert (row.reset.dead_share, row.reset.mean_wait_s, row.reset.worst_wait_s) == (0.2079, 6.5, 63)
    assert hl.row(300, "aws").held and hl.row(900, "aws").reset.worst_wait_s == 553


def test_polling_waits_half_a_heartbeat_whatever_the_firewall_does():
    assert hl.poll_wait() == (150, 300)
    assert hl.poll_wait(60) == (30, 60)


def test_the_presets_say_how_each_was_checked():
    idle = {f.id: f.idle_s for f in hl.FIREWALLS.values()}
    assert idle == {"azure": 240, "aws": 350, "gcp": 1200, "enterprise": 3600}
    for f in hl.FIREWALLS.values():
        if f.confirmed:
            assert f.url and "read 2026-12-19" in f.source
        else:
            assert "not re-read" in f.source and not f.url
    # The cloud defaults sit under RFC 5382's floor of 2 hours 4 minutes.
    assert all(f.idle_s < 2 * 3600 + 4 * 60 for f in hl.FIREWALLS.values())


def test_the_endpoint_serves_the_table_and_the_chosen_row():
    body = client.get("/api/heldline").json()
    assert len(body["rows"]) == 12
    assert body["chosen"]["held"] is True and body["chosen"]["keepaliveS"] == 60
    assert all(r["held"] for r in body["rows"] if r["keepaliveS"] == 60)
    chosen = client.get("/api/heldline?keepalive=900&idle=aws").json()["chosen"]
    assert chosen["silent"] == {"detectS": 30, "deadShare": 0.6249, "meanWaitS": 182.1, "worstWaitS": 583}
    assert body["polling"] == {"heartbeatS": 300, "meanWaitS": 150, "worstWaitS": 300}
    assert client.get("/api/heldline?keepalive=61").status_code == 404
    assert client.get("/api/heldline?idle=nowhere").status_code == 404


def test_nothing_served_calls_an_estimate_dells():
    for level in range(1, 6):
        body = client.get(f"/api/heldline?level={level}").json()
        text = " ".join(body["notes"])
        assert "estimate" in text.lower()
        assert "443" in body["perConnection"] and "8443" in body["perConnection"]
        assert "Dell's keep-alive is" not in text and "Dell's heartbeat is" not in text
    assert len({client.get(f"/api/heldline?level={n}").json()["notes"][0] for n in range(1, 6)}) == 5


def test_the_trace_is_untouched():
    """The line is still open on every step, and the served trace's digest is
    the one accepted before this module existed."""
    trace = simulate()
    assert all(set(STANDING_FLOWS) <= set(s.active_flows) for s in trace)
    body = client.get("/api/support").content
    assert hashlib.sha256(body).hexdigest() == SUPPORT_SHA256


#: sha256 of GET /api/support as served before DCI-349.
SUPPORT_SHA256 = "90642be53f17f25450b62bb2e32e9b589e4837a351b6c915e7ed3c35ab352e15"


def test_the_use_case_carries_the_table():
    (uc,) = [u for u in USE_CASES if u.id == "behind-a-cloud-nat"]
    values = " ".join(s.value for s in uc.outcomes)
    for figure in ("28%", "93 s", "74%", "693 s", "150 s"):
        assert figure in values, figure
    assert all("estimate" in s.value or "estimate" in s.label for s in uc.outcomes[:4])


def test_the_frontend_fixture_is_what_the_endpoint_serves():
    """frontend/test/heldline.test.ts reads this file; rewrite it with
    ``WRITE_FIXTURES=1 pytest DellSecureConnectGateway``."""
    import json
    import os
    from pathlib import Path

    fixture = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "heldline.json"
    want = client.get("/api/heldline").json()
    if os.environ.get("WRITE_FIXTURES"):
        fixture.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(fixture.read_text()) == want
