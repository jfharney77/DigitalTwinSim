"""DCI-144: holdover when the sled loses its time source.

The five-row table and the two backwards-read ratings are pinned; the two
timing-loss scenarios are checked for the shared trace invariants, for
sharing the bring-up's steps byte-for-byte, and for the claims they make.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.holdover as holdover_module
import app.scenarios as scenarios_module
from app.anatomy import ANATOMY
from app.engine import simulate, unsynced_sectors
from app.holdover import (
    CASES,
    OCXO,
    OSCILLATORS,
    RATED_HOLDOVER_HOURS,
    RATING_SOURCE,
    TCXO,
    TDD_BUDGET_S,
    X0_S,
    holdover_s,
    rating_reads,
    table,
    time_error_s,
)
from app.main import app as api
from app.scenarios import (
    BASELINE,
    SCENARIO_IDS,
    TIMING_LOSS,
    TIMING_LOSS_TCXO,
    simulate_scenario,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

BRINGUP = ["off", "power", "boot", "timing", "fronthaul", "layer1", "onair"]
PROFILES = {
    TIMING_LOSS: TraceProfile(
        phases=[*BRINGUP, "ptp-lost", "synce-lost", "restored"], anatomy=ANATOMY
    ),
    TIMING_LOSS_TCXO: TraceProfile(
        phases=[*BRINGUP, "ptp-lost", "synce-lost", "muted", "restored"],
        anatomy=ANATOMY,
    ),
}

#: DCI-144's table, hours.
SPEC_HOURS = {
    "ocxo-both-lost": 13.7,
    "ocxo-warming": 12.1,
    "ocxo-synce-kept": 333.0,
    "tcxo-both-lost": 20 / 60,
    "tcxo-swing": 10 / 60,
}

client = TestClient(api)


# --- the closed form ---------------------------------------------------------


def test_the_five_table_rows_reproduce_within_one_percent():
    rows = {r["id"]: r for r in table()}
    assert list(rows) == list(SPEC_HOURS)
    for rid, hours in SPEC_HOURS.items():
        assert rows[rid]["holdover_hours"] == pytest.approx(hours, rel=0.01), rid


def test_the_rows_to_a_tenth_of_an_hour():
    rows = {r["id"]: round(r["holdover_hours"], 1) for r in table()}
    assert rows == {
        "ocxo-both-lost": 13.7,
        "ocxo-warming": 12.1,
        "ocxo-synce-kept": 333.3,
        "tcxo-both-lost": 0.3,
        "tcxo-swing": 0.2,
    }


def test_the_closed_form_lands_on_the_budget():
    """time_error_s at holdover_s is the budget, for every case."""
    for c in CASES:
        t = holdover_s(TDD_BUDGET_S, X0_S, c.oscillator, c.delta_t_c, c.synce_kept)
        x = time_error_s(t, X0_S, c.oscillator, c.delta_t_c, c.synce_kept)
        assert x == pytest.approx(TDD_BUDGET_S, rel=1e-9), c.id


def test_no_margin_means_no_holdover():
    assert holdover_s(TDD_BUDGET_S, TDD_BUDGET_S, OCXO) == 0.0


def test_the_ratings_read_backwards():
    """A 4 h rating implies a residual offset under ~7.9e-11 and an 8 h
    rating under ~3.3e-11, on the OCXO's estimated aging."""
    reads = {r["rating_hours"]: r["max_residual_offset"] for r in rating_reads()}
    assert reads[4] == pytest.approx(7.9e-11, rel=0.01)
    assert reads[8] == pytest.approx(3.3e-11, rel=0.01)
    assert tuple(reads) == RATED_HOLDOVER_HOURS
    assert "ServNet" in RATING_SOURCE and "4- or 8-hour" in RATING_SOURCE


def test_the_lessons_order_hold():
    """SyncE kept beats the best oscillator alone, which beats the plain
    crystal; warming shortens both."""
    h = {r["id"]: r["holdover_s"] for r in table()}
    assert h["ocxo-synce-kept"] > h["ocxo-both-lost"] > h["ocxo-warming"]
    assert h["ocxo-warming"] > h["tcxo-both-lost"] > h["tcxo-swing"]


def test_every_oscillator_constant_is_a_labelled_estimate_with_a_range():
    for osc in OSCILLATORS.values():
        assert osc.source == "estimate"
        for value, (lo, hi) in [
            (osc.y0, osc.y0_range),
            (osc.aging_per_day, osc.aging_range),
            (osc.temp_coeff_per_c, osc.temp_coeff_range),
        ]:
            assert lo <= value <= hi, osc.name
    lo, hi = holdover_module.X0_RANGE_S
    assert lo <= X0_S <= hi
    lo, hi = holdover_module.SYNCE_RESIDUAL_RANGE
    assert lo <= holdover_module.SYNCE_RESIDUAL <= hi


