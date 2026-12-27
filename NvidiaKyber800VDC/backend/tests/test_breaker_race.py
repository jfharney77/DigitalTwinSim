"""The breaker's race (DCI-258): ``app/breaker_race.py``'s closed forms
against ``tools/kyber_breaker_race.py`` (a step-by-step Runge-Kutta
integration that shares only the constants), against ``app/fault.py``'s
complex-arithmetic form of the same circuit, and against the catalog item's
tables."""

from __future__ import annotations

import ast
import importlib.util
import math
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import breaker_race as b
from app import breaker_race_presets as presets
from app import fault
from app.main import app
from twinkit.testing import assert_engine_is_pure

TOOL_PATH = Path(__file__).resolve().parents[3] / "tools" / "kyber_breaker_race.py"
_spec = importlib.util.spec_from_file_location("kyber_breaker_race", TOOL_PATH)
tool = importlib.util.module_from_spec(_spec)
sys.modules["kyber_breaker_race"] = tool
_spec.loader.exec_module(tool)

client = TestClient(app)
TRIP = presets.TRIP_AMPS
BASE = b.circuit(b.DEFAULT_CAP_MF, b.DEFAULT_LOOP_UH)
GRID = [(cap, loop) for cap in b.CAP_CHOICES_MF for loop in b.LOOP_CHOICES_UH]

# DCI-258's sensitivity table: (C mF, L uH) -> (peak kA, at us, opens at us,
# I_open kA, half L I squared J). Its figures came from a 10 ns Euler march.
SPEC_GRID = {
    (2, 0.5): (40.4, 45, 3.6, 5.63, 7.9), (2, 1): (30.4, 66, 5.2, 4.07, 8.3),
    (2, 2): (22.5, 95, 8.3, 3.28, 10.8), (4, 0.5): (52.6, 62, 3.6, 5.64, 7.9),
    (4, 1): (40.4, 90, 5.2, 4.08, 8.3), (4, 2): (30.4, 131, 8.3, 3.29, 10.8),
    (8, 0.5): (66.7, 83, 3.6, 5.64, 8.0), (8, 1): (52.6, 123, 5.2, 4.08, 8.3),
    (8, 2): (40.4, 181, 8.3, 3.29, 10.8),
}
# Delay us -> (opens at us, I_open kA, J).
SPEC_DELAY = {1: (4.2, 3.30, 5.4), 2: (5.2, 4.08, 8.3), 5: (8.2, 6.39, 20.4), 10: (13.2, 10.12, 51.2)}


def test_the_modules_are_pure():
    assert_engine_is_pure(b)
    assert_engine_is_pure(presets)


def test_the_tool_shares_only_constants_with_the_twin():
    names = set()
    for node in ast.walk(ast.parse(TOOL_PATH.read_text())):
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("app"):
            assert node.module == "app.breaker_race"
            names |= {a.name for a in node.names}
        if isinstance(node, ast.Import):
            assert not any(a.name.split(".")[0] in ("app", "twinkit") for a in node.names)
    assert names and all(n == n.upper() for n in names), names


# --- the twin's own figures ------------------------------------------------------


def test_rated_currents_and_busbar_resistance_are_the_engines():
    assert b.RATED_AMPS == 1250.0
    assert b.CF_RATED_AMPS == pytest.approx(18518.5, abs=0.05)
    # 258 W at 1,250 A: 0.165 milliohm of the 5 milliohm loop.
    assert b.BUSBAR_OHMS * 1e3 == pytest.approx(0.165, abs=0.0005)
    assert b.BUSBAR_OHMS < b.LOOP_OHMS
    assert TRIP == 2500.0


def test_the_base_circuit():
    assert b.regime(BASE) == "underdamped"
    assert b.slope_amps_per_s(BASE) * 1e-6 == pytest.approx(800.0)
    assert b.z0_ohms(BASE) * 1e3 == pytest.approx(15.8, abs=0.05)
    assert b.zeta(BASE) == pytest.approx(0.158, abs=0.0005)
    assert b.stored_joules(BASE) == pytest.approx(1280.0)
    assert b.peak_amps(BASE) == pytest.approx(40_358, abs=1)
    assert b.peak_seconds(BASE) * 1e6 == pytest.approx(90.44, abs=0.01)
    # The undamped bound V/Z0 is above it.
    assert b.peak_amps(BASE) < BASE.volts / b.z0_ohms(BASE)


