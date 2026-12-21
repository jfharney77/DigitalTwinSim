"""The model-does-not-fit failure scenario (app/scenarios.py), in the house
style: full-trace assertions, and the HTTP layer only for the endpoint
checks at the bottom.

The healthy trace says in a sentence that no power mode changes which
models fit. This trace plays it: the same oversized model is offered in the
15 W row and in the 25 W row. The signature invariants are the ones that
must hold *because* the failure happened.
"""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import MEMORY_TOTAL_GB, MODE, memory_ledger, model_fits, simulate
from app.leveling import resolve
from app.main import app
from app.scenarios import (
    BIG_WEIGHTS_GB,
    MODEL_DOES_NOT_FIT,
    MODEL_DOES_NOT_FIT_PHASES,
    REFUSED_PHASES,
    SCENARIOS,
    simulate_model_does_not_fit,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=MODEL_DOES_NOT_FIT_PHASES, anatomy=ANATOMY)

# The fields ModeState had before the scenario existed, and the sha256 of the
# healthy trace over exactly those fields, taken before scenarios.py was
# written and before models.py was touched. Editing the healthy trace's
# prose or numbers on purpose means updating this hash on purpose.
ORIGINAL_FIELDS = [
    "step", "phase", "label", "description", "activeRegions", "powered",
    "powerMode", "nvpmodelId", "modeBudgetWatts", "cpuCoresOnline",
    "cpuMaxMhz", "gpuMaxMhz", "memoryMaxMhz", "cpuWatts", "gpuWatts",
    "memoryWatts", "socWatts", "moduleWatts", "headroomWatts",
    "wattsOverModeBudget", "hardwareChanged", "settingsChanged",
    "partsCount", "carrierWatts", "kitWatts", "tokensPerSecond",
    "tokensPerJoule", "memoryTotalGb", "memoryUsedGb", "memoryFreeGb",
    "junctionTempC", "throttled", "fanPercent", "elapsedMinutes",
    "cycleCost",
]
HEALTHY_SHA256 = "9dc5a2130ba9a5a55173725b4c8c15fdb1201061bda0ae8025ddb13d949a28e3"
SCENARIO_FIELDS = {
    "memoryRequestedGb": 0.0,
    "memoryShortGb": 0.0,
    "loadsRefused": 0,
    "modelName": "",
}


def _at(phase: str):
    (state,) = [s for s in simulate_model_does_not_fit() if s.phase == phase]
    return state


# --- the shared invariants ---------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(simulate_model_does_not_fit(), PROFILE)
    assert_deterministic(simulate_model_does_not_fit)


def test_the_scenario_module_is_as_pure_as_the_engine():
    import app.scenarios as scenarios_module

    assert_engine_is_pure(scenarios_module, also_ban=("random",))


# --- the happy path is untouched ----------------------------------------------


def test_the_healthy_trace_is_byte_identical_to_before():
    dumped = [s.model_dump(by_alias=True) for s in simulate()]
    original = [{k: d[k] for k in ORIGINAL_FIELDS} for d in dumped]
    blob = json.dumps(original, sort_keys=True, ensure_ascii=False)
    assert hashlib.sha256(blob.encode()).hexdigest() == HEALTHY_SHA256


def test_the_healthy_trace_never_touches_the_scenario_fields():
    for s in simulate():
        d = s.model_dump(by_alias=True)
        assert set(d) == set(ORIGINAL_FIELDS) | set(SCENARIO_FIELDS)
        for field, default in SCENARIO_FIELDS.items():
            assert d[field] == default, f"step {s.step}: {field} = {d[field]!r}"


def test_the_first_two_steps_are_the_happy_paths_own():
    healthy = simulate()[:2]
    failing = simulate_model_does_not_fit()[:2]
    assert [s.model_dump() for s in failing] == [s.model_dump() for s in healthy]


# --- what must hold because the failure happened -------------------------------


def test_the_power_mode_changes_nothing_about_fit():
    """THE point. The model is offered in two different rows and the memory
    ledger reads the same request and the same shortfall in both."""
    low, high = _at("attempt"), _at("retry")
    assert low.power_mode == "15W" and high.power_mode == "25W"
    assert low.mode_budget_watts == 15 and high.mode_budget_watts == 25
    assert low.memory_requested_gb == high.memory_requested_gb == 9.2
    assert low.memory_short_gb == high.memory_short_gb == 1.2
    # The mode really did change between the attempts, and only the mode.
    assert low.settings_changed == 0 and high.settings_changed == 4
    assert high.gpu_max_mhz > low.gpu_max_mhz
    assert high.memory_max_mhz > low.memory_max_mhz
    assert low.hardware_changed == high.hardware_changed == 0


def test_the_shortfall_is_the_engines_own_memory_ledger():
    request = memory_ledger({"system": 1.6, "weights": BIG_WEIGHTS_GB, "runtime": 0.6})
    assert BIG_WEIGHTS_GB == 7.0
    for phase in REFUSED_PHASES:
        s = _at(phase)
        assert s.memory_requested_gb == request["used"]
        assert s.memory_short_gb == request["over"]
        assert round(s.memory_requested_gb - s.memory_total_gb, 1) == s.memory_short_gb
    assert not model_fits(BIG_WEIGHTS_GB)


