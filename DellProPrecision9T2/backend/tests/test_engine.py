"""Full-trace invariants for the Pro Precision 9 T2 power-budget engine:
assert over the whole simulate() trace, no HTTP layer."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.anatomy import ANATOMY
from app.budget import CARDS, PROCESSORS, REST_W, SUPPLIES
from app.engine import (
    BIG_CARD_W,
    CPU_W,
    FITTED_CPU,
    FITTED_PSU,
    PAIR_CARD_W,
    RATING_W,
    ledger,
    simulate,
)
from app.models import BudgetState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "idle", "render", "ask", "second-600", "dual-max-q", "pair-idle",
    "pair-render", "done",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
KIND = {r.id: r.kind for r in ANATOMY.regions}


def _at(phase: str) -> BudgetState:
    return next(s for s in simulate() if s.phase == phase)


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle — and deterministic."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_the_fitted_parts_are_the_listed_ones():
    assert (FITTED_PSU, FITTED_CPU) == ("psu-1500", "xeon-658x")
    assert RATING_W == SUPPLIES["psu-1500"].rating_w == 1500
    assert CPU_W == PROCESSORS["xeon-658x"].watts == 250
    assert BIG_CARD_W == CARDS["rtx-pro-6000"].watts == 600
    assert PAIR_CARD_W == CARDS["rtx-pro-6000-max-q"].watts == 300


# --- the running ledger -----------------------------------------------------

def test_the_running_machine_is_never_over_its_supply():
    for s in simulate():
        assert s.over_budget_watts == 0, s.step
        assert s.dc_watts <= s.psu_rating_watts, s.step


def test_the_model_refuses_an_over_budget_state():
    state = simulate()[2].model_dump()
    state["over_budget_watts"] = 1
    with pytest.raises(ValidationError):
        BudgetState(**state)


def test_the_counter_is_computed_not_typed():
    """The same ledger returns a positive number for a supply too small."""
    assert ledger(250, 600, 0, 140, rating_w=750)["over_budget_watts"] == 240
    assert ledger(250, 600, 600, 140)["over_budget_watts"] == 90
    assert ledger(250, 300, 300, 140)["over_budget_watts"] == 0


def test_dc_is_the_sum_of_its_terms_on_every_step():
    for s in simulate():
        assert s.gpu_watts == s.card_a_watts + s.card_b_watts, s.step
        assert s.dc_watts == s.cpu_watts + s.gpu_watts + s.rest_watts, s.step
        assert s.headroom_watts == s.psu_rating_watts - s.dc_watts, s.step
        assert s.load_percent == round(100 * s.dc_watts / s.psu_rating_watts), s.step


def test_the_rating_never_changes():
    assert {s.psu_rating_watts for s in simulate()} == {1500}


def test_no_part_exceeds_its_listed_watts():
    for s in simulate():
        assert s.cpu_watts <= CPU_W, s.step
        per_card = BIG_CARD_W if s.cards_600w else PAIR_CARD_W
        assert s.card_a_watts <= per_card and s.card_b_watts <= per_card, s.step
        assert s.rest_watts <= REST_W, s.step


def test_the_two_renders_draw_the_same_990_watts():
    one, pair = _at("render"), _at("pair-render")
    assert (one.cpu_watts, one.card_a_watts, one.card_b_watts, one.rest_watts) == (250, 600, 0, 140)
    assert (pair.cpu_watts, pair.card_a_watts, pair.card_b_watts, pair.rest_watts) == (250, 300, 300, 140)
    assert one.dc_watts == pair.dc_watts == 990
    assert one.load_percent == pair.load_percent == 66
    assert one.headroom_watts == pair.headroom_watts == 510
    assert max(s.dc_watts for s in simulate()) == 990


def test_installed_cards_are_counted_by_their_listed_watts():
    counts = [(s.cards_600w, s.cards_300w) for s in simulate()]
    assert counts == [(1, 0)] * 6 + [(0, 2)] * 3
    for s in simulate():
        assert (s.card_b_watts > 0) <= (s.cards_300w == 2), s.step


def test_the_wire_spells_the_card_counters_one_way():
    """Fields with digits camelize with a capital after the digit; types.ts
    spells them the same."""
    wire = simulate()[0].model_dump(by_alias=True)
    assert {"cards600W", "cards300W", "paperCards600W", "paperCards300W", "cardAWatts", "cardBWatts"} <= set(wire)


# --- the paper ledger -------------------------------------------------------

def test_the_paper_ledger_closes_on_every_step():
    for s in simulate():
        assert s.paper_dc_watts == s.paper_cpu_watts + s.paper_gpu_watts + s.paper_rest_watts, s.step
        assert s.paper_gpu_watts == 600 * s.paper_cards_600w + 300 * s.paper_cards_300w, s.step
        assert s.paper_headroom_watts == s.psu_rating_watts - s.paper_dc_watts, s.step
        assert s.paper_over_watts == max(0, s.paper_dc_watts - s.psu_rating_watts), s.step
        assert s.paper_load_percent == round(100 * s.paper_dc_watts / s.psu_rating_watts), s.step
        assert (s.paper_cpu_watts, s.paper_rest_watts) == (CPU_W, REST_W), s.step


def test_the_refused_step_shows_1590_watts_against_the_1500_watt_line():
    """Spec acceptance."""
    s = _at("second-600")
    assert (s.paper_dc_watts, s.psu_rating_watts, s.paper_over_watts) == (1590, 1500, 90)
    assert s.paper_load_percent == 106 and s.paper_headroom_watts == -90
    assert (s.paper_cards_600w, s.paper_cards_300w) == (2, 0)
    assert not s.paper_listed
    assert "1,590 W" in s.label and "1,500 W" in s.label
    for level_text in (s.description,):
        assert "1,590 W" in level_text and "1,450" in level_text and "50 W" in level_text


def test_only_the_unlisted_build_passes_the_rating_and_only_on_paper():
    over = [s.phase for s in simulate() if s.paper_over_watts > 0]
    unlisted = [s.phase for s in simulate() if not s.paper_listed]
    assert over == unlisted == ["second-600"]


def test_the_listed_pair_sums_to_what_one_big_card_does():
    s = _at("dual-max-q")
    assert (s.paper_dc_watts, s.paper_over_watts, s.paper_load_percent) == (990, 0, 66)
    assert (s.paper_cards_600w, s.paper_cards_300w) == (0, 2) and s.paper_listed
    assert s.paper_dc_watts == _at("render").dc_watts


def test_nothing_is_built_while_the_buyer_weighs():
    """The two paper steps leave the running machine as it was."""
    ask = _at("ask")
    for phase in ("second-600", "dual-max-q"):
        s = _at(phase)
        assert (s.cpu_watts, s.card_a_watts, s.card_b_watts, s.rest_watts) == (
            ask.cpu_watts, ask.card_a_watts, ask.card_b_watts, ask.rest_watts)
        assert (s.cards_600w, s.cards_300w) == (1, 0)


def test_off_the_weighing_steps_the_paper_build_is_the_installed_one():
    for s in simulate():
        if s.phase in ("second-600", "dual-max-q"):
            continue
        assert (s.paper_cards_600w, s.paper_cards_300w) == (s.cards_600w, s.cards_300w), s.step
        assert s.dc_watts <= s.paper_dc_watts, s.step


def test_a_render_reaches_its_paper_sum_exactly():
    for phase in ("render", "pair-render"):
        s = _at(phase)
        assert s.dc_watts == s.paper_dc_watts


# --- pacing and lighting ----------------------------------------------------

def test_the_first_render_is_the_unique_longest_stage():
    trace = simulate()
    longest = max(s.cycle_cost for s in trace)
    assert [s.phase for s in trace if s.cycle_cost == longest] == ["render"]


def test_the_supply_and_rail_are_lit_whenever_anything_draws_power():
    for s in simulate():
        if s.dc_watts:
            assert {"psu", "rail-12v"} <= set(s.active_regions), s.step
        else:
            assert s.active_regions == []


def test_the_cables_are_lit_when_a_card_draws_more_than_a_slot_gives():
    for s in simulate():
        if max(s.card_a_watts, s.card_b_watts) > 75:
            assert "gpu-cables" in s.active_regions, s.step


def test_the_second_position_is_dark_until_it_is_weighed_or_filled():
    lit = [s.phase for s in simulate() if "card-b" in s.active_regions]
    assert lit == ["second-600", "dual-max-q", "pair-idle", "pair-render", "done"]


def test_every_level_of_the_refused_step_states_the_sum_and_whose_estimate_it_is():
    from fastapi.testclient import TestClient

    from app.main import app as api

    for level in (1, 2, 3, 4, 5):
        body = TestClient(api).get(f"/api/budget?level={level}").json()
        text = body["trace"][4]["description"].replace(",", "")
        assert "1590" in text and "1500" in text, level
        assert "1450" in text and "50 W" in text.replace("50 watts", "50 W"), level
