"""DCI-084: the power cap acts through the clock.

Four things are pinned here: the worked check on the ``warm-day`` scenario,
the depth table the explain entry quotes, the clock floor, and that
``cap_mode = "utilization"`` is the engine as it was before the clock (by
digest, taken from the pre-change engine at commit 5a22ed87).
"""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

import pytest

from app import dvfs
from app.constants import CONSTANTS
from app.constants import value as C
from app.engine import simulate
from app.leveling import leveled
from app.models import (
    ComputeBlock,
    DataBlock,
    FacilityBlock,
    FactoryConfig,
    Scenario,
    SimEvent,
    TrainingJob,
)
from app.presets import EXPLAINS, GUIDED_SCENARIOS

WARM = next(g for g in GUIDED_SCENARIOS if g.id == "warm-day").scenario
COMPUTE_APP = Path(__file__).resolve().parents[3] / "PhysicsCompute" / "backend" / "app"


def _with_mode(scenario: Scenario, mode: str) -> Scenario:
    d = scenario.model_dump()
    d["config"]["facility"]["cap_mode"] = mode
    return Scenario.model_validate(d)


# --- The worked check ----------------------------------------------------------

def test_warm_day_caps_through_the_clock():
    trace, _log, summary = simulate(WARM)
    before, capped = trace[240], trace[260]
    assert not before.power_capped and before.clock_fraction == 1.0
    assert capped.power_capped and capped.facility_mw == 0.95
    assert round(capped.clock_fraction, 3) == 0.974
    # The clock holds the offered work: utilization does not move.
    assert capped.gpu_util_pct == before.gpu_util_pct == 95.9
    # The spec's 108,432 used u0 rounded to 0.959; the engine's unrounded u0
    # gives 108,445.2.
    assert capped.tokens_per_s == pytest.approx(108445.2, abs=0.2)
    loss = 1.0 - capped.tokens_per_s / before.tokens_per_s
    assert 0.0175 < loss < 0.0185              # 1.8 %
    assert summary.power_capped_hours == 99
    assert summary.tokens_total_b == pytest.approx(142.126, abs=0.002)


def test_the_capped_hour_rebuilt_from_the_formulas():
    """phi and tokens/s at t = 260 h from the budget, independently of the
    engine's own solve."""
    trace, _log, _summary = simulate(WARM)
    s = trace[260]
    peak, idle = 1200.0, C("gpu_idle_fraction") * 1200.0
    it_allowed = 0.95 / s.pue
    gpu_allowed_mw = it_allowed / (1.0 + C("other_it_fraction")) - s.fabric_mw - s.storage_mw
    per_gpu_w = gpu_allowed_mw * 1e6 / s.gpus_online
    u0 = trace[240].tokens_per_s / (s.gpus_online * WARM.job.tokens_per_gpu_s)
    clamp = (per_gpu_w - idle) / ((peak - idle) * u0)
    phi = clamp ** (1.0 / 2.5)
    assert s.clock_fraction == pytest.approx(phi, abs=1e-4)
    speed = 1.0 / ((1.0 - 0.3) / phi + 0.3)
    assert s.tokens_per_s == pytest.approx(trace[240].tokens_per_s * speed, abs=0.5)
    assert s.gpu_mw == pytest.approx(gpu_allowed_mw, abs=1e-4)


def test_the_warm_spell_costs_a_third_of_the_linear_figure():
    clock = simulate(WARM)[2].tokens_total_b
    linear = simulate(_with_mode(WARM, "utilization"))[2].tokens_total_b
    mild = simulate(WARM.model_copy(update={"events": []}))[2].tokens_total_b
    assert mild == pytest.approx(142.838, abs=0.002)
    assert mild - clock == pytest.approx(0.71, abs=0.01)     # billions
    assert mild - linear == pytest.approx(2.48, abs=0.01)
    assert (mild - linear) > 3 * (mild - clock)


def test_the_memory_bound_share_sets_the_loss():
    def loss(m: float) -> float:
        sc = WARM.model_copy(update={"job": WARM.job.model_copy(update={"mem_bound_fraction": m})})
        tr = simulate(sc)[0]
        return 100.0 * (1.0 - tr[260].tokens_per_s / tr[240].tokens_per_s)

    assert loss(0.0) == pytest.approx(2.57, abs=0.03)
    assert loss(0.3) == pytest.approx(1.81, abs=0.03)
    assert loss(0.6) == pytest.approx(1.04, abs=0.03)
    assert loss(0.0) > loss(0.3) > loss(0.6) > 0


