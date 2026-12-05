"""Property-based tests (future_enhancements/38): the array's IOPS balance
and capacity arithmetic are asserted in ``test_engine.py`` on a few authored
scenarios; here Hypothesis writes the scenarios and the same ledgers are
checked on every tick of each.

The strategies come from the ``Scenario`` model's own bounds
(``twinkit.proptest``). The model leaves ``drive_tb`` unbounded and checks the
group's shape (member minimums, mirror pairs, slot count) as validation rules
instead, so ``DOMAIN`` gives the drive sizes and the in-domain draw keeps only
the configurations the app's own rules do not mark as an error. An event's
payload has no bounds at all, so ``ACTIONS`` gives each action the range of
what it sets. ``test_anything_the_model_accepts_runs`` drops all of that and
draws whatever the model lets through.

Reproducible by construction: the profile is derandomised and keeps no
example database. A failure worth keeping goes in ``tests/regressions/``.
"""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient
from hypothesis import Phase, given, settings
from hypothesis import strategies as st

from app.constants import value as C
from app.engine import simulate
from app.main import app
from app.models import (
    DRIVE_TB_OPTIONS,
    FAILURE_TOLERANCE,
    WRITE_PENALTY,
    ArrayConfig,
    Scenario,
    SimEvent,
    Workload,
)
from app.validation import validate
from twinkit.proptest import (
    assert_close,
    assert_http_rejects,
    assert_no_negatives,
    assert_rejected,
    assert_replays_identically,
    assert_tick_clock,
    describe,
    invalid_payloads,
    like,
    model_strategy,
    property_settings,
    regression_params,
    scenarios,
)

# Storage time is long: a 20 TB spindle rebuilds in about 111 hours. The
# duration is drawn up to 48,000 sim-minutes and the tick is then widened
# until the run is at most MAX_STEPS states, which is what keeps 200
# scenarios, each run twice, to seconds.
MAX_MINUTES = 48_000
MAX_STEPS = 400
SLOTS = 24

# The one field the model leaves unbounded and validates as a rule instead.
DOMAIN = {"ArrayConfig.drive_tb": st.sampled_from(DRIVE_TB_OPTIONS)}

SLOT = st.integers(0, SLOTS - 1)

# What each event sets, and so what range its payload has.
ACTIONS = {
    "set-workload": {"workload": model_strategy(Workload)},
    "fail-drive": {"index": SLOT},
    "replace-drive": {"index": SLOT},
    "fail-controller": {},
    "restore-controller": {},
    "set-offered": {"value": like(Workload, "offered_kiops")},
}


def _bounded_steps(scenario: Scenario) -> Scenario:
    """Widen the tick until the run is at most MAX_STEPS states."""
    need = math.ceil(scenario.duration_min / MAX_STEPS)
    if scenario.tick_minutes >= need:
        return scenario
    return scenario.model_copy(update={"tick_minutes": need})


def _no_rule_errors(scenario: Scenario) -> bool:
    return not any(v.level == "error" for v in validate(scenario))


SCENARIOS = scenarios(
    Scenario, duration="duration_min", max_ticks=MAX_MINUTES,
    event_model=SimEvent, at="at_min", actions=ACTIONS, overrides=DOMAIN,
).map(_bounded_steps).filter(_no_rule_errors)
ANYTHING = scenarios(
    Scenario, duration="duration_min", max_ticks=MAX_MINUTES,
    event_model=SimEvent, at="at_min", wild=True,
).map(_bounded_steps)
INVALID = invalid_payloads(Scenario, SCENARIOS)

# Nothing in this trace is a signed quantity by design. drives_failed is here
# only because the engine can report it below zero (a finding: see
# test_a_rebuild_never_restores_more_drives_than_failed); the drive ledger
# it belongs to is still checked on every tick.
SIGNED = ("drives_failed",)

# The finding needs one slot to fail and be replaced while a hot spare is
# already rebuilding for it, which a draw over 24 slots reaches rarely. This
# draw stays there, so the property that carries the xfail mark fails on the
# first few examples instead of passing by luck.
REPLACED_WHILE_SPARE_REBUILDS = st.builds(
    lambda raid, slot, gap, offered: Scenario(
        config=ArrayConfig(
            drive_type="ssd", drive_count=12, drive_tb=2, raid_level=raid, spares=1,
        ),
        workload=Workload(offered_kiops=offered),
        duration_min=720,
        events=[
            SimEvent(at_min=5, action="fail-drive", index=slot),
            SimEvent(at_min=5 + gap, action="replace-drive", index=slot),
        ],
    ),
    st.sampled_from(["5", "6"]),
    st.integers(0, 10),
    st.integers(0, 60),
    st.floats(0.0, 20.0),
)

# For the property that carries a finding: the shrunk example is already
# saved as a fixture, so do not spend the budget shrinking it again each run.
FIND_ONLY = settings(property_settings(), phases=(Phase.explicit, Phase.generate))

