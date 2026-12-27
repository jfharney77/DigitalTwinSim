"""DCI-118: voltage droop on the power-delivery ladder (app/pdn.py).

Checked against closed forms (the matrix exponential, the lossless stage's
sine, the ramp's exact peak), against the bound derived in spec_32, against
linearity, and against the H100 table DCI-118 computed independently."""

from __future__ import annotations

import ast
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.engine import simulate
from app.main import app
from app.models import PdnStage, Workload
from app.pdn import (
    STRETCH_TRIP_V,
    analyze_pdn,
    beyond_loadline_per_amp,
    expm,
    min_safe_ramp,
    pdn_view,
    peak_sag_per_amp,
    r_total,
    ramp_wave,
    stage_numbers,
    step_response,
)
from app.profiles import PDN, PDN_SOURCES, PROFILES

client = TestClient(app)
H100 = PDN["H100-SXM"]
AMPS = PROFILES["H100-SXM"].power.lane_w * PROFILES["H100-SXM"].total_cores() / H100.vdd_v


def lossless(l_h=1e-12, c_f=2.5e-6):
    return [PdnStage(name="lc", l_h=l_h, r_ohm=0.0, c_f=c_f, esr_ohm=0.0)]


# --- the matrix exponential -----------------------------------------------------

def test_expm_matches_a_rotation_and_a_decay():
    w = 3.7
    e = expm([[0.0, -w], [w, 0.0]])
    assert e[0][0] == pytest.approx(math.cos(w), abs=1e-12)
    assert e[1][0] == pytest.approx(math.sin(w), abs=1e-12)
    e = expm([[-2.0, 1.0], [0.0, -2.0]])  # a Jordan block: e^-2 [[1, 1], [0, 1]]
    assert e[0][0] == pytest.approx(math.exp(-2.0), rel=1e-12)
    assert e[0][1] == pytest.approx(math.exp(-2.0), rel=1e-12)
    assert e[1][0] == 0.0


@pytest.mark.parametrize("t", [1e-9, 20e-9, 250e-9])
def test_expm_of_a_badly_scaled_oscillator_matches_its_closed_form(t):
    """The die stage's scale: omega 6.3e8 rad/s, so A mixes 1 and 4e17."""
    w, z = 6.3e8, 0.16
    a = [[0.0, 1.0], [-w * w, -2 * z * w]]
    e = expm([[v * t for v in row] for row in a])
    sig, wd = z * w, w * math.sqrt(1 - z * z)
    decay = math.exp(-sig * t)
    x00 = decay * (math.cos(wd * t) + sig / wd * math.sin(wd * t))
    x01 = decay * math.sin(wd * t) / wd
    assert e[0][0] == pytest.approx(x00, abs=1e-9 * max(decay, 1e-300) + 1e-14)
    assert e[0][1] == pytest.approx(x01, abs=1e-9 * decay / wd + 1e-24)


# --- one stage: the closed forms ---------------------------------------------------

def test_lossless_stage_step_is_minus_z_sin_omega_t():
    st = lossless()
    z = math.sqrt(st[0].l_h / st[0].c_f)
    w = 1 / math.sqrt(st[0].l_h * st[0].c_f)
    ts, vs, _ = step_response(st)
    for t, v in zip(ts[1:400:7], vs[1:400:7]):
        expect = -z * math.sin(w * t)
        assert v == pytest.approx(expect, abs=1e-3 * z)
    assert peak_sag_per_amp(st) == pytest.approx(z, rel=1e-3)


@pytest.mark.parametrize("l_h", [0.5e-12, 1e-12, 4e-12])
@pytest.mark.parametrize("c_f", [1e-6, 2.5e-6, 10e-6])
@pytest.mark.parametrize("ramp_ns", [2.0, 7.0, 25.0, 80.0])
def test_ramp_on_a_lossless_stage_obeys_the_two_l_over_t_bound(l_h, c_f, ramp_ns):
    """|v| <= min(Z, 2 L / t_r), and the peak is the exact closed form:
    during the ramp (Z / w t_r)(1 - cos w t), after it the amplitude
    Z |sin(w t_r / 2)| / (w t_r / 2)."""
    st = lossless(l_h, c_f)
    z = math.sqrt(l_h / c_f)
    w = 1 / math.sqrt(l_h * c_f)
    tr = ramp_ns * 1e-9
    # A lossless stage rings for ever and the response grid coarsens after
    # 300 ns (real ladders are damped by then), so read the first 300 ns.
    times = [i * 0.01e-9 for i in range(1, 30000)]
    peak = -min(ramp_wave(st, tr, times)[1])
    assert peak <= min(z, 2 * l_h / tr) * (1 + 1e-3)
    wt = w * tr
    during = (z / wt) * (1 - math.cos(min(wt, math.pi)))
    after = z * abs(math.sin(wt / 2)) / (wt / 2)
    assert peak == pytest.approx(max(during, after), rel=5e-3)