def test_the_base_opening_and_its_energy_ledger():
    o = b.open_at(BASE, TRIP, 2e-6)
    assert o.trip_s * 1e6 == pytest.approx(3.151, abs=0.001)
    assert o.open_s * 1e6 == pytest.approx(5.151, abs=0.001)
    assert o.open_amps == pytest.approx(4063.7, abs=0.1)
    assert o.inductor_j == pytest.approx(8.257, abs=0.001)
    assert o.i2t == pytest.approx(28.56, abs=0.01)
    # What left the capacitors is in the inductance or was burnt in R.
    assert o.cap_released_j == pytest.approx(o.inductor_j + o.resistor_j, rel=1e-9)
    assert o.cap_released_j < 0.01 * b.stored_joules(BASE)
    # The straight-line estimate is high by under 1%.
    assert o.linear_amps == 4100.0
    assert 0 < o.linear_amps / o.open_amps - 1 < 0.01


# --- the catalog item's tables -----------------------------------------------------


@pytest.mark.parametrize("key", sorted(SPEC_GRID))
def test_the_sensitivity_table(key):
    cap, loop = key
    peak_ka, peak_us, open_us, open_ka, joules = SPEC_GRID[key]
    c = b.circuit(cap, loop)
    assert b.peak_amps(c) / 1e3 == pytest.approx(peak_ka, abs=0.05)
    assert b.peak_seconds(c) * 1e6 == pytest.approx(peak_us, abs=0.6)
    o = b.open_at(c, TRIP, 2e-6)
    assert o.open_s * 1e6 == pytest.approx(open_us, abs=0.06)
    # The item's opening currents are from an Euler march and run up to 0.5%
    # high; the closed form and the Runge-Kutta tool agree with each other.
    assert o.open_amps / 1e3 == pytest.approx(open_ka, rel=0.006)
    assert o.open_amps / 1e3 <= open_ka + 0.005
    assert o.inductor_j == pytest.approx(joules, abs=0.12)


@pytest.mark.parametrize("delay", sorted(SPEC_DELAY))
def test_the_delay_table(delay):
    open_us, open_ka, joules = SPEC_DELAY[delay]
    o = b.open_at(BASE, TRIP, delay * 1e-6)
    assert o.open_s * 1e6 == pytest.approx(open_us, abs=0.06)
    assert o.open_amps / 1e3 == pytest.approx(open_ka, rel=0.006)
    assert o.inductor_j == pytest.approx(joules, rel=0.012)


def test_the_real_delay_table():
    got = [
        (round(o.open_s * 1e6, 2), round(o.open_amps), round(o.inductor_j, 2))
        for o in (b.open_at(BASE, TRIP, d * 1e-6) for d in b.DELAY_CHOICES_US)
    ]
    assert got == [(4.15, 3284, 5.39), (5.15, 4064, 8.26), (8.15, 6372, 20.3), (13.15, 10109, 51.1)]


def test_inductor_energy_grows_with_delay_and_opening_current_falls_with_inductance():
    joules = [b.open_at(BASE, TRIP, d * 1e-6).inductor_j for d in b.DELAY_CHOICES_US]
    assert joules == sorted(joules) and len(set(joules)) == len(joules)
    for cap in b.CAP_CHOICES_MF:
        opens = [b.open_at(b.circuit(cap, loop), TRIP, 2e-6) for loop in b.LOOP_CHOICES_UH]
        amps = [o.open_amps for o in opens]
        assert amps == sorted(amps, reverse=True)
        # More inductance: a slower rise, so less current, but the half L I
        # squared still grows.
        assert [o.inductor_j for o in opens] == sorted(o.inductor_j for o in opens)


