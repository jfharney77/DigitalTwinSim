"""How warm the coolant can be (DCI-383).

Three kinds of check. The lemmas of ``spec_supply_temperature.md`` as
properties of ``app.supply``; the numbers the spec's tables print, pinned; and
the second implementation, ``tools/xe9685l_supply_tables.py``, run and
compared figure by figure. That tool reaches each figure another way (Lambert
W where the backend runs Newton, bisection where the backend has a closed
form, and a forward-Euler integration), so a figure here that moves has moved
in two programs that share no code and no method.
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import supply as s
from app.engine import (
    COOLANT_CP_J_PER_KG_K,
    COOLANT_DENSITY_KG_PER_L,
    FLOW_LPM,
    GPU_FULL_WATTS,
    _LOADS,
    _gpus,
    coolant_rise_c,
    simulate,
)
from app.main import app
from twinkit.testing import assert_engine_is_pure

BACKEND = Path(__file__).resolve().parents[1]
TOOL = BACKEND.parents[1] / "tools" / "xe9685l_supply_tables.py"

CHAIN, GPU = s.chain_for(), s.gpu_for()
FOULS = (1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0)
INLETS = [10.0 + 0.5 * i for i in range(141)]          # 10 to 80 °C

client = TestClient(app)


def _cases():
    for layout in s.LAYOUTS:
        for foul in FOULS:
            for cap in (False, True):
                yield s.chain_for(layout, foul), s.gpu_for(cap)


def test_supply_is_pure():
    assert_engine_is_pure(s)


# --- the engine figures the chain stands on -------------------------------------

def test_the_inputs_are_the_engines():
    """2 L/min a plate on Dow's 40 °C row: 132.64 W/K, so R_eff is
    0.03577 K/W. The catalog item wrote 0.0359 from 1.02 kg/L and
    3.80 kJ/(kg·K), figures the engine does not use."""
    assert CHAIN.flow_lpm == 2.0
    assert CHAIN.capacity_w_per_k == pytest.approx(
        2.0 / 60 * COOLANT_DENSITY_KG_PER_L * COOLANT_CP_J_PER_KG_K)
    assert CHAIN.capacity_w_per_k == pytest.approx(132.644, abs=1e-3)
    assert CHAIN.r_eff == pytest.approx(0.0357695, abs=1e-7)
    assert (GPU.p_full_w, GPU.leak_ref_w, GPU.dyn_full_w) == (1000.0, 120.0, 880.0)
    assert GPU.watts(s.T_REF_C, 1.0) == pytest.approx(GPU_FULL_WATTS)


def test_the_flow_split_closes_on_the_engines_coolant_rise():
    """Sixteen of the 20 L/min through eight GPU plates at 1,000 W each and
    four through the processor and switch plates: the flow-weighted mix of
    the two outlets is the rise the engine prints at full load."""
    load = _LOADS[-1]
    gpu_w = sum(w for r, w in load.items() if r in _gpus())
    liquid = simulate()[-1].liquid_watts
    assert gpu_w == 8 * GPU_FULL_WATTS
    per_lpm = COOLANT_DENSITY_KG_PER_L * COOLANT_CP_J_PER_KG_K / 60
    gpu_rise = GPU_FULL_WATTS / CHAIN.capacity_w_per_k
    other_rise = (liquid - gpu_w) / ((FLOW_LPM - s.GPU_FLOW_LPM) * per_lpm)
    mixed = (s.GPU_FLOW_LPM * gpu_rise + (FLOW_LPM - s.GPU_FLOW_LPM) * other_rise) / FLOW_LPM
    assert mixed == pytest.approx(liquid / (FLOW_LPM * per_lpm), rel=1e-12)
    assert round(mixed, 1) == coolant_rise_c(liquid, FLOW_LPM) == 6.9
    assert gpu_rise == pytest.approx(7.539, abs=1e-3)


def test_the_ledgers_thousand_watts_is_one_supply_temperature():
    """The trace's 1,000 W a GPU is what this model gives at a 65 °C die,
    which is a 29.2 °C supply. Warmer water means more watts than the ledger
    carries: 1,070 W at 40 °C."""
    at = 65.0 - CHAIN.r_eff * 1000.0
    assert at == pytest.approx(29.2305, abs=1e-4)
    assert s.fixed_point(CHAIN, GPU, at) == pytest.approx(65.0, abs=1e-9)
    assert s.governed(CHAIN, GPU, 40.0).gpu_watts == pytest.approx(1070.12, abs=0.01)


# --- Lemma 1: existence, and the solver near the tangency -------------------------

@pytest.mark.parametrize("foul", FOULS)
@pytest.mark.parametrize("clock", [0.5, 0.8, 1.0])
def test_the_balance_is_convex_with_its_minimum_at_the_tangency(foul, clock):
    chain = s.chain_for(foul=foul)
    _, t_star = s.tangency(chain, GPU)
    grid = [t_star - 80 + 0.1 * i for i in range(1601)]
    g = [s.balance(chain, GPU, 30.0, clock, t) for t in grid]
    assert all(a + c - 2 * b > 0 for a, b, c in zip(g, g[1:], g[2:]))
    assert min(range(len(g)), key=g.__getitem__) == 800
    assert s.loop_gain(chain, GPU, t_star) == pytest.approx(1.0, rel=1e-12)


@pytest.mark.parametrize("foul", FOULS)
@pytest.mark.parametrize("clock", [0.5, 0.8, 1.0])
def test_a_fixed_point_exists_exactly_up_to_the_runaway_inlet(foul, clock):
    """None just above the closed-form threshold, a root just below it, and
    at the threshold itself the root is the tangency temperature."""
    chain = s.chain_for(foul=foul)
    run = s.runaway_inlet(chain, GPU, clock)
    _, t_star = s.tangency(chain, GPU)
    assert s.fixed_point(chain, GPU, run + 1e-9, clock) is None
    assert s.fixed_point(chain, GPU, run + 5.0, clock) is None
    near = s.fixed_point(chain, GPU, run - 1e-9, clock)
    # A square-root approach: 1e-9 K of inlet is about 1e-4 K of die here.
    assert near is not None and 0 <= t_star - near < 0.01
    for below in (0.01, 1.0, 10.0, 40.0):
        root = s.fixed_point(chain, GPU, run - below, clock)
        assert root is not None and root < t_star
        assert s.balance(chain, GPU, run - below, clock, root) == pytest.approx(0.0, abs=1e-9)
        assert s.loop_gain(chain, GPU, root) < 1.0


def test_the_root_found_is_the_lower_one():
    """At 45 °C supply the balance has two roots, 85.09 and 144.89 °C. The
    solver returns the lower; the balance is negative between them."""
    root = s.fixed_point(CHAIN, GPU, 45.0)
    assert root == pytest.approx(85.088, abs=1e-3)
    assert s.balance(CHAIN, GPU, 45.0, 1.0, 144.89) == pytest.approx(0.0, abs=1e-2)
    assert s.balance(CHAIN, GPU, 45.0, 1.0, 110.0) < 0


# --- Lemma 2: the amplification -----------------------------------------------------

@pytest.mark.parametrize("inlet", [25.0, 35.0, 45.0, 55.0, 59.0])
def test_a_kelvin_of_supply_is_one_over_one_minus_gain_at_the_die(inlet):
    h = 1e-4
    lo, hi = (s.fixed_point(CHAIN, GPU, inlet + d) for d in (-h, h))
    gain = s.loop_gain(CHAIN, GPU, s.fixed_point(CHAIN, GPU, inlet))
    assert (hi - lo) / (2 * h) == pytest.approx(1.0 / (1.0 - gain), rel=1e-5)


def test_loop_gain_at_the_stated_die_temperatures():
    got = {t: round(s.loop_gain(CHAIN, GPU, t), 4) for t in (65.0, 85.0, 88.0)}
    assert got == {65.0: 0.1488, 85.0: 0.2975, 88.0: 0.3301}
    assert 1 / (1 - got[88.0]) == pytest.approx(1.493, abs=1e-3)


# --- Lemmas 3 and 4: the governor ----------------------------------------------------

def test_the_die_limit_is_below_the_tangency_at_every_fouling_served():
    """Lemma 3's condition, T_max < T*, holds for every fouling the endpoint
    accepts, so the governed die sits on the stable root."""
    for foul in FOULS:
        for layout in s.LAYOUTS:
            assert s.tangency(s.chain_for(layout, foul), GPU)[1] > GPU.t_max_c


def test_the_governed_point_is_a_steady_state_under_every_limit():
    for chain, gpu in _cases():
        for inlet in INLETS:
            p = s.governed(chain, gpu, inlet)
            if p.state == "runaway":
                assert p.die_c is None and inlet > s.runaway_inlet(chain, gpu, gpu.clock_min)
                continue
            assert s.balance(chain, gpu, inlet, p.clock, p.die_c) == pytest.approx(0.0, abs=1e-8)
            assert p.gpu_watts == pytest.approx(gpu.watts(p.die_c, p.clock), abs=1e-8)
            assert p.loop_gain < 1.0
            if p.state == "over-limit":
                assert p.clock == gpu.clock_min and p.die_c > gpu.t_max_c
                continue
            assert p.die_c <= gpu.t_max_c + 1e-9
            if gpu.cap_w is not None:
                assert p.gpu_watts <= gpu.cap_w + 1e-8
            if p.state == "full":
                assert p.clock == 1.0 and p.limited_by == "none"
            else:
                assert gpu.clock_min <= p.clock < 1.0
                assert p.limited_by in ("temperature", "power cap")


def test_the_governed_clock_is_the_highest_allowed():
    """A hair more clock than the governor chose breaks a limit."""
    for chain, gpu in _cases():
        for inlet in INLETS[::7]:
            p = s.governed(chain, gpu, inlet)
            if p.state != "throttled":
                continue
            die = s.fixed_point(chain, gpu, inlet, p.clock + 1e-6)
            watts = gpu.watts(die, p.clock + 1e-6)
            over_t = die > gpu.t_max_c
            over_p = gpu.cap_w is not None and watts > gpu.cap_w
            assert over_t or over_p


def test_the_clock_never_rises_with_supply_or_with_fouling():
    for layout in s.LAYOUTS:
        for cap in (False, True):
            gpu = s.gpu_for(cap)
            table = [
                [s.march(s.chain_for(layout, foul), gpu, t)[-1].clock for t in INLETS]
                for foul in FOULS
            ]
            for row in table:
                assert all(a >= b for a, b in zip(row, row[1:]))
            for a, b in zip(table, table[1:]):
                assert all(x >= y for x, y in zip(a, b))


def test_a_power_cap_is_a_die_temperature_limit():
    """Lemma 4: at a steady state T = inlet + R P, so holding P to 1,000 W
    holds the die to inlet + R x 1,000 W, which is the die temperature a
    constant-power model reports."""
    capped = s.gpu_for(cap=True)
    for inlet in (30.0, 35.0, 40.0, 45.0, 50.0):
        p = s.governed(CHAIN, capped, inlet)
        assert p.limited_by == "power cap" and p.gpu_watts == pytest.approx(1000.0)
        assert p.die_c == pytest.approx(s.blind_die(CHAIN, capped, inlet))
    assert s.governed(CHAIN, capped, 55.0).limited_by == "temperature"
    assert s.governed(CHAIN, capped, 55.0).clock == pytest.approx(s.governed(CHAIN, GPU, 55.0).clock)
    # The cap never buys clock.
    for inlet in INLETS:
        assert s.governed(CHAIN, capped, inlet).clock <= s.governed(CHAIN, GPU, inlet).clock + 1e-12


def test_the_states_past_the_floor():
    floor = s.floor_inlet(CHAIN, GPU)
    assert floor == pytest.approx(73.283, abs=1e-3)
    assert s.governed(CHAIN, GPU, floor - 0.01).state == "throttled"
    over = s.governed(CHAIN, GPU, floor + 0.01)
    assert over.state == "over-limit" and over.die_c > 88.0
    fouled = s.chain_for(foul=4.0)
    gone = s.governed(fouled, GPU, 80.0)
    assert gone.state == "runaway" and gone.die_c is None and gone.clock == 0.5


# --- the numbers the spec prints ---------------------------------------------------------

def test_the_clean_plate_table():
    got = {
        t: (round(p.die_c, 2), round(p.gpu_watts, 1), round(p.clock, 4))
        for t in (25.0, 30.0, 40.0, 45.0, 50.0, 55.0, 60.0, 65.0)
        for p in [s.governed(CHAIN, GPU, t)]
    }
    assert got == {
        25.0: (60.10, 981.3, 1.0),
        30.0: (65.91, 1003.8, 1.0),
        40.0: (78.28, 1070.1, 1.0),
        45.0: (85.09, 1120.7, 1.0),
        50.0: (88.0, 1062.4, 0.9622),
        55.0: (88.0, 922.6, 0.8933),
        60.0: (88.0, 782.8, 0.8147),
        65.0: (88.0, 643.0, 0.7216),
    }


def test_the_headline_limits():
    """47.0 and 59.6 °C; the catalog item wrote 46.9 and 59.5 on coolant
    figures the engine does not use."""
    assert s.full_clock_limit(CHAIN, GPU) == pytest.approx(46.998, abs=1e-3)
    assert s.runaway_supply(CHAIN, GPU) == pytest.approx(59.648, abs=1e-3)
    assert s.blind_limit(CHAIN, GPU) == pytest.approx(52.230, abs=1e-3)
    assert s.tangency(CHAIN, GPU) == pytest.approx((806.66, 119.98), abs=0.01)


def test_a_leakage_blind_model_reads_the_die_cool():
    gap = {t: round(s.governed(CHAIN, GPU, t).die_c - s.blind_die(CHAIN, GPU, t), 2)
           for t in (30.0, 40.0, 45.0)}
    assert gap == {30.0: 0.14, 40.0: 2.51, 45.0: 4.32}
    # Below the 29.2 °C anchor the GPU draws under 1,000 W and it reads warm.
    assert s.governed(CHAIN, GPU, 25.0).die_c < s.blind_die(CHAIN, GPU, 25.0)


def test_the_fouling_table():
    got = {}
    for m in (1.0, 1.5, 2.0, 3.0):
        chain = s.chain_for(foul=m)
        l_star, t_star = s.tangency(chain, GPU)
        got[m] = (round(chain.r_eff, 5), round(l_star, 1), round(t_star, 2),
                  round(s.runaway_supply(chain, GPU), 2), round(s.full_clock_limit(chain, GPU), 2))
    assert got == {
        1.0: (0.03577, 806.7, 119.98, 59.65, 47.00),
        1.5: (0.04177, 690.8, 115.50, 49.89, 40.12),
        2.0: (0.04777, 604.0, 111.63, 40.74, 33.24),
        3.0: (0.05977, 482.8, 105.17, 23.71, 19.49),
    }
    fouled = s.chain_for(foul=2.0)
    assert [round(s.governed(fouled, GPU, t).clock, 4) for t in (35.0, 40.0)] == [0.9837, 0.9348]


def test_the_layouts():
    """Two plates on a path cost 2.0 K of supply at the same total flow and
    8.0 K at half of it. The catalog item's "about 8 K" is the second."""
    limit = {name: s.full_clock_limit(s.chain_for(name), GPU) for name in s.LAYOUTS}
    assert limit == pytest.approx(
        {"parallel": 46.998, "series": 45.019, "series-low-flow": 38.994}, abs=1e-3)
    run = {name: s.runaway_supply(s.chain_for(name), GPU) for name in s.LAYOUTS}
    assert run == pytest.approx(
        {"parallel": 59.648, "series": 57.878, "series-low-flow": 50.573}, abs=1e-3)
    low = s.chain_for("series-low-flow")
    first, second = s.march(low, GPU, 40.0)
    assert second.inlet_c == pytest.approx(40.0 + first.gpu_watts / low.capacity_w_per_k)
    assert (round(second.inlet_c, 2), round(second.clock, 4)) == (48.07, 0.9868)
    assert round(s.march(low, GPU, 30.0)[1].inlet_c, 2) == 37.57
    same = s.chain_for("series")
    assert same.flow_lpm == 4.0 and same.r_eff < CHAIN.r_eff
    assert [p.state for p in s.march(same, GPU, 45.0)] == ["full", "full"]
    assert [p.state for p in s.march(same, GPU, 45.1)] == ["full", "throttled"]


