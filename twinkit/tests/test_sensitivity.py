"""scripts/sensitivity.py: the constant sweep behind docs/ESTIMATE_SENSITIVITY.md.

The sweep itself takes minutes and is not run here. These tests pin the parts
a wrong result would come from: the override puts the constant back even when
the run raises, the perturbation rules keep bounded quantities inside their
range, one real worker shard restores its app's constants and reproduces its
baseline, and the committed Markdown is exactly what the committed JSON renders.
"""

from __future__ import annotations

import importlib.util
import json
import math
import pathlib
import subprocess
import sys

import pytest
from pydantic import BaseModel

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "sensitivity.py"


def _load():
    spec = importlib.util.spec_from_file_location("sensitivity_script", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


S = _load()


class _Constant(BaseModel):
    value: float
    unit: str
    estimated: bool = True


def test_override_swaps_a_copy_and_restores_the_original_object():
    original = _Constant(value=2.0, unit="W")
    d = {"x": original}
    with S.override(d, "x", 3.0) as new:
        assert d["x"].value == 3.0 and new is d["x"]
        assert original.value == 2.0, "the original object must not be mutated"
    assert d["x"] is original


def test_override_restores_on_exception():
    original = _Constant(value=2.0, unit="W")
    d = {"x": original}
    with pytest.raises(RuntimeError):
        with S.override(d, "x", 9.0):
            raise RuntimeError("engine blew up")
    assert d["x"] is original


def test_override_works_on_plain_numbers():
    d = {"x": 1.5}
    with S.override(d, "x", 3.0):
        assert d["x"] == 3.0
    assert d["x"] == 1.5


def test_the_supplys_light_load_points_are_swept_and_put_back():
    """DCI-275 step 5: the points below the first certified load are guesses."""
    from types import SimpleNamespace

    from twinkit import eightyplus as ep

    supply = ep.SupplyCurve(grade="gold", input="230v-internal",
                            light_load=((0.0, 0.80), (0.10, 0.87)),
                            light_load_source="estimate")
    curve = ep.points(supply)
    app = SimpleNamespace(PSU_SUPPLY=supply, PSU_EFFICIENCY_CURVE=curve)
    points = S.curve_points(app)
    assert {n: (p.value, p.index, p.estimated) for n, p in points.items()} == {
        "psu_efficiency_at_0pct_load": (0.80, 0, True),
        "psu_efficiency_at_10pct_load": (0.87, 1, True)}
    assert S.curve_points(SimpleNamespace()) == {}
    name, p = next(iter(points.items()))
    new, mode, _ = S.perturb(name, p.unit, p.value, 0.5)
    assert mode == "logit" and 0 < new < p.value
    before = list(curve)
    with pytest.raises(RuntimeError):
        with S.override_point(curve, p.index, new):
            assert ep.interpolate(curve, 0.0) == new
            raise RuntimeError("engine blew up")
    assert curve == before


def test_every_app_with_a_supply_curve_has_its_points_in_the_report():
    data = json.loads((ROOT / "docs" / "estimate_sensitivity.json").read_text())
    have = {tw: sorted(n for n in t["constants"] if n.startswith("psu_efficiency_at_"))
            for tw, t in data["twins"].items()}
    assert {tw: n for tw, n in have.items() if n} == {
        "DellPowerEdgeR760Thermal": ["psu_efficiency_at_0pct_load"],
        "PhysicsClient": ["psu_efficiency_at_0pct_load", "psu_efficiency_at_10pct_load"],
        "PhysicsCompute": ["psu_efficiency_at_0pct_load"],
        "PhysicsMX7000": ["psu_efficiency_at_0pct_load", "psu_efficiency_at_10pct_load"],
        "PhysicsXR": ["psu_efficiency_at_0pct_load"]}


@pytest.mark.parametrize("f", S.FACTORS)
def test_plain_constants_scale(f):
    v, mode, clipped = S.perturb("tau_s", "s", 40.0, f)
    assert (v, mode, clipped) == (40.0 * f, "scale", False)


@pytest.mark.parametrize("f", S.FACTORS)
def test_absolute_temperatures_shift_in_kelvin(f):
    v, mode, _ = S.perturb("chip_trip_c", "°C", 87.0, f)
    assert mode == "offset-K" and v == 87.0 + S.TEMP_OFFSETS[f]
    # A rise in °C is a difference, so it scales.
    assert S.perturb("storage_rise_c", "°C", 8.0, f)[1] == "scale"


@pytest.mark.parametrize("f", S.FACTORS)
@pytest.mark.parametrize("p", [0.02, 0.5, 0.9, 0.985])
def test_bounded_fractions_stay_inside_zero_one(p, f):
    v, mode, clipped = S.perturb("psu_efficiency", "fraction", p, f)
    assert mode == "logit" and 0 < v < 1
    assert (v > p) == (f > 1), "the direction of the move must follow the factor"
    assert math.isclose(v / (1 - v), p / (1 - p) * f)
    assert clipped == (not 0 < p * f < 1)


def test_two_times_a_near_one_fraction_is_reported_as_clipped():
    v, _, clipped = S.perturb("psu_efficiency", "fraction", 0.985, 2.0)
    assert clipped and v < 1


def test_percentages_of_a_whole_stay_under_one_hundred():
    v, mode, clipped = S.perturb("fan_floor_pct", "% rpm", 80.0, 2.0)
    assert mode == "logit-%" and 80 < v < 100 and clipped


def test_multipliers_above_one_scale_their_excess():
    v, mode, _ = S.perturb("psu_trip_fraction", "× capacity", 1.05, 2.0)
    assert mode == "excess" and math.isclose(v, 1.10)
    v, _, _ = S.perturb("pue_air", "PUE", 1.45, 0.5)
    assert math.isclose(v, 1.225)


def test_exponents_below_one_are_not_treated_as_fractions():
    v, mode, _ = S.perturb("hx_film_exponent", "—", 0.65, 2.0)
    assert mode == "scale" and math.isclose(v, 1.3)


def test_zero_is_not_swept():
    assert S.perturb("offset", "W", 0.0, 2.0) == (None, "zero", False)


def test_a_worker_shard_restores_its_constants_and_reproduces_its_baseline():
    """One real shard (two constants of PhysicsDisplay) in its own process:
    the script re-grades the baseline at the end and compares fingerprints."""
    p = subprocess.run(
        [sys.executable, str(SCRIPT), "--worker", "PhysicsDisplay", "0", "11"],
        capture_output=True, text=True, cwd=str(ROOT), timeout=600,
    )
    assert p.returncode == 0, p.stderr[-2000:]
    out = json.loads(p.stdout.strip().splitlines()[-1])
    assert out["restored"] is True
    assert out["constants"], "the shard swept nothing"
    for rec in out["constants"].values():
        assert rec["mode"] == "zero" or set(rec["steps"]) == {str(f) for f in S.FACTORS}
    labs = out["baselineLabs"]
    assert any(k.endswith("|reference") for k in labs)
    assert all(v["passed"] for k, v in labs.items() if k.endswith("|reference"))
    assert not any(v["passed"] for k, v in labs.items() if not k.endswith("|reference"))


def test_the_committed_report_is_what_the_committed_data_renders():
    md = ROOT / "docs" / "ESTIMATE_SENSITIVITY.md"
    js = ROOT / "docs" / "estimate_sensitivity.json"
    if not md.exists() or not js.exists():
        pytest.skip("report not generated yet: run python3 scripts/sensitivity.py")
    data = json.loads(js.read_text())
    assert S.render(data) == md.read_text()
    assert S.dump_json(data) == js.read_text()


def test_the_committed_report_covers_every_sweepable_app_and_restored_each():
    js = ROOT / "docs" / "estimate_sensitivity.json"
    if not js.exists():
        pytest.skip("report not generated yet")
    data = json.loads(js.read_text())
    swept, skipped = S.discover()
    assert sorted(data["twins"]) == sorted(swept)
    assert sorted(data["notSwept"]) == sorted(skipped)
    for twin, t in data["twins"].items():
        assert t["restored"], twin
        assert len(t["constants"]) == t["constantsTotal"], f"{twin}: a constant was not swept"
