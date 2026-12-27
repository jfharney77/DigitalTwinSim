"""Property-based tests (future_enhancements/38): the identities in
``test_engine.py`` hold on a few authored scenarios; here Hypothesis writes
the scenarios and the same identities are asserted on every tick of each.

The strategies come from the ``Scenario`` model's own bounds
(``twinkit.proptest``). The model leaves the four Exascale pool sizes without
a ceiling and checks them as a validation rule instead, so their domain is
stated in ``DOMAIN`` below; and an event's ``value`` has no bounds at all, so
``ACTIONS`` gives each action that reads it a range.
``test_anything_the_model_accepts_runs`` drops both and draws whatever the
model lets through.

Reproducible by construction: the profile is derandomised and keeps no
example database. A failure worth keeping goes in ``tests/regressions/``.
"""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient
from hypothesis import given
from hypothesis import strategies as st

from app.constants import PROTECTION_OVERHEAD, value as C
from app.engine import flash_overprovision, flash_pe_cycles, service_scv, simulate
from app.tail import p99_response
from app.flash import live_fraction, protection_write_multiplier, wa_fifo
from app.main import app
from app.models import Scenario, SimEvent, Workload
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
    model_strategy,
    property_settings,
    regression_params,
    scenarios,
)

# Hours. A fortnight and a bit: long enough for a controller-rate rebuild of
# a big drive to finish, several checkpoint stampedes and a pool to fill.
MAX_TICKS = 400

# ge=0 with no ceiling in the model; the rule is that `units` (at most 100)
# covers the sum of the four pools, so a quarter each is the domain.
POOL = st.integers(0, 25)
DOMAIN = {
    "StorageConfig.lightning_units": POOL,
    "StorageConfig.file_units": POOL,
    "StorageConfig.object_units": POOL,
    "StorageConfig.block_units": POOL,
}

