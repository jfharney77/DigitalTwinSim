"""TI-123: a lost feed, and what three supplies leave the eight GPUs."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import feed
from app.anatomy import ANATOMY
from app.engine import _LOADS, simulate
from app.leveling import LEVELS, leveled
from app.main import app
from app.viz import FEED_VIZ
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

PHASES = ["load", "feed-lost", "capped", "feed-restored"]
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY)
FULL = _LOADS[-1]
client = TestClient(app)


@pytest.mark.parametrize("mode", feed.MODES.values())
def test_trace_invariants_and_the_heat_closes(mode):
    trace = feed.simulate_feed_lost(mode)
    assert_trace_invariants(trace, PROFILE)
    assert_deterministic(lambda: feed.simulate_feed_lost(mode))
    for s in trace:
        assert s.liquid_watts + s.air_watts == s.power_watts
        assert s.psus_live == feed.PSUS_PER_FEED * s.feeds_up


def test_the_module_is_pure():
    assert_engine_is_pure(feed)


def test_the_cap_is_the_capacity_left_over_split_eight_ways():
    others = sum(FULL.values()) - FULL["psu-bank"] - 8 * 1000
    assert others == 4_200
    assert feed.gpu_cap_watts(3, FULL) == (3 * 3000 - others) // 8 == 600
    assert feed.gpu_cap_watts(6, FULL) == feed.gpu_cap_watts(5, FULL) == 1000
    assert feed.gpu_cap_watts(1, FULL) == 0


def test_the_capped_step():
    s = feed.simulate_feed_lost()[2]
    assert s.phase == "capped" and s.gpu_watts_each == 600
    assert s.supply_output_watts <= s.supply_capacity_watts == 9_000
    assert s.shortfall_watts == 0
    # The draw is the output plus the supplies' own loss, in the full-load ratio.
    loss = s.power_watts - s.supply_output_watts
    assert loss == round(780 * 9_000 / 12_200) == 575
    assert (s.power_watts, s.liquid_watts, s.air_watts, s.liquid_share_percent) == (
        9_575, 5_900, 3_675, 61.6)


def test_the_loss_step_is_short_and_recovery_returns_the_full_load():
    trace = feed.simulate_feed_lost()
    full = simulate()[-1]
    assert trace[1].shortfall_watts == 12_200 - 9_000
    for s in (trace[0], trace[1], trace[3]):
        assert (s.power_watts, s.gpu_watts_each) == (full.power_watts, 1000)


def test_both_policies_give_the_same_numbers_and_say_they_differ():
    a, b = (feed.simulate_feed_lost(m) for m in ("3+3", "5+1"))
    drop = {"description"}
    assert [s.model_dump(exclude=drop) for s in a] == [s.model_dump(exclude=drop) for s in b]
    assert a[1].description != b[1].description


def test_the_rack():
    rack = feed.feed_rack()
    assert (rack.servers, rack.full_watts, rack.capped_watts, rack.capped_output_watts) == (
        12, 155_760, 114_900, 108_000)


def test_the_cap_is_labelled_as_the_twins_arithmetic():
    text = feed.simulate_feed_lost()[2].description
    assert "no more than 600 W" in text and "not Dell behaviour" in text


@pytest.mark.parametrize("scenario", feed.MODES)
def test_the_endpoint_at_every_level(scenario):
    bodies = [client.get(f"/api/poweron?scenario={scenario}&level={n}").json() for n in LEVELS]
    for step in range(4):
        texts = [b["trace"][step]["description"] for b in bodies]
        assert len(set(texts)) == 5, f"step {step}"
    assert len(bodies[0]["trace"][2]["description"]) > len(bodies[4]["trace"][2]["description"])
    assert bodies[2]["mode"] == feed.MODES[scenario]
    assert_viz(bodies[2])


def test_the_default_is_untouched_and_unknown_ids_are_404():
    default = client.get("/api/poweron").json()
    assert client.get("/api/poweron?scenario=power-on").json() == default
    assert "psusLive" not in default["trace"][0]
    assert client.get("/api/poweron?scenario=nope").status_code == 404
    assert [s["id"] for s in client.get("/api/scenarios").json()] == [
        "power-on", *feed.MODES]
    assert FEED_VIZ.ledgers
    assert leveled(feed.SCENARIOS[1], 1).summary != feed.SCENARIOS[1].summary
