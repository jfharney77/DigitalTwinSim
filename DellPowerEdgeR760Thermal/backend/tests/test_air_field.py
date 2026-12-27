"""DCI-010: the illustrative air field, its conservation identities, and
the pins that show the engine's own trace did not move when it was added."""

from __future__ import annotations

import hashlib
import json
import math

import pytest
from fastapi.testclient import TestClient

from app import airfield
from app.airfield import COLS, ROWS, SOURCES, AirInputs
from app.anatomy import ANATOMY
from app.constants import CONSTANTS, value as C
from app.engine import simulate, simulate_air
from app.main import AIR_GEOMETRY as GEO, app
from app.models import Scenario
from app.presets import BALANCED, DATABASE, GUIDED_SCENARIOS
from twinkit.testing import assert_engine_is_pure

CLIENT = TestClient(app)
CP = C("air_cp")
DEAD = C("air_dead_lane_flow_fraction")
MIX = C("air_lateral_mix_fraction")
NTU = C("air_heatsink_ntu")
FLOW_N = C("heatsink_flow_exponent")
GUIDED = {g.id: g.scenario for g in GUIDED_SCENARIOS}

# Taken from the engine before airfield.py existed (2026-12-05).
DIGESTS = {
    "default": "fc8360b0b36b7790f405c5073d9859337b863fca1c09a2d993e5593222478252",
    "idle-to-full": "d459e93398069bcfe31c2295445c4e7a3e9727d561eaeef2d91e93f8dc3f3e1c",
    "fan-feedback": "183d3b01bff25deab7156db6c71444bf9d98fd4fc4b3af899fd7da4bb3f8235a",
    "kill-a-fan": "829ce55e9f7213c9ff82a62d59acdcedb5250c42727c397b1a603b8b9dfb5afc",
    "350w-problem": "7aa2db8d6b25261e2e882e1a41cf5e7b3898bbbf6d941cabdbb1e50923ae6013",
    "recirculation": "608f3fae79cbf4c62e4061802042307175b24d2a5ab85b24eb7667f2b4cb9757",
    "psu-sweet-spot": "21a635a0dde0991b0e78771649e1527832c1fa43557d1e3518519b4e34a54c9e",
    "altitude": "7e436f80dc7174a27b200766cd33f75e43512929cfd4a966ce8a7c0ba3835a71",
}


def _digest(s: Scenario) -> str:
    tr, log, summ = simulate(s)
    blob = json.dumps(
        [[x.model_dump(by_alias=True) for x in tr],
         [x.model_dump() for x in log], summ.model_dump()],
        sort_keys=True, default=str,
    )
    return hashlib.sha256(blob.encode()).hexdigest()


def _scenario(name: str) -> Scenario:
    if name == "default":
        return Scenario(config=BALANCED, workload=DATABASE)
    return GUIDED[name]


@pytest.mark.parametrize("name", sorted(DIGESTS))
def test_existing_traces_are_byte_identical(name):
    assert _digest(_scenario(name)) == DIGESTS[name]


def field(inp: AirInputs, **kw):
    args = dict(cp=CP, dead_share=DEAD, mix=MIX, ntu=NTU, flow_exponent=FLOW_N)
    args.update(kw)
    return airfield.air_field(inp, GEO, **args)


def test_module_is_pure_and_trace_is_shared():
    assert_engine_is_pure(airfield)
    s = _scenario("kill-a-fan")
    trace, inputs = simulate_air(s)
    assert trace == simulate(s)[0]
    assert len(inputs) == len(trace)
    assert simulate_air(s)[1] == inputs  # deterministic


def test_geometry_comes_from_the_anatomy():
    assert len(GEO.fans) == int(C("fan_count"))
    assert airfield.row_fans(GEO) == [0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5]
    for s in SOURCES:
        dep = airfield.deposit(GEO, s, ())
        assert abs(sum(map(sum, dep)) - 1.0) < 1e-9, s
        # A cell holds the arriving air, so heat in the last column would
        # never be shown. No source reaches it.
        assert all(row[COLS - 1] == 0 for row in dep), s
    assert sum(map(sum, airfield.deposit(GEO, "fans", tuple(range(6))))) == 0


def test_released_heat_by_source_sums_to_air_heat():
    for name in DIGESTS:
        trace, inputs = simulate_air(_scenario(name))
        for st, inp in zip(trace, inputs):
            assert set(inp.heat_w) <= set(SOURCES)
            assert all(v >= 0 for v in inp.heat_w.values())
            assert abs(sum(inp.heat_w.values()) - st.air_heat_w) <= 0.06, (name, st.t)