def test_the_cap_table():
    capped = s.gpu_for(cap=True)
    assert s.full_clock_limit(CHAIN, capped) == pytest.approx(29.231, abs=1e-3)
    got = [round(s.governed(CHAIN, capped, t).clock, 4) for t in (30.0, 40.0, 45.0, 50.0, 55.0)]
    assert got == [0.9986, 0.9758, 0.9606, 0.9421, 0.8933]


def test_the_sensitivities_served():
    rows = {r.id: (r.full_clock_limit_c, r.runaway_supply_c) for r in s.sensitivity("parallel", 1.0, False)}
    assert rows == {
        "leak-8": (48.7, 69.9), "leak-16": (45.3, 52.8), "leak-20": (43.5, 47.8),
        "doubling-15": (44.1, 46.9), "doubling-30": (49.2, 90.3),
        "tmax-83": (43.5, 59.6), "tmax-93": (50.2, 59.6),
        "rjc-015": (52.7, 68.4), "rjc-025": (41.3, 51.5),
        "flow-075": (45.6, 57.5), "flow-150": (48.4, 61.8),
        "isothermal": (46.5, 59.0),
    }


# --- the endpoint ---------------------------------------------------------------------------

def test_the_endpoint_at_its_defaults():
    body = client.get("/api/supply").json()
    assert (body["supplyC"], body["foul"], body["layout"], body["cap"]) == (40.0, 1.0, "parallel", False)
    assert body["plates"] == [{
        "inletC": 40.0, "clock": 1.0, "dieC": 78.28, "gpuWatts": 1070.1,
        "leakageWatts": 190.1, "loopGain": 0.2357, "amplification": 1.308,
        "blindDieC": 75.77, "state": "full", "limitedBy": "none",
    }]
    assert body["limits"] == {
        "rEffKPerW": 0.03577, "capacityWPerK": 132.64, "leakStarW": 806.7,
        "tStarC": 119.98, "fullClockLimitC": 47.0, "runawaySupplyC": 59.65,
        "floorLimitC": 73.28, "blindLimitC": 52.23,
    }
    assert [p["supplyC"] for p in body["curve"]] == [float(t) for t in range(20, 66)]
    assert {c["basis"] for c in body["constants"]} == {"Dell, through a summary", "Dow", "estimate"}
    assert [r["temperatureC"] for r in body["references"]] == [40.0, 45.0]
    assert len(body["notes"]) == 3


