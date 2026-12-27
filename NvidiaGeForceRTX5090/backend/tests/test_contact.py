"""DCI-168: the six pins with wire, temperature and wear (``app/contact.py``)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import contact as c
from app.engine import pin_currents, simulate
from app.leveling import leveled
from app.main import app

ROOT = Path(__file__).resolve().parents[3]
AMPS = c.load_amps()
client = TestClient(app)


@pytest.fixture(scope="module")
def report():
    return c.connector_report()


def test_the_model_is_pure():
    assert_engine_is_pure(c)


def test_the_load_is_the_traces_connector_current():
    full = next(s for s in simulate() if s.phase == "full")
    assert round(AMPS, 2) == full.connector_amps


@pytest.mark.parametrize("contacts", [(6.0,) * 6, (16.0,) + (6.0,) * 5,
                                      (1.0, 1.0, 11.0, 11.0, 11.0, 11.0)])
def test_currents_sum_to_the_load(contacts):
    s = c.solve(contacts, AMPS, c.AMBIENT_C)
    assert not s.runaway
    assert sum(s.amps) == pytest.approx(AMPS)
    assert s.contact_w == pytest.approx(
        [i ** 2 * r / 1000 for i, r in zip(s.amps, s.card_mohm)], rel=1e-6)


def test_a_worse_contact_carries_less_and_a_hotter_path_loses_current():
    base = c.solve((6.0,) * 6, AMPS, c.AMBIENT_C)
    worse = c.solve((7.0,) + (6.0,) * 5, AMPS, c.AMBIENT_C)
    assert worse.amps[0] < base.amps[0]
    assert all(w > b for w, b in zip(worse.amps[1:], base.amps[1:]))


def test_without_the_wire_the_model_is_the_traces_divider():
    bare = c.NOMINAL._replace(length_m=0.0, supply_mohm=0.0, theta_w=0.0,
                              theta_s=0.0, theta_m=0.0)
    ohms = (1.0, 1.0, 11.0, 11.0, 11.0, 11.0)
    s = c.solve(ohms, AMPS, 25.0, bare)
    assert s.amps == pytest.approx(pin_currents(563, ohms), abs=0.01)


def test_lemma_1_matches_a_grid_search():
    rest = c.wire_mohm(20, 0.6) + 6.0
    others = (6.0 + rest,) * 5
    r_star, p_max = c.peak_self_heating(AMPS, others, rest)

    def power(r):
        g = [1 / (r + rest)] + [1 / o for o in others]
        return (AMPS * g[0] / sum(g)) ** 2 * r / 1000

    best = max((n / 100 for n in range(100, 6000)), key=power)
    assert best == pytest.approx(r_star, abs=0.01)
    assert power(best) == pytest.approx(p_max, rel=1e-6)
    assert (round(r_star, 1), round(p_max * 1000)) == (17.9, 488)


def test_a_lone_wire_runs_away_exactly_above_the_closed_form():
    bare = c.NOMINAL._replace(supply_mohm=0.0, theta_s=0.0, theta_m=0.0)
    edge = c.run_amps(bare.theta_w)
    assert edge == pytest.approx(40.12, abs=0.01)
    below = c.solve((0.0,), edge * 0.99, c.AMBIENT_C, bare, max_iter=20000, bound_c=1e8)
    above = c.solve((0.0,), edge * 1.01, c.AMBIENT_C, bare, max_iter=20000, bound_c=1e8)
    assert not below.runaway and above.runaway
    assert below.wire_c[0] - c.AMBIENT_C == pytest.approx(
        c.wire_rise(edge * 0.99, bare.theta_w), rel=1e-4)
    assert c.wire_rise(edge * 1.01, bare.theta_w) is None


def test_the_crowding_table(report):
    assert [r.wire_rise_k for r in report.crowding] == [16, 25, 48, 140, None]
    assert [r.amps_per_wire for r in report.crowding] == [9.4, 11.7, 15.6, 23.5, 46.9]


def test_result_1_the_wire_dilutes_the_uneven_case(report):
    assert (report.uneven_good_amps, report.uneven_poor_amps) == (10.7, 6.4)
    bad = c.age(c.CASES[2])[0][0]
    assert bad.max_pin_amps == pytest.approx(22.0, abs=0.1)
    assert bad.pins_over_rating == 2


def test_theorem_1_the_bound_covers_the_jacobian_and_is_below_one(report):
    s = c.solve((6.0,) * 6, AMPS, c.AMBIENT_C)
    proven, plain = c.loop_gains(s)
    assert plain < proven < 1
    assert report.contraction_bound == round(proven, 2)


def test_theorem_2_the_closed_form_matches_the_full_solve():
    worse, other = c.pin_slopes()
    assert c.spread_slope() == pytest.approx(worse - other, rel=1e-4)
    assert 0 < worse < other  # the worse pin warms less: stable


def test_the_spread_shrinks_while_one_worn_ages():
    _, stopped, contacts = c.age(c.CASES[1])
    spreads = [max(r) - min(r) for r in contacts]
    assert spreads == sorted(spreads, reverse=True)
    assert stopped is not None


def test_theorem_3_the_critical_resistance_is_where_the_solve_stops():
    crit = c.critical_contact_mohm()
    assert not c.solve((crit * 0.7,) * 6, AMPS, c.AMBIENT_C, max_iter=20000).runaway
    assert c.solve((crit * 1.03,) * 6, AMPS, c.AMBIENT_C, max_iter=20000).runaway


def test_the_even_case_stops_when_the_quadrature_says(report):
    even = report.cases[0]
    exact = next(r for r in report.blowup if r.ea_ev == c.NOMINAL.ea_ev)
    assert even.stopped_at_year == pytest.approx(exact.exact_years_to_ceiling, abs=0.1)


def test_the_sweep_says_which_results_survive(report):
    survives = {r.id: r.survives for r in report.results}
    assert survives == {
        "wire-dilutes": True, "one-contact-peaks": True,
        "even-is-stable": False, "plug-runs-away": True,
        "last-wire-runs-away": False,
    }
    assert all(r.holds_at_estimates for r in report.results)
    assert all(r.points == 486 for r in report.results)


def test_the_estimates_sit_slightly_over_the_rise_limit(report):
    """Stated on the panel, not tuned away."""
    assert report.rise_at_rating_k == 33.0 > report.rise_limit_k


def test_every_case_is_drawn_and_ends_honestly(report):
    for case in report.cases:
        assert len(case.samples) == c.SAMPLES
        years = [s.years for s in case.samples]
        assert years == sorted(years) and years[0] == 0
        assert case.samples[-1].runaway == (case.stopped_at_year is not None)
        assert not any(s.runaway for s in case.samples[:-1])


def test_the_assumptions_name_every_swept_constant(report):
    text = " ".join(report.assumptions)
    for lo, hi in c.SWEEP.values():
        assert f"swept {lo:g} to {hi:g}" in text
    assert "not a forecast" in text


def test_the_endpoint_is_leveled_and_beside_the_trace():
    one = client.get("/api/connector", params={"level": 1}).json()
    five = client.get("/api/connector", params={"level": 5}).json()
    assert one["intro"] != five["intro"]
    assert one["cases"] == five["cases"]
    assert "connector" not in client.get("/api/power").json()
    assert leveled(c.connector_report(), 3) == c.connector_report()


def test_the_specs_tables_are_the_independent_scripts():
    out = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "rtx5090_contact_tables.py"), "--check"],
        capture_output=True, text=True,
    )
    assert out.returncode == 0, out.stderr
