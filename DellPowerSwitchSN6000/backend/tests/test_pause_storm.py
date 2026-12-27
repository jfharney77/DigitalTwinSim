"""The pause-storm scenario (app/scenarios.py, TI-061): one hung NIC stops the
whole lossless fabric with every link up and nothing dropped, and the PFC
watchdog ends it by discarding."""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.main import app
from app.scenarios import (
    FLOWS,
    HEALTHY_STEADY_TBPS,
    HUNG_LEAF,
    HUNG_PORT,
    PAUSE_FRAMES_PER_SEC,
    SCENARIOS,
    STORM_PHASES,
    WATCHDOG_DETECT_MS,
    simulate_gray_link,
    simulate_pause_storm,
)
from twinkit.testing import TraceProfile, assert_deterministic, assert_trace_invariants

# The storm is over in about a second, so elapsed_seconds holds still across
# it; since_hang_ms is its clock.
PROFILE = TraceProfile(phases=STORM_PHASES, anatomy=ANATOMY, strict_clock=False)
ENDPOINTS = ["endpoint-e1", "endpoint-e2", "endpoint-e3", "endpoint-e4"]
client = TestClient(app)


def _at(trace, phase):
    return next(s for s in trace if s.phase == phase)


def _tier(link: str) -> str:
    return "spine" if ":spine-" in link else "rack"


def test_trace_invariants():
    assert_trace_invariants(simulate_pause_storm(), PROFILE)
    assert_deterministic(simulate_pause_storm)
    ms = [s.since_hang_ms for s in simulate_pause_storm()[1:]]
    assert all(a < b for a, b in zip(ms, ms[1:]))


def test_links_pause_in_adjacency_order():
    """Endpoint-leaf, then the hung leaf's uplinks, then spines to the other
    leaves, then those leaves to their racks."""
    last = _at(simulate_pause_storm(), "stopped").paused_links
    assert [p.hop for p in last] == sorted(p.hop for p in last)
    by_hop = {h: [p for p in last if p.hop == h] for h in range(4)}
    assert [p.link for p in by_hop[0]] == [HUNG_PORT]
    assert {p.link for p in by_hop[1]} == {f"{HUNG_LEAF}:spine-s1", f"{HUNG_LEAF}:spine-s2"}
    assert all(p.paused_by == HUNG_LEAF for p in by_hop[1])
    assert all(_tier(p.link) == "spine" and p.paused_by.startswith("spine") for p in by_hop[2])
    assert {p.link.split(":")[0] for p in by_hop[2]} == {"leaf-l1", "leaf-l3", "leaf-l4"}
    assert all(_tier(p.link) == "rack" for p in by_hop[3])
    # Each hop starts from a node an earlier hop had already stopped.
    reached = {HUNG_PORT.split(":")[1]}
    for hop in range(4):
        for p in by_hop[hop]:
            assert p.paused_by in reached, p
        reached |= {end for p in by_hop[hop] for end in p.link.split(":")}
    assert len({p.link for p in last}) == len(last) == 12


def test_the_spread_grows_and_never_skips():
    trace = simulate_pause_storm()
    storm = trace[: _at(trace, "stopped").step + 1]
    for a, b in zip(storm, storm[1:]):
        assert b.paused_links[: len(a.paused_links)] == a.paused_links
        assert b.fabric_tbps <= a.fabric_tbps


def test_stopped_with_every_link_up_and_nothing_dropped():
    s = _at(simulate_pause_storm(), "stopped")
    assert s.fabric_tbps == 0
    assert s.dropped_packets == 0
    assert s.links_up == 12
    assert s.sick_link_status is None
    assert s.victim_endpoints == ENDPOINTS
    assert s.pfc_pauses_per_sec == PAUSE_FRAMES_PER_SEC == 23842


