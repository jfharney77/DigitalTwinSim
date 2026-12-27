"""The counterflow exchanger (``app/hx.py``) against closed forms, an
independent LMTD calculation, and a published rating table.

Fluid properties are literals here on purpose (see ``test_engine.py``): a
check that read them from ``app.constants`` would cancel the engine's own
values against themselves.
"""

from __future__ import annotations

import ast
import inspect
import math

import pytest

from app import hx
from app.constants import CONSTANTS
from app.constants import value as C

# The rack coolant at the design point's 20 °C supply: Dow's 30 % propylene
# glycol table (Form No. 180-01314-1019) through its rows gives 1.02950 kg/L
# and 3.84818 kJ/(kg·K). Written here, not read from twinkit.fluids.
COOLANT_KJ_PER_L_K = 1.0295045 * 3.8481818   # 3.9617
WATER_CP, WATER_RHO = 4.186, 0.998   # kJ/(kg·K), kg/L
SPLIT = (0.55, 0.40, 0.05)
N = 0.65


def c_pg(lpm: float) -> float:
    return lpm / 60.0 * COOLANT_KJ_PER_L_K


def c_water(lpm: float) -> float:
    return lpm / 60.0 * WATER_RHO * WATER_CP


# --- Effectiveness: the closed forms -------------------------------------

@pytest.mark.parametrize("ntu", [0.1, 0.5, 1.0, 2.0, 5.0])
def test_one_stream_with_infinite_capacity_gives_one_minus_e_to_the_minus_ntu(ntu):
    # Cr → 0: a condensing or boiling stream, any flow arrangement.
    assert hx.effectiveness(ntu, 0.0) == pytest.approx(1.0 - math.exp(-ntu), rel=1e-12)
    assert hx.effectiveness(ntu, 1e-9) == pytest.approx(1.0 - math.exp(-ntu), rel=1e-6)


@pytest.mark.parametrize("ntu", [0.1, 1.0, 3.0, 10.0])
def test_balanced_counterflow_gives_ntu_over_one_plus_ntu(ntu):
    assert hx.effectiveness(ntu, 1.0) == pytest.approx(ntu / (1.0 + ntu))
    # Approaching the limit from below agrees with it (no jump at 1e-6).
    assert hx.effectiveness(ntu, 1.0 - 1e-5) == pytest.approx(ntu / (1.0 + ntu), rel=1e-4)


def test_effectiveness_is_monotone_in_ntu_and_bounded():
    for cr in (0.0, 0.3, 0.611, 0.9, 1.0):
        prev = 0.0
        for k in range(1, 200):
            e = hx.effectiveness(k * 0.05, cr)
            assert prev < e < 1.0
            prev = e
    assert hx.effectiveness(0.0, 0.5) == 0.0


def test_effectiveness_falls_as_the_streams_become_balanced():
    for ntu in (0.5, 2.0, 5.0):
        es = [hx.effectiveness(ntu, cr / 10) for cr in range(11)]
        assert all(a > b for a, b in zip(es, es[1:]))


# --- The rate equation: ε-NTU and LMTD are the same exchanger ------------

@pytest.mark.parametrize("c_s,c_p,ua,t_hot,t_cold", [
    (22.39, 36.67, 47.3, 45.0, 17.0),    # the design point
    (13.83, 36.67, 40.0, 50.0, 17.0),    # one pump
    (22.39, 6.60, 30.0, 70.0, 40.0),     # starved facility branch
    (22.39, 22.39 * (1 - 1e-8), 47.3, 40.0, 20.0),  # balanced
    (5.0, 50.0, 3.0, 30.0, 10.0),        # weak exchanger
])
def test_ua_times_lmtd_is_the_heat_to_a_tenth_of_a_percent(c_s, c_p, ua, t_hot, t_cold):
    q = hx.transfer_rate(c_s, c_p, ua) * (t_hot - t_cold)
    hot_out = t_hot - q / c_s
    cold_out = t_cold + q / c_p
    lm = hx.lmtd(t_hot, hot_out, t_cold, cold_out)
    assert ua * lm == pytest.approx(q, rel=1e-3)


def test_lmtd_edge_cases():
    assert hx.lmtd(30, 20, 15, 25) == pytest.approx(5.0)   # equal end gaps
    assert hx.lmtd(30, 20, 15, 31) == 0.0                  # a cross has no log mean


def test_approach_from_the_closed_form():
    # a = Q(1/(ε·C_min) − 1/C_s); when C_s is C_min this is ΔT_s(1/ε − 1).
    c_s, c_p, ua, q = 10.0, 30.0, 25.0, 100.0
    eps = hx.effectiveness(ua / c_s, c_s / c_p)
    assert hx.approach(q, c_s, c_p, ua) == pytest.approx(q / c_s * (1 / eps - 1))
    assert hx.approach(0.0, c_s, c_p, ua) == 0.0
    assert hx.approach(q, c_s, 0.0, ua) == math.inf


# --- The flow law --------------------------------------------------------