def test_the_endpoint_takes_the_what_ifs():
    body = client.get("/api/supply", params={
        "supply_c": 40, "foul": 2, "layout": "series-low-flow", "cap": 1}).json()
    assert len(body["plates"]) == 2 and body["cap"] is True
    assert body["plates"][1]["inletC"] > 40.0
    assert body["limits"]["fullClockLimitC"] < 33.24
    hot = client.get("/api/supply", params={"supply_c": 80, "foul": 4}).json()
    assert hot["plates"][0]["state"] == "runaway" and hot["plates"][0]["dieC"] is None


def test_the_endpoint_refuses_what_it_cannot_answer():
    assert client.get("/api/supply", params={"layout": "ring"}).status_code == 404
    for bad in ({"supply_c": 5}, {"supply_c": 81}, {"foul": 0.5}, {"foul": 4.5}, {"cap": 2}):
        assert client.get("/api/supply", params=bad).status_code == 422


def test_the_notes_change_register_and_not_numbers():
    by_level = {n: client.get("/api/supply", params={"level": n}).json() for n in (1, 2, 3, 4, 5)}
    notes = [tuple(by_level[n]["notes"]) for n in (1, 2, 3, 4, 5)]
    assert len(set(notes)) == 5
    for n in (1, 2, 4, 5):
        assert {k: v for k, v in by_level[n].items() if k != "notes"} == {
            k: v for k, v in by_level[3].items() if k != "notes"}
    for text in ("47.0 °C", "4.3 K", "1.49 times", "59.6 °C", "33.2 °C", "45.0 °C", "39.0 °C", "29.2 °C"):
        assert any(text in note for note in by_level[3]["notes"]), text