# --- cap_mode = "utilization" is the engine before the clock ---------------------

# sha256 of (trace without clockFraction, log, summary) from the engine at
# 5a22ed87, before DCI-084.
PRE_CLOCK = {
    "default": "04cefb7cd0643847f5ed3b9d156414c81a254bd874e2f1b623298bbb87a686db",
    "stand-up": "c03a55d6606f7bcb090cbd263a221c81bf71eb6516088353749d0d313398e3d5",
    "starved-cluster": "e525cab914397924ffd776108545e8b6a9eb3053cad0a4f0d6d8d7b46d2281c7",
    "checkpoint-goldilocks": "fcfb436ccd77d122658d61bba8fbd7f8e95dc4d5ca1683b10e83cbdfbe8bc0be",
    "warm-day": "8065ad52799e1a599e45c2deaa296ca95fa748b8d82cd1d6ada90876ca672704",
}
CASES = {"default": Scenario(), **{g.id: g.scenario for g in GUIDED_SCENARIOS}}


def _digest(scenario: Scenario) -> str:
    trace, log, summary = simulate(scenario)
    rows = [s.model_dump(by_alias=True) for s in trace]
    for r in rows:
        assert r.pop("clockFraction") is not None
    blob = json.dumps(
        [rows, [e.model_dump() for e in log], summary.model_dump()],
        sort_keys=True, separators=(",", ":"),
    )
    return hashlib.sha256(blob.encode()).hexdigest()


@pytest.mark.parametrize("case", sorted(PRE_CLOCK))
def test_utilization_mode_is_the_engine_before_the_clock(case):
    assert _digest(_with_mode(CASES[case], "utilization")) == PRE_CLOCK[case]


@pytest.mark.parametrize("case", sorted(set(PRE_CLOCK) - {"warm-day"}))
def test_a_run_that_is_never_capped_did_not_move(case):
    """The clock changes only capped hours: every shipped scenario but the
    warm day is the same trace as before, in the default mode too."""
    trace, _log, summary = simulate(CASES[case])
    assert summary.power_capped_hours == 0
    assert all(s.clock_fraction == 1.0 for s in trace)
    assert _digest(CASES[case]) == PRE_CLOCK[case]


def test_the_today_table_is_unchanged_under_utilization():
    trace, _log, summary = simulate(_with_mode(WARM, "utilization"))
    a, b = trace[240], trace[260]
    assert (a.pue, a.facility_mw, a.gpu_mw, a.gpu_util_pct, a.tokens_per_s) == (
        1.15, 0.8536, 0.6661, 95.9, 110444.7)
    assert (b.pue, b.facility_mw, b.gpu_mw, b.gpu_util_pct, b.tokens_per_s) == (
        1.35, 0.95, 0.6294, 89.8, 103494.3)
    assert summary.power_capped_hours == 99 and summary.tokens_total_b == 140.361
    assert all(s.clock_fraction == 1.0 for s in trace)


# --- The depth table and the floor -------------------------------------------------

DEPTH_TABLE = [   # dynamic power allowed, clock, tokens (linear), tokens (clock)
    (0.9, 0.959, 0.900, 0.971),
    (0.8, 0.915, 0.800, 0.939),
    (0.7, 0.867, 0.700, 0.903),
    (0.6, 0.815, 0.600, 0.863),
    (0.5, 0.758, 0.500, 0.817),
]


def test_the_depth_table():
    alpha, m = C("dvfs_exponent"), TrainingJob().mem_bound_fraction
    for allowed, phi, linear, clock in DEPTH_TABLE:
        got = dvfs.clock_fraction(allowed, alpha)
        assert round(got, 3) == phi
        assert round(dvfs.speed(got, m), 3) == clock
        assert linear == allowed


def test_the_explain_entry_quotes_the_depth_table():
    entry = next(e for e in EXPLAINS if e.id == "clock-cap")
    text = leveled(entry, 3).explanation
    quoted = ", ".join(f"{100 * row[3]:.1f}" for row in DEPTH_TABLE[:-1])
    assert f"{quoted} and {100 * DEPTH_TABLE[-1][3]:.1f}% of tokens" in text
    assert "clock^2.5" in entry.equation


def _deep(mw: float, mode: str = "clock", hours: int = 300) -> Scenario:
    return Scenario(
        config=FactoryConfig(
            compute=ComputeBlock(racks=8), data=DataBlock(storage_gbps=1200),
            facility=FacilityBlock(mw_budget=mw, cap_mode=mode),
        ),
        duration_h=hours,
    )