def test_clean_exchanger_at_design_flows_has_its_design_conductance():
    assert hx.conductance(47.3, 1.0, 1.0, split=SPLIT, exponent=N) == pytest.approx(47.3)


def test_conductance_rises_with_either_flow_and_falls_with_fouling():
    base = hx.conductance(47.3, 1.0, 1.0, split=SPLIT, exponent=N)
    assert hx.conductance(47.3, 1.2, 1.0, split=SPLIT, exponent=N) > base
    assert hx.conductance(47.3, 1.0, 1.2, split=SPLIT, exponent=N) > base
    assert hx.conductance(47.3, 0.6, 1.0, split=SPLIT, exponent=N) < base
    fouled = hx.conductance(47.3, 1.0, 1.0, split=SPLIT, exponent=N,
                            fouling_k_per_kw=1.0 / 47.3)
    assert fouled == pytest.approx(47.3 / 2)      # +100% of the clean resistance
    assert hx.conductance(47.3, 0.0, 1.0, split=SPLIT, exponent=N) == 0.0


def test_the_valve_solve_finds_the_flow_that_moves_the_heat():
    c_s = c_pg(340)

    def rate_at(c_p):
        ua = hx.conductance(47.3, 1.0, c_p / (220 / 6), split=SPLIT, exponent=N)
        return hx.transfer_rate(c_s, c_p, ua)

    want = 0.8 * rate_at(220 / 6)
    c_p, sat = hx.solve_primary(want, c_s, 220 / 6, rate_at)
    assert not sat and rate_at(c_p) == pytest.approx(want, rel=1e-9)
    c_p, sat = hx.solve_primary(2 * want, c_s, 220 / 6, rate_at)
    assert sat and c_p == 220 / 6


# --- Calibration: the design point and the published check --------------

def test_rated_point_is_a_three_kelvin_approach():
    """220 kW, 340 L/min of coolant, the facility branch wide open at its 6 K
    design rise. The spec's acceptance: 3.0 ± 0.1 K, and UA within 1% of
    Q ÷ LMTD of the four temperatures."""
    c_s, c_p, ua0 = c_pg(340), 220.0 / 6.0, C("hx_ua0_kw_per_k")
    a = hx.approach(220.0, c_s, c_p, ua0)
    assert abs(a - 3.0) <= 0.1
    sec_ret = 17.0 + a + 220.0 / c_s
    lm = hx.lmtd(sec_ret, 17.0 + a, 17.0, 17.0 + 220.0 / c_p)
    assert 220.0 / lm == pytest.approx(ua0, rel=0.01)
    # The hand check written in the spec: ε 0.766, NTU 2.11.
    assert hx.effectiveness(ua0 / c_s, c_s / c_p) == pytest.approx(0.766, abs=0.001)


def test_design_conductance_for_the_range_of_real_approaches():
    c_s, c_p = c_pg(340), 220.0 / 6.0
    assert hx.design_ua0(220, c_s, c_p, 2.0) == pytest.approx(61.6, abs=0.1)
    assert hx.design_ua0(220, c_s, c_p, 3.0) == pytest.approx(C("hx_ua0_kw_per_k"), abs=0.1)
    assert hx.design_ua0(220, c_s, c_p, 5.0) == pytest.approx(32.7, abs=0.1)


def test_the_flow_law_reproduces_a_published_cdu_rating_table():
    """Delta SuperCDU-1200 specification page (cited in constants.py and
    sources.json): 1200 kW at a 5 °C approach with 1200 L/min on each side,
    1050 kW at 4.5 °C with 1260 L/min of coolant, 900 kW at 4 °C with
    1350 L/min; 25% PG secondary, water primary at 17 °C, primary flow
    1200 L/min throughout. Calibrate on the first row, predict the other two
    with this model's split and exponent."""
    c_p = c_water(1200)
    ua0 = hx.design_ua0(1200, c_pg(1200), c_p, 5.0)
    for q, lpm, published in [(1050, 1260, 4.5), (900, 1350, 4.0)]:
        ua = hx.conductance(ua0, lpm / 1200, 1.0, split=SPLIT, exponent=N)
        assert abs(hx.approach(q, c_pg(lpm), c_p, ua) - published) <= 0.25


def test_the_exchanger_constants_are_the_ones_tested_here():
    assert (C("hx_split_secondary"), C("hx_split_primary"), C("hx_split_wall")) == SPLIT
    assert sum(SPLIT) == pytest.approx(1.0)
    assert C("hx_film_exponent") == N
    assert CONSTANTS["hx_ua0_kw_per_k"].estimated


def test_hx_module_is_pure():
    tree = ast.parse(inspect.getsource(hx))
    imported = {a.name.split(".")[0] for n in ast.walk(tree)
                if isinstance(n, (ast.Import, ast.ImportFrom))
                for a in n.names} | {
        n.module.split(".")[0] for n in ast.walk(tree)
        if isinstance(n, ast.ImportFrom) and n.module}
    assert imported <= {"__future__", "math", "annotations", "exp", "log"}