def test_no_earlier_answer_moved():
    """``golden_before_supply.json`` is the digest store as it stood before
    this endpoint existed. Every route in it is still in the store with the
    same digest: the power-on trace, its scenarios and the load sweep do not
    read ``supply.py``."""
    def digests(name):
        rows = json.loads((BACKEND / "tests" / name).read_text())["routes"]
        return {row["route"]: row["sha256"] for row in rows}

    before, now = digests("golden_before_supply.json"), digests("golden.json")
    assert before and all(now.get(route) == value for route, value in before.items())
    assert sorted(set(now) - set(before)) == sorted(
        ["GET /api/supply"] + [f"GET /api/supply?level={n}" for n in (1, 2, 3, 4, 5)])


# --- the second implementation ------------------------------------------------------------------

@pytest.fixture(scope="module")
def tool():
    done = subprocess.run([sys.executable, str(TOOL), "--json"],
                          capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


def test_the_tool_shares_no_code_with_the_backend():
    """Standard library only, by its imports."""
    imported = set()
    for node in ast.walk(ast.parse(TOOL.read_text())):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module)
    assert imported == {"__future__", "json", "math", "sys"}


TOL = dict(rel=1e-7, abs=1e-6)


def test_both_implementations_agree_on_the_clean_table(tool):
    assert tool["r_eff"] == pytest.approx(CHAIN.r_eff, rel=1e-9)
    assert tool["capacity_w_per_k"] == pytest.approx(CHAIN.capacity_w_per_k, rel=1e-5)
    assert tool["blind_limit"] == pytest.approx(s.blind_limit(CHAIN, GPU), **TOL)
    for key, row in tool["clean"].items():
        p = s.governed(CHAIN, GPU, float(key))
        assert row["state"] == p.state
        assert (row["clock"], row["die"], row["watts"], row["leak"], row["gain"]) == pytest.approx(
            (p.clock, p.die_c, p.gpu_watts, p.leakage_watts, p.loop_gain), **TOL), key
        assert row["blind_die"] == pytest.approx(s.blind_die(CHAIN, GPU, float(key)), **TOL)
    for key, gain in tool["gain_at"].items():
        assert gain == pytest.approx(s.loop_gain(CHAIN, GPU, float(key)), **TOL)


