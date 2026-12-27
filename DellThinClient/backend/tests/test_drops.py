"""A link drop against the broker's timers (DCI-184)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import drops as D
from app.drops_panel import DROPS
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from twinkit.golden import digest

#: The golden digest of ``GET /api/session`` before ``dropBand`` was added.
BEFORE = "040b776410d6bac92ccf8351d8771d7cda4b9e9f1116f302616cfd60b8aa76f7"


def test_the_spec_table_from_the_closed_form():
    s = D.band_shares(6.0, 1.6, D.WORKED)
    pct = {k: 100 * v for k, v in s.items()}
    # The spec's 98.33 % was a seeded simulation; the closed form is 98.32.
    assert pct["hold"] == pytest.approx(98.32, abs=0.005)
    assert round(pct["auto"], 2) == 0.95
    assert round(pct["signin"], 2) == 0.72
    assert round(pct["lost"], 3) == 0.003
    assert sum(s.values()) == pytest.approx(1.0)
    assert 1 / s["signin"] == pytest.approx(140, abs=2)


def test_the_mean_outage_and_pause():
    assert D.mean_outage(6.0, 1.6) == pytest.approx(21.58, abs=0.005)
    pause = D.expected_pause(6.0, 1.6, D.WORKED)
    assert pause == pytest.approx(21.9, abs=0.05)
    assert pause / D.mean_outage(6.0, 1.6) - 1 == pytest.approx(0.015, abs=0.001)


def test_shortening_the_hold_moves_the_tail_not_the_mean():
    short = D.with_hold(D.WORKED, 60.0)
    # Closed form 1.67; the spec's seeded run read 1.68.
    assert round(100 * D.band_shares(6, 1.6, short)["signin"], 2) == 1.67
    extra = lambda t: D.expected_pause(6, 1.6, t) - D.mean_outage(6, 1.6)
    # The spec's +0.34 s counts the hand sign-ins only. A shorter hold also
    # sends about 5 % more drops through the 8 s automatic reconnect.
    assert extra(short) - extra(D.WORKED) == pytest.approx(0.72, abs=0.01)
    hand = lambda t: 35 * D.band_shares(6, 1.6, t)["signin"]
    assert round(hand(D.WORKED), 2) == 0.25 and round(hand(short), 2) == 0.59


@pytest.mark.parametrize("timers", D.BROKERS, ids=lambda t: t.id)
def test_the_closed_form_matches_a_seeded_simulation(timers):
    closed = D.band_shares(6.0, 1.6, timers)
    sim = D.simulate(200_000, 184, 6.0, 1.6, timers)
    for band in D.BANDS:
        # 0.1 points, the spec's bar, or four standard errors where a share
        # sits mid-range (Azure's 30 s hold) and 200,000 draws cannot do 0.1.
        se = (closed[band] * (1 - closed[band]) / 200_000) ** 0.5
        assert abs(sim.shares[band] - closed[band]) < max(0.001, 4 * se), band
    assert sim.mean_outage_s == pytest.approx(D.mean_outage(6.0, 1.6), rel=0.02)
    assert D.simulate(200_000, 184, 6.0, 1.6, timers) == sim


def test_classify_and_its_edges():
    w = D.WORKED
    assert D.classify(40, D.BROKER_BY_ID["citrix"]) == "hold"
    assert D.classify(180, w) == "hold"
    assert D.classify(181, w) == "auto"
    assert D.classify(301, w) == "signin"
    # The logoff timer starts when the hold ends.
    assert D.classify(3700, w) == "signin"
    assert D.classify(3781, w) == "lost"
    # No logoff configured: nothing is ever lost.
    assert D.classify(10**7, D.BROKER_BY_ID["citrix"]) == "signin"
    assert D.band_shares(6, 1.6, D.BROKER_BY_ID["citrix"])["lost"] == 0


def test_every_timer_says_how_well_it_is_known():
    for broker in D.BROKERS:
        for t in (broker.hold, broker.auto, broker.logoff):
            assert t.status in ("read", "to-confirm", "estimate")
            assert t.source
            if t.status == "read":
                assert t.url and "2026-12-11" in t.source


def test_the_drop_step_is_classified_and_nothing_else_moved():
    trace = simulate()
    assert [s.drop_band for s in trace if s.phase == "drop"] == ["hold"]
    assert all(s.drop_band is None for s in trace if s.phase != "drop")
    assert D.classify(40, D.WORKED) == "hold"
    body = TestClient(api).get("/api/session").json()
    for step in body["trace"]:
        del step["dropBand"]
    assert digest(body) == BEFORE


def test_the_endpoint_carries_every_case_at_every_level():
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/drops?level={level}").json()
        assert len(body["cases"]) == len(D.BROKERS) * len(body["holdStopsS"]) * len(body["medianStopsS"])
        assert body["condition"].strip() and body["traceOutageS"] == 40
        for case in body["cases"]:
            total = case["holdShare"] + case["autoShare"] + case["signinShare"] + case["lostShare"]
            assert total == pytest.approx(1.0, abs=1e-6)
    for broker in D.BROKERS:
        assert broker.hold_s in DROPS.hold_stops_s


def test_the_prose_is_leveled():
    reg = registry()
    for text in [DROPS.condition, DROPS.illustration, *(b.note for b in DROPS.brokers)]:
        assert {1, 3, 5} <= set(reg[text]), text