def test_first_column_is_inlet_and_last_column_mean_is_exhaust():
    """The spec's check, on every tick of every guided scenario and not
    only at steady state. Rows differ at the rear (that is the picture), so
    'equals exhaust' is the flow-weighted mean, which is the energy
    balance."""
    for name in DIGESTS:
        trace, inputs = simulate_air(_scenario(name))
        for st, inp in list(zip(trace, inputs))[::7]:
            f = field(inp)
            assert all(abs(f[r][0] - st.inlet_effective_c) <= 0.006 for r in range(ROWS))
            if not st.powered_on:
                continue
            sh = airfield.flow_shares(GEO, inp.dead_fans, DEAD)
            mean = sum(sh[r] * f[r][COLS - 1] for r in range(ROWS))
            assert abs(mean - st.exhaust_c) <= max(0.02, 1e-4 * abs(st.exhaust_c)), (name, st.t)


def test_energy_balance_at_every_column():
    _, inputs = simulate_air(_scenario("kill-a-fan"))
    for inp in (inputs[100], inputs[-1]):
        f = field(inp)
        sh = airfield.flow_shares(GEO, inp.dead_fans, DEAD)
        g = airfield.conductance(GEO, inp.dead_fans, DEAD, NTU, FLOW_N)
        deps = {s: airfield.deposit(GEO, s, inp.dead_fans, g) for s in SOURCES}
        upstream = 0.0
        for c in range(COLS):
            mean_rise = sum(sh[r] * (f[r][c] - inp.inlet_c) for r in range(ROWS))
            assert abs(mean_rise * inp.m_dot * CP - upstream) < 1e-6 * max(1.0, upstream)
            upstream += sum(
                inp.heat_w[s] * deps[s][r][c] for s in SOURCES for r in range(ROWS)
            )


def test_shapes_and_rises_rebuild_the_direct_field():
    for name in ("kill-a-fan", "350w-problem"):
        _, inputs = simulate_air(_scenario(name))
        for inp in inputs[::53]:
            direct = field(inp)
            sh = airfield.shapes(GEO, inp.dead_fans, DEAD, MIX, ntu=NTU, flow_exponent=FLOW_N)
            rebuilt = airfield.compose(inp.inlet_c, airfield.rises(inp, CP), sh)
            for r in range(ROWS):
                for c in range(COLS):
                    assert abs(direct[r][c] - rebuilt[r][c]) < 1e-9


def _toy(heat: dict[str, float], dead=(), m_dot=0.05) -> AirInputs:
    return AirInputs(True, 20.0, m_dot, tuple(dead), heat)


def test_hand_calculation_full_height_source():
    """The planar source spans every lane. 100 W into 0.05 kg/s of air is
    100 / (0.05 * 1005) = 1.990 K, the same in every lane, at any mixing."""
    for mix in (0.0, MIX, 0.4):
        f = field(_toy({"planar": 100.0}), mix=mix)
        for r in range(ROWS):
            assert abs(f[r][COLS - 1] - (20.0 + 100.0 / (0.05 * 1005))) < 1e-9
            assert f[r][0] == 20.0


def test_hand_calculation_one_lane_no_mixing():
    """With no mixing a lane is a pipe. The OCP card sits at y 40 to 45;
    lane 11 covers y 42.17 to 46, so it takes (45 - 42.17) / 5 = 56.7% of
    the card's heat into 1/12 of the air."""
    f = field(_toy({"ocp": 50.0}), mix=0.0)
    lane_h = ANATOMY.height / ROWS
    frac = (45 - 11 * lane_h) / 5
    expect = 20.0 + 50.0 * frac / ((0.05 / ROWS) * 1005)
    assert abs(f[11][COLS - 1] - expect) < 1e-9
    assert f[0][COLS - 1] == 20.0  # lanes the card does not touch stay cold
    # Upstream of the card nothing has warmed.
    assert f[11][int(52 / (ANATOMY.width / COLS)) - 1] == 20.0


def test_mixing_only_moves_heat_sideways():
    heat = {"cpu1": 200.0, "ocp": 30.0}
    a, b = field(_toy(heat), mix=0.0), field(_toy(heat), mix=0.4)
    mean = lambda f: sum(f[r][COLS - 1] for r in range(ROWS)) / ROWS
    assert abs(mean(a) - mean(b)) < 1e-9
    spread = lambda f: max(f[r][COLS - 1] for r in range(ROWS)) - min(
        f[r][COLS - 1] for r in range(ROWS))
    assert spread(b) < spread(a)