def test_both_implementations_agree_on_fouling(tool):
    for key, row in tool["fouling"].items():
        chain = s.chain_for(foul=float(key))
        l_star, t_star = s.tangency(chain, GPU)
        assert (row["r_eff"], row["l_star"], row["t_star"]) == pytest.approx(
            (chain.r_eff, l_star, t_star), **TOL)
        # The tool bisects on whether W exists; the backend has the closed form.
        assert row["runaway"] == pytest.approx(s.runaway_inlet(chain, GPU), **TOL)
        assert row["limit"] == pytest.approx(s.full_clock_limit(chain, GPU), **TOL)
        assert row["floor"] == pytest.approx(s.floor_inlet(chain, GPU), **TOL)
        for supply, clock in row["clock_at"].items():
            assert clock == pytest.approx(s.governed(chain, GPU, float(supply)).clock, **TOL)


def test_both_implementations_agree_on_the_layouts(tool):
    for name, row in tool["layouts"].items():
        chain = s.chain_for(name)
        assert row["limit"] == pytest.approx(s.full_clock_limit(chain, GPU), **TOL)
        assert row["runaway"] == pytest.approx(s.runaway_supply(chain, GPU), **TOL)
        for supply, plates in row["at"].items():
            ours = s.march(chain, GPU, float(supply))
            assert len(ours) == len(plates)
            for theirs, p in zip(plates, ours):
                assert (theirs["inlet"], theirs["clock"], theirs["die"], theirs["watts"]) == pytest.approx(
                    (p.inlet_c, p.clock, p.die_c, p.gpu_watts), **TOL)


