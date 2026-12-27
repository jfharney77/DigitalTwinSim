"""TI-063: the part counts read as failures and blast radii."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import reliability as rel
from app.engine import CF_RADIX, RADIX, simulate
from app.main import app
from twinkit.testing import assert_engine_is_pure

MTBFS = [(s, e) for s in rel.SWITCH_MTBF_CHOICES for e in rel.LINK_END_MTBF_CHOICES]


def _pair(**kwargs):
    return rel.design("a", "a", RADIX, **kwargs), rel.design("b", "b", CF_RADIX, **kwargs)


def test_counts_match_the_trace_at_the_full_build():
    last = simulate()[-1]
    two, three = _pair()
    assert last.endpoints_reachable == rel.ENDPOINTS == 131_072
    assert (two.tiers, two.switches, two.link_ends) == (
        last.tiers, last.switches_used, last.optics_used)
    assert (three.tiers, three.switches, three.link_ends) == (
        last.cf_tiers, last.cf_switches, last.cf_optics)


def test_every_endpoint_sits_behind_one_leaf():
    two, three = _pair()
    for d in (two, three):
        assert d.leaves * d.endpoints_per_leaf == rel.ENDPOINTS
    assert (two.endpoints_per_leaf, two.leaves) == (256, 512)
    assert (three.endpoints_per_leaf, three.leaves) == (128, 1024)


@pytest.mark.parametrize("switch_mtbf,end_mtbf", MTBFS)
def test_the_two_results_that_no_mtbf_moves(switch_mtbf, end_mtbf):
    two, three = _pair(mtbf_switch=switch_mtbf, mtbf_end=end_mtbf)
    assert two.stranded_endpoint_hours_per_year == pytest.approx(
        three.stranded_endpoint_hours_per_year)
    assert two.hours_per_switch_failure / three.hours_per_switch_failure == (
        pytest.approx(2_560 / 768))
    assert two.hours_per_link_end_failure / three.hours_per_link_end_failure == (
        pytest.approx(786_432 / 524_288))
    # Both bounds favour fewer parts, and the lower one counts fewer events.
    for a, b in ((two.interrupts_per_week, three.interrupts_per_week),
                 (two.cutting_interrupts_per_week, three.cutting_interrupts_per_week)):
        assert a < b
    for d in (two, three):
        assert d.cutting_interrupts_per_week < d.interrupts_per_week


def test_the_default_figures():
    two, three = _pair()
    assert round(two.hours_per_switch_failure) == 260
    assert round(three.hours_per_switch_failure) == 78
    assert round(two.hours_per_link_end_failure, 1) == 9.5
    assert round(three.hours_per_link_end_failure, 1) == 6.4
    assert round(two.interrupts_per_week, 1) == 18.3
    assert round(three.interrupts_per_week, 1) == 28.6
    assert round(two.cutting_interrupts_per_week, 1) == 9.2
    assert round(three.cutting_interrupts_per_week, 1) == 9.7
    assert round(two.stranded_endpoint_hours_per_year) == 22_964
    assert two.top_switches == 256


def test_the_route_labels_the_rates_and_leaves_the_trace_alone():
    client = TestClient(app)
    body = client.get("/api/reliability").json()
    assert [d["switches"] for d in body["designs"]] == [768, 2560]
    assert "estimates" in body["assumptions"][0]
    assert body["highlightRegions"] == ["leaf-l1", "pod-p1"]
    assert client.get("/api/reliability?level=1").json()["finding"] != body["finding"]
    assert "reliability" not in client.get("/api/fabric").json()


def test_the_module_is_pure():
    assert_engine_is_pure(rel)
