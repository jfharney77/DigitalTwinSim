"""The loop-overruns failure scenario (app/scenarios.py), in the house
style: full-trace assertions, and the HTTP layer only for the endpoint
checks at the bottom.

The happy trace closes a 50 ms loop with NVIDIA's 39.9 ms for GR00T N1.7 in
its fastest published build. This one runs the same ledger with NVIDIA's
stage times for the older N1.6 with plain TensorRT, and checks that the
overrun is counted, not hidden.
"""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import PERIOD_US, ROUND_TRIP_US, simulate
from app.leveling import resolve
from app.main import app
from app.scenarios import (
    NVIDIA_ACT_US,
    NVIDIA_REASON_US,
    NVIDIA_REMOTE_US,
    PHASE_ORDER,
    REMOTE_ACT_US,
    REMOTE_REASON_US,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    arithmetic,
    missed,
    simulate_loop_overruns,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

# sha256 of the happy path's trace as served at reading levels 1, 3 and 5.
# Re-pinned on 5 December 2026, when DCI-020 moved the default trace from an
# independent developer's 41 ms to NVIDIA's published 39.9 ms. The digests
# the default had before that are pinned in tests/test_developer.py, where
# the former default lives on as the ``developer-engine`` scenario.
HAPPY_SHA256 = {
    1: "c8e2c60c65896ca8ec9c92d55a9eedb1768f05a2580c1ae0c0aeb51de3c00b58",
    3: "1146404609286bfa739af5bbeac59febc91f69140afd858e6376010df1b156f7",
    5: "0584b49ddd75913b03bc0b478a1036a8692dac91db833125f9192c95d003e6b9",
}
# The failure scenario's own trace, pinned the same day: its numbers did not
# move when the default did (its prose names the new default).
OVERRUN_SHA256 = {
    1: "aa92632e2255ebc22c629bedaebe8ffc7bef2a8d8a768a2089eddc58102ff0f6",
    3: "318cb2c30ac5dfaacd16740f9e36454dc9b72c5de32c0c5d9ce99716fe7e6a37",
    5: "d18d14ced73b271f4b490a34b6e362b509b94bcbdd88a35452580babff3ce182",
}
HAPPY_KEYS = ["arithmetic", "intro", "introTitle", "trace", "viz"]


def _digest(trace) -> str:
    blob = json.dumps(trace, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


def _phase(name: str):
    return next(s for s in simulate_loop_overruns() if s.phase == name)


# --- the shared invariants ---------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(simulate_loop_overruns(), PROFILE)
    assert_deterministic(simulate_loop_overruns)


def test_the_scenario_module_is_as_pure_as_the_engine():
    import app.scenarios as scenarios_module

    assert_engine_is_pure(scenarios_module, also_ban=("random",))


# --- the happy path is untouched ----------------------------------------------


def test_the_happy_path_is_pinned():
    client = TestClient(app)
    for level, want in HAPPY_SHA256.items():
        body = client.get(f"/api/loop?level={level}").json()
        assert sorted(body) == HAPPY_KEYS, "the happy response gained or lost a key"
        assert _digest(body["trace"]) == want, f"level {level}"
        assert "overrunUs" not in body["trace"][0]
    assert client.get("/api/loop").json() == client.get("/api/loop?scenario=loop").json()
    assert all(s.deadlines_missed == 0 for s in simulate())


def test_the_failure_trace_is_pinned():
    client = TestClient(app)
    for level, want in OVERRUN_SHA256.items():
        body = client.get(f"/api/loop?scenario={SCENARIO_ID}&level={level}").json()
        assert _digest(body["trace"]) == want, f"level {level}"


# --- what must hold because the loop overran -----------------------------------


def test_the_stage_times_are_nvidias_own():
    assert _phase("reason").duration_us == NVIDIA_REASON_US == 38_000
    assert _phase("act").duration_us == NVIDIA_ACT_US == 49_000
    assert REMOTE_REASON_US + REMOTE_ACT_US == NVIDIA_REMOTE_US == 31_000


def test_the_time_ledger_sums_exactly():
    """Every microsecond is in a stage: the durations chain with no gap and
    sum to the time used, which is a whole number of periods."""
    trace = simulate_loop_overruns()
    clock = 0
    for s in trace:
        assert s.elapsed_us == clock
        assert s.cumulative_us == s.elapsed_us + s.duration_us
        clock = s.cumulative_us
    assert sum(s.duration_us for s in trace) == trace[-1].cumulative_us == 2 * PERIOD_US
    work = sum(s.duration_us for s in trace if s.phase != "wait")
    assert work == 94_000 == arithmetic().work_us
    assert _phase("wait").duration_us == 2 * PERIOD_US - work == 6_000
    # The offloaded ledger closes on the same tick.
    assert sum(s.cf_duration_us for s in trace) == trace[-1].cf_cumulative_us == 2 * PERIOD_US


def test_the_deadline_miss_is_counted_not_hidden():
    """The counter is recomputed here from the running total: it reads 0
    while the total is inside the period and 1 from the stage that passes
    it, and it is never reset."""
    trace = simulate_loop_overruns()
    for s in trace:
        want = 0 if s.cumulative_us <= PERIOD_US else (s.cumulative_us - 1) // PERIOD_US
        assert s.deadlines_missed == want == missed(s.cumulative_us), s.phase
        assert s.overrun_us == max(s.cumulative_us - PERIOD_US, 0)
        assert s.slack_us == max(PERIOD_US - s.cumulative_us, 0)
        assert s.periods_used == s.deadlines_missed + 1
    assert [s.deadlines_missed for s in trace] == [0, 0, 0, 0, 1, 1, 1, 1]
    first_miss = next(s for s in trace if s.deadlines_missed)
    assert first_miss.phase == "act"
    assert first_miss.elapsed_us < PERIOD_US < first_miss.cumulative_us
    assert _phase("actuate").overrun_us == 44_000


def test_ending_exactly_on_a_tick_does_not_miss_that_tick():
    assert missed(PERIOD_US) == 0 and missed(PERIOD_US + 1) == 1
    assert missed(2 * PERIOD_US) == 1 and missed(2 * PERIOD_US + 1) == 2


def test_the_loop_still_closes_on_the_robot():
    """Late, but local: no stage lights a network region."""
    kinds = {r.id: r.kind for r in ANATOMY.regions}
    for s in simulate_loop_overruns():
        assert s.network_hops_in_loop == 0
        assert not any(kinds[r] in ("network", "offboard", "radio") for r in s.active_regions)


def test_offloading_with_nvidias_figures_also_misses_and_takes_two_hops():
    last = simulate_loop_overruns()[-1]
    work = _phase("actuate")
    assert work.cf_cumulative_us == 72_000 == arithmetic().offloaded_total_us
    assert work.cf_deadlines_missed == 1 and work.cf_network_hops == 2
    assert work.cf_overrun_us == 22_000 == arithmetic().offloaded_overrun_us
    assert last.cf_network_hops == 2
    # It would fit only with a round trip of 8 ms or less.
    assert arithmetic().break_even_round_trip_us == PERIOD_US - (72_000 - ROUND_TRIP_US) == 8_000


def test_energy_is_a_running_sum_inside_the_envelope():
    energy = 0
    for s in simulate_loop_overruns():
        energy += s.module_watts * s.duration_us
        assert s.energy_uj == energy
        assert s.module_watts <= arithmetic().envelope_max_watts
    assert arithmetic().energy_per_cycle_uj == energy
    assert arithmetic().average_watts == round(energy / (2 * PERIOD_US), 2)


def test_no_power_mode_fits_the_period():
    assert not any(m.fits_period for m in arithmetic().power_modes)


def test_the_longest_dwell_is_the_action_head_and_is_unique():
    costs = {s.phase: s.cycle_cost for s in simulate_loop_overruns()}
    assert max(costs, key=costs.get) == "act"
    assert list(costs.values()).count(max(costs.values())) == 1


def test_the_new_prose_is_leveled_and_the_levels_differ():
    for s in simulate_loop_overruns():
        novice, standard, expert = (resolve(s.description, n) for n in (1, 3, 5))
        assert len({novice, standard, expert}) == 3, s.phase
        assert len(novice) > len(expert), s.phase


def test_the_scenario_says_what_is_documented_and_what_is_not():
    assert "Documented" in SCENARIO.basis and "twin's reading" in SCENARIO.basis
    anatomy_urls = {src.url for src in ANATOMY.sources}
    assert SCENARIO.sources and {src.url for src in SCENARIO.sources} <= anatomy_urls


# --- the endpoints -------------------------------------------------------------


def test_the_endpoint_serves_the_scenario_lists_it_and_404s_an_unknown_id():
    client = TestClient(app)
    assert [s["id"] for s in client.get("/api/scenarios").json()] == [
        s.id for s in SCENARIOS
    ] == ["loop", SCENARIO_ID, "developer-engine"]
    body = client.get(f"/api/loop?scenario={SCENARIO_ID}").json()
    assert body["scenario"]["id"] == SCENARIO_ID
    assert [s["phase"] for s in body["trace"]] == PHASE_ORDER
    assert body["trace"][4]["deadlinesMissed"] == 1
    assert body["trace"][-1]["cumulativeUs"] == 100_000
    assert body["arithmetic"]["workUs"] == 94_000
    assert client.get("/api/loop?scenario=no-such").status_code == 404
    for level in (1, 3, 5):
        assert client.get(f"/api/loop?scenario={SCENARIO_ID}&level={level}").status_code == 200
