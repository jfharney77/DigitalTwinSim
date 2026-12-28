"""Invariants of the Pro Tower's build trace."""

from __future__ import annotations

import itertools

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app import budget as b
from app.anatomy import ANATOMY
from app.engine import (
    PHASES,
    REFUSED_PHASES,
    SHARES,
    curve,
    matrix,
    parts,
    region_overrides,
    simulate,
    verdict_model,
)
from app.main import app as api
from app.models import BuildState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY)
REFUSED_PROFILE = TraceProfile(phases=REFUSED_PHASES, anatomy=ANATOMY)
ORDERS = list(itertools.product(b.CPUS, b.CARDS, b.SUPPLIES))
ROWS = ("cpu_watts", "card_watts", "board_watts", "memory_watts", "drive_watts")


def at(phase, *order) -> BuildState:
    return next(s for s in simulate(*order) if s.phase == phase)


@pytest.mark.parametrize("cpu,card,supply", ORDERS)
def test_trace_invariants(cpu, card, supply):
    trace = simulate(cpu, card, supply)
    profile = PROFILE if b.fits(cpu, card, supply) else REFUSED_PROFILE
    assert_trace_invariants(trace, profile)
    assert_deterministic(lambda: simulate(cpu, card, supply))


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


@pytest.mark.parametrize("cpu,card,supply", ORDERS)
def test_the_ledger_closes_on_every_step(cpu, card, supply):
    for s in simulate(cpu, card, supply):
        rows = [getattr(s, r) for r in ROWS]
        assert round(sum(rows) * 10) == round(s.dc_watts * 10), s.step
        assert round((s.board_watts + s.memory_watts + s.drive_watts) * 10) == round(s.rest_watts * 10)
        assert round((s.dc_watts + s.headroom_watts) * 10) == s.psu_rating_watts * 10
        assert round((s.wall_watts - s.dc_watts) * 10) == round(s.supply_heat_watts * 10)
        assert s.over_budget_watts == 0
        if s.dc_watts > 0:
            assert s.wall_watts > s.dc_watts


@pytest.mark.parametrize("cpu,card,supply", ORDERS)
def test_buildable_orders_end_at_the_planned_sum_and_refused_ones_power_nothing(cpu, card, supply):
    trace = simulate(cpu, card, supply)
    if b.fits(cpu, card, supply):
        assert [s.phase for s in trace] == PHASES
        assert trace[-1].dc_watts == trace[-1].planned_dc_watts == b.planned_dc_w(cpu, card)
        assert all(s.dc_watts <= s.psu_rating_watts for s in trace)
    else:
        assert [s.phase for s in trace] == REFUSED_PHASES
        assert all(s.dc_watts == 0 and s.wall_watts == 0 for s in trace)
        assert trace[0].planned_dc_watts > trace[0].psu_rating_watts


def test_the_model_refuses_an_over_budget_state():
    state = simulate()[-1]
    with pytest.raises(ValidationError):
        BuildState(**{**state.model_dump(), "over_budget_watts": 0.1})


def test_the_default_order():
    assert (b.DEFAULT_CPU, b.DEFAULT_CARD, b.DEFAULT_SUPPLY) == ("i5-14500", "rx-7400", "180")
    full = at("full")
    assert (full.cpu_watts, full.card_watts, full.rest_watts, full.dc_watts) == (65, 55, 35, 155)
    assert (full.headroom_watts, full.load_percent, full.efficiency_percent) == (25, 86.1, 82.8)
    assert (full.wall_watts, full.supply_heat_watts) == (187.1, 32.1)
    assert (full.other_wall_watts, full.other_supply_heat_watts) == (169.3, 14.3)
    idle = at("idle")
    assert (idle.dc_watts, idle.wall_watts, idle.supply_heat_watts) == (26.1, 32.7, 6.6)
    assert (idle.other_wall_watts, idle.other_supply_heat_watts) == (31.6, 5.5)


def test_the_supply_step_names_the_allowance_and_the_card_it_would_refuse():
    step = at("supply")
    assert step.label == "The supply picks the card"
    for figure in ("155 W", "80 W for a card", "55 W", "245 W", "refused here"):
        assert figure in step.description, figure
    refused = at("supply", "i5-14500", "rtx-5060", "180")
    assert refused.label == "The supply refuses the card"
    assert "65 W short" in refused.description and "Dell's own rule" in refused.description
    large = at("supply", "i5-14500", "rx-7400", "360")
    assert "Every card in the catalog fits" in large.description


def test_the_platinum_supply_keeps_less_heat_on_every_running_step():
    for cpu, card in itertools.product(b.CPUS, b.CARDS):
        if not b.fits(cpu, card, "180"):
            continue
        small, large = simulate(cpu, card, "180"), simulate(cpu, card, "360")
        for s, l in zip(small, large):
            assert s.dc_watts == l.dc_watts
            if s.dc_watts > 0:
                assert l.supply_heat_watts < s.supply_heat_watts, (cpu, card, s.phase)
                assert s.other_supply_heat_watts == l.supply_heat_watts
                assert l.other_supply_heat_watts == s.supply_heat_watts


def test_the_gap_between_the_supplies_grows_from_idle_to_full():
    idle, full = at("idle"), at("full")
    gap = lambda s: round(s.supply_heat_watts - s.other_supply_heat_watts, 1)
    assert (gap(idle), gap(full)) == (1.1, 17.8)