def test_both_implementations_agree_on_the_cap(tool):
    capped = s.gpu_for(cap=True)
    assert tool["cap"]["limit"] == pytest.approx(s.full_clock_limit(CHAIN, capped), **TOL)
    for supply, row in tool["cap"]["at"].items():
        p = s.governed(CHAIN, capped, float(supply))
        assert (row["clock"], row["die"], row["watts"]) == pytest.approx(
            (p.clock, p.die_c, p.gpu_watts), **TOL)


def test_both_implementations_agree_on_the_sensitivities(tool):
    changes = {
        "base": ({}, {}),
        "leak-8": ({}, {"leak_share": 0.08}), "leak-16": ({}, {"leak_share": 0.16}),
        "leak-20": ({}, {"leak_share": 0.20}),
        "doubling-15": ({}, {"doubling_k": 15.0}), "doubling-25": ({}, {"doubling_k": 25.0}),
        "doubling-30": ({}, {"doubling_k": 30.0}),
        "tmax-83": ({}, {"t_max_c": 83.0}), "tmax-93": ({}, {"t_max_c": 93.0}),
        "rjc-015": ({"r_jc_k_per_w": 0.015}, {}), "rjc-025": ({"r_jc_k_per_w": 0.025}, {}),
        "flow-1.5": ({"flow_lpm": 1.5}, {}), "flow-3": ({"flow_lpm": 3.0}, {}),
        "alpha-2.2": ({}, {"alpha": 2.2}), "alpha-3": ({}, {"alpha": 3.0}),
        "isothermal": ({"isothermal": True}, {}),
    }
    assert set(changes) == set(tool["sensitivity"])
    for name, (chain_kw, gpu_kw) in changes.items():
        chain, gpu = s.chain_for(**chain_kw), s.gpu_for(**gpu_kw)
        row = tool["sensitivity"][name]
        assert row["r_eff"] == pytest.approx(chain.r_eff, rel=1e-9), name
        assert row["limit"] == pytest.approx(s.full_clock_limit(chain, gpu), **TOL), name
        assert row["runaway"] == pytest.approx(s.runaway_inlet(chain, gpu), **TOL), name
        assert row["clock_55"] == pytest.approx(s.governed(chain, gpu, 55.0).clock, **TOL), name


