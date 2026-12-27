"""TI-036: the fronthaul delay budget bounds where the sled can sit."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import reach
from app.engine import SITE, SLED, servers_needed, simulate
from app.main import app
from app.reach import (
    BUDGET_US,
    HOP_CHOICES,
    US_PER_KM,
    hub_sleds,
    max_km,
    placement,
    pooled_demand,
    ports_per_site,
    reach_response,
    sites_per_sled,
)
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)


def test_reach_is_pure():
    assert_engine_is_pure(reach)


def test_reach_at_100_us_with_no_switch_is_20_4_km():
    assert US_PER_KM == 4.9
    assert round(max_km(100, 0), 1) == 20.4


def test_the_fibre_figure_follows_from_the_group_index():
    assert 1.468 / 299_792_458 * 1e9 == pytest.approx(US_PER_KM, abs=0.01)


@pytest.mark.parametrize("per_hop", HOP_CHOICES)
def test_each_switch_costs_its_delay_in_kilometres(per_hop):
    for hops in range(4):
        lost = max_km(100, hops, per_hop) - max_km(100, hops + 1, per_hop)
        assert lost == pytest.approx(per_hop / 4.9)
        assert lost > 0


def test_switches_that_use_up_the_budget_leave_no_reach():
    assert max_km(25, 4, 10) == 0


def test_negative_inputs_are_refused():
    with pytest.raises(ValueError):
        max_km(100, -1)


def test_one_site_is_still_one_sled():
    assert pooled_demand(1)["sectors"] == 1
    assert hub_sleds(1) == servers_needed(SITE, SLED) == 1
    assert ports_per_site() == 20


def test_two_sites_on_direct_fibre_need_two_sleds():
    assert hub_sleds(2) == servers_needed(pooled_demand(2), SLED) == 2
    row = reach_response().direct[1]
    assert (row.ports_needed, row.cores_needed, row.sleds) == (40, 108, 2)


def test_pooled_counts_for_one_to_six_sites():
    data = reach_response()
    assert [r.sleds for r in data.direct] == [1, 2, 3, 4, 5, 5]
    assert [r.sleds for r in data.aggregated] == [1, 2, 3, 3, 4, 5]
    # On direct fibre the port count is never below the core count; behind a
    # switch the core count is never below the port count.
    assert all(r.set_by in ("ports", "both") for r in data.direct)
    assert all(r.set_by in ("cores", "both") for r in data.aggregated)


def test_a_site_kept_whole_takes_a_sled_of_its_own():
    assert sites_per_sled() == sites_per_sled(reach.RADIOS_PER_LINK) == 1


def test_a_mast_beyond_reach_is_unservable_not_bought_off():
    near = placement([5.0, 10.0])
    both = placement([5.0, 10.0, 25.0, 90.0])
    assert both.served == [0, 1]
    assert both.unservable == [2, 3]
    assert both.sleds == near.sleds == 2
    assert placement([25.0]).sleds == 0


def test_the_default_placement_is_high100_on_direct_fibre():
    p = reach_response().placement
    assert p.max_km == pytest.approx(BUDGET_US["high100"] / 4.9)
    assert (p.served, p.unservable, p.sleds) == ([0, 1, 2, 3], [4, 5], 4)


def test_route_serves_the_grid_and_levels_its_prose():
    one = client.get("/api/reach?level=1").json()
    five = client.get("/api/reach?level=5").json()
    assert len(one["reach"]) == len(BUDGET_US) * 5 * len(HOP_CHOICES)
    assert one["reach"] == five["reach"]
    for key in ("title", "intro", "caveat", "poolingNote"):
        assert one[key] != five[key]


def test_the_bring_up_still_counts_one_server():
    assert {s.servers_per_site for s in simulate()} == {1}
