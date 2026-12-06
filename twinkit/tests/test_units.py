"""DCI-030: tests of the dimension algebra, the unit vocabulary and the
engine harness in ``twinkit/units.py``.

The per-twin runs live in each physics twin's ``tests/test_units.py``; this
file checks the checker, including the constructed bugs it must catch.
"""

from __future__ import annotations

import ast
import importlib
import math
import pathlib
import sys
import textwrap

import pytest

from twinkit import units as U
from twinkit.unit_vocab import VOCAB
from twinkit.units import (
    DimensionError,
    PlainNumberError,
    Q,
    ScaleError,
    TemperatureError,
    TwinUnits,
    UnknownUnitError,
    check_engine,
    parse,
    q,
    shortened,
)

REPO = pathlib.Path(__file__).resolve().parents[2]
PHYSICS = sorted(REPO.glob("Physics*/backend/app/constants.py")) + [
    REPO / "DellPowerEdgeR760Thermal/backend/app/constants.py"
]


# --- the parser ---------------------------------------------------------------


def test_parse_reads_prefixes_products_quotients_and_powers() -> None:
    assert parse("kW").scale == 1000.0
    assert parse("kJ/(kg·K)").same_dims(parse("J/(kg·K)"))
    assert parse("kJ/(kg·K)").scale == pytest.approx(1000.0)
    assert parse("m³/s").dims == parse("m^3/s").dims == parse("m*m*m/s").dims
    assert parse("L/min").scale == pytest.approx(1e-3 / 60)
    assert parse("Wh").scale == 3600.0
    assert parse("GB/s").scale == pytest.approx(8e9)
    assert parse("Gb/s").scale == pytest.approx(1e9)
    assert parse("KiB").scale == 8 * 1024
    assert parse("%").dimensionless and parse("%").scale == 0.01
    assert parse("1000 kg").scale == pytest.approx(1000.0)
    assert parse("W").same_dims(parse("V") * parse("A"))
    assert parse("kgCO2e/kWh").same_dims(parse("kgCO2e") / parse("J"))


def test_parse_rejects_what_it_does_not_know() -> None:
    for bad in ("furlong", "kW/", "(W", "Ki%"):
        with pytest.raises(UnknownUnitError):
            parse(bad)


def test_carbon_money_and_information_are_their_own_dimensions() -> None:
    assert not parse("kgCO2e").same_dims(parse("kg"))
    assert not parse("USD").dimensionless
    assert not parse("B").dimensionless
    with pytest.raises(DimensionError):
        q(1, "kgCO2e") + q(1, "kg")
    assert (q(0.4, "kgCO2e/kWh") * q(10, "kWh")).u.same_dims(parse("kgCO2e"))


# --- the algebra ----------------------------------------------------------------


def test_addition_needs_the_same_dimension_and_the_same_scale() -> None:
    assert (q(1, "W") + q(2, "W")).v == 3
    with pytest.raises(DimensionError):
        q(1, "W") + q(1, "s")
    with pytest.raises(ScaleError) as err:
        q(1, "W", "a") + q(1, "kW", "b")
    assert "a" in str(err.value) and "b" in str(err.value)
    with pytest.raises(ScaleError):
        q(1, "W") < q(1, "kW")


def test_products_combine_exponents_and_scales() -> None:
    e = q(2, "kW") * q(3, "h")
    assert e.u.same_dims(parse("J")) and e.u.scale == pytest.approx(3.6e6)
    e.check_unit("kWh", "energy")
    with pytest.raises(ScaleError):
        e.check_unit("Wh", "energy")
    r = q(10, "V") / q(2, "A")
    r.check_unit("Ω", "resistance")


def test_plain_numbers_add_only_to_pure_numbers_or_as_zero() -> None:
    assert (q(0.5, "1") + 1.0).v == 1.5
    assert (q(5, "W") + 0).v == 5
    assert (q(5, "W") - 1e-9).v == pytest.approx(5)      # a rounding guard
    with pytest.raises(PlainNumberError):
        q(5, "W") + 2.0
    assert q(5, "W") > 2.0                               # untyped literal
    # A plain zero times a quantity keeps the unit (the clock at step 0);
    # a plain zero divided by one stays untyped (an empty sum over a quantity).
    (0 * q(5, "W")).check_unit("W", "zero watts")
    assert not isinstance(0 / q(5, "W"), Q)


def test_powers_and_square_roots() -> None:
    (q(4, "A") ** 2).check_unit("A^2", "square")
    root = U.MATH_SHIM.sqrt(q(16, "A^2"))
    assert root.v == 4.0
    root.check_unit("A", "root")
    with pytest.raises(DimensionError):
        U.MATH_SHIM.sqrt(q(16, "A"))
    with pytest.raises(DimensionError):
        q(2, "W") ** 0.65
    assert (q(0.5, "1") ** 0.65).v == pytest.approx(0.5 ** 0.65)