def test_forward_euler_settles_on_the_fixed_point_and_diverges_past_the_threshold(tool):
    """C dT/dt = P(T) - (T - T_in)/R from the inlet temperature, in the
    tool. Below the runaway supply it settles within 0.05 K of the backend's
    root; above it the die passes 400 °C."""
    run = s.runaway_inlet(CHAIN, GPU)
    rows = list(tool["euler"].values())
    assert sum(r["settled"] for r in rows) == 4 and len(rows) == 6
    for r in rows:
        root = s.fixed_point(CHAIN, GPU, r["supply"])
        if r["supply"] < run:
            assert r["settled"] and abs(r["euler"] - root) < 0.05
            assert r["tau"] == pytest.approx(
                CHAIN.r_eff * 200.0 / (1 - s.loop_gain(CHAIN, GPU, root)), rel=1e-6)
        else:
            assert root is None and not r["settled"]
    # The upper root is unstable: 0.01 K above it runs away, below returns.
    assert s.balance(CHAIN, GPU, 45.0, 1.0, tool["upper_root_45"]) == pytest.approx(0.0, abs=1e-6)
    assert tool["from_above_upper"] is False
    assert tool["from_below_upper"] == pytest.approx(s.fixed_point(CHAIN, GPU, 45.0), abs=0.05)


def test_the_tool_closes_on_the_engines_rise_too(tool):
    assert tool["mixed_rise"] == pytest.approx(tool["engine_rise"], rel=1e-12)
    assert round(tool["engine_rise"], 1) == coolant_rise_c(simulate()[-1].liquid_watts, FLOW_LPM)
    assert tool["supply_for_ledger_watts"] == pytest.approx(65.0 - CHAIN.r_eff * 1000.0, **TOL)
