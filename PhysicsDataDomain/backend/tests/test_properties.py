"""Property-based tests (future_enhancements/38): the identities in
``test_engine.py`` hold on a few authored scenarios; here Hypothesis writes
the scenarios and the same identities are asserted on every day of each.

The strategies come from the ``Scenario`` model's own bounds
(``twinkit.proptest``). Every dataset and schedule field is bounded in the
model, so nothing needs a stated domain; an event's ``value`` has no bounds,
so ``ACTIONS`` gives each action the range of the field it sets.
``test_anything_the_model_accepts_runs`` drops that and draws whatever the
model lets through.

Reproducible by construction: the profile is derandomised and keeps no
example database. A failure worth keeping goes in ``tests/regressions/``.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from hypothesis import given
from hypothesis import strategies as st

from app.anatomy import ANATOMY
from app.constants import APPLIANCES, value as C
from app.engine import simulate
from app.index_model import bloom_fpr
from app.main import app
from app.models import Dataset, Scenario, SimEvent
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
    like,
    property_settings,
    regression_params,
    scenarios,
)

# Days. Long enough for a retention window to fill, cleaning to start and a
# store to fill; the model allows 730.
MAX_TICKS = 200

# Every configuration field is bounded in the model.
DOMAIN: dict = {}

# What each event sets, and so what range its payload has.
ACTIONS = {
    "set-change-rate": {"value": like(Dataset, "daily_change_pct")},
    "set-entropy": {"value": like(Dataset, "entropy_pct")},
    "enable-host-encryption": {},
    "disable-host-encryption": {},
    # Percent of the dataset newly encrypted per day.
    # The top of the range is drawn on purpose: an
    # attack that takes the whole estate in a day is the edge nobody authors.
    "ransomware-start": {"value": st.one_of(st.floats(0, 100), st.just(100.0))},
    "ransomware-stop": {},
    # TBu to add; past any tier's ceiling on purpose, so refusals are drawn.
    "add-licence": {"value": st.floats(0, 300)},
    # Lead time in days, zero (already on the dock) included.
    "add-shelf": {"value": st.floats(0, 60)},
}

SCENARIOS = scenarios(
    Scenario, duration="duration_days", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_day", actions=ACTIONS, overrides=DOMAIN,
)
ANYTHING = scenarios(
    Scenario, duration="duration_days", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_day", wild=True,
)
INVALID = invalid_payloads(Scenario, SCENARIOS)

REGION_IDS = {r.id for r in ANATOMY.regions}

# Rounding of the reported figures: TB to 3 places, novel and reclaimed TB to
# 4, percentages to 2 (entropy and pressure to 1).
TB = 0.0005
TB4 = 0.00005


def check_every_tick(scenario: Scenario) -> None:
    """Everything this engine promises, on every day of one scenario."""
    trace, log, summary = assert_replays_identically(simulate, scenario)
    appliance = APPLIANCES[scenario.appliance]
    full = scenario.dataset.full_tb
    retention = scenario.schedule.retention_days
    ovh = 1.0 + C("metadata_overhead_fraction")
    base_entropy = scenario.dataset.entropy_pct

    assert_tick_clock(trace, clock="day", duration=scenario.duration_days)
    # capacity_trend_tb is a straight line projected from the days before a
    # disturbance; where cleaning was shrinking the store it slopes down and
    # can cross zero. Everything else is an amount, a rate or a share.
    assert_no_negatives(trace, clock="day", signed=["capacity_trend_tb"])
    # Generations accrue and stay; ciphertext at rest is never decrypted.
    assert_monotone(
        trace, ["generations_retained", "logical_tb", "encrypted_fraction_pct"],
        clock="day",
    )

    assert trace[0].physical_tb == 0 and trace[0].logical_tb == 0, "day 0 is the empty store"
    noticed = False
    stored = 0.0
    for prev, s in zip([None, *trace], trace):
        day = s.day
        # THE identity, capacity conservation: physical(t) = physical(t-1) +
        # (novel - reclaimed) x (1 + metadata overhead).
        if prev is not None:
            assert_close(
                s.physical_tb,
                prev.physical_tb + (s.todays_novel_physical_tb - s.gc_reclaimed_tb) * ovh,
                2 * TB + 2 * TB4 * ovh + 1e-9,
                "physical vs yesterday + (novel - reclaimed) x overhead", at=f"day {day}",
            )
        # The same ledger from day zero: what is stored is everything that
        # ever came in minus everything cleaning took out.
        stored += s.todays_novel_physical_tb - s.gc_reclaimed_tb
        assert_close(
            s.physical_tb, stored * ovh, TB + (day + 1) * 2 * TB4 * ovh + 1e-9,
            "physical vs cumulative novel - reclaimed", at=f"day {day}",
        )

        # Logical is generational: every retained backup counts as a full.
        assert s.generations_retained == min(day, retention), f"day {day}"
        assert_close(s.logical_tb, s.generations_retained * full, TB + 1e-9,
                     "logical vs generations x full", at=f"day {day}")
        assert_close(s.todays_logical_tb, full if day >= 1 else 0.0, TB + 1e-9,
                     "today's logical vs one full", at=f"day {day}")

        # The ratio is the ledger's quotient, never an input.
        if s.physical_tb > 0:
            # Both sides of the quotient are rounded to 0.001 TB, which for a
            # very small dataset is a large share of the figure, so the bound
            # is the exact interval the rounding allows, not a linearisation.
            low = max(s.logical_tb - TB, 0.0) / (s.physical_tb + TB)
            high = (
                (s.logical_tb + TB) / (s.physical_tb - TB)
                if s.physical_tb > TB else float("inf")
            )
            assert low - 0.00501 <= s.dedupe_ratio <= high + 0.00501, (
                f"day {day}: dedupe ratio {s.dedupe_ratio} is not logical / physical "
                f"({s.logical_tb} / {s.physical_tb}, between {low} and {high})"
            )
        # Full is measured against the licence where there is one.
        usable = s.licensed_tbu if s.licensed_tbu is not None else appliance.usable_tb
        assert_close(
            s.capacity_used_pct, 100.0 * s.physical_tb / usable,
            0.005 + 100.0 * TB / usable + 1e-9,
            "capacity used vs physical / usable", at=f"day {day}",
        )
        if appliance.tiers:
            ceilings = [t.active_tbu for t in appliance.tiers]
            assert s.installed_ceiling_tbu in ceilings, f"day {day}"
            assert appliance.min_licence_tbu <= s.licensed_tbu <= s.installed_ceiling_tbu, (
                f"day {day}: licence {s.licensed_tbu} outside "
                f"[{appliance.min_licence_tbu}, {s.installed_ceiling_tbu}]"
            )
            assert s.licensed_tbu % appliance.licence_step_tbu == 0, f"day {day}"
            assert_close(s.ceiling_used_pct, 100.0 * s.physical_tb / s.installed_ceiling_tbu,
                         0.005 + 100.0 * TB / s.installed_ceiling_tbu + 1e-9,
                         "ceiling used vs physical / ceiling", at=f"day {day}")
            if prev is not None:
                assert s.licensed_tbu >= prev.licensed_tbu, f"day {day}: licence fell"
                assert s.installed_ceiling_tbu >= prev.installed_ceiling_tbu, f"day {day}"
        else:
            assert s.licensed_tbu is None and s.installed_ceiling_tbu is None
            assert s.ceiling_used_pct is None

        # Cleaning cannot run before a generation has aged out.
        if day <= retention:
            assert s.gc_reclaimed_tb == 0, f"day {day}: cleaning ran inside retention"

        # Shares and the alarm.
        assert 0 <= s.encrypted_fraction_pct <= 100, f"day {day}: {s.encrypted_fraction_pct}% encrypted"
        assert 0 <= s.stream_entropy_pct <= 100, f"day {day}: entropy {s.stream_entropy_pct}%"
        threshold = min(base_entropy + C("entropy_alarm_delta"), C("entropy_alarm_floor_pct"))
        if day == 0:
            assert not s.entropy_alarm, "the alarm fired on the empty store"
        elif s.entropy_alarm:
            assert s.stream_entropy_pct >= threshold - 0.051, f"day {day}: alarm below threshold"
        else:
            assert s.stream_entropy_pct <= threshold + 0.051, f"day {day}: no alarm above threshold"
        if s.host_encrypted and day >= 1:
            assert s.stream_entropy_pct == C("encrypted_entropy_pct"), f"day {day}"
            # Fresh session keys: the whole backup is novel ciphertext.
            assert_close(s.todays_novel_physical_tb, full, TB4 + 1e-9,
                         "novel vs a full under host encryption", at=f"day {day}")

        # Today's stream narrows at each stage and never widens (DCI-051).
        assert s.todays_novel_physical_tb <= s.todays_unique_logical_tb + 2 * TB4, (
            f"day {day}: {s.todays_novel_physical_tb} TB stored from "
            f"{s.todays_unique_logical_tb} TB of unmatched data"
        )
        assert s.todays_unique_logical_tb <= s.todays_logical_tb + TB + TB4, f"day {day}"
        assert s.todays_stranded_tb <= (prev.physical_tb if prev else 0.0) / ovh + TB, (
            f"day {day}: stranded more than the store held"
        )
        if s.host_encrypted and day >= 1:
            assert_close(s.todays_unique_logical_tb, full, TB4 + 1e-9,
                         "unique vs a full under host encryption", at=f"day {day}")

        # The fingerprint index (DCI-053). Unique chunks are counted in logical
        # bytes, so they lie between the stored bytes and the stored bytes at
        # the best local compression.
        chunk = C("avg_chunk_kb") * 1024.0
        data_tb = s.physical_tb / ovh
        low_m = (data_tb - TB) * 1e12 / chunk / 1e6 - 0.06
        high_m = (data_tb + TB) * C("lz_max_ratio") * 1e12 / chunk / 1e6 + 0.06
        assert low_m <= s.unique_chunks_m <= high_m, (
            f"day {day}: {s.unique_chunks_m} M chunks outside [{low_m}, {high_m}]"
        )
        assert_close(s.index_gb, s.unique_chunks_m * C("index_entry_bytes") / 1e3,
                     0.005 + 0.05 * C("index_entry_bytes") / 1e3 + 1e-9,
                     "index size vs chunks x descriptor", at=f"day {day}")
        assert 0 <= s.chain_depth <= max(0, day - 1), f"day {day}: chain depth {s.chain_depth}"
        if prev is not None:
            assert s.chain_depth in (0, prev.chain_depth + 1), f"day {day}"
        # One cache load per region at the very worst; a rate, never above one.
        region = C("change_region_kib") * 1024.0 / chunk
        assert 0 <= s.lpc_miss_rate <= 1.0 / region + 1e-6, f"day {day}: m = {s.lpc_miss_rate}"
        assert 0 <= s.filter_fpr <= 1.0, f"day {day}"
        if day >= 1:
            assert_close(s.filter_fpr,
                         bloom_fpr(s.filter_bits_per_chunk, C("summary_vector_hashes")),
                         0.002 + 0.02 * s.filter_fpr,
                         "false positives vs bits per chunk", at=f"day {day}")
        assert s.io_per_chunk <= max(s.filter_fpr, 2 * s.lpc_miss_rate) + 2e-6, f"day {day}"

        # Ingest is the lowest ceiling that exists today, and names it.
        if day == 0:
            assert s.ingest_limit == "idle" and s.logical_ingest_gbps == 0
            assert s.backup_window_hours == 0
        else:
            ceilings = {"cpu": s.cpu_ceiling_gbps}
            if s.disk_ceiling_gbps is not None:
                ceilings["disk"] = s.disk_ceiling_gbps
            if s.write_ceiling_gbps is not None:
                ceilings["write"] = s.write_ceiling_gbps
            lowest = min(ceilings.values())
            assert_close(s.logical_ingest_gbps, lowest, 0.00051,
                         "logical ingest vs the lowest ceiling", at=f"day {day}")
            assert_close(ceilings[s.ingest_limit], lowest, 0.00051,
                         "the named ceiling is the lowest", at=f"day {day}")
            assert s.cpu_ceiling_gbps == round(appliance.boost_max_tb_per_hr / 3.6, 3)
            if s.logical_ingest_gbps > 0.01:
                window = full * 1000.0 / (s.logical_ingest_gbps * 3600.0)
                assert_close(s.backup_window_hours, window,
                             0.001 + window * 0.0006 / s.logical_ingest_gbps,
                             "ingest time vs a full / logical ingest", at=f"day {day}")
            # What is written can never outrun what arrives.
            assert s.ingest_gbps <= s.logical_ingest_gbps + 0.001, f"day {day}"

        # Once the capacity watch has noticed, it stays noticed.
        assert s.capacity_noticed or not noticed, f"day {day}: the capacity notice was withdrawn"
        noticed = s.capacity_noticed

        assert set(s.region_load) == REGION_IDS, f"day {day}"
        assert all(0.0 <= v <= 1.0 for v in s.region_load.values()), f"day {day}"

    # The summary is the trace, summarised.
    last = trace[-1]
    assert summary.final_ratio == last.dedupe_ratio
    assert summary.final_logical_tb == last.logical_tb
    assert summary.final_physical_tb == last.physical_tb
    assert summary.final_capacity_used_pct == last.capacity_used_pct
    assert summary.peak_stream_entropy_pct == max(s.stream_entropy_pct for s in trace)
    first = lambda pred: next((s.day for s in trace if pred(s)), -1)  # noqa: E731
    assert summary.alarm_day == first(lambda s: s.entropy_alarm)
    assert summary.capacity_notice_day == first(lambda s: s.capacity_noticed)
    full_day = summary.capacity_full_day
    if full_day == -1:
        assert all(s.capacity_used_pct <= 100.0 for s in trace)
    else:
        assert trace[full_day].capacity_used_pct >= 100.0
        assert all(s.capacity_used_pct <= 100.0 for s in trace[:full_day])
    assert all(0 <= e.day <= scenario.duration_days for e in log)


def check_novel_never_exceeds_logical(scenario: Scenario) -> None:
    """A mass bound on the day's stream: a store cannot receive more novel
    bytes than the backup that carried them (local compression is >= 1x and
    ciphertext is 1x)."""
    trace, _, _ = simulate(scenario)
    for s in trace:
        assert s.todays_novel_physical_tb <= s.todays_logical_tb + TB + TB4, (
            f"day {s.day}: {s.todays_novel_physical_tb} TB novel from a "
            f"{s.todays_logical_tb} TB backup"
        )


@property_settings()
@given(SCENARIOS)
def test_identities_hold_on_every_tick_of_every_generated_scenario(scenario):
    describe(scenario)
    check_every_tick(scenario)


# This was a strict xfail until 2026-12-05: churn and ransomware were both
# charged against the same clean data on one day. The engine now takes churn
# only from the data ransomware left clean (engine.py, the incremental branch),
# and the saved counter-example in regressions/ passes.
@property_settings()
@given(SCENARIOS)
def test_todays_novel_bytes_never_exceed_todays_backup(scenario):
    describe(scenario)
    check_novel_never_exceeds_logical(scenario)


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


@pytest.mark.parametrize("payload", regression_params(__file__, "novel-within-logical"))
def test_saved_novel_within_logical_regressions(payload):
    check_novel_never_exceeds_logical(Scenario.model_validate(payload))


@pytest.mark.parametrize("payload", regression_params(__file__, "accepted-runs"))
def test_saved_accepted_runs_regressions(payload):
    simulate(Scenario.model_validate(payload))