def test_transcendental_functions_need_a_pure_number() -> None:
    assert U.MATH_SHIM.exp(q(0, "1")) == 1.0
    with pytest.raises(DimensionError):
        U.MATH_SHIM.exp(q(1, "s"))
    with pytest.raises(ScaleError):
        U.MATH_SHIM.log(q(50, "%"))                      # 50 is not a pure number
    assert U.MATH_SHIM.log(q(2, "s") / q(1, "s")) == pytest.approx(math.log(2))
    with pytest.raises(DimensionError):
        2.0 ** q(1, "K")
    with pytest.raises(DimensionError):
        float(q(1, "W"))


# --- temperature ------------------------------------------------------------------


def test_temperature_is_affine() -> None:
    a, b = q(30, "°C", "inlet"), q(20, "°C", "outlet")
    (a - b).check_unit("K", "rise")
    (a + q(5, "K")).check_unit("°C", "warmer")
    ((a + b) / 2).check_unit("°C", "mean")
    (0.25 * a + 0.75 * b).check_unit("°C", "weighted mean")
    with pytest.raises(TemperatureError):
        (a + b).check_unit("°C", "sum")
    with pytest.raises(TemperatureError):
        (a + b) > a
    with pytest.raises(TemperatureError):
        (a - b).check_unit("°C", "rise stored as a temperature")


def test_absolute_celsius_needs_kelvin_in_a_product() -> None:
    t = q(85, "°C", "tmax")
    with pytest.raises(TemperatureError):
        1.0 / t
    with pytest.raises(TemperatureError):
        q(2185, "K") / t
    tk = t + 273.15
    assert (q(2185, "K") / tk).u.dimensionless
    (tk - 273.15).check_unit("°C", "back to celsius")


# --- the vocabulary ----------------------------------------------------------------


def _constant_units(path: pathlib.Path) -> list[tuple[str, str, int]]:
    out = []
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            for key, val in zip(node.keys, node.values):
                if isinstance(val, ast.Call) and getattr(val.func, "id", "") == "Constant":
                    kw = {k.arg: k.value for k in val.keywords}
                    out.append((ast.literal_eval(key), ast.literal_eval(kw["unit"]),
                                val.lineno))
    return out


def test_every_physics_constant_declares_a_known_unit() -> None:
    """An unknown unit string fails with its file, line and constant."""
    assert len(PHYSICS) == 17
    missing = [
        f"{path.relative_to(REPO)}:{line} {name!r} unit {unit!r}"
        for path in PHYSICS for name, unit, line in _constant_units(path)
        if unit not in VOCAB
    ]
    assert not missing, "add these unit strings to twinkit/unit_vocab.py:\n" + "\n".join(missing)


def test_every_vocabulary_entry_parses_and_is_used() -> None:
    used = {unit for path in PHYSICS for _, unit, _ in _constant_units(path)}
    for raw, canon in VOCAB.items():
        parse(canon)
    unused = sorted(set(VOCAB) - used)
    assert not unused, f"vocabulary entries no constant uses: {unused}"


def test_the_two_water_heat_capacities_differ_by_exactly_the_prefix() -> None:
    """The motivating pair: PhysicsCDU keeps cp_water in kJ/(kg·K), PhysicsCompute
    keeps water_cp in J/(kg·K). Read as quantities they agree."""
    cdu = q(4.186, VOCAB["kJ/(kg·K)"])
    compute = q(4186, VOCAB["J/(kg·K)"])
    assert cdu.v * cdu.u.scale == pytest.approx(compute.v * compute.u.scale)


# --- the harness, end to end on a fake twin --------------------------------------

_FAKE_MODELS = '''
from pydantic import BaseModel, Field

class Constant(BaseModel):
    value: float
    unit: str

class SimEvent(BaseModel):
    at_s: int
    action: str
    value: float | None = None

class Scenario(BaseModel):
    inlet_c: float = 25.0
    load_w: float = 500.0
    duration_s: int = Field(600, ge=10)
    events: list[SimEvent] = []

class SimState(BaseModel):
    t: int
    outlet_c: float
    rise_k: float
    runtime_min: float

class Summary(BaseModel):
    peak_outlet_c: float
'''

_FAKE_CONSTANTS = '''
from .models import Constant

CONSTANTS = {
    "air_cp": Constant(value=1005, unit="J/(kg·K)"),
    "mass_flow": Constant(value=0.05, unit="kg/s"),
    "battery_wh": Constant(value=100, unit="W"),
}

def value(name):
    return CONSTANTS[name].value
'''

_FAKE_ENGINE = '''
from .constants import value as C
from .models import SimState, Summary

DT = 1.0
MIX = {mix}


def simulate(scenario):
    trace = []
    peak = scenario.inlet_c
    for step in range(int(scenario.duration_s / DT) + 1):
        rise = scenario.load_w / (C("mass_flow") * C("air_cp"))
        outlet = {outlet}
        runtime = C("battery_wh") * 3600.0 / scenario.load_w / 60.0
        peak = max(peak, outlet)
        trace.append(SimState(t=step, outlet_c=round(outlet, 2),
                              rise_k=round(rise, 3), runtime_min=round(runtime, 1)))
    return trace, Summary(peak_outlet_c=round(peak, 2))
'''


