"""Full-trace invariants for the DM5500 engine, in both orders."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.capacity import LADDER
from app.engine import DRIVES_BEFORE_CACHE, PHASES, PHASES_DRIVES_FIRST, simulate
from app.main import app as api
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

ORDERS = {None: PHASES, DRIVES_BEFORE_CACHE: PHASES_DRIVES_FIRST}
PROFILE = TraceProfile(phases=list(PHASES), anatomy=ANATOMY)


def _phase(trace, name):
    return next(s for s in trace if s.phase == name)


@pytest.mark.parametrize("scenario", ORDERS)
def test_trace_invariants(scenario):
    profile = TraceProfile(phases=list(ORDERS[scenario]), anatomy=ANATOMY)
    assert_trace_invariants(simulate(scenario), profile)
    assert_deterministic(lambda: simulate(scenario))
    assert len(simulate(scenario)) == 11


def test_engine_is_pure():
    import app.engine as engine_module
    import app.scenarios as scenarios_module

    assert_engine_is_pure(engine_module)
    assert_engine_is_pure(scenarios_module)


def test_an_unknown_order_is_refused():
    with pytest.raises(KeyError):
        simulate("nope")


@pytest.mark.parametrize("scenario", ORDERS)
def test_both_counters_are_zero_on_every_step(scenario):
    for s in simulate(scenario):
        assert s.licensed_above_fitted_tb == 0, s.phase
        assert s.capacity_above_cache_tb == 0, s.phase


@pytest.mark.parametrize("scenario", ORDERS)
def test_the_three_capacities_nest(scenario):
    for s in simulate(scenario):
        assert s.stored_tb <= s.licensed_tb <= s.allowed_tb < s.raw_tb, s.phase
        assert s.licensed_tb == 0 or s.licensed_tb in LADDER
        assert s.cloud_tier_tb == 2 * s.licensed_tb
        if not s.slot_three_filled:
            assert s.allowed_tb == 24


@pytest.mark.parametrize("scenario", ORDERS)
def test_the_slots_agree_with_the_counts(scenario):
    for s in simulate(scenario):
        assert len(s.slots) == 24
        assert s.slots.count("customer") == s.customer_drives
        assert (s.slots[3] == "cache") == s.slot_three_filled
        assert s.raw_tb == 12 * s.customer_drives + 96 * s.enclosures


@pytest.mark.parametrize("scenario", ORDERS)
def test_nothing_is_ever_taken_out(scenario):
    trace = simulate(scenario)
    for a, b in zip(trace, trace[1:]):
        for field in ("raw_tb", "allowed_tb", "licensed_tb", "stored_tb", "enclosures", "cache_tb"):
            assert getattr(a, field) <= getattr(b, field), (b.phase, field)


def test_every_rung_is_bought_once_and_in_order():
    bought = [tb for s in simulate() for tb in s.steps_bought]
    assert tuple(bought) == LADDER
    assert _phase(simulate(), "enclosure-3").last_step_tb == 16


def test_the_cache_step_changes_no_capacity_in_the_default_order():
    trace = simulate()
    before, cache, drives = (_phase(trace, p) for p in ("fill", "cache", "drives"))
    for field in ("raw_tb", "allowed_tb", "licensed_tb", "stored_tb"):
        assert getattr(cache, field) == getattr(before, field), field
    assert cache.slot_three_filled and not before.slot_three_filled
    assert (drives.raw_tb, drives.allowed_tb, drives.licensed_tb) == (216, 96, 24)


def test_the_other_order_leaves_ten_drives_idle():
    trace = simulate(DRIVES_BEFORE_CACHE)
    drives, cache = _phase(trace, "drives"), _phase(trace, "cache")
    assert (drives.raw_tb, drives.allowed_tb, drives.idle_drives) == (216, 24, 10)
    assert (cache.raw_tb, cache.allowed_tb, cache.idle_drives) == (216, 96, 0)
    assert cache.label == "One SSD in slot 3 releases 72 TB"
    assert all(s.idle_drives == 0 for s in simulate())


def test_both_orders_agree_everywhere_else():
    a, b = simulate(), simulate(DRIVES_BEFORE_CACHE)
    for i in (*range(0, 4), *range(6, 11)):
        assert a[i] == b[i]


def test_lit_regions_agree_with_what_is_fitted():
    for scenario in ORDERS:
        for s in simulate(scenario):
            lit = set(s.active_regions)
            for n in (1, 2, 3):
                assert f"enclosure-{n}" not in lit or n <= s.enclosures
            if not s.software_up:
                assert not lit


def test_prose_quotes_the_computed_numbers():
    trace = simulate()
    assert "8 x 12 = 96 TB" in _phase(trace, "racked").description
    assert "18 x 12 = 216 TB fitted, 96 TB allowed, 24 TB licensed" in _phase(trace, "drives").description
    assert "216 + 96 = 312 TB fitted" in _phase(trace, "enclosure-1").description
    assert "204 TB" in _phase(trace, "enclosure-2").description
    assert "summary" in _phase(trace, "enclosure-2").description
    assert "21 x 12 = 252" in _phase(trace, "enclosure-3").description
    assert "512 TB" in _phase(trace, "steady").description


def test_the_copy_says_what_is_not_published():
    text = " ".join(s.description for s in simulate())
    assert "no page read explains the gap" in text
    assert "illustrative" in text


def test_scenarios_endpoint_and_404():
    client = TestClient(api)
    infos = client.get("/api/scenarios").json()
    assert [i["id"] for i in infos] == [DRIVES_BEFORE_CACHE]
    assert (infos[0]["idleDrives"], infos[0]["rawTb"], infos[0]["allowedTb"]) == (10, 216, 24)
    before = client.get("/api/capacity").json()
    body = client.get(f"/api/capacity?scenario={DRIVES_BEFORE_CACHE}").json()
    assert body["scenario"] == DRIVES_BEFORE_CACHE and len(body["trace"]) == 11
    assert client.get("/api/capacity?scenario=nope").status_code == 404
    assert client.get("/api/capacity").json() == before and before["scenario"] is None


def test_wire_keys_are_what_the_frontend_reads():
    body = TestClient(api).get("/api/capacity").json()
    for key in ("rawTb", "allowedTb", "licensedTb", "storedTb", "cloudTierTb", "cacheTb", "cacheGbPerTb",
                "idleDrives", "slotThreeFilled", "stepsBought", "lastStepTb", "licensedAboveFittedTb",
                "capacityAboveCacheTb", "customerDrives", "elapsedDays"):
        assert key in body["trace"][5], key
    for key in ("ladder", "builds", "cacheRuleTb", "licenceStepTb", "maxLicenceTb", "cloudPerActive",
                "uiInstalledTwoEnclosuresTb"):
        assert key in body["arithmetic"], key
    for key in ("stepTb", "slotThree", "customerDrives", "rawTb", "cacheGbPerTb"):
        assert key in body["arithmetic"]["ladder"][0], key
    for key in ("addedTb", "usableOverRaw"):
        assert key in body["arithmetic"]["builds"][0], key
