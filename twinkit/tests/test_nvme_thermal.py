"""DCI-178: the drive-row thermal model, its theorems, and the second
implementation in ``tools/nvme_thermal_tables.py``."""

import importlib.util
import pathlib
import random

import pytest

from twinkit import nvme_thermal as nv
from twinkit.units import parse, q

ROOT = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("nvme_thermal_tables", ROOT / "tools" / "nvme_thermal_tables.py")
tables = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tables)

ROW = nv.DriveRow(n=40, p_idle_w=5, p_max_w=20, t_throttle_c=75, r0_k_per_w=1.6,
                  q0_cfm=3, exponent=0.8, share=0.85)
SINKS = nv.SinkPair(p_cpu_w=500, tj_max_c=95, r0_k_per_w=0.10, q0_cfm=30, share=0.8)
FANS = nv.Fans(q_ref_cfm=150, p_ref_w=180)

# ambient, drive W, Q drives, Q processors, Q set, fan W, binds, preheat
SPEC_TABLE = [
    (25, 5, 14.3, 55.7, 55.7, 9.2, "processors", 6.5),
    (25, 10, 34.0, 61.9, 61.9, 12.7, "processors", 11.7),
    (25, 20, 80.8, 74.2, 80.8, 28.1, "drives", 18.0),
    (35, 5, 18.9, 67.2, 67.2, 16.2, "processors", 5.4),
    (35, 10, 44.9, 74.5, 74.5, 22.1, "processors", 9.7),
    (35, 20, 106.8, 88.8, 106.8, 65.0, "drives", 13.6),
]


@pytest.mark.parametrize("amb,p,qd,qc,qs,fw,binds,pre", SPEC_TABLE)
def test_both_implementations_reproduce_the_table(amb, p, qd, qc, qs, fw, binds, pre):
    op = nv.operate(ROW, SINKS, FANS, amb, p, nv.COOL_DRIVES)
    other = tables.row(amb, p)
    mine = (nv.q_drive(ROW, amb, p), nv.q_cpu(ROW, SINKS, amb, p), op.q_cfm, op.fan_w, op.preheat_k)
    theirs = (other["q_drives"], other["q_processors"], other["q_set"], other["fan_w"], other["preheat_k"])
    for a, b, pinned in zip(mine, theirs, (qd, qc, qs, fw, pre)):
        assert a == pytest.approx(b, abs=1e-6)
        assert round(a, 1) == pinned
    assert op.binds == other["binds"] == binds


@pytest.mark.parametrize("amb,pstar,flow", [(25, 18.25, 72.1), (35, 16.48, 83.8)])
def test_crossover_and_fixed_point(amb, pstar, flow):
    p = nv.crossover(ROW, SINKS, amb)
    assert round(p, 2) == pstar
    assert round(nv.q_cpu(ROW, SINKS, amb, p), 1) == flow
    assert tables.crossover(amb) == pytest.approx(p, abs=1e-6)
    assert tables.fixed_point(amb)[0] == pytest.approx(p, abs=1e-6)


def test_the_worked_fixed_point_at_35():
    held = nv.operate(ROW, SINKS, FANS, 35, 20, nv.HOLD_FANS)
    assert (round(held.q_cfm, 1), round(held.fan_w, 1)) == (83.8, 31.4)
    assert (round(held.drive_w, 2), round(held.throttle, 3), round(held.preheat_k, 1)) == (16.48, 0.765, 14.3)
    assert held.throttled and held.tc_c == pytest.approx(75) and held.tj_c == pytest.approx(95)


def _random_case(rng):
    row = nv.DriveRow(n=rng.randint(4, 48), p_idle_w=rng.uniform(1, 6), p_max_w=rng.uniform(14, 30),
                      t_throttle_c=rng.uniform(65, 85), r0_k_per_w=rng.uniform(0.6, 3),
                      q0_cfm=rng.uniform(1, 6), exponent=rng.uniform(0.35, 0.95),
                      share=rng.uniform(0.5, 1))
    sinks = nv.SinkPair(p_cpu_w=rng.uniform(150, 500), tj_max_c=rng.uniform(85, 105),
                        r0_k_per_w=rng.uniform(0.05, 0.2), q0_cfm=rng.uniform(20, 45),
                        share=rng.uniform(0.5, 1))
    return row, sinks, rng.uniform(15, 45)


def test_for_any_constants_holding_the_fans_lands_on_the_crossover():
    rng = random.Random(7)
    checked = 0
    while checked < 200:
        row, sinks, amb = _random_case(rng)
        p = nv.crossover(row, sinks, amb)
        if not row.p_idle_w < p < row.p_max_w:
            continue
        held = nv.operate(row, sinks, FANS, amb, row.p_max_w, nv.HOLD_FANS)
        assert held.drive_w == pytest.approx(p, abs=1e-6)
        checked += 1


def test_below_the_crossover_nothing_throttles_and_above_it_the_drives_bind():
    for amb in (25, 35, 45):
        p = nv.crossover(ROW, SINKS, amb)
        below = nv.operate(ROW, SINKS, FANS, amb, p - 0.5, nv.HOLD_FANS)
        assert not below.throttled and below.drive_w == p - 0.5
        assert nv.operate(ROW, SINKS, FANS, amb, p - 0.5, nv.COOL_DRIVES).binds == "processors"
        assert nv.operate(ROW, SINKS, FANS, amb, p + 0.5, nv.COOL_DRIVES).binds == "drives"


@pytest.mark.parametrize("n", [0.5, 0.8])
def test_fan_watts_follow_the_3_over_n_power_law(n):
    row = nv.DriveRow(**{**ROW.__dict__, "exponent": n})
    ratio = nv.fan_w(FANS, nv.q_drive(row, 35, 20)) / nv.fan_w(FANS, nv.q_drive(row, 25, 20))
    assert ratio == pytest.approx(((75 - 25) / (75 - 35)) ** (3 / n), rel=1e-9)
    assert round(ratio, 2) == {0.5: 3.81, 0.8: 2.31}[n]


def test_air_constant_has_the_units_it_claims():
    carried = q(nv.RHO_AIR_KG_M3, "kg/m³") * q(nv.CP_AIR_J_KG_K, "J/(kg·K)") * q(1.0, "CFM")
    assert carried.u.dims == parse("W/K").dims
    assert carried.v * carried.u.scale == pytest.approx(nv.W_PER_K_PER_CFM, rel=1e-3)
    assert 1 / nv.W_PER_K_PER_CFM == pytest.approx(1.814, abs=5e-4)


def test_the_sensitivity_sweep_is_seeded_and_bounded():
    a = nv.drives_bind_fraction(ROW, SINKS, 35, 20, draws=500)
    assert a == nv.drives_bind_fraction(ROW, SINKS, 35, 20, draws=500)
    assert nv.drives_bind_fraction(ROW, SINKS, 35, 15, draws=500) < a
    assert nv.drives_bind_fraction(ROW, SINKS, 35, 20, draws=200, spread=0.0) == 1.0
    assert nv.drives_bind_fraction(ROW, SINKS, 35, 15, draws=200, spread=0.0) == 0.0


def test_refusals():
    with pytest.raises(ValueError):
        nv.q_drive(ROW, 80, 10)
    with pytest.raises(ValueError):
        nv.crossover(nv.DriveRow(**{**ROW.__dict__, "exponent": 1.2}), SINKS, 25)
    with pytest.raises(ValueError):
        nv.operate(ROW, SINKS, FANS, 25, 10, "pray")