def test_dead_fan_makes_a_pocket_behind_its_own_lane():
    """Same watts, same total flow, fan 3 dead: the air behind fan 3 warms
    more than the air behind any other fan, at every column past the heat."""
    heat = {"backplane": 40.0, "cpu1": 200.0, "cpu2": 200.0, "dimm-a": 30.0,
            "dimm-b": 30.0, "planar": 60.0, "fans": 30.0}
    healthy = field(_toy(heat))
    dead = field(_toy(heat, dead=(2,)))
    rf = airfield.row_fans(GEO)
    c0 = int(46 / (ANATOMY.width / COLS)) + 1  # past the CPU and DIMM zone
    for c in range(c0, COLS):
        rise = [dead[r][c] - healthy[r][c] for r in range(ROWS)]
        behind = min(rise[r] for r in range(ROWS) if rf[r] == 2)
        elsewhere = max(rise[r] for r in range(ROWS) if rf[r] != 2)
        assert behind > elsewhere and behind > 0.5, c
    # No special case: a dead lane with full flow is no pocket at all.
    same = field(_toy(heat, dead=(2,)), dead_share=1.0)
    full = field(_toy({**heat}), dead_share=1.0)
    # (Only the dead fan's own motor heat is missing from its lane.)
    assert max(abs(same[r][COLS - 1] - full[r][COLS - 1]) for r in range(ROWS)) < 0.5


def test_kill_a_fan_scenario_warms_the_dead_lane_most():
    s = _scenario("kill-a-fan")
    kill = next(e for e in s.events if e.action == "kill-fan")
    _, inputs = simulate_air(s)
    before, after = field(inputs[kill.at_s - 1]), field(inputs[kill.at_s])
    rf = airfield.row_fans(GEO)
    rise = [after[r][COLS - 1] - before[r][COLS - 1] for r in range(ROWS)]
    behind = min(rise[r] for r in range(ROWS) if rf[r] == kill.index)
    elsewhere = max(rise[r] for r in range(ROWS) if rf[r] != kill.index)
    assert behind > elsewhere


def test_powered_off_and_all_fans_dead_are_finite():
    off = AirInputs(False, 30.0, 0.0, (), {})
    assert field(off) == [[30.0] * COLS for _ in range(ROWS)]
    f = field(_toy({"cpu1": 100.0}, dead=tuple(range(6))))
    assert all(v == v and abs(v) < 1e6 for row in f for v in row)
    assert abs(sum(airfield.flow_shares(GEO, tuple(range(6)), DEAD)) - 1) < 1e-12


def test_endpoint_serves_shapes_and_rises():
    body = _scenario("kill-a-fan").model_dump(by_alias=True)
    r = CLIENT.post("/api/airfield", json=body)
    assert r.status_code == 200
    j = r.json()
    sim = CLIENT.post("/api/simulate", json=body).json()["trace"]
    assert (j["cols"], j["rows"]) == (COLS, ROWS)
    assert j["sources"] == list(SOURCES)
    assert "llustrative" in j["label"]
    assert len(j["frames"]) == len(sim)
    assert len(j["kernels"]) == 2 and j["kernels"][0]["deadFans"] == []
    for k in j["kernels"]:
        assert len(k["shapes"]) == len(SOURCES)
        assert all(len(s) == ROWS * COLS for s in k["shapes"])
    # What the frontend does with it, against the trace it is drawn beside.
    for fr, st in list(zip(j["frames"], sim))[::41]:
        k = j["kernels"][fr["kernel"]]
        assert fr["inletC"] == st["inletEffectiveC"]
        assert abs(sum(fr["riseK"]) - st["deltaTC"]) <= 0.02
        last = [
            fr["inletC"] + sum(
                rise * k["shapes"][s][r * COLS + COLS - 1]
                for s, rise in enumerate(fr["riseK"])
            )
            for r in range(ROWS)
        ]
        mean = sum(w * v for w, v in zip(k["flowShares"], last))
        assert abs(mean - st["exhaustC"]) <= 0.5
    assert len(r.content) < 400_000
    # Levels change the prose only.
    j1 = CLIENT.post("/api/airfield?level=1", json=body).json()
    assert j1["frames"] == j["frames"] and len(j1["note"]) > len(j["note"])
    assert len(CLIENT.post("/api/airfield?level=5", json=body).json()["note"]) < len(j["note"])