def test_the_opening_current_does_not_follow_the_capacitance():
    """The item asked for under 0.1% across a fourfold change in C. The
    closed form gives 0.12 to 0.15% at the 2 us delay; the residual is the
    second-order term of the slope during the delay."""
    for loop in b.LOOP_CHOICES_UH:
        amps = [b.open_at(b.circuit(cap, loop), TRIP, 2e-6).open_amps for cap in b.CAP_CHOICES_MF]
        spread = max(amps) / min(amps) - 1
        assert 0.001 < spread < 0.002, (loop, spread)
        peaks = [b.peak_amps(b.circuit(cap, loop)) for cap in b.CAP_CHOICES_MF]
        assert 0.6 < max(peaks) / min(peaks) - 1 < 0.85
        # The trip pins the current at I_trip whatever C is, so C only acts
        # during the delay: the slope there is (V/L)(1 - ... - t^2/2LC).
        mid = b.open_at(b.circuit(4.0, loop), TRIP, 2e-6)
        tt, tau = mid.trip_s, 2e-6
        shape = (tt * tt + tt * tau + tau * tau / 3) / 2
        d_w0sq = (1 / 2e-3 - 1 / 8e-3) / (loop * 1e-6)
        predicted = 800 / (loop * 1e-6) * tau * d_w0sq * shape / mid.open_amps
        assert spread == pytest.approx(predicted, rel=0.05)
    # At the longest delay offered it is still under 2%.
    worst = max(s.spread_percent for s in presets.race_response().spreads)
    assert 1.5 < worst < 2.0


def test_a_millisecond_breaker_lets_everything_out():
    for open_s in (b.MCCB_OPEN_S, b.SPEC_MCCB_OPEN_S):
        s = b.slow_open(BASE, open_s)
        assert s.discharge_over
        assert s.energy_j == pytest.approx(1280.0, rel=1e-6)
        assert s.cap_i2t == pytest.approx(b.total_cap_i2t(BASE), rel=1e-6) == pytest.approx(256_000)
        assert s.peak_amps == pytest.approx(b.peak_amps(BASE))
    # The item's rectifier follow-on, "about 35,000" at 10 ms and 1.5 x rated.
    assert b.slow_open(BASE, 10e-3).rectifier_i2t == pytest.approx(35_156.25)
    assert b.slow_open(BASE, b.MCCB_OPEN_S).rectifier_i2t == pytest.approx(70_312.5)
    # Its first-loop figure belongs to a ring with no diodes.
    assert b.first_loop_i2t_ringing(BASE) == pytest.approx(162_397, abs=1)
    assert b.first_loop_i2t_ringing(BASE) < b.total_cap_i2t(BASE)


def test_the_54_volt_bus_cannot_reach_its_own_trip():
    low = b.circuit(b.DEFAULT_CAP_MF, b.DEFAULT_LOOP_UH, volts=54)
    assert b.peak_amps(low) == pytest.approx(2724, abs=1)
    assert b.peak_amps(low) < b.CF_RATED_AMPS < presets.CF_TRIP_AMPS
    assert b.open_at(low, presets.CF_TRIP_AMPS, 2e-6) is None
    assert b.stored_joules(low) / b.stored_joules(BASE) == pytest.approx((54 / 800) ** 2)
    # The peak scales with voltage and nothing else.
    assert b.peak_amps(low) / b.peak_amps(BASE) == pytest.approx(54 / 800)


# --- three damping regimes ---------------------------------------------------------


def _critical_ohms(c: b.Circuit) -> float:
    return 2.0 * math.sqrt(c.henries / c.farads)