PER_DRIVE = {
    "hdd-7.2k": "hdd_72k_iops", "hdd-10k": "hdd_10k_iops", "ssd": "ssd_iops",
}
BASE_LATENCY = {
    "hdd-7.2k": "hdd_72k_latency_ms", "hdd-10k": "hdd_latency_ms",
    "ssd": "ssd_latency_ms",
}


def check_every_tick(scenario: Scenario) -> None:
    """Everything this engine promises, on every tick of one scenario."""
    trace, log, summary = assert_replays_identically(simulate, scenario)
    cfg = scenario.config
    tick = scenario.tick_minutes

    assert_tick_clock(trace, clock="t", duration=scenario.duration_min, dt=tick)
    assert_no_negatives(trace, clock="t", signed=SIGNED)

    wp = WRITE_PENALTY[cfg.raid_level]
    tolerance = FAILURE_TOLERANCE[cfg.raid_level]
    group_n = cfg.drive_count - cfg.spares
    per_drive = C(PER_DRIVE[cfg.drive_type])
    base_lat = C(BASE_LATENCY[cfg.drive_type])
    reserve = C("rebuild_reserve_frac")

    # Capacity arithmetic, rebuilt here from the configuration alone.
    raw = float(cfg.drive_count * cfg.drive_tb)
    spare = float(cfg.spares * cfg.drive_tb)
    members = {"1": group_n // 2, "10": group_n // 2, "5": group_n - 1, "6": group_n - 2}
    usable = float(members[cfg.raid_level] * cfg.drive_tb)

    events = sorted(scenario.events, key=lambda e: e.at_min)
    ei = 0
    wl = scenario.workload
    was_online = True
    spares_left = cfg.spares
    prev = None
    for s in trace:
        t = s.t
        while ei < len(events) and events[ei].at_min <= t:
            ev = events[ei]
            ei += 1
            if ev.action == "set-workload":
                wl = ev.workload
            elif ev.action == "set-offered":
                wl = wl.model_copy(update={"offered_kiops": ev.value})

        # THE capacity identity: raw = usable + protection overhead + spares,
        # exactly, and every term is what the configuration says it is.
        assert s.raw_tb == s.usable_tb + s.overhead_tb + s.spare_tb, f"t={t}: capacity ledger open"
        assert (s.raw_tb, s.usable_tb, s.spare_tb) == (raw, usable, spare), f"t={t}: capacity terms"

        # THE IOPS identity: disk-side I/O is reads x read cost plus writes
        # x the RAID write penalty. Each figure is rounded to 0.001 kIOPS.
        assert s.write_penalty == wp, f"t={t}: write penalty"
        assert s.read_cost in (1.0, C("degraded_read_cost")), f"t={t}: read cost {s.read_cost}"
        assert_close(
            s.backend_disk_kiops,
            s.served_read_kiops * s.read_cost + s.served_write_kiops * wp,
            0.0005 * (1 + s.read_cost + wp) + 1e-9,
            "backend disk I/O vs reads x cost + writes x penalty", at=t,
        )
        assert_close(
            s.served_kiops, s.served_read_kiops + s.served_write_kiops, 0.0016,
            "served vs reads + writes", at=t,
        )
        # The array serves the offered mix, never more than was offered.
        assert_close(s.offered_kiops, wl.offered_kiops, 0.0051, "offered load vs the dial", at=t)
        assert s.served_kiops <= wl.offered_kiops + 0.0006, f"t={t}: served more than offered"
        assert_close(
            s.served_read_kiops, s.served_kiops * wl.read_pct / 100.0, 0.0011,
            "served reads vs the read share", at=t,
        )
        assert_close(
            s.throughput_mbps, s.served_kiops * 1000.0 * wl.block_kb / 1024.0,
            0.051 + 0.5 * wl.block_kb / 1024.0, "throughput vs IOPS x block size", at=t,
        )
        # Two ceilings: the controllers' front end and the drives' budget.
        fe_cap = s.controllers_alive * C("ctrl_cap_kiops")
        assert s.served_kiops <= fe_cap + 0.0006, f"t={t}: served above the controller ceiling"
        # A rebuild that completed this tick was still running, with one
        # member fewer, when the tick's service was computed.
        states = [(s.drives_serving, s.rebuilding)]
        if prev is not None and prev.rebuilding:
            states.append((s.drives_serving - 1, True))
            states.append((s.drives_serving, True))
        budgets = [n * per_drive / 1000.0 * (1.0 - (reserve if rb else 0.0)) for n, rb in states]
        assert s.backend_disk_kiops <= max(budgets) + 0.0006, (
            f"t={t}: {s.backend_disk_kiops} kIOPS of disk work on a budget of {max(budgets)}"
        )
        if s.saturated:
            # Saturated means one of the two ceilings is binding.
            assert (
                abs(s.served_kiops - fe_cap) <= 0.0006
                or any(abs(s.backend_disk_kiops - b) <= 0.0006 for b in budgets)
            ), f"t={t}: saturated below both ceilings"
        elif s.online and s.drives_serving > 0:
            assert_close(
                s.served_kiops, wl.offered_kiops, 0.0006 + 0.001 * wl.offered_kiops,
                "unsaturated service vs offered", at=t,
            )
        assert 0 <= s.disk_util_pct <= 100, f"t={t}: disk utilisation {s.disk_util_pct}%"

        # Latency: above the drive's own service time, below the cap.
        if s.online and s.drives_serving > 0:
            assert base_lat + C("ctrl_overhead_ms") - 0.006 <= s.latency_ms, (
                f"t={t}: latency {s.latency_ms} ms below the drive's own"
            )
        assert s.latency_ms <= C("latency_cap_ms"), f"t={t}: latency above the cap"

        # --- Hardware ledger ------------------------------------------------
        assert 0 <= s.controllers_alive <= cfg.controllers, f"t={t}: controllers"
        assert s.spares_left <= spares_left, f"t={t}: a spare came back"
        spares_left = s.spares_left
        if not was_online:
            assert not s.online, f"t={t}: array back online with no event that restores it"
        if s.online:
            assert s.drives_serving + s.drives_failed == group_n, (
                f"t={t}: {s.drives_serving} serving + {s.drives_failed} failed of {group_n}"
            )
            assert s.drives_failed <= tolerance, (
                f"t={t}: online with {s.drives_failed} failed, tolerance {tolerance}"
            )
            assert s.degraded == (s.drives_failed > 0), f"t={t}: degraded flag"
            if not s.degraded:
                assert s.risk_index == 0, f"t={t}: risk {s.risk_index} on a healthy group"
                # On the tick a rebuild completes, service was computed
                # while the group was still degraded.
                if prev is None or not prev.degraded:
                    assert s.read_cost == 1.0, f"t={t}: healthy reads cost {s.read_cost}"
        else:
            # An offline array serves nothing and does no disk work.
            assert (
                s.served_kiops == s.served_read_kiops == s.served_write_kiops == 0
                and s.backend_disk_kiops == 0 and s.throughput_mbps == 0
                and s.latency_ms == 0 and s.drives_serving == 0
                and not s.degraded and not s.rebuilding and not s.saturated
            ), f"t={t}: an offline array is doing work"
        assert 0 <= s.rebuild_pct <= 100, f"t={t}: rebuild {s.rebuild_pct}%"
        assert 0 <= s.risk_index <= 100, f"t={t}: risk index {s.risk_index}"
        if not s.rebuilding:
            assert s.rebuild_pct == 0 and s.rebuild_hours_remaining == 0, (
                f"t={t}: rebuild progress with no rebuild running"
            )
        was_online = s.online
        prev = s

    # The summary is the trace, summarised.
    last = trace[-1]
    assert_close(summary.peak_served_kiops, max(s.served_kiops for s in trace), 0.0006, "peak served")
    assert_close(summary.peak_latency_ms, max(s.latency_ms for s in trace), 0.0051, "peak latency")
    assert summary.steady_served_kiops == last.served_kiops
    assert summary.usable_tb == usable
    assert bool(summary.offline_reason) == (not last.online)
    if summary.data_lost:
        assert not last.online and last.risk_index == 100
    # Rebuild hours: every tick that ends with a rebuild running was one,
    # and no tick counts twice.
    running = sum(1 for s in trace if s.rebuilding)
    assert running * tick / 60.0 - 0.006 <= summary.rebuild_hours_total <= len(trace) * tick / 60.0 + 0.006
    assert all(0 <= e.t <= scenario.duration_min for e in log)


def check_drive_ledger_floor(scenario: Scenario) -> None:
    trace, _, _ = simulate(scenario)
    group_n = scenario.config.drive_count - scenario.config.spares
    for s in trace:
        assert s.drives_failed >= 0, f"t={s.t}: {s.drives_failed} drives failed"
        assert s.drives_serving <= group_n, (
            f"t={s.t}: {s.drives_serving} drives serving in a group of {group_n}"
        )
        if s.rebuilding:
            assert s.drives_failed > 0, f"t={s.t}: rebuilding with no member missing"


@property_settings()
@given(SCENARIOS)
def test_identities_hold_on_every_tick_of_every_generated_scenario(scenario):
    describe(scenario)
    check_every_tick(scenario)


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason=(
        "finding 2026-12-05: a failed drive that is replaced while a hot "
        "spare is already rebuilding for it queues a second rebuild for the "
        "same failure; when that one completes, failures_outstanding goes to "
        "-1 and the group serves one more drive than it has members. Saved "
        "as regressions/replaced-while-spare-rebuilds.json. The engine is "
        "not this test's to change."
    ),
)
@FIND_ONLY
@given(REPLACED_WHILE_SPARE_REBUILDS)
def test_a_rebuild_never_restores_more_drives_than_failed(scenario):
    describe(scenario)
    check_drive_ledger_floor(scenario)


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


@pytest.mark.parametrize("payload", regression_params(__file__, "drive-ledger-floor"))
def test_saved_drive_ledger_floor_regressions(payload):
    check_drive_ledger_floor(Scenario.model_validate(payload))


@pytest.mark.parametrize("payload", regression_params(__file__, "accepted-runs"))
def test_saved_accepted_runs_regressions(payload):
    simulate(Scenario.model_validate(payload))