def test_idle_sits_below_the_first_certified_load_on_both_supplies():
    for supply in b.SUPPLIES:
        idle = at("idle", b.DEFAULT_CPU, b.DEFAULT_CARD, supply)
        assert idle.load_percent < 20 and b.estimated(idle.dc_watts, supply)


def test_prose_says_where_the_efficiency_is_an_estimate():
    # On 360 W the memory check and office work sit under 20 % load too.
    for supply in b.SUPPLIES:
        for phase in ("post", "idle", "office"):
            s = at(phase, b.DEFAULT_CPU, b.DEFAULT_CARD, supply)
            own = "efficiency is an estimate" in s.description
            assert own == b.estimated(s.dc_watts, supply), (supply, phase)
            if phase != "post":
                said = "of heat (estimated)" in s.description
                assert said == b.other_estimated(s.dc_watts, supply), (supply, phase)


def test_the_full_load_step_compares_only_supplies_that_can_carry_it():
    assert "gap is the grade" in at("full").description
    alone = at("full", "i5-14500", "rtx-5060", "360").description
    assert "cannot carry this load" in alone and "gap" not in alone


def test_the_other_supply_is_blank_where_it_could_not_carry_the_load():
    full = at("full", "i5-14500", "rtx-5060", "360")
    assert full.dc_watts == 245 and full.other_wall_watts is None and full.other_supply_heat_watts is None
    assert at("idle", "i5-14500", "rtx-5060", "360").other_wall_watts is not None


def test_the_shares_are_fractions_and_full_is_everything():
    assert SHARES["full"] == (1.0, 1.0, 1.0, 1.0, 1.0)
    for shares in SHARES.values():
        assert all(0 < s <= 1 for s in shares)
    trace = simulate()
    assert trace[3].dc_watts < trace[4].dc_watts < trace[2].dc_watts < trace[5].dc_watts


def test_the_matrix_is_every_card_on_both_supplies():
    rows = matrix()
    assert [r.card_id for r in rows] == list(b.CARDS)
    (ordered,) = [r for r in rows if r.ordered]
    assert ordered.card_id == b.DEFAULT_CARD
    by = {r.card_id: r for r in rows}
    big = by["rtx-5060"]
    assert (big.fits_small, big.fits_large, big.needs_cable) == (False, True, True)
    assert big.wall_small_watts is None and big.heat_small_watts is None
    assert (big.planned_dc_watts, big.wall_large_watts, big.heat_large_watts) == (245, 269.5, 24.5)
    for r in rows:
        if r.fits_small:
            assert r.heat_large_watts < r.heat_small_watts


def test_the_parts_sum_to_the_planned_load_and_carry_their_tags():
    rows = parts(b.DEFAULT_CPU, b.DEFAULT_CARD)
    assert sum(r.watts for r in rows) == b.planned_dc_w(b.DEFAULT_CPU, b.DEFAULT_CARD)
    assert {r.id: r.source for r in rows} == {
        "cpu": "estimate", "card": "maker", "board": "estimate", "memory": "estimate", "drive": "estimate",
    }


def test_the_curve_marks_the_uncertified_region_and_stops_the_small_supply_at_its_rating():
    pts = curve()
    assert pts[0].small_estimated and pts[0].large_estimated
    for p in pts:
        if p.dc_watts > 180:
            assert p.small_heat_watts is None and p.small_efficiency_percent is None
        else:
            assert p.large_heat_watts < p.small_heat_watts
    at180 = next(p for p in pts if p.dc_watts == 180)
    assert (at180.small_efficiency_percent, at180.large_efficiency_percent) == (82.0, 92.0)


def test_the_supply_block_is_drawn_in_proportion_to_its_rating():
    small = {o.id: o for o in region_overrides("i5-14500", "rx-7400", "180")}
    large = {o.id: o for o in region_overrides("i5-14500", "rx-7400", "360")}
    assert large["psu"].w == 2 * small["psu"].w
    psu = next(r for r in ANATOMY.regions if r.id == "psu")
    assert psu.w == small["psu"].w and psu.label == small["psu"].label
    assert region_overrides("i5-14500", "integrated", "180")[2].label == "No card fitted"


def test_the_verdict_model():
    v = verdict_model("i5-14500", "rx-7400", "180")
    assert (v.fits, v.card_allowance_watts, v.short_by_watts) == (True, 80, 0)
    r = verdict_model("i5-14500", "rtx-5060", "180")
    assert (r.fits, r.short_by_watts) == (False, 65) and "65 W short" in r.reason


def test_the_endpoint_takes_the_order_and_refuses_unknown_parts():
    client = TestClient(api)
    default = client.get("/api/build").json()
    assert default == client.get("/api/build?cpu=i5-14500&card=rx-7400&supply=180").json()
    assert [s["phase"] for s in default["trace"]] == PHASES
    assert default["verdict"]["fits"] and default["order"]["supplyName"] == "180 W Bronze"
    refused = client.get("/api/build?card=rtx-5060").json()
    assert [s["phase"] for s in refused["trace"]] == REFUSED_PHASES
    assert not refused["verdict"]["fits"] and refused["introTitle"].startswith("Refused")
    large = client.get("/api/build?card=rtx-5060&supply=360").json()
    assert "360 W rating" in str(large["viz"]["ledgers"][0]) and "180 W" not in str(large["viz"])
    for bad in ("?card=rtx-5090", "?supply=260", "?cpu=ultra9-285k"):
        assert client.get("/api/build" + bad).status_code == 422, bad