def test_victims_include_racks_that_never_send_to_the_hung_nic():
    to_hung = {src for _, src, _, _, hung in FLOWS if hung}
    innocent = {e for e in ENDPOINTS if int(e[-1]) not in to_hung | {2}}
    assert innocent == {"endpoint-e3", "endpoint-e4"}
    assert innocent <= set(_at(simulate_pause_storm(), "leafpause").victim_endpoints)


def test_the_traffic_matrix_is_the_healthy_steady_state():
    assert sum(f[3] for f in FLOWS) == HEALTHY_STEADY_TBPS * 10
    first = simulate_pause_storm()[0]
    assert (first.fabric_tbps, first.peak_link_percent) == (29, 68)


def test_the_watchdog_discards_and_frees_everyone_else():
    trace = simulate_pause_storm()
    for s in trace[: _at(trace, "watchdog").step]:
        assert s.dropped_packets == 0 and s.watchdog_dropped == 0
    for s in trace[_at(trace, "watchdog").step :]:
        assert s.dropped_packets == s.watchdog_dropped > 0
        assert s.victim_endpoints == [] and s.paused_links == []
    isolated = _at(trace, "isolated")
    assert isolated.isolated_port == HUNG_PORT
    assert isolated.fabric_tbps > 0
    # Job A lost a rank, so only job B is moving.
    assert isolated.fabric_tbps == (sum(f[3] for f in FLOWS if f[0] == "B") + 5) // 10
    assert _at(trace, "watchdog").since_hang_ms == WATCHDOG_DETECT_MS == 300
    assert trace[-1].fabric_tbps == HEALTHY_STEADY_TBPS
    assert trace[-1].isolated_port is None


def test_without_the_watchdog_the_trace_ends_stopped():
    off = simulate_pause_storm(watchdog=False)
    on = simulate_pause_storm()
    assert off[-1].phase == "stopped"
    assert off[-1].fabric_tbps == 0 and off[-1].dropped_packets == 0
    assert off[-1].paused_links == on[off[-1].step].paused_links


def test_the_storm_fields_stay_off_the_other_traces():
    """Healthy and gray-link answers carry none of the new keys."""
    keys = {
        "pausedLinks", "victimEndpoints", "watchdogDropped", "linksUp",
        "isolatedPort", "sinceHangMs",
    }
    for q in ("", "?scenario=gray-link", "?watchdog=off"):
        for s in client.get("/api/fabric" + q).json()["trace"]:
            assert not keys & set(s), q
    assert all(s.paused_links == [] for s in simulate_gray_link())


def test_default_and_gray_link_bytes_ignore_the_watchdog_switch():
    for q in ("scenario=healthy", "scenario=gray-link"):
        a = client.get(f"/api/fabric?{q}").content
        b = client.get(f"/api/fabric?{q}&watchdog=off").content
        assert hashlib.sha256(a).hexdigest() == hashlib.sha256(b).hexdigest()


def test_the_wire():
    body = client.get("/api/fabric?scenario=pause-storm").json()
    assert body["scenario"] == "pause-storm"
    assert body["trace"][5]["pausedLinks"][0]["pausedBy"] == "endpoint-e2"
    off = client.get("/api/fabric?scenario=pause-storm&watchdog=off").json()
    assert off["trace"][-1]["phase"] == "stopped" and off["trace"][-1]["fabricTbps"] == 0
    assert client.get("/api/fabric?scenario=pause-storm&watchdog=maybe").status_code == 422
    one = client.get("/api/fabric?scenario=pause-storm&level=1").json()
    assert one["trace"][1]["description"] != body["trace"][1]["description"]
    json.dumps(body)


def test_the_scenario_is_listed_with_sources_and_leveled_steps():
    from app.leveling import registry

    storm = {s.id: s for s in SCENARIOS}["pause-storm"]
    assert storm.phases == STORM_PHASES
    assert len(storm.sources) == 3
    reg = registry()
    for watchdog in (True, False):
        for s in simulate_pause_storm(watchdog):
            assert {1, 3, 5} <= set(reg[s.description]), s.step