def test_damped_single_stage_estimate_is_close_to_the_ladder():
    """spec_32: dI Z exp(-zeta (pi/2) / sqrt(1 - zeta^2)) for the die stage
    alone (336 mV) against the full ladder's 343 mV beyond the load line."""
    die = stage_numbers(H100.stages[-1])
    est = AMPS * die["z_ohm"] * math.exp(-die["zeta"] * (math.pi / 2) / math.sqrt(1 - die["zeta"] ** 2))
    # 336 mV in the spec, with zeta rounded to 0.16; exactly 0.158 gives 337.6
    assert est * 1e3 == pytest.approx(337.6, abs=0.5)
    ladder = beyond_loadline_per_amp(H100.stages) * AMPS
    assert est == pytest.approx(ladder, rel=0.03)


# --- the H100 ladder: DCI-118's table -----------------------------------------------

def test_h100_ladder_numbers():
    n = [stage_numbers(s) for s in H100.stages]  # regulator, board, die
    assert [round(x["f_hz"] / 1e6, 2) for x in n] == [0.25, 2.91, 100.66]
    assert [round(x["zeta"], 2) for x in n] == [0.30, 0.30, 0.16]
    assert n[2]["z_ohm"] / (H100.tolerance * H100.vdd_v / AMPS) == pytest.approx(10.85, abs=0.05)
    assert r_total(H100.stages) == pytest.approx(40e-6)


@pytest.mark.parametrize("ramp_ns, peak_mv, beyond_mv", [
    (0, 370.3, 342.9), (10, 120.6, 93.2), (30, 56.8, 29.3), (100, 45.2, 17.8),
    (300, 35.8, 8.3), (1000, 33.9, 6.4), (3000, 31.1, 3.7), (10000, 28.5, 1.0),
])
def test_h100_table_reproduces(ramp_ns, peak_mv, beyond_mv):
    peak = peak_sag_per_amp(H100.stages, ramp_ns * 1e-9) * AMPS * 1e3
    beyond = beyond_loadline_per_amp(H100.stages, ramp_ns * 1e-9) * AMPS * 1e3
    assert peak == pytest.approx(peak_mv, abs=0.5)
    assert beyond == pytest.approx(beyond_mv, abs=0.5)


def test_h100_min_safe_ramp_is_184_ns():
    budget = H100.tolerance * H100.vdd_v - r_total(H100.stages) * AMPS
    assert budget * 1e3 == pytest.approx(12.5, abs=0.1)
    ramp = min_safe_ramp(H100.stages, budget / AMPS)
    assert ramp * 1e9 == pytest.approx(184, abs=5)
    # and it is the answer, not the single-stage bound (2 L dI / budget)
    bounds = [2 * s.l_h * AMPS / budget * 1e9 for s in H100.stages]
    assert [round(b) for b in bounds] == [2189, 328, 109]
    assert bounds[2] < ramp * 1e9 < bounds[0]


def test_coupled_sag_sits_below_the_sum_of_bounds_on_every_row():
    view = pdn_view("H100-SXM", PROFILES["H100-SXM"], H100, 184.0, PDN_SOURCES["H100-SXM"])
    for row in view.table:
        assert row.peak_sag_mv <= row.bound_mv + 1e-9
    beyond = [r.beyond_loadline_mv for r in view.table]
    assert beyond == sorted(beyond, reverse=True)  # longer ramps never sag more


def test_linearity_doubling_the_edge_doubles_the_droop():
    st = H100.stages
    _, one = ramp_wave(st, 50e-9)
    # the response is per amp; the read-out scales it, so check the scaling
    # end to end through two traces whose edges differ by a factor of two
    trace = simulate(PROFILES["H100-SXM"], Workload(N=8, tileSize=4))
    info = analyze_pdn(H100, trace, 50.0)
    per_amp = {round(e.droop_mv / abs(e.edge_amps), 9) for e in info.edges}
    assert len(per_amp) == 1
    assert per_amp.pop() == pytest.approx(-min(one) * 1e3, rel=1e-8)


# --- prices ---------------------------------------------------------------------