def test_simulate_response_did_not_gain_a_field():
    j = CLIENT.get("/api/simulate").json()
    assert set(j) == {"validations", "trace", "log", "summary"}


def test_throttle_limits_and_warning_margin_are_served():
    """The frontend reads these; it holds no numeric limit of its own."""
    k = CLIENT.get("/api/constants").json()["constants"]
    assert k["cpu_throttle_c"]["value"] == CONSTANTS["cpu_throttle_c"].value == 98
    assert k["gpu_throttle_c"]["value"] == CONSTANTS["gpu_throttle_c"].value == 92
    assert k["throttle_warn_margin_c"]["value"] == 8
    assert k["fan_count"]["value"] == 6


def test_frontend_holds_no_throttle_limit():
    from pathlib import Path
    src = Path(__file__).resolve().parents[2] / "frontend" / "src"
    for name in ("components/Instruments.tsx", "components/ThermalChassisView.tsx",
                 "App.tsx", "margin.ts"):
        text = (src / name).read_text()
        for bad in ("limit={98}", "limit={92}", "limit - 8", "/6 alive"):
            assert bad not in text, (name, bad)


def test_conductance_limits():
    """Lane conductance g_r = w_r * eps(NTU_r) / eps(NTU_live). No dead fan:
    all 1. Large NTU: g -> w (every lane leaves at the surface temperature,
    so the air rises equally). NTU -> 0: g -> w ** n. The dead lane's air
    rises by g / w = eps_dead / eps_live, between 1 and w ** (n - 1)."""
    assert airfield.conductance(GEO, (), DEAD, NTU, FLOW_N) == [1.0] * ROWS
    rf = airfield.row_fans(GEO)
    big = airfield.conductance(GEO, (2,), DEAD, 50.0, FLOW_N)
    small = airfield.conductance(GEO, (2,), DEAD, 1e-9, FLOW_N)
    zero = airfield.conductance(GEO, (2,), DEAD, 0.0, FLOW_N)
    here = airfield.conductance(GEO, (2,), DEAD, NTU, FLOW_N)
    for r in range(ROWS):
        w = DEAD if rf[r] == 2 else 1.0
        assert abs(big[r] - w) < 1e-9
        assert abs(small[r] - w ** FLOW_N) < 1e-6
        assert abs(zero[r] - w ** FLOW_N) < 1e-12
        assert w - 1e-12 <= here[r] <= w ** FLOW_N + 1e-12
    # Hand calculation at the shipped values: NTU_dead = 0.7 * 0.25^-0.35.
    ntu_dead = NTU * DEAD ** (FLOW_N - 1)
    eps = lambda n: 1 - math.exp(-n)
    assert abs(here[rf.index(2)] - DEAD * eps(ntu_dead) / eps(NTU)) < 1e-12
    ratio = eps(ntu_dead) / eps(NTU)
    assert 1.3 < ratio < 1.4  # the dead lane's air rises about 35% more
    # A fully blocked lane takes no heat and the rest still sums to the source.
    assert airfield.conductance(GEO, (2,), 0.0, NTU, FLOW_N)[rf.index(2)] == 0.0


def test_ntu_constant_matches_its_derivation():
    """air_heatsink_ntu's source derives 0.67 from this model's constants,
    with half the CPU resistance taken as fin-to-air convection."""
    h_a = 1.0 / (0.5 * C("cpu_r_th_hp"))
    m = (C("heatsink_ref_cfm") * C("lane_a_share") / 2 * C("cfm_to_m3s")
         * C("air_density_sl"))
    assert abs(h_a / (m * CP) - NTU) < 0.05


def test_air_never_hotter_than_the_hottest_part():
    """Second law: air heated by a surface cannot leave hotter than that
    surface. The uniform-by-area deposit broke this (air 91 C behind an
    85 C processor after kill-a-fan); the conductance split must not. The
    comparison is against the hottest part the engine reports this tick."""
    for name in DIGESTS:
        trace, inputs = simulate_air(_scenario(name))
        for st, inp in list(zip(trace, inputs))[::5]:
            if not st.powered_on:
                continue
            hot = max(st.cpu_temp_c, st.gpu_temp_c, st.drive_temp_c)
            f = field(inp)
            assert max(max(row) for row in f) <= hot, (name, st.t)