def test_the_pool_is_eight_gigabytes_on_every_step_and_never_overfilled():
    for s in simulate_model_does_not_fit():
        assert s.memory_total_gb == MEMORY_TOTAL_GB == 8, s.step
        assert round(s.memory_used_gb + s.memory_free_gb, 1) == 8, s.step
        assert 0 <= s.memory_used_gb <= s.memory_total_gb, s.step


def test_a_refused_load_leaves_nothing_resident_and_makes_no_tokens():
    for phase in REFUSED_PHASES:
        s = _at(phase)
        assert s.memory_used_gb == 1.6, phase  # the system alone
        assert s.tokens_per_second == 0 and s.tokens_per_joule == 0, phase
        assert "gpu" not in s.active_regions, phase


def test_every_refusal_is_counted_and_the_count_never_falls():
    trace = simulate_model_does_not_fit()
    assert [s.loads_refused for s in trace] == [0, 0, 1, 1, 2, 2, 2]
    # A load is refused exactly on the steps whose request reads short.
    short = [s.phase for s in trace if s.memory_short_gb > 0]
    assert short == list(REFUSED_PHASES)


def test_the_model_that_fits_loads_and_the_mode_sets_its_speed():
    fallback, restore = _at("fallback"), _at("restore")
    assert fallback.memory_requested_gb == fallback.memory_used_gb == 4.2
    assert fallback.memory_short_gb == 0
    healthy = {s.phase: s for s in simulate()}
    assert fallback.tokens_per_second == healthy["high"].tokens_per_second == 39.2
    assert restore.tokens_per_second == healthy["low"].tokens_per_second == 27.7
    assert restore.settings_changed == 0


def test_the_happy_paths_zero_counters_survive_the_failure():
    for s in simulate_model_does_not_fit():
        assert s.hardware_changed == 0, s.step
        assert s.watts_over_mode_budget == 0, s.step
        assert not s.throttled, s.step
        assert s.module_watts == round(
            s.cpu_watts + s.gpu_watts + s.memory_watts + s.soc_watts, 1
        )


def test_the_second_refusal_is_the_unique_longest_stage():
    trace = simulate_model_does_not_fit()
    longest = max(s.cycle_cost for s in trace)
    assert [s.phase for s in trace if s.cycle_cost == longest] == ["retry"]


def test_only_rows_with_a_budget_are_selected():
    for s in simulate_model_does_not_fit():
        assert s.power_mode in {MODE["super-15w"].name, MODE["super-25w"].name}


def test_the_copy_says_what_is_the_twins_reading():
    """Spec 51: the scenario states which parts are documented and which are
    this twin's reading, at the level a newcomer reads and at standard."""
    (scenario,) = [s for s in SCENARIOS if s.id == MODEL_DOES_NOT_FIT]
    assert "This twin's reading" in resolve(scenario.intro, 3)
    assert "our reading" in resolve(scenario.intro, 1)
    assert "twin's reading" in resolve(scenario.telemetry_note, 3)
    assert "twin's reading" in resolve(_at("attempt").description, 3)
    assert scenario.sources


def test_scenario_prose_is_authored_at_levels_one_three_and_five():
    texts = [s.description for s in simulate_model_does_not_fit()[2:]]
    (scenario,) = [s for s in SCENARIOS if s.id == MODEL_DOES_NOT_FIT]
    texts += [scenario.summary, scenario.intro, scenario.intro_title, scenario.telemetry_note]
    for text in texts:
        one, three, five = (resolve(text, level) for level in (1, 3, 5))
        assert three == text
        assert len({one, three, five}) == 3
        assert len(one) > len(five)


# --- the endpoints -------------------------------------------------------------


def test_the_endpoint_serves_the_scenario_and_404s_on_an_unknown_one():
    client = TestClient(app)
    plain = client.get("/api/powermode").json()
    assert plain["scenario"] == "healthy"
    assert [s["phase"] for s in plain["trace"]] == [s.phase for s in simulate()]
    assert client.get("/api/powermode?scenario=healthy").json() == plain

    failing = client.get(f"/api/powermode?scenario={MODEL_DOES_NOT_FIT}").json()
    assert failing["scenario"] == MODEL_DOES_NOT_FIT
    assert [s["phase"] for s in failing["trace"]] == MODEL_DOES_NOT_FIT_PHASES
    assert failing["trace"][4]["memoryShortGb"] == 1.2

    missing = client.get("/api/powermode?scenario=no-such-thing")
    assert missing.status_code == 404
    assert "no-such-thing" in missing.json()["detail"]


def test_the_scenario_list_is_healthy_first_with_sources_on_the_failure():
    listed = TestClient(app).get("/api/scenarios").json()
    assert [s["id"] for s in listed] == ["healthy", MODEL_DOES_NOT_FIT, "fan-stops"]
    assert listed[0]["phases"] == [s.phase for s in simulate()]
    assert listed[1]["phases"] == MODEL_DOES_NOT_FIT_PHASES
    assert len(listed[1]["sources"]) == 3
    novice = TestClient(app).get("/api/scenarios?level=1").json()
    assert novice[1]["intro"] != listed[1]["intro"]