def test_the_full_die_step_cannot_be_guardbanded_and_a_ramp_is_cheap():
    view = pdn_view("H100-SXM", PROFILES["H100-SXM"], H100, 300.0, PDN_SOURCES["H100-SXM"])
    step = view.table[0]
    assert step.ramp_ns == 0
    assert step.guardband_mv / 1e3 / H100.vdd_v > 0.40  # 330 mV on a 0.8 V rail
    assert step.guardband_power_cost == pytest.approx(0.996, abs=0.005)
    r300 = next(r for r in view.table if r.ramp_ns == 300)
    assert r300.guardband_mv == 0.0
    assert r300.ramp_work_cost < 0.0005  # under 0.05 % at 1,000 edges a second
    safe = next(r for r in view.table if r.ramp_ns == round(view.min_safe_ramp_ns, 3))
    assert safe.ramp_work_cost == pytest.approx(0.000092, abs=0.000003)


# --- the stretcher's trap ----------------------------------------------------------

def test_naive_stretcher_never_settles_and_hysteresis_with_a_ramped_release_does():
    view = pdn_view("H100-SXM", PROFILES["H100-SXM"], H100, 184.0, PDN_SOURCES["H100-SXM"])
    naive, hyst = view.stretch
    # It cuts the step's sag roughly in half...
    assert naive.worst_beyond_loadline_mv == pytest.approx(156.6, abs=1.0)
    # ...but every restore is a new half-size edge whose ESR step alone
    # (r_die x dI / 2) is deeper than the 20 mV trip margin: a limit cycle.
    assert H100.stages[-1].esr_ohm * AMPS / 2 > STRETCH_TRIP_V
    assert naive.settled_ns is None
    assert naive.trips > 1000
    assert naive.mean_clock_last_us == pytest.approx(0.75, abs=0.01)
    # Hysteresis plus a release over the die stage's bound settles at once.
    assert hyst.release_ns == pytest.approx(109.4, abs=0.5)
    assert hyst.settled_ns is not None and hyst.settled_ns < 1000
    assert hyst.trips <= 3
    assert hyst.mean_clock_last_us == 1.0
    assert hyst.lost_ns < 100


# --- every ladder -------------------------------------------------------------------

def test_every_ladder_is_illustrative_and_resized_to_the_same_lesson():
    ref = beyond_loadline_per_amp(H100.stages) * AMPS / H100.vdd_v
    for name, pdn in PDN.items():
        assert PDN_SOURCES[name].startswith("illustrative")
        p = PROFILES[name]
        amps = p.power.lane_w * p.total_cores() / pdn.vdd_v
        frac = beyond_loadline_per_amp(pdn.stages) * amps / pdn.vdd_v
        assert frac == pytest.approx(ref, rel=1e-6), name
        fs = [round(stage_numbers(s)["f_hz"]) for s in pdn.stages]
        assert fs == [round(stage_numbers(s)["f_hz"]) for s in H100.stages]


# --- the wire -----------------------------------------------------------------------

def _req(profile="H100-SXM", **w):
    prof = client.get("/api/profiles").json()
    body = next(p for p in prof if p["name"] == profile)
    return {"profile": body, "workload": {"N": 8, "tileSize": 4, **w}}


def test_pdn_off_changes_nothing_and_on_changes_only_the_summary():
    off = client.post("/api/simulate", json=_req()).json()
    assert "pdn" not in off["summary"]
    assert not {"pdn", "pdnRampNs", "pdnStretch"} & set(off["workload"])
    on = client.post("/api/simulate", json=_req(pdn=True)).json()
    assert on["trace"] == off["trace"]
    rest = {k: v for k, v in on["summary"].items() if k != "pdn"}
    assert rest == off["summary"]
    pdn = on["summary"]["pdn"]
    # The twin's own teaching edge: 96 W on H100 at N = 8 is 120 A, and
    # sags 343 x 120 / 686 = 60 mV beyond the load line as a step.
    assert pdn["worstEdgeAmps"] == pytest.approx(120.0)
    assert pdn["worstBeyondLoadlineMv"] == pytest.approx(342.85 * 120 / AMPS, abs=0.1)


def test_pdn_refusals():
    r = client.post("/api/simulate", json=_req(profile="Generic-128", pdn=True))
    assert r.status_code == 422 and "ladder" in r.text
    with pytest.raises(ValidationError):
        Workload(N=4, pdn=True, gpus=2)
    assert client.post("/api/pdn", json={"profile": "Generic-128"}).status_code == 404


def test_ladders_route_lists_the_five_profiles():
    r = client.get("/api/pdn/ladders").json()
    assert sorted(x["profile"] for x in r) == sorted(PDN)
    assert len(PDN) == 5


def test_pdn_module_is_pure():
    tree = ast.parse((Path(__file__).parents[1] / "app" / "pdn.py").read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(a.name in ("math", "bisect", "functools") for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level > 0 or node.module == "__future__"