def _fake_twin(tmp_path: pathlib.Path, name: str, outlet: str = "scenario.inlet_c + rise",
               mix: str = "0.5") -> object:
    pkg = tmp_path / name
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "models.py").write_text(_FAKE_MODELS)
    (pkg / "constants.py").write_text(_FAKE_CONSTANTS)
    (pkg / "engine.py").write_text(textwrap.dedent(_FAKE_ENGINE.format(outlet=outlet, mix=mix)))
    sys.path.insert(0, str(tmp_path))
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(str(tmp_path))


_SPEC = TwinUnits(
    module_units={"engine": {"DT": "s"}},
    field_units={"t": "1"},
    # The fake's battery constant is labelled "W"; it is really Wh.
    constant_units={"battery_wh": "Wh", "mass_flow": "kg/s"},
)


def _scenario(app: object) -> object:
    return importlib.import_module(f"{app.__name__}.models").Scenario(duration_s=20)


def test_a_clean_engine_passes_and_reproduces_the_float_run(tmp_path: pathlib.Path) -> None:
    app = _fake_twin(tmp_path, "units_fake_clean")
    report = check_engine(app=app, scenario=_scenario(app), spec=_SPEC)
    assert report.checked == 3 * 21 + 1        # t stays a plain step count
    assert report.fields["runtime_min"] == "min"


def test_adding_an_inlet_temperature_to_an_inlet_temperature_fails(tmp_path: pathlib.Path) -> None:
    """DCI-030 §4, the third constructed bug: absolute + absolute."""
    app = _fake_twin(tmp_path, "units_fake_abs", outlet="scenario.inlet_c + scenario.inlet_c")
    with pytest.raises(TemperatureError) as err:
        check_engine(app=app, scenario=_scenario(app), spec=_SPEC)
    assert "inlet_c" in str(err.value)


def test_a_wrong_prefix_is_caught_with_the_constant_named(tmp_path: pathlib.Path) -> None:
    app = _fake_twin(tmp_path, "units_fake_prefix")
    with pytest.raises(ScaleError) as err:
        check_engine(app=app, scenario=_scenario(app), spec=_SPEC,
                     overrides={"air_cp": (1.005, "kJ/(kg·K)")})
    assert "air_cp" in str(err.value)


def test_an_untyped_literal_must_be_declared(tmp_path: pathlib.Path) -> None:
    app = _fake_twin(tmp_path, "units_fake_literal", outlet="scenario.inlet_c + rise + 2.0")
    with pytest.raises(PlainNumberError):
        check_engine(app=app, scenario=_scenario(app), spec=_SPEC)
    declared = TwinUnits(**{**_SPEC.__dict__,
                            "literal_units": {"engine": [("rise + 2.0", 2.0, "K")]}})
    check_engine(app=app, scenario=_scenario(app), spec=declared)


def test_only_literals_written_in_the_expression_convert(tmp_path: pathlib.Path) -> None:
    """``x / 60.0`` converts; ``x * MIX`` with ``MIX = 60.0`` at module level
    is a model number; a loop counter equal to 8 is a number."""
    src = tmp_path / "units_fake_sites.py"
    src.write_text("MIX = 60.0\n\ndef f(x, n):\n    return x / 60.0, x * MIX, x * n, (x * 8) * 3600\n")
    sys.path.insert(0, str(tmp_path))
    try:
        mod = importlib.import_module("units_fake_sites")
    finally:
        sys.path.remove(str(tmp_path))
    U.register_literals(mod)
    sites = U._SITES[str(src)]
    assert sorted(sites.values()) == sorted([(1.0, 60.0), (1.0, 8.0), (8.0, 3600.0)])
    a, b, c, d = mod.f(q(120, "s"), 8)
    a.check_unit("min", "x / 60.0")
    b.check_unit("s", "x * MIX")
    c.check_unit("s", "x * n")
    assert d.u.scale == pytest.approx(1 / 28800)  # both literals are factors
    U._SITES.pop(str(src))


def test_quantity_mode_restores_the_engine(tmp_path: pathlib.Path) -> None:
    app = _fake_twin(tmp_path, "units_fake_restore")
    engine = importlib.import_module(f"{app.__name__}.engine")
    before = dict(vars(engine))
    check_engine(app=app, scenario=_scenario(app), spec=_SPEC)
    after = dict(vars(engine))
    assert before.keys() == after.keys()
    assert all(before[k] is after[k] for k in before)


def test_shortened_keeps_every_event_and_the_model_minimum(tmp_path: pathlib.Path) -> None:
    app = _fake_twin(tmp_path, "units_fake_short")
    models = importlib.import_module(f"{app.__name__}.models")
    s = models.Scenario(duration_s=900, events=[models.SimEvent(at_s=300, action="x")])
    assert shortened(s).duration_s == 360
    assert shortened(models.Scenario(duration_s=900)).duration_s == 60
    assert shortened(s, ticks=5, tail=0, cap=1).duration_s == 10


def test_no_engine_imports_the_checker() -> None:
    """Quantity mode patches from outside; production engines never import
    it, so a normal run pays nothing."""
    for path in REPO.glob("*/backend/app/*.py"):
        text = path.read_text(encoding="utf-8")
        assert "twinkit.units" not in text and "unit_vocab" not in text, path
