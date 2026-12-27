"""The rectifier-trips scenario: one of four rectifier modules trips.

House style: assert over the whole trace. The shared trace invariants come
from twinkit.testing; what stays here is what must hold because the
module tripped, and that adding the scenario left the energisation trace
exactly as it was.
"""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

import app.scenarios as scenarios_module
from app.anatomy import ANATOMY, BUS_VOLTS, CF_BUS_VOLTS
from app.engine import RATED_BUSBAR_WATTS, STAGES_54, STAGES_800, ledger, simulate
from app.leveling import leveled
from app.main import app as api
from app.scenarios import (
    DEFAULT_ID,
    DEGRADED_BUSBAR_WATTS,
    FULL_DELIVERED_WATTS,
    MODULE_BUSBAR_WATTS,
    PHASE_ORDER,
    RECTIFIER_MODULES,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    simulate_rectifier_trips,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY, region_fields=("failed_regions",))
client = TestClient(api)

# sha256 of the happy-path trace as served, per reading level, taken before
# the scenario was added (json.dumps, sort_keys, ensure_ascii=False).
HAPPY_DIGESTS = {
    1: "d8fffd76b8a65e6db5a62ea8bd16b4057ecfc1b0a228ee271df01c81367d56de",
    2: "bf22ea7d4642c89912aa2c41227caa92c0c126043b34f67483d73880dcc726d2",
    3: "69f68cd7eafc0ea6168ad1324376d26a66b6a4682481b453f182fd65d6696a6e",
    4: "e01daeac0b3b0d67b64af76b694437a446321e5ac5c39ab8c57940d821d19357",
    5: "126652b225345cd625b1182bce13304c1f52346ad899d153c3a9054283646113",
}