def test_holdover_module_is_pure():
    assert_engine_is_pure(holdover_module)
    assert_engine_is_pure(scenarios_module)


# --- the scenarios -----------------------------------------------------------


@pytest.mark.parametrize("sid", [TIMING_LOSS, TIMING_LOSS_TCXO])
def test_scenario_trace_invariants(sid):
    assert_trace_invariants(simulate_scenario(sid), PROFILES[sid])
    assert_deterministic(lambda: simulate_scenario(sid))


@pytest.mark.parametrize("sid", [TIMING_LOSS, TIMING_LOSS_TCXO])
def test_the_bringup_is_the_scenarios_prefix(sid):
    base = simulate()
    trace = simulate_scenario(sid)
    assert [s.model_dump() for s in trace[: len(base)]] == [s.model_dump() for s in base]


def test_the_baseline_answer_has_no_scenario_fields():
    """The bring-up serializes as it did before DCI-144: none of the new
    keys appear, with or without ?scenario=baseline."""
    a = client.get("/api/cellsite").json()
    b = client.get("/api/cellsite?scenario=baseline").json()
    assert a == b
    assert "scenario" not in a
    for s in a["trace"]:
        assert not {"timeErrorNs", "holdoverLeftS", "inHoldover", "oscillator"} & set(s)


@pytest.mark.parametrize("sid", [TIMING_LOSS, TIMING_LOSS_TCXO])
def test_holdover_fields_move_the_right_way(sid):
    """In holdover the time error never falls and holdover-left never
    rises; nothing transmits outside the budget on any step."""
    trace = simulate_scenario(sid)
    held = [s for s in trace if s.in_holdover]
    assert len(held) >= 4
    for a, b in zip(held, held[1:]):
        assert b.time_error_ns >= a.time_error_ns, b.step
        assert b.holdover_left_s <= a.holdover_left_s, b.step
    for s in trace:
        assert s.unsynced_sectors == 0, s.step
        if s.time_error_ns is not None and s.sectors_on_air:
            assert s.time_error_ns < TDD_BUDGET_S * 1e9, s.step


def test_with_the_module_the_sectors_stay_on_air_through_the_outage():
    trace = simulate_scenario(TIMING_LOSS)
    outage = trace[len(simulate()):]
    assert all(s.sectors_on_air == 3 for s in outage)
    assert any(s.phase == "ptp-lost" and s.frequency_locked for s in outage)
    assert any(s.phase == "synce-lost" and not s.frequency_locked for s in outage)
    assert all(s.oscillator == OCXO.name for s in outage)


def test_without_the_module_the_carriers_mute_at_the_budget():
    trace = simulate_scenario(TIMING_LOSS_TCXO)
    muted = next(s for s in trace if s.phase == "muted")
    before = trace[muted.step - 1]
    assert before.sectors_on_air == 3 and muted.sectors_on_air == 0
    assert muted.time_error_ns == pytest.approx(TDD_BUDGET_S * 1e9, abs=0.1)
    assert muted.holdover_left_s == 0
    synce_lost = next(s for s in trace if s.phase == "synce-lost")
    minutes = (muted.elapsed_seconds - synce_lost.elapsed_seconds) / 60
    assert 18 <= minutes <= 22
    assert muted.oscillator == TCXO.name
    assert trace[-1].phase == "restored" and trace[-1].sectors_on_air == 3


def test_synce_hours_are_the_same_on_either_crystal():
    """Lesson 2: while SyncE arrives the oscillator does not matter."""
    a = simulate_scenario(TIMING_LOSS)
    b = simulate_scenario(TIMING_LOSS_TCXO)
    for x, y in zip(a, b):
        if x.phase == "ptp-lost":
            assert (x.time_error_ns, x.holdover_left_s) == (y.time_error_ns, y.holdover_left_s)


def test_unsynced_sectors_counts_out_of_budget_transmission():
    assert unsynced_sectors(3, False) == 3
    assert unsynced_sectors(3, False, within_budget=True) == 0
    assert unsynced_sectors(3, True) == 0


def test_scenario_endpoints():
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == SCENARIO_IDS == [BASELINE, TIMING_LOSS, TIMING_LOSS_TCXO]
    body = client.get(f"/api/cellsite?scenario={TIMING_LOSS}").json()
    assert body["scenario"] == TIMING_LOSS
    assert "timeErrorNs" in body["trace"][-1]
    assert client.get("/api/cellsite?scenario=nope").status_code == 404
    h = client.get("/api/holdover").json()
    assert h["budgetNs"] == pytest.approx(1500)
    assert len(h["rows"]) == 5 and len(h["ratingReads"]) == 2
    for level in (1, 3, 5):
        assert client.get(f"/api/cellsite?scenario={TIMING_LOSS_TCXO}&level={level}").status_code == 200
