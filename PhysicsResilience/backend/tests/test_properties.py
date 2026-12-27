"""Property-based tests (future_enhancements/38): the identities in
``test_engine.py`` hold on a few authored scenarios; here Hypothesis writes
the scenarios and the same identities are asserted on every tick of each.

The strategies come from the ``Scenario`` model's own bounds
(``twinkit.proptest``). Every configuration field is bounded in the model, so
there is no ``DOMAIN`` of overrides here; an event's ``value`` has no bounds
at all, so ``ACTIONS`` gives the one action that reads it a range.
``test_anything_the_model_accepts_runs`` drops that and draws whatever the
model lets through.

Reproducible by construction: the profile is derandomised and keeps no
example database. A failure worth keeping goes in ``tests/regressions/``.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from hypothesis import Phase, given, settings
from hypothesis import strategies as st

from app.constants import value as C
from app.engine import simulate
from app.main import app
from app.models import Scenario, SimEvent
from tests.test_shelves import assert_shelves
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

# Hours. Past 720 so the monthly false-alarm bill lands, and several
# business weeks so the in-house queue is seen open and closed.
MAX_TICKS = 800

# The estate split into systems (DCI-090). A list drawn field by field would
# mostly be refused (ids must be unique, needs must point back at a listed
# system, sizes must fit the estate), so the whole list is drawn valid: up to
# five systems of at most 0.2 TB each, which fits the smallest estate the
# model allows (1 TB) and usually leaves a remainder, each needing any of the
# systems listed before it. Half the draws leave the estate as one block.
@st.composite
def _systems(draw):
    n = draw(st.integers(1, 5))
    out = []
    for i in range(n):
        earlier = [f"s{k}" for k in range(i)]
        out.append({
            "id": f"s{i}", "name": f"System {i}",
            "tb": draw(st.floats(0.01, 0.2, allow_nan=False)),
            "cost_per_h": draw(st.floats(0, 100, allow_nan=False)),
            "needs": draw(st.lists(st.sampled_from(earlier), unique=True, max_size=2))
            if earlier else [],
        })
    return out


# No other configuration field is unbounded in this model.
DOMAIN: dict = {
    "ResilienceConfig.systems": st.one_of(st.none(), _systems()),
}

# The corruption rate in GB/h. The model gives the event value no range; the
# engine's own defaults are 500 (loud) and 20 (slow), used when none is sent.
SPREAD = st.one_of(st.none(), st.floats(0, 5000, allow_nan=False))

ACTIONS = {
    "incident": {"value": SPREAD},
    "slow-incident": {"value": SPREAD},
    "attempt-restore": {},
    "contain": {},
    "compromise": {},
    "access-review": {},
}

SCENARIOS = scenarios(
    Scenario, duration="duration_h", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_h", actions=ACTIONS, overrides=DOMAIN,
)
ANYTHING = scenarios(
    Scenario, duration="duration_h", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_h", wild=True, overrides=DOMAIN,
)
INVALID = invalid_payloads(Scenario, SCENARIOS)
# Small estates on a fast link (both inside the model's bounds), with a
# restore ordered at hour 2 just ahead of an incident, on top of whatever
# else was drawn: the restore then lands while data is still being corrupted.
RESTORES = scenarios(
    Scenario, duration="duration_h", max_ticks=200,
    event_model=SimEvent, at="at_h", actions=ACTIONS,
    overrides={
        **DOMAIN,
        "ResilienceConfig.estate_tb": st.floats(1, 50, allow_nan=False),
        "ResilienceConfig.restore_gbps": st.floats(1, 10, allow_nan=False),
    },
).map(lambda sc: sc.model_copy(update={
    "events": [
        SimEvent(at_h=2, action="attempt-restore"),
        SimEvent(at_h=2, action="incident"),
        *sc.events,
    ],
}))
# The access-graph mode only: Fort Zero, with one identity compromised at
# hour zero on top of whatever else was drawn. Small, unsegmented
# estates (both inside the model's bounds), because that is where a user's
# grants can outnumber the assets there are to reach.
FORT_ZERO = scenarios(
    # Two days is enough: the reachable set grows by a hop an hour.
    Scenario, duration="duration_h", max_ticks=48,
    event_model=SimEvent, at="at_h", actions=ACTIONS,
    overrides={
        **DOMAIN,
        "ResilienceConfig.product": st.just("fortzero"),
        "ResilienceConfig.assets": st.integers(10, 20),
        "ResilienceConfig.microseg_segments": st.just(1),
    },
).map(lambda sc: sc.model_copy(update={
    "events": [SimEvent(at_h=0, action="compromise"), *sc.events],
}))

# rpo_realised_h is -1 until a restore has been ordered: a sentinel, not an
# amount. Everything else is a size, a count, a duration or a percentage.
# next_sync_in_h is -1 when the configuration has no vault (DCI-056).
SIGNED = ("rpo_realised_h", "next_sync_in_h")

# Counters that only ever accumulate.
COUNTERS = (
    "false_alarms_cum", "investigation_hours_cum", "failed_restores",
    "peak_blast_gb",
)
# Flags that latch.
LATCHES = ("detected", "contained", "recovered", "restore_failed")


def _check_score(s, cfg) -> None:
    # corrupted_tb is rounded to 0.01 TB and the score to 0.1.
    assert_close(
        s.corruption_score, min(100.0, 100.0 * s.corrupted_tb / (cfg.estate_tb * 0.2)),
        0.051 + 100.0 * 0.005 / (cfg.estate_tb * 0.2),
        "corruption score vs corrupted share", at=s.t_h,
    )


def check_score_on_every_tick(scenario: Scenario) -> None:
    """The scanner's score matches the corrupted share on every tick,
    the tick a restore lands included."""
    trace, _, _ = simulate(scenario)
    for s in trace:
        _check_score(s, scenario.config)


def check_every_tick(scenario: Scenario) -> None:
    """Everything this engine promises, on every tick of one scenario."""
    trace, log, summary = assert_replays_identically(simulate, scenario)
    cfg = scenario.config

    assert_tick_clock(trace, clock="t_h", duration=scenario.duration_h)
    assert_no_negatives(trace, clock="t_h", signed=SIGNED)
    assert_monotone(trace, COUNTERS, clock="t_h")
    assert_monotone(trace, LATCHES, clock="t_h")
    # The copy shelves and the gate the map draws (DCI-056).
    for s in trace:
        assert_shelves(s, cfg)
    # Vault copies are locked: with no copy crossing the gap the shelf holds
    # the same copies, one hour older.
    for a, b in zip(trace, trace[1:]):
        if not b.vault_copied:
            assert [(c.age_h + 1, c.intact) for c in a.vault_shelf] == [
                (c.age_h, c.intact) for c in b.vault_shelf
            ], f"t_h={b.t_h}: the vault changed with the gap shut"

    detection_on = cfg.detection or cfg.product == "cyberdetect"
    month_alarms = int(C("false_alarms_per_month_per_sensitivity") * cfg.sensitivity)
    transfer_h = cfg.estate_tb * 1000.0 / (cfg.restore_gbps * 3600.0)
    checks = int(
        C("zt_policy_checks") if cfg.architecture == "zerotrust"
        else C("perimeter_policy_checks")
    )

    was_recovered = False
    for s in trace:
        t = s.t_h
        # Data is conserved: every terabyte is clean or corrupted.
        assert_close(s.clean_tb + s.corrupted_tb, cfg.estate_tb, 0.0101,
                     "clean + corrupted vs the estate", at=t)
        # corrupted_tb is rounded to 0.01 TB = 10 GB; the radius to 0.1 GB.
        assert_close(s.blast_radius_gb, s.corrupted_tb * 1000.0, 5.06,
                     "blast radius vs corrupted data", at=t)
        assert s.peak_blast_gb >= s.blast_radius_gb, f"t_h={t}: peak below the present radius"
        # The score is the corrupted share. The one tick a restore lands is
        # left to test_score_tracks_corruption_on_the_recovery_tick (a known
        # finding); every other tick is checked here.
        if not (s.recovered and not was_recovered):
            _check_score(s, cfg)
        was_recovered = s.recovered

        # The backup ledger: copies held is policy arithmetic, and so is the
        # storage they take.
        held = min(cfg.retention_copies, t // cfg.backup_every_h)
        assert s.repo_copies_intact <= held, (
            f"t_h={t}: {s.repo_copies_intact} intact of {held} copies ever kept"
        )
        assert s.vault_copies_intact <= cfg.retention_copies
        if not cfg.vault:
            assert s.vault_copies_intact == 0, f"t_h={t}: a vault copy with no vault"
        storage = (
            held * cfg.change_gb_day / 1000.0 * cfg.backup_every_h / 24.0
            / cfg.dedupe_ratio + cfg.estate_tb / cfg.dedupe_ratio
        )
        assert_close(s.backup_storage_tb, storage, 0.0051, "backup storage ledger", at=t)
        # A repository reachable from production is corrupted with it.
        if s.incident_active and not s.contained:
            assert s.repo_copies_intact == 0, (
                f"t_h={t}: {s.repo_copies_intact} repository copies intact mid-spread"
            )
        assert s.last_clean_point_age_h <= t, f"t_h={t}: clean point older than the run"

        # Detection: the false-alarm bill is sensitivity times months.
        expected_alarms = (t // 720) * month_alarms if detection_on else 0
        assert s.false_alarms_cum == expected_alarms, (
            f"t_h={t}: {s.false_alarms_cum} false alarms, expected {expected_alarms}"
        )
        assert_close(
            s.investigation_hours_cum,
            expected_alarms * C("investigation_h_per_alarm"), 0.051,
            "investigation hours vs alarms", at=t,
        )
        if s.detected:
            assert detection_on, f"t_h={t}: detected with no detector"
        if cfg.response == "mdr":
            assert s.alerts_backlog == 0, f"t_h={t}: an MDR queue built a backlog"

        # Recovery: RTO is deciding plus moving bytes.
        assert_close(s.decision_hours, C("decision_hours"), 0.051, "decision hours", at=t)
        assert_close(s.transfer_hours, transfer_h, 0.051, "transfer hours", at=t)
        if not s.recovered:
            assert_close(s.rto_hours, C("decision_hours") + transfer_h, 0.051,
                         "RTO estimate vs decision + transfer", at=t)
        assert (s.restore_stage != "") == s.restoring, (
            f"t_h={t}: stage {s.restore_stage!r} with restoring={s.restoring}"
        )
        assert 0 <= s.restore_progress_pct <= 100
        if s.restore_stage == "deciding":
            assert s.restore_progress_pct == 0, f"t_h={t}: bytes moved while deciding"
        if not s.restoring:
            assert s.restore_progress_pct in (0, 100) or s.recovered or s.restore_failed
        assert not (s.recovered and s.restoring), f"t_h={t}: recovered and still restoring"
        assert s.rpo_realised_h >= 0 or s.rpo_realised_h == -1.0

        # Fort Zero.
        assert s.policy_checks_per_session == checks
        if cfg.product != "fortzero":
            assert s.reachable_assets == 0 and s.stale_grants == 0, (
                f"t_h={t}: access-graph numbers outside Fort Zero mode"
            )
        for region, load in s.region_load.items():
            assert 0 <= load <= 100, f"t_h={t}: region {region} at {load}"

    # The summary is the trace, summarised.
    last = trace[-1]
    assert summary.false_alarms == last.false_alarms_cum
    assert summary.failed_restores == last.failed_restores
    assert summary.recovery_succeeded == last.recovered
    assert summary.detection_latency_h == last.detection_latency_h
    assert summary.time_to_contain_h == last.time_to_contain_h
    assert summary.peak_reachable_assets == max(s.reachable_assets for s in trace)
    assert_close(summary.data_recovered_tb, cfg.estate_tb if last.recovered else 0.0,
                 0.051, "data recovered")
    if last.recovered:
        assert_close(summary.blast_radius_gb, max(s.blast_radius_gb for s in trace),
                     1e-9, "summary blast radius")
        assert summary.rpo_hours == last.rpo_realised_h
    else:
        assert summary.blast_radius_gb == last.blast_radius_gb
        assert summary.rpo_hours == last.last_clean_point_age_h
        assert summary.rto_hours == last.rto_hours
    assert all(0 <= e.t_h <= scenario.duration_h for e in log)

    # Restore order (DCI-090): the share back is a percentage that only
    # rises and is whole exactly when the estate is; and splitting the
    # estate changes no other number in the trace.
    if cfg.systems is None:
        assert all(s.recovered_weight_pct is None for s in trace)
    else:
        shares = [s.recovered_weight_pct for s in trace]
        assert all(0 <= x <= 100 for x in shares)
        assert all(a <= b for a, b in zip(shares, shares[1:])), "share back fell"
        for s in trace:
            if s.recovered:
                assert s.recovered_weight_pct == 100
            elif not s.restoring:
                assert s.recovered_weight_pct == 0 or s.failed_restores or s.restore_failed
        block = scenario.model_copy(update={
            "config": cfg.model_copy(update={"systems": None}),
        })
        block_trace, _, block_summary = simulate(block)
        drop = {"recovered_weight_pct"}
        assert [s.model_dump(exclude=drop) for s in trace] == [
            s.model_dump(exclude=drop) for s in block_trace
        ], "splitting the estate moved a number that is not the restore order's"
        assert summary == block_summary


def check_reach_is_within_the_estate(scenario: Scenario) -> None:
    """A compromised identity cannot reach more assets than exist."""
    trace, _, _ = simulate(scenario)
    for s in trace:
        assert s.reachable_assets <= scenario.config.assets, (
            f"t_h={s.t_h}: {s.reachable_assets} assets reachable "
            f"of {scenario.config.assets}"
        )


@property_settings()
@given(SCENARIOS)
def test_identities_hold_on_every_tick_of_every_generated_scenario(scenario):
    describe(scenario)
    check_every_tick(scenario)


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason=(
        "finding 2026-12-05: on the tick a restore completes the engine "
        "computes corruption_score before the recovery step zeroes "
        "corrupted_tb (engine.py, Detection runs ahead of Recovery), so that "
        "one state reports a score of up to 100 beside 0 TB corrupted. Saved "
        "as regressions/score-stale-on-recovery-tick.json. The engine is not "
        "this test's to change; remove the mark when the score is computed "
        "after recovery."
    ),
)
# Generate only: the shrunk example is saved as a fixture, and shrinking an
# 800-hour run again on every execution costs minutes.
# The saved fixture runs first as an explicit example, so the strict xfail
# fails on it every time instead of only when the search happens to find the
# defect again (it did not in the root run, and the mark then failed).
@settings(property_settings(), phases=(Phase.explicit, Phase.generate))
@known_failures(__file__, "score-every-tick", Scenario)
@given(RESTORES)
def test_score_tracks_corruption_on_the_recovery_tick(scenario):
    describe(scenario)
    check_score_on_every_tick(scenario)


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason=(
        "finding 2026-12-05: in zero-trust mode the reachable set is "
        "grants_per_user (+ stale grants) over segments, plus one, with no "
        "cap at the asset count (engine.py:365, the Fort Zero access graph): 10 "
        "assets with 10 grants per user reports 11 reachable. Saved as "
        "regressions/reach-exceeds-assets.json. The engine is not this "
        "test's to change; remove the mark when the count is capped."
    ),
)
# Generate only: the shrunk example is already saved as a fixture, and
# shrinking it again on every run costs most of a minute.
@settings(property_settings(), phases=(Phase.explicit, Phase.generate))
@known_failures(__file__, "reach-within-estate", Scenario)
@given(FORT_ZERO)
def test_reach_never_exceeds_the_asset_count(scenario):
    describe(scenario)
    check_reach_is_within_the_estate(scenario)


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


@pytest.mark.parametrize("payload", regression_params(__file__, "score-every-tick"))
def test_saved_score_regressions(payload):
    check_score_on_every_tick(Scenario.model_validate(payload))


@pytest.mark.parametrize("payload", regression_params(__file__, "reach-within-estate"))
def test_saved_reach_regressions(payload):
    check_reach_is_within_the_estate(Scenario.model_validate(payload))


@pytest.mark.parametrize("payload", regression_params(__file__, "accepted-runs"))
def test_saved_accepted_runs_regressions(payload):
    simulate(Scenario.model_validate(payload))