# What each event sets, and so what range its payload has.
ACTIONS = {
    "set-workload": {"workload": model_strategy(Workload)},
    "fail-drive": {},
    "fail-controller": {},
    "fail-node": {},
    # How many nodes join: a whole, positive number of them.
    "add-nodes": {"value": st.integers(1, 8).map(float)},
    "attempt-delete": {},
    # A multiplier on write demand; a burst is more writes, not fewer.
    "write-burst": {"value": st.floats(1, 10, allow_nan=False)},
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


def _alert_for(used_pct: float) -> str:
    for threshold in ("95", "90", "80"):
        if used_pct >= int(threshold):
            return threshold
    return "none"


def check_every_tick(scenario: Scenario) -> None:
    """Everything this engine promises, on every tick of one scenario."""
    trace, log, summary = assert_replays_identically(simulate, scenario)
    cfg = scenario.config

    assert_tick_clock(trace, clock="t_h", duration=scenario.duration_h)
    # Nothing here is signed: capacities, rates, latencies and percentages.
    assert_no_negatives(trace, clock="t_h")
    # Snapshots only accumulate; nothing in the model deletes one.
    assert_monotone(trace, ["snapshot_tb"], clock="t_h")

    raw = cfg.units * cfg.drives_per_unit * cfg.drive_tb
    usable = raw * (1.0 - C(PROTECTION_OVERHEAD[cfg.protection]))
    controller_array = cfg.product in ("powerstore", "powermax")

    # The dials the engine is reading this hour, replayed from the events:
    # what the capacity ledger and the demand identity are stated against.
    events = sorted(scenario.events, key=lambda e: e.at_h)
    ei = 0
    wl = scenario.workload
    units = cfg.units
    data_tb = 0.0       # physical, after reduction
    snap_tb = 0.0
    burst_mult, burst_until = 1.0, -1.0
    was_online = True
    flash_applies = scenario.flash is not None and cfg.drive_class != "hdd"
    flash_op = flash_overprovision(scenario)
    flash_pe = flash_pe_cycles(scenario)
    flash_m = protection_write_multiplier(C(PROTECTION_OVERHEAD[cfg.protection]))
    flash_physical = cfg.units * cfg.drives_per_unit * cfg.drive_tb * (1.0 + flash_op)
    prev_wear = 0.0

    for s in trace:
        t = s.t_h
        while ei < len(events) and events[ei].at_h <= t:
            ev = events[ei]
            ei += 1
            if ev.action == "set-workload" and ev.workload is not None:
                wl = ev.workload
            elif ev.action == "fail-node" and not controller_array and units > 1:
                units -= 1
            elif ev.action == "add-nodes" and ev.value is not None:
                units += int(ev.value)
            elif ev.action == "attempt-delete" and not cfg.immutable:
                data_tb *= 0.95
            elif ev.action == "write-burst" and ev.value is not None:
                burst_mult, burst_until = ev.value, t + 6

        # Data loss is final.
        assert was_online or not s.online, f"t_h={t}: came back online after data loss"
        was_online = s.online
        assert s.units_online == units, f"t_h={t}: {s.units_online} units, expected {units}"
        assert s.units_online >= 1

        # Capacity arithmetic: raw -> usable -> effective.
        assert_close(s.raw_tb, raw, 0.0501, "raw capacity", at=t)
        assert_close(s.usable_tb, usable, 0.0501, "usable = raw x (1 - overhead)", at=t)
        assert s.usable_tb <= s.raw_tb + 0.1
        assert s.reduction_ratio == wl.reduction_ratio
        assert_close(s.effective_tb, usable * wl.reduction_ratio, 0.0501,
                     "effective = usable x reduction", at=t)

        # The fill ledger: ingest over reduction lands every online hour,
        # snapshots take their share on top, and it stops at usable.
        if s.online:
            data_tb += wl.ingest_tb_day / 24.0 / wl.reduction_ratio
            snap_tb += (
                data_tb * (C("snapshot_ovh_per_snap_pct") / 100.0)
                * wl.snapshots_per_day / 24.0
            )
        assert_close(s.snapshot_tb, snap_tb, 0.0051, "snapshot ledger", at=t)
        assert_close(s.used_tb, min(data_tb + snap_tb, usable), 0.0051,
                     "used = min(data + snapshots, usable)", at=t)
        assert 0 <= s.used_pct <= 100, f"t_h={t}: {s.used_pct}% used"
        assert_close(s.used_pct, 100.0 * min(data_tb + snap_tb, usable) / usable,
                     0.0051, "used % vs used / usable", at=t)
        assert s.capacity_alert in {
            _alert_for(s.used_pct - 0.006), _alert_for(s.used_pct + 0.006)
        }, f"t_h={t}: alert {s.capacity_alert!r} at {s.used_pct}%"

        if s.online:
            # Demand is the dial, with the write share multiplied in a burst.
            mult = burst_mult if t <= burst_until else 1.0
            if cfg.product == "exascale" and t > 0 and t % int(C("checkpoint_period_h")) == 0:
                mult = max(mult, C("checkpoint_burst_multiplier"))
            read = wl.read_pct / 100.0
            if wl.outstanding:
                # TI-142: the demand is solved for, and Little's law holds.
                if s.iops_capacity_k > 0.1:   # the ceiling is rounded to 0.1k
                    assert s.littles_n == pytest.approx(wl.outstanding, rel=1e-3)
                    assert s.iops_delivered_k <= s.iops_capacity_k + 0.051
                    assert not s.saturated
            else:
                assert s.littles_n is None and not s.past_clamp
                assert_close(s.iops_demand_k, wl.iops_demand_k * (read + (1 - read) * mult),
                             0.0501, "demand vs dial x burst", at=t)
            # Delivered is demand, capped by capacity.
            assert_close(s.iops_delivered_k, min(s.iops_demand_k, s.iops_capacity_k),
                         0.101, "delivered = min(demand, capacity)", at=t)
            if s.saturated:
                assert s.iops_demand_k >= s.iops_capacity_k - 0.101, (
                    f"t_h={t}: saturated below capacity"
                )
            elif s.iops_demand_k > s.iops_capacity_k + 0.101:
                raise AssertionError(f"t_h={t}: demand over capacity and not saturated")
            assert_close(
                s.throughput_gbs,
                s.iops_delivered_k * C("gbps_per_iopsk_8k") * (wl.block_kb / 8.0),
                0.0051 + 0.05 * C("gbps_per_iopsk_8k") * (wl.block_kb / 8.0),
                "throughput vs delivered x block size", at=t,
            )
            assert s.latency_ms > 0, f"t_h={t}: online with no latency"
            assert_close(s.cache_hit_pct, wl.working_set_fit_pct, 0.0501, "cache hit", at=t)
            if cfg.product != "exascale" and s.iops_demand_k >= 1.0:
                assert_close(
                    s.gpu_idle_due_to_data_pct,
                    100.0 * (1.0 - s.iops_delivered_k / s.iops_demand_k),
                    0.051 + 100.0 * 0.1 / s.iops_demand_k,
                    "GPU idle vs undelivered share", at=t,
                )
        else:
            # A lost array serves nothing.
            assert (
                s.iops_capacity_k == s.iops_delivered_k == s.throughput_gbs
                == s.latency_ms == s.rpo_seconds == 0
            ), f"t_h={t}: an offline array is serving"
            assert not s.saturated
        if scenario.queue_tail == "fixed":
            assert_close(s.p99_ms, s.latency_ms * C("p99_multiplier"),
                         0.00051 * (1 + C("p99_multiplier")), "p99 vs latency", at=t)
        elif s.online:
            # DCI-070, "pk": p99 is read off the queue. It is never below the
            # service time or the blip, and with nothing added to the queue
            # it is tail.py's quantile of the factors this tick reports.
            scaled = s.service_ms * s.rebuild_factor
            blip = s.added_ms - s.srdf_latency_ms
            assert s.p99_ms >= scaled + blip - 0.0011, f"t_h={t}: p99 below the service time"
            if s.added_ms == 0:
                scv = service_scv(scenario)
                if scv == 1.0 and s.iops_demand_k >= 0:
                    assert_close(s.p99_ms, math.log(100.0) * s.latency_ms,
                                 0.00051 * (1 + math.log(100.0)), "p99 = ln 100 x mean", at=t)
                assert_close(s.latency_ms, scaled * s.queue_factor, 0.00051 + 2e-6 * s.rebuild_factor,
                             "mean vs its factors", at=t)
                # A closed loop past the clamp reads the unclamped curve.
                if not s.past_clamp:
                    assert s.p99_ms <= p99_response(scaled, C("rho_clamp"), scv) + 0.00051, (
                        f"t_h={t}: p99 above the clamp's wall"
                    )
        else:
            assert s.p99_ms == 0

        # Bounded quantities stay in their ranges.
        assert 0 <= s.utilization_pct <= 200
        assert 0 <= s.rebuild_pct <= 100
        assert 0 <= s.gpu_idle_due_to_data_pct <= 100
        for name, load in {**s.region_load, **s.pool_util_pct}.items():
            assert 0 <= load <= 200, f"t_h={t}: {name} at {load}"
        if not s.rebuilding:
            assert s.rebuild_hours_left == 0 and not s.exposure, (
                f"t_h={t}: rebuild figures with no rebuild running"
            )
        # Flash write amplification and wear (spec_flash_wear.md).
        assert s.flash_model == (scenario.flash is not None)
        assert s.write_amplification >= 1.0, f"t_h={t}: WA {s.write_amplification}"
        assert s.wear_pct >= prev_wear, f"t_h={t}: wear went backwards"
        prev_wear = s.wear_pct
        if flash_applies and s.online:
            alpha = live_fraction(s.used_pct, flash_op)
            assert_close(s.live_fraction, alpha, 0.0002, "alpha vs used % / (1 + OP)", at=t)
            wa = wa_fifo(alpha, C("alpha_floor"), C("alpha_clamp"))
            # used_pct is rounded to 0.01, and WA is steep when nearly full.
            assert_close(s.write_amplification, wa, 0.0002 + 0.02 * wa, "WA vs the closed form", at=t)
            assert 0 < s.ceiling_factor, f"t_h={t}: ceiling factor {s.ceiling_factor}"
            if wl.read_pct == 100:
                assert s.ceiling_factor == 1.0, f"t_h={t}: reads paid for garbage collection"
            flash_tb = s.host_tb_day * flash_m * s.write_amplification / wl.reduction_ratio
            assert_close(s.flash_tb_day, flash_tb, 0.002 + 0.0005 * flash_tb,
                         "flash TB/day = host x m x WA / r", at=t)
            cycles = s.flash_tb_day / flash_physical
            assert_close(s.wear_pct_per_year, 100.0 * 365.0 * cycles / flash_pe,
                         0.0002 + 0.001 * s.wear_pct_per_year, "wear rate vs cycles / PE", at=t)
            if s.years_to_rated_wear is None:
                assert s.flash_tb_day <= 0.0005, f"t_h={t}: writes with no wear-out date"
            elif s.wear_pct_per_year >= 1.0:
                assert_close(s.years_to_rated_wear, 100.0 / s.wear_pct_per_year,
                             0.006 + 0.002 * s.years_to_rated_wear,
                             "years = 100 / wear % per year", at=t)
        else:
            # Off, an HDD pool, or lost: nothing amplified, nothing wearing.
            assert s.write_amplification == 1.0 and s.write_cost_factor == 1.0
            assert s.ceiling_factor == 1.0 and s.live_fraction == 0.0
            assert s.host_tb_day == s.flash_tb_day == s.wear_pct_per_year == 0.0
            assert s.years_to_rated_wear is None
            if not flash_applies:
                assert s.wear_pct == 0.0

        if not (cfg.product == "powermax" and cfg.srdf == "async"):
            assert s.rpo_seconds == 0, f"t_h={t}: an RPO with no async replication"
        if not (cfg.product == "powermax" and cfg.srdf == "sync"):
            assert s.srdf_latency_ms == 0, f"t_h={t}: SRDF latency with no sync replication"
        if cfg.product != "exascale":
            assert s.pool_util_pct == {}

    # The summary is the trace, summarised.
    last = trace[-1]
    assert_close(summary.peak_latency_ms, max(s.latency_ms for s in trace), 0.00051,
                 "peak latency")
    assert summary.steady_latency_ms == last.latency_ms
    assert summary.final_used_pct == last.used_pct
    assert summary.hours_saturated == sum(1 for s in trace if s.saturated)
    assert summary.data_survived == last.online
    assert 0 <= summary.min_delivered_ratio <= 1
    still_rebuilding = sum(1 for s in trace if s.rebuilding and s.online)
    assert still_rebuilding <= summary.rebuild_hours <= len(trace)
    assert all(0 <= e.t_h <= scenario.duration_h for e in log)
    assert summary.peak_write_amplification == max(s.write_amplification for s in trace)
    assert summary.min_ceiling_factor == min(s.ceiling_factor for s in trace)
    assert summary.final_wear_pct == last.wear_pct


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


@property_settings()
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