def test_below_the_floor_the_cap_sheds_utilization():
    trace, _log, _summary = simulate(_deep(0.25))
    s = trace[-1]
    free = simulate(_deep(5.0))[0][-1]
    assert s.power_capped and s.clock_fraction == C("clock_floor_fraction") == 0.5
    assert 0 < s.gpu_util_pct < free.gpu_util_pct          # work was shed too
    assert s.facility_mw == pytest.approx(0.25, abs=1e-4)
    # Tokens are the shed utilization at half-clock speed.
    want = s.gpus_online * 200 * (s.gpu_util_pct / 100.0) * dvfs.speed(0.5, 0.3)
    assert s.tokens_per_s == pytest.approx(want, rel=2e-3)


def test_just_above_the_floor_utilization_is_untouched():
    free = simulate(_deep(5.0))[0][-1]
    s = simulate(_deep(0.45))[0][-1]
    assert s.power_capped and 0.5 < s.clock_fraction < 1.0
    assert s.gpu_util_pct == free.gpu_util_pct


@pytest.mark.parametrize("mode", ["clock", "utilization"])
@pytest.mark.parametrize("mw", [0.2, 0.3, 0.45, 0.6, 0.8, 0.95])
def test_the_budget_is_a_wall_in_both_modes(mode, mw):
    sc = _deep(mw, mode, hours=360).model_copy(update={"events": [
        SimEvent(at_h=250, action="warm-day", value=0.3),
        SimEvent(at_h=300, action="degrade-storage", value=40),
    ]})
    trace, _log, _summary = simulate(sc)
    for s in trace:
        if s.gpu_util_pct > 0:
            assert s.facility_mw <= mw + 1e-4, s.t_h
        assert C("clock_floor_fraction") <= s.clock_fraction <= 1.0
        assert s.power_capped or s.clock_fraction == 1.0
        if mode == "utilization":
            assert s.clock_fraction == 1.0


def test_the_clock_never_costs_more_than_the_linear_cap():
    for mw in (0.3, 0.45, 0.6, 0.8):
        clock = simulate(_deep(mw))[2].tokens_total_b
        linear = simulate(_deep(mw, "utilization"))[2].tokens_total_b
        assert clock > linear, mw


# --- One physics in two twins --------------------------------------------------------

def _function_source(path: Path, name: str) -> str:
    tree = ast.parse(path.read_text())
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    return ast.dump(fn)


@pytest.mark.parametrize("name", ["clock_fraction", "step_time"])
def test_the_helpers_are_physicscomputes(name):
    here = Path(dvfs.__file__)
    assert _function_source(here, name) == _function_source(COMPUTE_APP / "pace.py", name)


def _compute_constant(name: str) -> float:
    """PhysicsCompute's value, read from its source: the two apps' ``app``
    packages cannot be imported side by side."""
    tree = ast.parse((COMPUTE_APP / "constants.py").read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            for key, val in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) and key.value == name:
                    kw = next(k for k in val.keywords if k.arg == "value")
                    return float(ast.literal_eval(kw.value))
    raise AssertionError(f"PhysicsCompute has no constant {name!r}")


def _compute_model_default(cls: str, field: str) -> float:
    tree = ast.parse((COMPUTE_APP / "models.py").read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == cls:
            for stmt in node.body:
                if isinstance(stmt, ast.AnnAssign) and stmt.target.id == field:
                    call = stmt.value
                    return float(ast.literal_eval(call.args[0] if isinstance(call, ast.Call) else call))
    raise AssertionError(f"PhysicsCompute has no {cls}.{field}")


def test_the_two_twins_share_the_exponent_and_the_memory_bound_default():
    assert C("dvfs_exponent") == _compute_constant("dvfs_exponent") == 2.5
    ours = TrainingJob().mem_bound_fraction
    assert ours == C("mem_bound_reference") == _compute_constant("mem_bound_fraction") == 0.3
    assert ours == _compute_model_default("Workload", "mem_bound_fraction")


def test_the_new_constants_are_labelled_estimates():
    for name in ("dvfs_exponent", "clock_floor_fraction", "mem_bound_reference"):
        c = CONSTANTS[name]
        assert c.estimated and c.source.startswith("estimate") and c.unit


def test_the_clock_helper_is_pure():
    tree = ast.parse(Path(dvfs.__file__).read_text())
    imports = [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
    assert [getattr(n, "module", None) for n in imports] == ["__future__"]