def _digest(trace) -> str:
    text = json.dumps(trace, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()


# --- the happy path is untouched ---------------------------------------------


def test_the_happy_path_trace_is_byte_identical_at_every_level():
    for level, digest in HAPPY_DIGESTS.items():
        body = client.get(f"/api/powerpath?level={level}").json()
        assert _digest(body["trace"]) == digest, f"level {level}"
        assert "scenario" not in body
        assert "failedRegions" not in body["trace"][0]


def test_naming_the_default_scenario_changes_nothing():
    assert (
        client.get("/api/powerpath").content
        == client.get(f"/api/powerpath?scenario={DEFAULT_ID}").content
    )


# --- the endpoint ------------------------------------------------------------


def test_scenarios_are_listed_and_served():
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [DEFAULT_ID, SCENARIO_ID]
    assert [s.id for s in SCENARIOS] == [DEFAULT_ID, SCENARIO_ID]
    body = client.get(f"/api/powerpath?scenario={SCENARIO_ID}").json()
    assert body["scenario"]["id"] == SCENARIO_ID
    assert len(body["trace"]) == len(simulate_rectifier_trips())
    # The failure fields survive the response model.
    assert body["trace"][2]["failedRegions"] == ["rectifier"]
    assert body["trace"][2]["storageWatts"] == MODULE_BUSBAR_WATTS
    # The two ledger tables stay at the rated megawatt, as on the happy path.
    assert body["ledger"] == client.get("/api/powerpath").json()["ledger"]
    for level in range(1, 6):
        r = client.get(f"/api/powerpath?scenario={SCENARIO_ID}&level={level}")
        assert r.status_code == 200


def test_an_unknown_scenario_is_a_404():
    r = client.get("/api/powerpath?scenario=no-such-thing")
    assert r.status_code == 404
    assert "/api/scenarios" in r.json()["detail"]


def test_the_scenario_says_what_is_documented_and_cites_it():
    assert "Documented" in SCENARIO.basis and "reading" in SCENARIO.basis
    cited = {s.url for s in ANATOMY.sources}
    assert SCENARIO.sources and all(s.url in cited for s in SCENARIO.sources)


def test_the_failure_viz_draws_fields_the_failure_states_carry():
    body = client.get(f"/api/powerpath?scenario={SCENARIO_ID}").json()
    for counter in body["viz"]["heroCounters"]:
        assert all(counter["field"] in s for s in body["trace"]), counter["field"]
    for chart in body["viz"]["charts"]:
        for field in [*chart["fields"], *([chart["total"]] if chart.get("total") else [])]:
            assert all(field in s for s in body["trace"]), field
        if chart.get("total"):
            for s in body["trace"]:
                assert sum(s[f] for f in chart["fields"]) == s[chart["total"]]


# --- shared invariants -------------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(simulate_rectifier_trips(), PROFILE)
    assert_deterministic(simulate_rectifier_trips)


def test_the_scenario_module_is_pure():
    assert_engine_is_pure(scenarios_module)


def test_it_starts_where_the_energisation_trace_ends():
    start, end = simulate_rectifier_trips()[0], simulate()[-1]
    assert set(start.active_regions) == set(end.active_regions)
    for name in ("busbar_watts", "grid_watts", "delivered_watts", "loss_watts",
                 "busbar_amps", "cf_grid_watts", "cf_busbar_amps", "bus_volts"):
        assert getattr(start, name) == getattr(end, name), name
    assert start.storage_watts == 0 and not start.failed_regions
    assert start.rectifier_modules_online == start.rectifier_modules_total == RECTIFIER_MODULES


# --- what must hold because a module tripped ---------------------------------


def test_the_trip_is_real_and_happens_at_full_load():
    trace = simulate_rectifier_trips()
    trip = next(s for s in trace if s.phase == "trip")
    assert trace[trip.step - 1].busbar_watts == RATED_BUSBAR_WATTS
    assert trip.busbar_watts == RATED_BUSBAR_WATTS
    for s in trace[trip.step:]:
        assert s.rectifier_modules_online == RECTIFIER_MODULES - 1, f"step {s.step}"
        assert s.failed_regions == ["rectifier"], f"step {s.step}"
        assert "rectifier" not in s.active_regions, f"step {s.step}"
        assert s.rectifier_capacity_watts == DEGRADED_BUSBAR_WATTS


def test_every_stage_ledger_still_closes_on_every_step():
    """The scenario's own invariant, first half. Rebuilt here from the
    engine's ledger: the stages upstream of the rack at what the rectifier
    supplies, the rack's stages at the busbar power; every row closes, the
    rows chain, and grid + storage == delivered + loss exactly."""
    for s in simulate_rectifier_trips():
        up = ledger(s.busbar_watts - s.storage_watts, STAGES_800, BUS_VOLTS)[:2]
        down = ledger(s.busbar_watts, STAGES_800, BUS_VOLTS)[2:]
        for row in [*up, *down]:
            assert row.in_watts == row.out_watts + row.loss_watts
        assert up[-1].out_watts + s.storage_watts == down[0].in_watts == s.busbar_watts
        assert s.grid_watts == up[0].in_watts
        assert s.delivered_watts == down[-1].out_watts
        assert s.loss_watts == sum(r.loss_watts for r in [*up, *down])
        assert s.grid_watts + s.storage_watts == s.delivered_watts + s.loss_watts
        assert s.supply_watts == s.grid_watts + s.storage_watts
        assert s.ledger_gap_watts == 0


def test_the_rectifier_never_carries_more_than_its_remaining_modules_can():
    for s in simulate_rectifier_trips():
        assert s.busbar_watts - s.storage_watts <= s.rectifier_capacity_watts, f"step {s.step}"


def test_storage_fills_exactly_the_gap_and_only_while_the_rack_is_at_full_load():
    for s in simulate_rectifier_trips():
        gap = max(0, s.busbar_watts - s.rectifier_capacity_watts)
        assert s.storage_watts == gap, f"step {s.step}"
        if s.phase in ("trip", "ride-through"):
            assert s.storage_watts == MODULE_BUSBAR_WATTS
            assert "storage" in s.active_regions
        else:
            assert s.storage_watts == 0


def test_delivered_power_falls_by_a_stated_amount():
    """Second half of the invariant: the fall is exact and is what the copy
    says it is."""
    trace = simulate_rectifier_trips()
    degraded = ledger(DEGRADED_BUSBAR_WATTS, STAGES_800, BUS_VOLTS)[-1].out_watts
    assert FULL_DELIVERED_WATTS == 896_768 and degraded == 672_619
    for s in trace:
        assert s.delivered_shortfall_watts == FULL_DELIVERED_WATTS - s.delivered_watts
    # Nothing is lost at the silicon while storage carries the gap.
    assert [s.delivered_shortfall_watts for s in trace] == [0, 0, 0, 224_149, 224_149]
    last = leveled(trace[-1], 3)
    assert "224,149" in last.description and "672,619" in last.description
    assert "937.5" in last.description and "13,888.9" in last.description


def test_the_quoted_numbers_in_the_prose_are_the_trace_s():
    trace = [leveled(s, 3) for s in simulate_rectifier_trips()]
    assert f"{trace[1].grid_watts:,}" in trace[1].description
    assert f"{trace[1].loss_watts:,}" in trace[1].description
    assert f"{trace[3].loss_watts:,}" in trace[3].description
    assert f"{trace[0].grid_watts:,}" in trace[0].description


def test_the_counterfactual_is_run_at_the_same_busbar_power():
    for s in simulate_rectifier_trips():
        cf = ledger(s.busbar_watts, STAGES_54, CF_BUS_VOLTS)
        assert s.cf_grid_watts == cf[0].in_watts
        assert s.cf_busbar_amps == round(s.busbar_watts / CF_BUS_VOLTS, 1)
        assert s.in_rack_ac_dc_conversions == 0
