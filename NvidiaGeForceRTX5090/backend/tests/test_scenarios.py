"""The half-seated-connector scenario: the plug stops short of home.

House style: assert over the whole trace. The shared trace invariants come
from twinkit.testing; what stays here is what must hold because the
plug is not seated, and that adding the scenario left the power trace
exactly as it was.
"""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

import app.scenarios as scenarios_module
from app.anatomy import ANATOMY
from app.engine import CARD_TGP_W, RAIL_VOLTS, SENSE_STATES, sense_row, simulate
from app.main import app as api
from app.scenarios import (
    DEFAULT_ID,
    PHASE_ORDER,
    READ_SENSE,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    simulate_half_seated,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY, region_fields=("failed_regions",))
client = TestClient(api)

# sha256 of the happy-path trace as served, per reading level (json.dumps,
# sort_keys, ensure_ascii=False). Re-pinned for TI-029, which changed words
# only ("sustained" wherever the zero is claimed); the numbers are pinned
# separately in test_psu.py.
HAPPY_DIGESTS = {
    1: "b519dfbe6d9e3631c54b7813792d70912ecb5b88f462d1919e07467dec0dd50f",
    2: "08c4c3ab7b44f4ff4f945a42a541f0f100995d05b3acda411cc1760717978cc9",
    3: "93d297c565c4ab1c28d0cbd0e1919eb58a25b107954386523d5f70988d5983e8",
    4: "346dc213492709c5b670278da7b9e09e0cf5b19a63691556ef76192b725e81c4",
    5: "a8e9a77f50d4e42d3e146d1f871d411cdac0e0947999982fa612195adc9617f8",
}


def _digest(trace) -> str:
    text = json.dumps(trace, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()


# --- the happy path is untouched ---------------------------------------------


def test_the_happy_path_trace_is_byte_identical_at_every_level():
    for level, digest in HAPPY_DIGESTS.items():
        body = client.get(f"/api/power?level={level}").json()
        assert _digest(body["trace"]) == digest, f"level {level}"
        assert "scenario" not in body
        assert "failedRegions" not in body["trace"][0]


def test_naming_the_default_scenario_changes_nothing():
    assert (
        client.get("/api/power").content
        == client.get(f"/api/power?scenario={DEFAULT_ID}").content
    )


# --- the endpoint ------------------------------------------------------------


def test_scenarios_are_listed_and_served():
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [
        DEFAULT_ID, SCENARIO_ID, "psu-rides-through", "psu-trip"]
    assert [s.id for s in SCENARIOS] == [DEFAULT_ID, SCENARIO_ID]
    body = client.get(f"/api/power?scenario={SCENARIO_ID}").json()
    assert body["scenario"]["id"] == SCENARIO_ID
    assert len(body["trace"]) == len(simulate_half_seated())
    # The failure fields survive the response model.
    assert body["trace"][2]["failedRegions"] == ["sense0", "sense1"]
    assert body["trace"][3]["ignoredAboveLimitWatts"] == 563
    for level in range(1, 6):
        r = client.get(f"/api/power?scenario={SCENARIO_ID}&level={level}")
        assert r.status_code == 200


def test_an_unknown_scenario_is_a_404():
    r = client.get("/api/power?scenario=no-such-thing")
    assert r.status_code == 404
    assert "/api/scenarios" in r.json()["detail"]


def test_the_scenario_says_what_is_documented_and_cites_it():
    assert "Documented" in SCENARIO.basis and "reading" in SCENARIO.basis
    cited = {s.url for s in ANATOMY.sources}
    assert SCENARIO.sources and all(s.url in cited for s in SCENARIO.sources)


def test_the_failure_viz_draws_fields_the_failure_states_carry():
    body = client.get(f"/api/power?scenario={SCENARIO_ID}").json()
    for counter in body["viz"]["heroCounters"]:
        assert all(counter["field"] in s for s in body["trace"]), counter["field"]


# --- shared invariants -------------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(simulate_half_seated(), PROFILE)
    assert_deterministic(simulate_half_seated)


def test_the_scenario_module_is_pure():
    assert_engine_is_pure(scenarios_module)


def test_it_starts_like_the_happy_path():
    bad, good = simulate_half_seated(), simulate()
    assert bad[0].model_dump(exclude={"description", "failed_regions", "plug_fully_seated",
                                      "card_powers_on", "demand_watts",
                                      "ignored_above_limit_watts"}) == good[0].model_dump(
        exclude={"description"})
    # The logic wakes on the slot at the same watts in both.
    assert bad[2].slot_watts == good[2].slot_watts
    assert bad[2].elapsed_seconds == good[2].elapsed_seconds


# --- what must hold because the plug is not seated ---------------------------


def test_the_failure_is_real():
    """Zero watts proves nothing unless the sense pins really are open: they
    are failed from the moment the cable goes in, and the card reads the
    table's no-power state."""
    trace = simulate_half_seated()
    assert SENSE_STATES[READ_SENSE].sustained_w == 0
    for s in trace[1:]:
        assert {"sense0", "sense1"} <= set(s.failed_regions), f"step {s.step}"
        assert not s.plug_fully_seated and not s.card_powers_on
    read = [s for s in trace if s.sense_pins_read]
    assert read and all(s.sense_code == "open/open" for s in read)
    assert all(s.sensed_limit_watts == 0 and s.active_limit_watts == 0 for s in trace)
    assert all(s.demand_watts == CARD_TGP_W for s in trace)


def test_the_connector_never_carries_more_than_the_stated_limit():
    """The scenario's own invariant. The stated limit is 0 W, so the
    connector carries 0 W and 0 A on every step."""
    for s in simulate_half_seated():
        assert s.connector_watts <= s.active_limit_watts, f"step {s.step}"
        assert s.connector_watts == 0, f"step {s.step}"
        assert s.connector_amps == 0 and s.even_share_pin_amps == 0
        assert s.watts_drawn_above_sensed_limit == 0
        assert s.headroom_watts == s.active_limit_watts - s.connector_watts


def test_no_power_pin_is_ever_lit():
    pins = {f"pin-{i}" for i in range(1, 7)} | {"input-plane", "vrm", "gpu", "gddr7"}
    for s in simulate_half_seated():
        assert not pins & set(s.active_regions), f"step {s.step}"
        assert not set(s.failed_regions) & set(s.active_regions), f"step {s.step}"


def test_both_power_ledgers_still_close():
    for s in simulate_half_seated():
        assert s.card_watts == s.slot_watts + s.connector_watts, f"step {s.step}"
        assert s.card_watts == (
            s.gpu_watts + s.memory_watts + s.regulator_loss_watts + s.rest_watts
        ), f"step {s.step}"
        assert s.gpu_watts == 0 and s.memory_watts == 0


def test_the_counterfactual_is_the_sense_tables_own_row():
    """A card that ignored the pins: the engine's open/open row, shown only
    once the pins have been read."""
    row = sense_row(READ_SENSE)
    assert row.ignored_above_limit_watts == row.ignored_connector_watts > 0
    assert row.ignored_connector_watts / RAIL_VOLTS > 0
    for s in simulate_half_seated():
        expected = row.ignored_above_limit_watts if s.sense_pins_read else 0
        assert s.ignored_above_limit_watts == expected, f"step {s.step}"


def test_the_card_still_measures_no_pin_individually():
    assert all(s.pins_monitored_individually == 0 for s in simulate_half_seated())
