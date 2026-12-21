"""Property-based tests (future_enhancements/38): the identities in
``test_engine.py`` hold on a few authored scenarios; here Hypothesis writes
the scenarios and the same identities are asserted on every hour of each.

The strategies come from the ``Scenario`` model's own bounds
(``twinkit.proptest``). The model leaves one configuration field without
bounds (``gpu_peak_w``, checked as a validation rule), so its domain is
stated in ``DOMAIN``; and an event's ``value`` has no bounds at all, so
``ACTIONS`` gives each action a range. ``test_anything_the_model_accepts_runs``
drops both and draws whatever the model lets through.

Reproducible by construction: the profile is derandomised and keeps no
example database. A failure worth keeping goes in ``tests/regressions/``.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from hypothesis import Phase, given, settings
from hypothesis import strategies as st

from app.constants import value as C
from app.dvfs import speed
from app.engine import simulate
from app.main import app
from app.models import GPU_WATT_TIERS, Scenario, SimEvent
from twinkit.proptest import (
    assert_close,
    assert_http_rejects,
    assert_monotone,
    assert_no_negatives,
    assert_rejected,
    assert_replays_identically,
    assert_tick_clock,
    describe,
    invalid_payloads,
    known_failures,
    property_settings,
    regression_params,
    scenarios,
)

# Training starts at 72 h procurement + 2 h per rack + 24 h bring-up: hour
# 98 for one rack, hour 224 for the 64-rack maximum. 600 h reaches training
# and the ramp on every configuration and still runs in seconds.
MAX_TICKS = 600

# The one field the model leaves unbounded and validates as a rule instead.
DOMAIN = {
    "ComputeBlock.gpu_peak_w": st.sampled_from(GPU_WATT_TIERS),
}

# An event's value has no field behind it in the model, so the ranges are
# the ones the engine and the guided scenarios give it.
ACTIONS = {
    # % of nominal throughput remaining; the engine clamps to 0–100.
    "degrade-storage": {"value": st.floats(0, 100, allow_nan=False)},
    "restore-storage": {},
    # PUE penalty added: the guided warm day uses 0.2; half a point is a
    # very bad day.
    "warm-day": {"value": st.floats(0, 0.5, allow_nan=False)},
    "end-warm-day": {},
    # GPUs lost at once, up to the largest cluster the model allows
    # (64 racks × 72). More than are installed is allowed: online floors at 0.
    "fail-gpus": {"value": st.integers(0, 64 * 72).map(float)},
    # DCI-295: the fraction of facility MW to shed; notice and method take
    # their model ranges.
    "curtail": {"value": st.floats(0, 1, allow_nan=False)},
    "end-curtail": {},
}

SCENARIOS = scenarios(
    Scenario, duration="duration_h", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_h", actions=ACTIONS, overrides=DOMAIN,
)
ANYTHING = scenarios(
    Scenario, duration="duration_h", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_h", wild=True,
)
INVALID = invalid_payloads(Scenario, SCENARIOS)

# MW readouts are rounded to 4 decimals: half a unit in the last place each.
HALF = 0.5e-4
PHASES = {"procure": 0, "install": 1, "bringup": 2, "train": 3}


def check_every_tick(scenario: Scenario) -> None:
    """Everything this engine promises, on every hour of one scenario."""
    trace, log, summary = assert_replays_identically(simulate, scenario)
    cfg = scenario.config
    job = scenario.job
    n_gpus = cfg.compute.racks * cfg.compute.gpus_per_rack
    peak_w = float(cfg.compute.gpu_peak_w)
    idle_w = C("gpu_idle_fraction") * peak_w
    of = C("other_it_fraction")
    capex_musd_per_h = (
        (cfg.compute.racks
         + (cfg.resilience.spare_gpus or 0) / cfg.compute.gpus_per_rack)
        * cfg.costs.capex_musd_per_rack
        / (cfg.costs.amortization_years * 8760.0)
    )

    assert_tick_clock(trace, clock="t_h", duration=scenario.duration_h)
    # Nothing here is a signed quantity: megawatts, tokens, dollars, shares.
    assert_no_negatives(trace, clock="t_h")
    # The cost meter and the failure count only run forward. The token
    # counter does not: a failure rewinds it to the last checkpoint, and
    # what it promises instead is asserted in the loop below.
    assert_monotone(trace, ["cost_usd_m", "failures_cum"], clock="t_h")

    prev = None
    for s in trace:
        at = s.t_h
        # THE identity: the subsystem draws sum to IT power, and the
        # facility draws IT × PUE.
        assert_close(
            s.gpu_mw + s.fabric_mw + s.storage_mw + s.other_mw, s.it_mw,
            5 * HALF + 1e-9, "subsystem MW vs IT MW", at=at,
        )
        assert_close(
            s.facility_mw, s.it_mw * s.pue,
            HALF + s.pue * HALF + s.it_mw * 0.5e-3 + 1e-9,
            "facility MW vs IT × PUE", at=at,
        )
        assert_close(
            s.other_mw, of * (s.gpu_mw + s.fabric_mw + s.storage_mw),
            HALF + of * 3 * HALF + 1e-9, "other IT vs its share", at=at,
        )
        assert s.pue >= 1.0, f"t_h={at}: PUE {s.pue} below 1"
        assert s.mw_budget == cfg.facility.mw_budget

        # GPU power lies between every online GPU idling and every one flat out.
        # Free spares (TI-083) idle beside the online GPUs once racks are in.
        spare_mw = 0.0
        if s.spares_free is not None:
            assert (s.gpus_online + s.gpus_in_repair + s.spares_free
                    == s.gpus_installed + cfg.resilience.spare_gpus), f"t_h={at}: spare units"
            if s.phase in ("bringup", "train"):
                spare_mw = s.spares_free * idle_w / 1e6
        assert s.gpu_mw >= s.gpus_online * idle_w / 1e6 + spare_mw - HALF - 1e-9, f"t_h={at}: GPUs below idle draw"
        assert s.gpu_mw <= s.gpus_online * peak_w / 1e6 + spare_mw + HALF + 1e-9, f"t_h={at}: GPUs above peak draw"
        assert_close(
            s.fabric_mw, s.gpus_online * C("fabric_kw_per_gpu") / 1000.0,
            HALF + 1e-9, "fabric MW vs online GPUs", at=at,
        )

        # The cap is load shedding: the facility is over budget only when
        # there is no GPU work left to shed (idle draw and fixed loads alone
        # exceed it), or no GPU online to shed it from (the engine still
        # reports the utilization the job asked for in that case).
        if s.facility_mw > s.mw_budget + HALF + 1e-9 and s.gpus_online > 0:
            assert s.gpu_util_pct == 0, (
                f"t_h={at}: {s.facility_mw} MW over the {s.mw_budget} MW budget "
                f"with GPUs still at {s.gpu_util_pct}%"
            )
        # A cap that still leaves the GPUs working lands exactly on the budget.
        # During a clock curtailment (DCI-295) the ceiling is the utility's
        # target, not the facility's own budget.
        cur = s.curtailment
        ceiling = cur.target_mw if cur is not None and cur.method == "clock" else s.mw_budget
        if s.power_capped and s.gpu_util_pct > 0:
            assert_close(s.facility_mw, ceiling, HALF + 1e-6, "capped facility vs budget", at=at)
        if cur is not None:
            assert cur.delivered_mw == s.facility_mw
            assert 0 <= cur.gpus_idled <= s.gpus_online
            assert cur.target_mw <= s.mw_budget + HALF
            # A request is missed only when nothing is left to shed.
            if not cur.met:
                assert s.tokens_per_s == 0, f"t_h={at}: request missed with work still running"

        # Counts.
        assert 0 <= s.gpus_online <= s.gpus_installed <= n_gpus, f"t_h={at}: GPU counts"
        if prev is not None:
            assert PHASES[s.phase] >= PHASES[prev.phase], f"t_h={at}: phase went backwards"
            assert s.gpus_installed >= prev.gpus_installed, f"t_h={at}: installed GPUs fell"

        # The clock (DCI-084): full unless the cap is acting through it,
        # never under the floor, and untouched by the linear cap.
        assert C("clock_floor_fraction") <= s.clock_fraction <= 1.0, (
            f"t_h={at}: clock {s.clock_fraction}")
        if s.clock_fraction < 1.0:
            assert s.power_capped and (cfg.facility.cap_mode == "clock" or cur is not None), (
                f"t_h={at}: clock {s.clock_fraction} with no clock cap")

        # Throughput coupling: tokens/s = online GPUs × per-GPU rate ×
        # utilization × clock speed (1 at full clock).
        if s.phase == "train":
            assert_close(
                s.tokens_per_s,
                (s.gpus_online - (cur.gpus_idled if cur is not None else 0))
                * job.tokens_per_gpu_s * s.gpu_util_pct / 100.0
                * speed(s.clock_fraction, job.mem_bound_fraction),
                0.051 + s.gpus_online * job.tokens_per_gpu_s * 0.00051,
                "tokens/s vs GPUs × rate × utilization × clock speed", at=at,
            )
            assert_close(
                s.storage_demand_gbps, s.gpus_online * job.data_gbps_per_gpu,
                0.051, "storage demand vs online GPUs", at=at,
            )
        else:
            assert s.tokens_per_s == 0 and s.gpu_util_pct == 0, f"t_h={at}: tokens before training"
            assert s.storage_demand_gbps == 0, f"t_h={at}: data demand before training"
        assert 0 <= s.gpu_util_pct <= 100, f"t_h={at}: utilization {s.gpu_util_pct}%"
        assert_close(
            s.data_util_pct + s.gpu_idle_data_pct, 100.0, 0.11,
            "data availability + idle-for-data", at=at,
        )
        # Idle-for-data means demand really exceeds supply.
        if s.gpu_idle_data_pct > 0.1:
            assert s.storage_demand_gbps > s.storage_supply_gbps - 0.11, (
                f"t_h={at}: idle for data with supply {s.storage_supply_gbps} "
                f"≥ demand {s.storage_demand_gbps}"
            )
        assert s.storage_supply_gbps <= cfg.data.storage_gbps + 0.051, f"t_h={at}: supply above nominal"

        # Ledgers. Cost: every hour adds energy plus amortization.
        before_cost = prev.cost_usd_m if prev else 0.0
        assert_close(
            s.cost_usd_m - before_cost,
            s.facility_mw * 1000.0 * cfg.costs.usd_per_kwh / 1e6 + capex_musd_per_h,
            0.00101 + HALF * 1000.0 * cfg.costs.usd_per_kwh / 1e6,
            "hourly cost vs energy + amortization", at=at,
        )
        # Tokens: an hour with no failure adds exactly this hour's output.
        # A failure hour first rewinds to the last checkpoint, so the
        # counter can end at most this hour's output above where it was.
        before_tok = prev.tokens_total_b if prev else 0.0
        before_fail = prev.failures_cum if prev else 0
        made_b = s.tokens_per_s * 3600.0 / 1e9
        tok_tol = 0.00101 + 0.05 * 3600.0 / 1e9
        began = cur is not None and (prev is None or prev.curtailment is None)
        if s.failures_cum == before_fail and not began:
            assert_close(s.tokens_total_b - before_tok, made_b, tok_tol, "token counter vs hourly output", at=at)
        else:
            assert s.tokens_total_b <= before_tok + made_b + tok_tol, (
                f"t_h={at}: a failure hour gained tokens beyond its own output"
            )
        prev = s

    # The summary is the trace, summarised.
    last = trace[-1]
    assert summary.tokens_total_b == last.tokens_total_b
    assert summary.usd_per_mtok == last.usd_per_mtok
    assert summary.failures == last.failures_cum
    assert summary.power_capped_hours == sum(
        1 for s in trace if s.power_capped and s.phase == "train"
    )
    assert_close(summary.peak_facility_mw, max(s.facility_mw for s in trace), 0.00056, "peak facility MW")
    producing = [s.t_h for s in trace if s.tokens_per_s > 0]
    if producing:
        # The trace rounds tokens/s to 0.1, so the engine's first token can
        # precede the first tick that shows one, never follow it.
        assert 0 <= summary.time_to_first_token_h <= producing[0]
        assert trace[summary.time_to_first_token_h].phase == "train"
    assert all(0 <= e.t_h <= scenario.duration_h for e in log)


@property_settings()
@given(SCENARIOS)
def test_identities_hold_on_every_tick_of_every_generated_scenario(scenario):
    describe(scenario)
    check_every_tick(scenario)


@property_settings()
@given(INVALID)
def test_an_invalid_scenario_is_a_validation_error(case):
    payload, label = case
    assert_rejected(Scenario, payload, label)


CLIENT = TestClient(app)


@property_settings(25)
@given(INVALID)
def test_the_http_edge_answers_an_invalid_scenario_with_422(case):
    payload, label = case
    assert_http_rejects(CLIENT, "/api/simulate", payload, label)


@pytest.mark.xfail(
    strict=True,
    raises=ZeroDivisionError,
    reason=(
        "finding 2026-12-05: ComputeBlock.gpu_peak_w is unbounded in the "
        "model, and 0 W makes the power-cap solve divide by peak minus idle "
        "= 0 once the facility is over budget. Saved as regressions/gpu- "
        "peak-zero-over-budget.json. The engine is not this test's to "
        "change; remove the mark when the model bounds the field. "
    ),
)
# No shrinking here: the known crash needs a run that reaches training, and
# shrinking 600-hour runs costs more than the rest of the file. The shrunk
# example is already saved in tests/regressions/.
@settings(property_settings(), phases=[Phase.explicit, Phase.generate])
@known_failures(__file__, "accepted-runs", Scenario)
@given(ANYTHING)
def test_anything_the_model_accepts_runs(scenario):
    """Whatever passes validation must not crash the engine: the HTTP edge
    hands the engine every scenario the model accepts."""
    describe(scenario)
    simulate(scenario)


@pytest.mark.parametrize("payload", regression_params(__file__, "every-tick"))
def test_saved_every_tick_regressions(payload):
    check_every_tick(Scenario.model_validate(payload))


@pytest.mark.parametrize("payload", regression_params(__file__, "accepted-runs"))
def test_saved_accepted_runs_regressions(payload):
    simulate(Scenario.model_validate(payload))
