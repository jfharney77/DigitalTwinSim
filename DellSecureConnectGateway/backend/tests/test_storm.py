"""The alert storm (DCI-169): a two-stage queue with a closed form to check it
against. S is illustrative; D and c are estimates."""

from __future__ import annotations

import itertools
import math

import pytest
from fastapi.testclient import TestClient

from app import storm
from app.engine import connection_ledger, FLOWS
from app.main import app
from app.storm import StormConfig, closed_form_last_case, simulate_storm, upload_min
from twinkit.testing import assert_deterministic, assert_engine_is_pure, assert_trace_invariants

from .test_engine import PROFILE

client = TestClient(app)


def cfg(**kw) -> StormConfig:
    return StormConfig(**kw)


@pytest.mark.parametrize("n,c,b", list(itertools.product(
    (1, 7, 10, 100, 401), (1, 5, 20, 40), (1, 5, 20, 100, 1000))))
def test_closed_form_equals_the_simulation_when_alerts_arrive_at_once(n, c, b):
    config = cfg(alerts=n, concurrency=c, uplink_mbps=b)
    assert simulate_storm(config).last_case_min == pytest.approx(
        closed_form_last_case(config), abs=1e-3)


#: N, B -> last case in minutes at c = 5 and c = 20, from the event simulation.
TABLE = {
    (10, 20): (8.4, 4.8),
    (100, 20): (80.4, 21.6),
    (400, 20): (320.4, 81.6),
    (400, 100): (320.08, 80.32),
}


def test_the_table():
    for (n, b), expected in TABLE.items():
        got = tuple(simulate_storm(cfg(alerts=n, uplink_mbps=b, concurrency=c)).last_case_min
                    for c in (5, 20))
        assert got == pytest.approx(expected), (n, b)


def test_the_specs_shorter_formula_gives_its_table_and_is_short():
    """DCI-169 wrote the last wave's upload as one collection's, S*8/B. The
    wave has r of them sharing the link. Its printed table follows its own
    formula; the engine is longer by (r - 1) collections of link time."""
    printed = {(10, 20): (8, 5), (100, 20): (80, 20), (400, 20): (320, 80), (400, 100): (320, 80)}
    for (n, b), expected in printed.items():
        for c, want in zip((5, 20), expected):
            config = cfg(alerts=n, uplink_mbps=b, concurrency=c)
            s, d = upload_min(config), config.collection_min
            theirs = max(math.ceil(n / c) * d + s, n * s + d)
            assert round(theirs) == want
            assert simulate_storm(config).last_case_min >= theirs - 1e-9


def test_more_concurrency_or_more_uplink_never_makes_it_later():
    cs, bs = (1, 2, 5, 10, 20, 40, 100, 400), (1, 2, 5, 10, 20, 50, 100, 1000)
    for spread in (0, 90):
        grid = {(c, b): simulate_storm(cfg(concurrency=c, uplink_mbps=b, arrival_spread_min=spread)).last_case_min
                for c in cs for b in bs}
        for (a, b), (x, y) in itertools.product(itertools.pairwise(cs), [(v, v) for v in bs]):
            assert grid[(b, x)] <= grid[(a, y)] + 1e-6
        for c in cs:
            for slow, fast in itertools.pairwise(bs):
                assert grid[(c, fast)] <= grid[(c, slow)] + 1e-6


def test_a_spread_arrival_lies_between_the_closed_form_and_it_plus_the_spread():
    """Alerts that arrive later cannot finish sooner, so counted from the first
    alert the closed form is a floor, not the ceiling DCI-169 called it."""
    for spread, c, b in itertools.product((10, 120, 600), (1, 5, 40), (5, 20, 100)):
        config = cfg(arrival_spread_min=spread, concurrency=c, uplink_mbps=b)
        floor = closed_form_last_case(config)
        got = simulate_storm(config).last_case_min
        assert floor - 1e-3 <= got <= floor + spread + 1e-3, (spread, c, b)


def test_bound_by_flips_where_a_wave_no_longer_clears_the_link():
    """c * s = D: with c = 40 and D = 4 min, s = 0.1 min, at B = 16 Mbit/s."""
    assert simulate_storm(cfg(concurrency=40, uplink_mbps=16.1)).bound_by == "collection"
    assert simulate_storm(cfg(concurrency=40, uplink_mbps=15.9)).bound_by == "upload"
    for c, b in itertools.product((1, 5, 20, 40, 100), (2, 5, 20, 100)):
        config = cfg(concurrency=c, uplink_mbps=b)
        k = math.ceil(config.alerts / c)
        s, d, r = upload_min(config), config.collection_min, config.alerts - (k - 1) * c
        by_waves, by_link = k * d + r * s, config.alerts * s + d
        if abs(by_waves - by_link) > 1e-9:
            assert simulate_storm(config).bound_by == ("collection" if by_waves > by_link else "upload")


def test_bytes_out():
    assert simulate_storm(cfg()).bytes_out_gb == pytest.approx(400 * 12 / 1000)
    grouped = simulate_storm(cfg(dedupe_incident=True))
    assert grouped.bytes_out_gb == pytest.approx(0.012)
    assert grouped.cases == 1 and grouped.first_case_min == grouped.last_case_min == pytest.approx(4.08)


def test_the_default_is_collection_bound_and_a_faster_uplink_barely_matters():
    slow, fast = simulate_storm(cfg(uplink_mbps=20)), simulate_storm(cfg(uplink_mbps=100))
    assert slow.bound_by == fast.bound_by == "collection"
    assert round(slow.last_case_min) == round(fast.last_case_min) == 320
    assert slow.last_case_min - fast.last_case_min < 1
    # Four times the concurrency is what moves it.
    assert simulate_storm(cfg(concurrency=20)).last_case_min < slow.last_case_min / 3.5


def test_the_timeline_counts_every_case_once():
    result = simulate_storm(cfg())
    times = [t for t, _ in result.timeline]
    counts = [n for _, n in result.timeline]
    assert times == sorted(set(times)) and counts == sorted(counts)
    assert result.timeline[0] == (0, 0) and counts[-1] == 400
    assert times[1] == result.first_case_min and times[-1] == result.last_case_min


def test_the_storm_trace_opens_nothing_inward():
    trace = storm.storm_trace()
    phases = ["watch", "alert", "forward", "case"]
    from twinkit.testing import TraceProfile
    assert_trace_invariants(trace, TraceProfile(phases=phases, anatomy=PROFILE.anatomy, strict_clock=False))
    assert_deterministic(storm.storm_trace)
    for s in trace:
        assert s.inbound_connections_from_dell == 0 and s.inbound_firewall_ports_opened == 0
        assert connection_ledger([FLOWS[f] for f in s.active_flows])["inbound"] == []
        assert s.sessions_opened == 0
    assert trace[-1].alerts_forwarded == 400
    assert trace[-1].elapsed_minutes == 320
    assert trace[-1].telemetry_sent_mb == pytest.approx(0.4 + 40 + 4800)


def test_the_endpoint():
    data = client.get("/api/storm").json()
    assert data["scenario"] == "alert-storm"
    assert len(data["runs"]) == len(storm.CONCURRENCY_CHOICES) * len(storm.UPLINK_CHOICES)
    assert data["runs"][0]["result"]["boundBy"] in ("collection", "upload")
    assert all(s["inboundConnectionsFromDell"] == 0 for s in data["trace"])
    assert {s["url"] for s in data["sources"]} == {storm.CAPACITY_URL, storm.MAINTENANCE_URL}


def test_the_module_is_pure():
    assert_engine_is_pure(storm, also_ban=("random",))
