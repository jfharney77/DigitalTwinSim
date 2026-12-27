"""TI-051: what a canary group can catch."""

from __future__ import annotations

import itertools

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import canary as cn
from app.main import app
from app.usecases import USE_CASES


def test_module_is_pure():
    assert_engine_is_pure(cn)


def test_every_value_matches_enumeration_on_a_fleet_of_eight():
    """Every placement-by-canary case of N = 8, counted one at a time."""
    n_fleet = 8
    for k in range(1, 9):
        for size in range(1, 9):
            canaries = list(itertools.combinations(range(n_fleet), size))
            held = [sum(1 for i in c if i < k) for c in canaries]
            contains = sum(m > 0 for m in held) / len(canaries)
            assert cn.contains_probability(n_fleet, k, size) == pytest.approx(contains)
            for s in (0.0, 0.3, 1.0):
                # Independent onsets: enumerate which canary members show.
                independent = sum(1 - (1 - s) ** m for m in held) / len(canaries)
                assert cn.independent_detection(n_fleet, k, size, s) == pytest.approx(independent)
                # Correlated onset: a miss either holds none or did not show.
                weights = [1.0 if m == 0 else 1 - s for m in held]
                left = sum(w * (k - m) for w, m in zip(weights, held))
                expected = left / sum(weights) if sum(weights) else 0.0
                assert cn.affected_exposed_if_missed(n_fleet, k, size, s) == pytest.approx(expected)


def test_the_specs_figures():
    got = [round(100 * cn.contains_probability(48, 3, n)) for n in (2, 4, 8, 14)]
    assert got == [12, 23, 43, 65]
    # Weeks to show against a one-hour check: it almost always passes.
    assert cn.shows_probability(1 / 24, 21) < 0.003


def test_whole_fleet_and_a_long_soak_is_certain():
    assert cn.build(size=48, soak_days=90, mean_days_to_show=1).detection == pytest.approx(1.0)
    assert cn.build(size=48, mean_days_to_show=0, soak_days=0).detection == 1.0


def test_detection_never_falls_as_size_or_soak_grows():
    for k in (1, 3, 20, 48):
        sizes = [cn.build(affected=k, size=n).detection for n in range(1, 49)]
        assert all(b >= a - 1e-12 for a, b in zip(sizes, sizes[1:]))
    soaks = [cn.build(soak_days=d).detection for d in (0, 1 / 24, 1, 7, 30, 90)]
    assert all(b >= a for a, b in zip(soaks, soaks[1:]))


def test_independent_onsets_never_lower_detection():
    for size in (1, 2, 8, 48):
        for k in (1, 3, 12):
            c = cn.build(size=size, affected=k)
            assert c.detection_independent >= c.detection - 1e-12


def test_one_per_variant_catches_a_variant_bound_defect():
    for variants in range(2, 9):
        for draw in (1, 2, 3):
            c = cn.build(variants=variants, draw=draw, mean_days_to_show=0)
            pick = [x for x in c.cells if x.in_variant_canary]
            assert len(pick) == variants
            assert sorted(x.variant for x in pick) == list(range(variants))
            assert all(x.affected == (x.variant == 0) for x in c.cells)
            assert c.by_variant.stratified_detection == 1.0
            assert c.by_variant.random_detection < 1.0


def test_too_few_servers_for_the_variants():
    c = cn.build(fleet=8, affected=7, size=1, variants=3)
    assert c.by_variant is None
    assert all(x.variant is None and not x.in_variant_canary for x in c.cells)


def test_the_example_draw_holds_what_it_says():
    for draw in range(1, 20):
        c = cn.build(draw=draw, size=5)
        assert len(c.cells) == 48
        assert sum(x.affected for x in c.cells) == 3
        assert sum(x.in_canary for x in c.cells) == 5
    assert cn.build(draw=4) == cn.build(draw=4)


def test_endpoints_agree_and_refuse_impossible_inputs():
    client = TestClient(app)
    got = client.get("/api/canary").json()
    assert got == client.post("/api/canary", json={}).json()
    assert got["serversAfterCanary"] == 46 and got["daysAdded"] == 1
    other = client.get("/api/canary?fleet=8&affected=2&size=8&soakDays=90&meanDaysToShow=0")
    assert other.json()["detection"] == 1.0
    assert client.get("/api/canary?fleet=8&affected=9").status_code == 422
    assert client.post("/api/canary", json={"fleet": 8, "size": 9}).status_code == 422
    assert client.get("/api/canary?level=1").json()["soakNote"] != got["soakNote"]


def test_the_use_case_no_longer_overstates_the_canary():
    urgent = next(u for u in USE_CASES if u.id == "urgent-fix")
    stats = {s.label: s.value for s in urgent.outcomes}
    assert stats["Fleet exposure to a bad package"] == "Limited to the canary for faults the canary shows"
