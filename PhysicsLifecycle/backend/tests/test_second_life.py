"""TI-048: the hand-off is a chance, so the headline is its expectation."""

from __future__ import annotations

import itertools

import pytest

from app.engine import expected_ratio, refurb_success, simulate, takes_second_life
from app.models import Scenario
from app.presets import BLOCKS, SEALED, SERVICEABLE

CHOICES = ("battery_replaceable", "ram_socketed", "ports_modular")
EIGHT_YEARS = 2920


def designs():
    for bits in itertools.product([False, True], repeat=3):
        yield SEALED.model_copy(update={
            **dict(zip(CHOICES, bits)), "chassis_recycled": True,
        })


def run(cfg, outcome="likely", days=EIGHT_YEARS):
    return simulate(Scenario(
        config=cfg.model_copy(update={"second_life_outcome": outcome}),
        duration_d=days,
    ))


@pytest.mark.parametrize("cfg", list(designs()))
def test_the_expectation_is_the_weighted_ratio_of_the_two_branches(cfg):
    yes_trace, _, yes = run(cfg, "yes")
    no_trace, _, no = run(cfg, "no")
    trace, _, s = run(cfg)
    p = refurb_success(cfg)
    c_yes, y_yes = yes_trace[-1].total_carbon_kg, yes_trace[-1].useful_years
    c_no, y_no = no_trace[-1].total_carbon_kg, no_trace[-1].useful_years
    assert (y_yes, y_no) == (8.0, 4.0)
    assert s.expected_useful_years == pytest.approx(4 + 4 * p, abs=0.01)
    assert s.expected_carbon_per_useful_year == pytest.approx(
        (p * c_yes + (1 - p) * c_no) / (p * y_yes + (1 - p) * y_no), abs=0.1)
    # The two forced runs are the two branches, and one of them is the
    # likely trace, state for state.
    assert s.second_life.refurbished.total_carbon_kg == c_yes
    assert s.second_life.recycled.total_carbon_kg == c_no
    assert trace == (yes_trace if takes_second_life(cfg) else no_trace)
    # The drawn outcome never moves the expectation.
    assert (yes.expected_carbon_per_useful_year
            == no.expected_carbon_per_useful_year
            == s.expected_carbon_per_useful_year)


def test_the_likely_path_is_the_forced_one_log_and_all():
    for cfg, same in ((SERVICEABLE, "yes"), (SEALED, "no")):
        assert run(cfg)[:2] == run(cfg, same)[:2]
    _, log, _ = run(SEALED, "yes")
    assert any("the outcome chosen to draw" in e.message for e in log)


def test_the_spec_table_of_expected_years():
    assert run(SEALED)[2].expected_useful_years == 5.4
    one = SEALED.model_copy(update={"battery_replaceable": True})
    assert run(one)[2].expected_useful_years == 6.0


@pytest.mark.parametrize("first_owner_years", [4, 5])
def test_better_odds_alone_never_raise_the_headline(first_owner_years):
    """With the part events held fixed, more likely second lives lower the
    ratio, continuously. True because a second-life year costs less carbon
    than a first-owner year; see the next test for where it does not."""
    for design in designs():
        cfg = design.model_copy(update={"first_owner_years": first_owner_years})
        sl = run(cfg)[2].second_life
        y, n = sl.refurbished, sl.recycled
        curve = [expected_ratio(i / 200, y.total_carbon_kg, y.useful_years,
                                n.total_carbon_kg, n.useful_years)[2]
                 for i in range(201)]
        assert all(b <= a + 1e-9 for a, b in zip(curve, curve[1:]))
        assert max(abs(b - a) for a, b in zip(curve, curve[1:])) < 1.0


def test_a_costly_second_life_can_raise_the_headline():
    """Ports modular only, handed on after 3 years: the battery and RAM both
    fail in the second life and each costs a whole device, so that life
    costs more per year than the first. More of them is then worse, and the
    app says so rather than forcing the direction."""
    cfg = SEALED.model_copy(update={
        "ports_modular": True, "chassis_recycled": True,
        "first_owner_years": 3,
    })
    sl = run(cfg)[2].second_life
    assert (sl.refurbished.carbon_per_useful_year
            > sl.recycled.carbon_per_useful_year)


def test_one_modular_choice_moves_the_headline_by_less_than_the_sealed_gap():
    sealed = SEALED.model_copy(update={"chassis_recycled": True})
    s = run(sealed)[2]
    gap = (s.second_life.recycled.carbon_per_useful_year
           - s.second_life.refurbished.carbon_per_useful_year)
    for choice in CHOICES:
        one = run(sealed.model_copy(update={choice: True}))[2]
        moved = abs(one.expected_carbon_per_useful_year
                    - s.expected_carbon_per_useful_year)
        assert moved < gap, choice


def test_a_run_that_ends_before_the_handoff_has_one_outcome():
    s = run(SERVICEABLE, days=1000)[2]
    assert not s.second_life.handoff_reached
    assert s.second_life.refurbished == s.second_life.recycled
    assert s.expected_carbon_per_useful_year == pytest.approx(
        s.carbon_per_useful_year, abs=0.1)


def test_telecom_has_no_expectation():
    s = simulate(Scenario(config=BLOCKS, duration_d=60))[2]
    assert s.second_life is None
    assert s.expected_carbon_per_useful_year is None
    assert s.expected_useful_years is None