@pytest.mark.parametrize("factor, kind", [(0.2, "underdamped"), (1.0, "critical"), (5.0, "overdamped")])
def test_every_regime_satisfies_the_circuit_equation(factor, kind):
    c = BASE._replace(ohms=_critical_ohms(BASE) * factor)
    assert b.regime(c) == kind
    h = 1e-9
    for t in (2e-6, 2e-5, 6e-5):
        i, v = b.ringing(t, c)
        di = (b.ringing(t + h, c)[0] - b.ringing(t - h, c)[0]) / (2 * h)
        dv = (b.ringing(t + h, c)[1] - b.ringing(t - h, c)[1]) / (2 * h)
        assert c.henries * di == pytest.approx(v - c.ohms * i, rel=1e-5, abs=1e-3)
        assert c.farads * dv == pytest.approx(-i, rel=1e-5)
    assert b.ringing(0.0, c) == pytest.approx((0.0, c.volts))
    assert b.ringing(h, c)[0] / h == pytest.approx(c.volts / c.henries, rel=1e-3)
    # The peak is where the slope is zero.
    tp = b.peak_seconds(c)
    assert b.ringing(tp, c)[0] > b.ringing(tp * 0.99, c)[0]
    assert b.ringing(tp, c)[0] > b.ringing(tp * 1.01, c)[0]


def test_the_regimes_meet_at_critical_damping():
    rc = _critical_ohms(BASE)
    at = b.peak_amps(BASE._replace(ohms=rc))
    assert b.peak_amps(BASE._replace(ohms=rc * (1 - 1e-6))) == pytest.approx(at, rel=1e-5)
    assert b.peak_amps(BASE._replace(ohms=rc * (1 + 1e-6))) == pytest.approx(at, rel=1e-5)
    # Critically damped peak: (V/L)(1/alpha)/e = 2V/(eR).
    assert at == pytest.approx(2 * BASE.volts / (math.e * rc), rel=1e-9)
    assert b.bus_empty_seconds(BASE._replace(ohms=rc * 5)) == math.inf


@pytest.mark.parametrize("ohms", [0.004, 0.005, 0.0316227766, 0.2])
def test_the_real_forms_agree_with_fault_pys_complex_form(ohms):
    c = BASE._replace(ohms=ohms)
    loop = fault.Loop(c.volts, c.henries, c.ohms, c.farads)
    for t in (1e-6, 5e-6, 5e-5, 2e-4, 2e-3):
        assert b.current_amps(t, c) == pytest.approx(fault.current_amps(t, loop), rel=1e-6, abs=1e-6)
        assert b.cap_volts(t, c) == pytest.approx(fault.bus_volts_at(t, loop), rel=1e-6, abs=1e-6)
    assert b.peak_seconds(c) == pytest.approx(fault.peak_seconds(loop), rel=1e-6)


def test_simpson_agrees_with_the_energy_balance():
    for cap, loop in GRID:
        c = b.circuit(cap, loop)
        for t in (5e-6, 5e-5, 1e-3):
            assert b.i2t_simpson(t, c, 4000) == pytest.approx(b.i2t_balance(t, c), rel=2e-4)


# --- the second implementation ---------------------------------------------------


@pytest.mark.parametrize("cap, loop", GRID)
def test_runge_kutta_agrees_on_the_unprotected_discharge(cap, loop):
    c = b.circuit(cap, loop)
    u = tool.unprotected(c.volts, cap, loop)
    assert u["peak"] == pytest.approx(b.peak_amps(c), rel=0.005)
    assert u["peak"] == pytest.approx(b.peak_amps(c), rel=1e-5)
    assert u["peak_t"] == pytest.approx(b.peak_seconds(c), rel=0.005)
    assert u["amps"] == pytest.approx(b.current_amps(2e-3, c), rel=0.005)
    assert u["i2t"] == pytest.approx(b.i2t_balance(2e-3, c), rel=0.005)


@pytest.mark.parametrize("cap, loop", GRID)
@pytest.mark.parametrize("delay", b.DELAY_CHOICES_US)
def test_runge_kutta_agrees_on_every_opening(cap, loop, delay):
    c = b.circuit(cap, loop)
    mine = b.open_at(c, TRIP, delay * 1e-6)
    theirs = tool.sscb(c.volts, cap, loop, TRIP, delay)
    assert theirs["trip_t"] == pytest.approx(mine.trip_s, rel=0.005)
    assert theirs["t"] == pytest.approx(mine.open_s, rel=0.005)
    assert theirs["amps"] == pytest.approx(mine.open_amps, rel=0.005)
    assert theirs["amps"] == pytest.approx(mine.open_amps, rel=1e-6)
    assert theirs["inductor_j"] == pytest.approx(mine.inductor_j, rel=0.005)
    assert theirs["i2t"] == pytest.approx(mine.i2t, rel=0.005)
    assert theirs["volts"] == pytest.approx(mine.cap_volts, rel=1e-6)


