"""The order arithmetic: parts, the two supplies, the verdict and the wall."""

from __future__ import annotations

import itertools

import pytest

from app import budget as b
from twinkit import eightyplus
from twinkit.testing import assert_engine_is_pure

ORDERS = list(itertools.product(b.CPUS, b.CARDS, b.SUPPLIES))


def test_budget_is_pure():
    assert_engine_is_pure(b)


def test_every_figure_is_tagged():
    for part in [*b.CPUS.values(), *b.CARDS.values(), *b.REST.values()]:
        assert part.source in {"dell", "maker", "estimate"}, part.id
        assert part.note.strip(), part.id
    # Dell's configurator gives the Core Ultra watts; no Dell page read gives the
    # 14th Gen ones, and no card wattage is Dell's.
    assert {p.id: p.source for p in b.CPUS.values()} == {
        "i3-14100": "estimate", "i5-14500": "estimate", "i7-14700": "estimate",
        "ultra5-235": "dell", "ultra7-265": "dell",
    }
    assert "dell" not in {c.source for c in b.CARDS.values()}
    assert {p.source for p in b.REST.values()} == {"estimate"}


def test_the_two_supplies_are_dells_and_the_curves_are_the_certified_rows():
    assert {(s.rated_w, s.grade) for s in b.SUPPLIES.values()} == {(180, "bronze"), (360, "platinum")}
    for s in b.SUPPLIES.values():
        pts = eightyplus.points(s.curve)
        eightyplus.assert_supply_curve_certified(pts, s.grade, b.INPUT)
        assert s.curve.light_load_estimated and "estimate" in s.curve.light_load_source


def test_the_rest_is_35_watts_and_the_small_supply_leaves_80_for_a_card():
    assert b.REST_W == 35
    assert b.card_allowance_w("i5-14500", "180") == 80
    assert b.card_allowance_w("i5-14500", "360") == 260
    assert b.card_allowance_w("i3-14100", "180") == 85


def test_the_5060_is_refused_on_180_and_built_on_360():
    v = b.verdict("i5-14500", "rtx-5060", "180")
    assert isinstance(v, b.Refused)
    assert (v.planned_w, v.rated_w, v.short_by_w) == (245, 180, 65)
    ok = b.verdict("i5-14500", "rtx-5060", "360")
    assert isinstance(ok, b.Fits) and ok.headroom_w == 115


def test_only_the_cabled_card_is_refused_and_only_on_the_small_supply():
    refused = {(cpu, card, s) for cpu, card, s in ORDERS if not b.fits(cpu, card, s)}
    assert refused == {(cpu, "rtx-5060", "180") for cpu in b.CPUS}
    # The cards Dell's US configurator listed all take their power from the slot.
    for c in b.CARDS.values():
        assert c.needs_cable == (c.dc_watts > b.SLOT_LIMIT_W), c.id
        if c.on_configurator:
            assert not c.needs_cable and b.fits("i7-14700", c.id, "180"), c.id


@pytest.mark.parametrize("cpu,card,supply", ORDERS)
def test_the_verdict_is_the_sum_against_the_rating(cpu, card, supply):
    planned = b.CPUS[cpu].dc_watts + b.CARDS[card].dc_watts + b.REST_W
    assert b.planned_dc_w(cpu, card) == planned
    assert b.fits(cpu, card, supply) == (planned <= b.SUPPLIES[supply].rated_w)


def test_wall_watts_at_100_w_dc():
    # The catalog item says "about 118 W" on Bronze and "about 109 W" on
    # Platinum. 118 is right. 109 is 100 / 0.92, the Platinum figure at 50 %
    # load; 100 W is 28 % of a 360 W supply, where the row gives 90.5 %.
    assert b.wall_w(100, "180") == 118.1
    assert b.wall_w(100, "360") == 110.5
    assert round(100 / 0.92, 1) == 108.7          # the item's figure, kept beside the real one
    assert b.efficiency(100, "360") == pytest.approx(0.90 + (100 / 360 - 0.2) / 0.3 * 0.02)
    assert b.efficiency(100, "180") == pytest.approx(0.85 - (100 / 180 - 0.5) / 0.5 * 0.03)


def test_the_gap_is_mostly_the_grade():
    """Split the heat gap into grade and size with a supply Dell does not
    sell: Bronze, rated 360 W. The prose says 'most of the gap is the grade'."""
    def bronze_360(dc):
        return dc / eightyplus.efficiency(b.SUPPLIES["180"].curve, dc / 360) - dc

    assert round(bronze_360(155), 1) == 28.9
    assert round(bronze_360(100), 1) == 20.8
    for cpu, card, supply in ORDERS:
        if not b.fits(cpu, card, "180"):
            continue
        dc = b.planned_dc_w(cpu, card)
        gap = b.supply_heat_w(dc, "180") - b.supply_heat_w(dc, "360")
        grade = bronze_360(dc) - b.supply_heat_w(dc, "360")
        assert grade > gap / 2, (cpu, card)


def test_wall_is_above_dc_and_platinum_keeps_less_heat_at_every_load():
    for dc in range(1, 181):
        for s in b.SUPPLIES:
            assert b.wall_w(dc, s) > dc
            assert b.supply_heat_w(dc, s) == pytest.approx(b.wall_w(dc, s) - dc)
        assert b.supply_heat_w(dc, "360") < b.supply_heat_w(dc, "180"), dc
    assert b.wall_w(0, "180") == 0 and b.supply_heat_w(0, "360") == 0


def test_below_20_percent_the_efficiency_is_flagged_as_an_estimate():
    assert b.estimated(35, "180") and not b.estimated(36, "180")
    assert b.estimated(71, "360") and not b.estimated(72, "360")
