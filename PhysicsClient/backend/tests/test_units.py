"""DCI-030: the engine's units check themselves.

Every scenario the app ships runs twice: once with floats, once with each
constant, each declared scenario input and the engine's declared module
numbers carried as a ``twinkit.units.Q``. The quantity run must reproduce
the float run exactly, raise on no dimensionally invalid ``+``, ``-`` or
comparison, and leave every ``SimState`` and ``Summary`` field in the unit
its name promises. See ``twinkit/units.py``.
"""

from __future__ import annotations

import pytest

import app
from app.models import Scenario
from app.presets import GUIDED_SCENARIOS
from twinkit.units import TwinUnits, check_engine, shortened

MODULES = ("engine",)

_EVENT_VALUE = {
    "set-ambient": "°C",
    "set-on-lap": "1",
    "set-charger": "W",
}

SPEC = TwinUnits(
    scenario_units={
        "SimEvent.value": lambda ev: _EVENT_VALUE.get(ev.action),
        "DeviceConfig.shell_area_mm2": "mm^2",
    },
    module_units={"engine": {
        "DT": "s", "CPU_FLOOR_W": "W", "DUST_WINDOW_S": "s",
        # DCI-305 / DCI-282: the units of the plain numbers handed to and
        # taken from twinkit/charge.py and app/adapter.py.
        "ONE_W": "W", "ONE_WH": "Wh", "ONE_PCT": "%", "ONE_K": "K", "ONE_S": "s",
    }},
    # ``ram_w_per_16gb`` is written "W" but is watts per 16 GB populated; the
    # engine's ``ram_gb / 16.0`` counts 16 GB modules.
    constant_units={
        "ram_w_per_16gb": "W/(16 GB)",
        # DCI-292: the reference shell's footprint, the same unit as
        # DeviceConfig.shell_area_mm2 it divides by.
        "skin_area_ref_mm2": "mm^2",
    },
    literal_units={"engine": [
        ("+ C(\"ram_w_per_16gb\") * cfg.ram_gb / 16.0", 16.0, "GB/(16 GB)"),
        # Lap use preheats the intake air by a fixed 6 K (``preheat``).
        ("env.ambient_c + preheat + ", 6.0, "K"),
        # Ticks per minute for the fps readouts.
        ("minute = int(60 / DT)", 60, "s"),
        ('C("skin_cap_c") - 1.5', 1.5, "K"),
        ('C("cpu_throttle_c") - 4', 4, "K"),
        ('C("gpu_throttle_c") - 4', 4, "K"),
        # Illustrative region temperatures for the device map: fixed rises
        # above ambient, and memory 20 K below the CPU.
        *[("round(amb if off else", v, "K") for v in (3, 20, 12, 10, 4, 15)],
        *[("amb if off else amb + 6 + (4 if", v, "K") for v in (6, 4)],
        ("amb + 8 + npu_w * 0.5", 8, "K"),
        # An illustrative NPU package resistance, used only for the map.
        ("amb + 8 + npu_w * 0.5", 0.5, "K/W"),
    ]},
    field_units={
        "t": "s",
        "region_temps": "°C",
        "fps_proxy": "1/s",
        "fps_minute_1": "1/s",
        "fps_minute_15": "1/s",
    },
    unitless_fields={"psu_efficiency"},
)


def scenarios() -> list[tuple[str, Scenario]]:
    return [(label, shortened(s)) for label, s in
            [("default", Scenario())] + [(g.id, g.scenario) for g in GUIDED_SCENARIOS]]


@pytest.mark.parametrize("label,scenario", scenarios(), ids=[s[0] for s in scenarios()])
def test_every_scenario_runs_clean_in_quantity_mode(label: str, scenario: Scenario) -> None:
    report = check_engine(app=app, scenario=scenario, spec=SPEC, modules=MODULES,
                          label=label)
    assert report.checked > 0