def test_runge_kutta_agrees_on_every_preset():
    """The item's acceptance: 0.5% on every preset."""
    for pid in presets.PRESET_IDS:
        run = presets.preset_run(pid)
        if run.breaker == "mccb":
            got = tool.unprotected(run.volts, run.cap_mf, run.loop_uh, end_s=b.MCCB_OPEN_S)
            assert got["peak"] == pytest.approx(run.peak_amps, rel=0.005)
            assert got["i2t"] == pytest.approx(run.let_through, rel=0.005)
            assert got["resistor_j"] == pytest.approx(run.energy_to_fault_joules, rel=0.005)
        elif run.open_us is None:
            got = tool.integrate(run.volts, run.cap_mf * 1e-3, run.loop_uh * 1e-6, run.ohms,
                                 2e-3, run.trip_amps, run.delay_us * 1e-6)
            assert got["trip_t"] is None
            assert got["peak"] == pytest.approx(run.peak_amps, rel=0.005)
        else:
            got = tool.sscb(run.volts, run.cap_mf, run.loop_uh, run.trip_amps, run.delay_us)
            assert got["t"] * 1e6 == pytest.approx(run.open_us, rel=0.005)
            assert got["amps"] == pytest.approx(run.open_amps, rel=0.005)
            assert got["inductor_j"] == pytest.approx(run.inductor_joules_at_open, rel=0.005)
            assert got["i2t"] == pytest.approx(run.let_through, rel=0.005)


def test_runge_kutta_agrees_on_the_bare_ring_and_the_page_circuit():
    assert tool.first_ring_i2t(800, 4, 1) == pytest.approx(b.first_loop_i2t_ringing(BASE), rel=0.005)
    page = b.circuit(b.PAGE_CIRCUIT_MF, b.PAGE_CIRCUIT_UH, ohms=b.PAGE_CIRCUIT_OHMS)
    assert (page.farads, page.henries, page.ohms) == (20e-3, 2e-6, 4e-3)
    theirs = tool.sscb(800, b.PAGE_CIRCUIT_MF, b.PAGE_CIRCUIT_UH, TRIP, 2.0, b.PAGE_CIRCUIT_OHMS)
    mine = b.open_at(page, TRIP, 2e-6)
    assert theirs["amps"] == pytest.approx(mine.open_amps, rel=0.005)
    # Five times the capacitance of the 4 mF, 2 uH cell: the same opening
    # current to 0.2%.
    assert mine.open_amps == pytest.approx(b.open_at(b.circuit(4, 2), TRIP, 2e-6).open_amps, rel=0.002)


def test_the_spec_documents_tables_are_the_tools():
    text = tool.DOC.read_text()
    block = text.split(tool.BEGIN, 1)[1].split(tool.END, 1)[0]
    assert block.strip() == tool.tables().strip()


# --- the route -----------------------------------------------------------------------


