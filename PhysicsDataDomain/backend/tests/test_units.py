"""DCI-030: the engine's units check themselves.

Every scenario the app ships runs twice: once with floats, once with each
constant, each declared scenario input and the engine's declared module
numbers carried as a ``twinkit.units.Q``. The quantity run must reproduce
the float run exactly, raise on no dimensionally invalid ``+``, ``-`` or
comparison, and leave every ``SimState`` and ``Summary`` field in the unit
its name promises. See ``twinkit/units.py``.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

import pytest

import app
import app.engine as engine
from app.models import Scenario
from app.presets import GUIDED_SCENARIOS
from twinkit.units import OUTPUT_SUFFIXES, TwinUnits, check_engine, shortened
from twinkit.units import _Proxy  # see _typed_appliances

MODULES = ("engine", "index_model")

_EVENT_VALUE = {
    "set-change-rate": "%",
    "set-entropy": "%",
    "ransomware-start": "%",
    "add-licence": "TB",
    # A shelf's lead time in days, added to the plain day index.
    "add-shelf": "1",
}

SPEC = TwinUnits(
    # ``TBu`` is Dell's usable terabyte: still terabytes.
    suffixes={**OUTPUT_SUFFIXES, "_tbu": "TB"},
    scenario_units={
        # The run length is a loop bound (``range(duration_days + 1)``).
        "duration_days": None,
        # Generations kept (one backup a day), used as a count.
        "retention_days": None,
        "Appliance.boost_max_tb_per_hr": "TB/h",
        "SimEvent.value": lambda ev: _EVENT_VALUE.get(ev.action),
    },
    # Unit-string fix for constants.py: "points" is percentage points of
    # entropy, added to ``entropy_pct``.
    constant_units={
        "entropy_alarm_delta": "%",
        # Not unit-string fixes: the engine's clock is a plain day index
        # (``for day in range(...)``, one trace entry a day), so a number of
        # days added to it or used as ``trace[-back]`` is a tick count, as
        # ``DT`` is left out where a twin's clock is a tick index.
        "capacity_trend_window_days": "1",
        "shelf_lead_time_days": "1",
    },
    literal_units={"engine": [
        # The Summary Vector is a Bloom filter: its "bits" are cells, a
        # count, eight to a byte of RAM. bloom_fpr takes cells per chunk as
        # a pure number, so the 8 is cells per byte, not bits of information.
        ("index_ram_gb * 1e9 * 8.0", 8.0, "1/B"),
        ("vector_bits / 8e9", 8e9, "1/GB"),
    ]},
    module_units={},
    field_units={
        # Named ``_gbps`` but gigabytes per second (models.py says GB/s and
        # the UI prints GB/s): bytes / 1e9, never bits.
        "disk_ceiling_gbps": "GB/s",
        "write_ceiling_gbps": "GB/s",
        "cpu_ceiling_gbps": "GB/s",
        "ingest_gbps": "GB/s",
        "logical_ingest_gbps": "GB/s",
        "restore_gbps": "GB/s",
        "restore_disk_gbps": "GB/s",
        "restore_mb_per_read": "MB",
        # Millions of chunks, not metres.
        "unique_chunks_m": "1e6",
    },
    unitless_fields={
        "dedupe_ratio", "final_ratio", "lpc_miss_rate", "lpc_containers",
        "region_load",
    },
)


class _TypedAppliances(dict):
    """``APPLIANCES`` that hands out quantity-typed appliances only while the
    engine is patched for quantity mode (the patch adds ``float`` to the
    engine module), so the float run still sees the plain models."""

    def __getitem__(self, key: Any) -> Any:
        val = dict.__getitem__(self, key)
        if "float" in vars(engine):
            return _Proxy(val, SPEC)
        return val


@contextmanager
def _typed_appliances() -> Iterator[None]:
    # HARNESS: TwinUnits has no declaration for a module-level table of
    # models (``engine.APPLIANCES``), so the appliance's usable capacity,
    # index RAM and DD Boost ceiling would stay plain and every comparison
    # of a stored TB against them would fail. Until it has one, the table is
    # swapped for the duration of each check.
    original = engine.APPLIANCES
    engine.APPLIANCES = _TypedAppliances(original)
    try:
        yield
    finally:
        engine.APPLIANCES = original


def check(scenario: Scenario, label: str = "scenario", spec: TwinUnits = SPEC, **kw: Any):
    with _typed_appliances():
        return check_engine(app=app, scenario=scenario, spec=spec, modules=MODULES,
                            label=label, **kw)


def scenarios() -> list[tuple[str, Scenario]]:
    return [(label, shortened(s)) for label, s in
            [("default", Scenario())] + [(g.id, g.scenario) for g in GUIDED_SCENARIOS]]


@pytest.mark.parametrize("label,scenario", scenarios(), ids=[s[0] for s in scenarios()])
def test_every_scenario_runs_clean_in_quantity_mode(label: str, scenario: Scenario) -> None:
    report = check(scenario, label)
    assert report.checked > 0
