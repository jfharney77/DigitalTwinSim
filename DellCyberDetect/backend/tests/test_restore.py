"""DCI-153: which snapshot to restore, as a probability.

The pinned numbers are checked against ``scripts/restore_tables.py``, an
independent re-computation (exact Poisson by recurrence, Simpson weights,
the monotone version as an explicit double sum).
"""

from __future__ import annotations

import importlib.util
import pathlib

import pytest
from fastapi.testclient import TestClient

import app.restore as restore_module
from app.anatomy import ANATOMY
from app.engine import simulate
from app.main import app as api
from app.restore import (
    AGES_AT_RESTORE_H,
    SLOW_START_COUNTS,
    bayes_factor,
    bisect_order,
    bisect_scans,
    compare_rules,
    count_threshold,
    min_fraction_for_power,
    naive_choice,
    onset_posterior,
    p_dirty,
    pois_tail,
    power,
    prior,
    ramp_counts,
    restore_advice,
    r_floor,
)
from app.scenarios import SLOW_START, simulate_scenario
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "scripts" / "restore_tables.py"


def _independent():
    spec = importlib.util.spec_from_file_location("restore_tables", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def tables():
    return _independent().tables(monotone=True)


# --- the spec's numbers, pinned -------------------------------------------------


def test_threshold_and_power():
    assert count_threshold() == 139
    assert pois_tail(139, 100) == pytest.approx(1.3e-4, rel=0.01)
    assert power(20) == pytest.approx(0.046, abs=0.001)
    assert power(200) > 0.9999
    assert min_fraction_for_power(0.9) == pytest.approx(5.5e-5, rel=0.01)


def test_bayes_factors():
    expected = {100: 0.175, 110: 0.32, 120: 0.87, 130: 5.0, 140: 71, 150: 2_326}
    for x, bf in expected.items():
        assert bayes_factor(x) == pytest.approx(bf, rel=0.01), x


def test_the_slow_start_posterior():
    assert SLOW_START_COUNTS == [100, 100, 100, 120, 298, 2_080, 19_898]
    post = onset_posterior(SLOW_START_COUNTS)
    assert post[3] == pytest.approx(0.461, abs=0.001)
    assert post[4] == pytest.approx(0.530, abs=0.001)
    assert sum(post[:3]) == pytest.approx(0.008, abs=0.0005)
    pd = p_dirty(post)
    assert [round(p, 4) for p in pd[:4]] == [0.0002, 0.0014, 0.0084, 0.4698]
    assert all(p > 0.999999 for p in pd[4:])


def test_the_restore_choice_and_break_even():
    pd = p_dirty(onset_posterior(SLOW_START_COUNTS))
    assert restore_advice(pd, 300)["snapshot"] == 3
    assert restore_advice(pd, 1_000)["snapshot"] == 3
    assert restore_advice(pd, 10_000)["snapshot"] == 2
    assert restore_advice(pd, 1_000)["break_even_r"] == pytest.approx(65, abs=0.5)
    assert naive_choice(SLOW_START_COUNTS) == 4


def test_the_first_night_sweep():
    got = {n: p_dirty(onset_posterior(ramp_counts(n)))[3] for n in (10, 20, 50, 100)}
    assert got[10] == pytest.approx(0.245, abs=0.001)
    assert got[20] == pytest.approx(0.47, abs=0.001)
    assert got[50] == pytest.approx(0.999, abs=0.001)
    assert got[100] > 0.9999
    for n in (10, 20, 50, 100):
        assert restore_advice(p_dirty(onset_posterior(ramp_counts(n))), 1_000)["snapshot"] == 3


def test_the_early_prior_moves_the_floor_and_the_choice():
    p3 = {}
    choice = {}
    for e in (0.0, 0.005, 0.02, 0.05):
        pd = p_dirty(onset_posterior(SLOW_START_COUNTS, prior(early=e)))
        p3[e] = pd[2]
        choice[e] = restore_advice(pd, 10_000)["snapshot"]
    assert [round(p3[e], 3) for e in p3] == [0.0, 0.002, 0.008, 0.023]
    assert [choice[e] for e in choice] == [3, 3, 2, 1]


def test_the_r_floor_is_refused():
    pd = p_dirty(onset_posterior(SLOW_START_COUNTS))
    assert r_floor() == AGES_AT_RESTORE_H[0] - AGES_AT_RESTORE_H[-1] == 180
    with pytest.raises(ValueError):
        restore_advice(pd, 100)


def test_bisection():
    assert bisect_order() == {"first": 4, "max_scans": 3, "scan_all": 7}
    for onset in [None, *range(1, 8)]:
        scans = bisect_scans(onset)
        assert len(scans) <= 3
        assert scans[0] == 4


def test_seeded_comparison():
    """The naive rule restores a dirty copy almost every time; the
    posterior rule never does (the spec's run: 95.5% and 0%)."""
    r = compare_rules(n=1_000)
    assert r["naive_dirty_share"] == pytest.approx(0.955, abs=0.03)
    assert r["posterior_dirty_share"] == 0.0
    assert r["posterior_mean_age_h"] > r["naive_mean_age_h"]


# --- properties -----------------------------------------------------------------


@pytest.mark.parametrize("first", [5, 20, 50, 500])
@pytest.mark.parametrize("version", ["independent", "monotone"])
def test_posterior_properties(first, version):
    counts = ramp_counts(first)
    post = onset_posterior(counts, version=version)
    assert sum(post) == pytest.approx(1.0, abs=1e-12)
    pd = p_dirty(post)
    assert all(b >= a - 1e-15 for a, b in zip(pd, pd[1:]))


@pytest.mark.parametrize("version", ["independent", "monotone"])
def test_a_clean_looking_copy_never_raises_an_earlier_copys_p_dirty(version):
    """Appending a clean-looking count (at the clean mean) to the history
    does not make any earlier copy more suspect."""
    base = [100, 100, 100, 120]
    k = len(base)
    pri = prior(k=k, first_dirty=4)
    before = p_dirty(onset_posterior(base, pri, version))
    # The shared onsets keep their prior; the new copy's onset gets a little
    # mass of its own, and the whole is renormalised.
    eps = 0.05
    pri2 = [p / (1 + eps) for p in [*pri[:k], eps, pri[k]]]
    after = p_dirty(onset_posterior([*base, 100], pri2, version))
    for r in range(k):
        assert after[r] <= before[r] + 1e-12, r


# --- against the independent script ------------------------------------------------


def test_every_pinned_number_matches_the_independent_script(tables):
    t = tables
    assert t["threshold"] == count_threshold()
    assert t["power_20"] == pytest.approx(power(20), rel=1e-6)
    for x, bf in t["bayes_factor"].items():
        assert bf == pytest.approx(bayes_factor(x), rel=1e-6)
    assert t["slow_counts"] == SLOW_START_COUNTS
    for a, b in zip(t["posterior"], onset_posterior(SLOW_START_COUNTS)):
        assert a == pytest.approx(b, abs=1e-6)
    pd = p_dirty(onset_posterior(SLOW_START_COUNTS))
    assert t["break_even_3_4"] == pytest.approx(restore_advice(pd, 1_000)["break_even_r"], rel=1e-4)
    for n, v in t["sweep"].items():
        assert v == pytest.approx(p_dirty(onset_posterior(ramp_counts(n)))[3], abs=1e-6)
    for e, v in t["early"].items():
        assert v == pytest.approx(p_dirty(onset_posterior(SLOW_START_COUNTS, prior(early=e)))[2], abs=1e-6)
    assert t["choice"] == {300: 3, 1000: 3, 10000: 2}


def test_the_monotone_version_matches_the_independent_double_sum(tables):
    t = tables
    mine = p_dirty(onset_posterior(SLOW_START_COUNTS, version="monotone"))
    for a, b in zip(t["monotone_p_dirty"], mine):
        assert a == pytest.approx(b, abs=5e-4)


def test_the_monotone_version_is_pinned():
    """Recorded difference: requiring ordered fractions raises P(3 dirty)
    to about 0.072 and moves the R = 1,000 advice to snapshot 2."""
    pd = p_dirty(onset_posterior(SLOW_START_COUNTS, version="monotone"))
    assert pd[2] == pytest.approx(0.072, abs=0.001)
    assert pd[3] == pytest.approx(0.793, abs=0.001)
    assert restore_advice(pd, 1_000)["snapshot"] == 2


def test_restore_module_is_pure():
    assert_engine_is_pure(restore_module)


# --- the slow-start scenario ----------------------------------------------------------


def test_slow_start_trace():
    trace = simulate_scenario(SLOW_START)
    assert_trace_invariants(
        trace,
        TraceProfile(
            phases=["clean", "intrusion", "encrypt", "blind", "inspect", "classify", "verdict", "recover", "restored"],
            anatomy=ANATOMY,
        ),
    )
    assert_deterministic(lambda: simulate_scenario(SLOW_START))
    base = simulate()
    assert [s.model_dump() for s in trace[:4]] == [s.model_dump() for s in base[:4]]
    verdict = next(s for s in trace if s.phase == "verdict")
    assert verdict.last_clean_snapshot == 3 == verdict.restore_advice.snapshot
    assert 0.4 <= verdict.p_dirty[3] <= 0.55
    assert verdict.restore_advice.naive_snapshot == 4


def test_slow_start_never_says_provably():
    from app.leveling import registry

    for s in simulate_scenario(SLOW_START)[4:]:
        for text in [s.description, *registry().get(s.description, {}).values()]:
            assert "provabl" not in text.lower().replace("'provably'", ""), s.step


def test_the_fixed_model_answers_are_unchanged():
    client = TestClient(api)
    body = client.get("/api/detect").json()
    assert "restore" not in body
    for s in body["trace"]:
        assert not {"flaggedFiles", "pDirty", "restoreAdvice"} & set(s)
    slow = client.get(f"/api/detect?scenario={SLOW_START}").json()
    assert slow["restore"]["threshold"] == 139
    assert slow["restore"]["naiveSnapshot"] == 4
    assert len(slow["restore"]["advice"]) == 32