def test_the_route_serves_the_grid_and_tags_every_input():
    r = client.get("/api/faultrace").json()
    assert (r["busVolts"], r["ratedAmps"], r["tripAmps"]) == (800, 1250.0, 2500.0)
    assert len(r["cells"]) == 9 and all(len(c["sscb"]) == 4 for c in r["cells"])
    assert len(r["spreads"]) == 12
    assert {i["tag"] for i in r["inputs"]} == {"source", "derived", "estimate"}
    tags = {i["id"]: i["tag"] for i in r["inputs"]}
    for circuit_value in ("cap", "loop", "ohms", "trip", "delay", "mccb", "rectifier"):
        assert tags[circuit_value] == "estimate"
    assert "estimate" in r["intro"]
    base = next(c for c in r["cells"] if (c["capMf"], c["loopUh"]) == (4.0, 1.0))
    assert base["peakAmps"] == 40357.5 and base["slopeAmpsPerUs"] == 800.0
    assert base["sscb"][1]["openAmps"] == 4063.68 and base["sscb"][1]["inductorJoules"] == 8.25675
    assert base["mccb"]["energyJoules"] == 1280.0 and base["mccb"]["openMs"] == 20.0
    assert r["lowVoltage"]["reachesTrip"] is False and r["lowVoltage"]["peakAmps"] == 2724.13
    assert r["pageCircuit"]["opening"]["openAmps"] == pytest.approx(3287.89)
    assert r["run"]["id"] == "base" and r["presets"] == ["base", "slow-sscb", "mccb", "54v"]


def test_the_presets_and_the_callers_own_circuit():
    runs = {p: client.get("/api/faultrace", params={"preset": p}).json()["run"] for p in presets.PRESET_IDS}
    assert runs["base"]["openAmps"] == 4063.68
    assert runs["slow-sscb"]["openAmps"] == 10109.1
    assert runs["mccb"]["energyToFaultJoules"] == 1280.0 and runs["mccb"]["breaker"] == "mccb"
    assert runs["54v"]["openUs"] is None and runs["54v"]["volts"] == 54
    # The step ledger: energy only rises, and the last step is the opening.
    steps = runs["base"]["steps"]
    energy = [s["energyToFaultJoules"] for s in steps]
    assert energy == sorted(energy)
    assert steps[-1]["amps"] == pytest.approx(runs["base"]["openAmps"], rel=1e-5)
    assert steps[-1]["inductorJoules"] == pytest.approx(runs["base"]["inductorJoulesAtOpen"], rel=1e-5)
    custom = client.get("/api/faultrace", params={"cap": 8, "loop": 2, "delay": 5}).json()["run"]
    assert custom["id"] == "custom" and custom["openAmps"] == pytest.approx(4451.59)
    slow = client.get("/api/faultrace", params={"breaker": "mccb", "cap": 2}).json()["run"]
    assert slow["energyToFaultJoules"] == 640.0
    assert client.get("/api/faultrace", params={"preset": "arc"}).status_code == 404
    assert client.get("/api/faultrace", params={"breaker": "fuse"}).status_code == 404
    assert client.get("/api/faultrace", params={"cap": 0}).status_code == 422
    assert client.get("/api/faultrace", params={"loop": 1000}).status_code == 422
    assert client.get("/api/faultrace", params={"delay": -1}).status_code == 422


def test_every_reading_level_serves_the_same_numbers():
    base = client.get("/api/faultrace").json()
    seen = {base["intro"]}
    for level in (1, 2, 4, 5):
        r = client.get("/api/faultrace", params={"level": level}).json()
        seen.add(r["intro"])
        assert r["run"]["summary"] != base["run"]["summary"]
        for key in ("cells", "spreads", "lowVoltage", "pageCircuit", "inputs"):
            assert r[key] == base[key]
    assert len(seen) == 5


def test_the_other_routes_are_untouched():
    assert "run" not in client.get("/api/fault").json()
    assert "race" not in client.get("/api/powerpath").json()


def test_the_tour_beat_sits_between_the_dc_beat_and_storage_and_leaves_the_signature():
    from app.tour import TOUR_RESPONSE

    ids = [s.id for s in TOUR_RESPONSE.tour.steps]
    at = ids.index("the-breakers-race")
    assert ids[at - 1] == "direct-current-has-no-zero" and ids[at + 1] == "storage-on-the-bus"
    assert "same-megawatt-fewer-amps" in ids and len(ids) == 9
    beat = TOUR_RESPONSE.tour.steps[at]
    assert "estimate" in beat.script and "protection" in beat.region_ids
    for level in (1, 3, 5):
        body = client.get("/api/tour", params={"level": level}).json()
        script = body["tour"]["steps"][at]["script"]
        assert "estimate" in script
