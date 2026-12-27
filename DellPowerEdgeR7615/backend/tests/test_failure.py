"""The dimm-fails trace (TI-108): the population rule and what follows from it."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import failure
from app.anatomy import ANATOMY
from app.failure import FAILED, SCENARIO_ID, simulate_dimm_fails
from app.leveling import LEVELS, leveled
from app.main import app as api
from app.rules import BYTES_PER_TRANSFER, MEMORY_RULE_BY_ID, allowed_counts, evaluate_population
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants

client = TestClient(api)
PHASES = ["all-twelve", "dimm-errors", "mapped-out", "run-or-pull", "remove-failed", "restored"]


def test_trace_invariants():
    assert_trace_invariants(simulate_dimm_fails(), TraceProfile(phases=PHASES, anatomy=ANATOMY))


def test_deterministic_and_pure():
    assert_deterministic(simulate_dimm_fails)
    assert_engine_is_pure(failure)


def test_every_count_to_twelve_is_allowed_and_only_twelve_is_balanced():
    assert allowed_counts() == tuple(range(1, 13))
    for n in allowed_counts():
        p = evaluate_population(n, 64)
        assert p.allowed and p.memory_gb == 64 * n
        assert p.balanced == (n == 12) == (p.peak_bandwidth_gbs is not None) == (not p.flag)


@pytest.mark.parametrize("count,gb", [(13, 64), (-1, 64), (12, 48)])
def test_unknown_populations_are_refused(count, gb):
    with pytest.raises(KeyError):
        evaluate_population(count, gb)


def test_every_population_is_allowed_or_flagged_with_dells_sentence():
    for s in simulate_dimm_fails():
        p = evaluate_population(s.channels_populated, 64)
        assert p.allowed
        assert s.rule_text == ("" if p.balanced else MEMORY_RULE_BY_ID["unbalanced-performance-loss"].text)


def test_bandwidth_is_channels_times_speed_or_not_published():
    for s in simulate_dimm_fails():
        if s.channels_populated == 12:
            assert s.peak_bandwidth_gbs == s.channels_populated * s.dimm_run_mts * BYTES_PER_TRANSFER / 1000
        else:
            assert s.peak_bandwidth_gbs is None


def test_healthy_removed_is_the_allowed_count_shortfall_minus_one():
    shortfall = 12 - max(n for n in allowed_counts() if n < 12)
    assert simulate_dimm_fails()[-2].healthy_removed == shortfall - 1 == 0
    assert all(s.healthy_removed == 0 for s in simulate_dimm_fails())


def test_capacity_and_channels_walk():
    t = simulate_dimm_fails()
    assert [s.memory_gb for s in t] == [768, 768, 704, 704, 704, 768]
    assert [s.channels_populated for s in t] == [12, 12, 11, 11, 11, 12]
    assert [s.dimms_fitted for s in t] == [12, 12, 12, 12, 11, 12]
    assert [s.failed_dimm for s in t] == ["", FAILED, FAILED, FAILED, FAILED, ""]


def test_the_last_step_equals_the_first():
    first, last = simulate_dimm_fails()[0], simulate_dimm_fails()[-1]
    assert (first.memory_gb, first.peak_bandwidth_gbs) == (last.memory_gb, last.peak_bandwidth_gbs) == (768, 460.8)


def test_routes():
    default = client.get("/api/assemble").json()
    assert client.get("/api/assemble?scenario=label-and-gpus").json() == default
    assert "scenario" not in default
    r = client.get(f"/api/assemble?scenario={SCENARIO_ID}").json()
    assert r["scenario"]["id"] == SCENARIO_ID and r["trace"][2]["peakBandwidthGbs"] is None
    assert [s["id"] for s in client.get("/api/scenarios").json()] == ["label-and-gpus", SCENARIO_ID]
    assert client.get("/api/assemble?scenario=nope").status_code == 404


def test_every_step_reads_differently_at_all_five_levels():
    by_level = [leveled(simulate_dimm_fails()[i], lv).description for i in range(6) for lv in LEVELS]
    assert len(set(by_level)) == 30
