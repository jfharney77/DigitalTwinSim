"""DCI-030: the engine's units check themselves.

Every scenario the app ships runs twice: once with floats, once with each
constant, each declared scenario input and the engine's declared module
numbers carried as a ``twinkit.units.Q``. The quantity run must reproduce
the float run exactly, raise on no dimensionally invalid ``+``, ``-`` or
comparison, and leave every ``SimState`` and ``Summary`` field in the unit
its name promises. See ``twinkit/units.py``.
"""

from __future__ import annotations

import functools
import importlib
import math
import operator
from contextlib import contextmanager
from typing import Any, Iterator

import pytest

import app
from app.models import Scenario
from app.presets import GUIDED_SCENARIOS
from twinkit.units import MATH_SHIM, Q, TwinUnits, check_engine, shortened

# ``twinkit.linkphy`` is named whole: it moved out of the app (DCI-033), and
# ``check_engine`` imports a dotted name as written.
MODULES = ("engine", "twinkit.linkphy", "rocecc", "ecmp", "polarization")

SPEC = TwinUnits(
    scenario_units={
        # A gray-failure event's value is the link's SNR margin.
        "SimEvent.value": lambda ev: "dB" if ev.action == "gray-failure" else None,
    },
    # The FEC's bits are Bernoulli trials here, not amounts of information:
    # twinkit/linkphy.py (symbol_error_probability and its inverse) raise a per-bit survival probability to the
    # power of bits_per_symbol, which needs a pure count. HARNESS: with
    # "bits per symbol" left as information bits (the vocabulary's ``bit``)
    # that exponent cannot be expressed, so the symbol width is a count and
    # the two places that turn bytes and gigabits into those counts say so.
    constant_units={"fec_symbol_bits": "1"},
    literal_units={"engine": [
        # Stall time in µs per second shown as a percentage: 1e4 µs/s is 1%.
        ("stall_us / 1e4", 1e4, "µs/(s·%)"),
    ], "linkphy": [
        # Eight bit-trials to a byte of frame.
        ("frame_bytes * 8 / code.payload_bits", 8, "1/B"),
        # 1e9 bit-trials to a gigabit of the RS decoder's rate (the line rate
        # unless the lane names another): codewords per second.
        ("lane.rs_rate_gbps * 1e9 / code.codeword_bits", 1e9, "1/Gb"),
    ]},
    module_units={"engine": {"DT": "s"}},
    field_units={
        "t": "s",
        "region_load": "%",
        "link_load": "%",
        "dropped_pps": "1/s",
        # Named ``_s`` but a rate: PFC pauses per second (the UI prints /s).
        "pause_events_s": "1/s",
        # Gigabits lost over the run: drops_gbps * DT summed.
        "total_drops": "Gb",
        # Named ``_gbps`` but a volume per burst: ports x pause time x port
        # rate. The engine multiplies it by bursts per second before
        # subtracting it from demand, which is right.
        "CongestionEpisode.paused_capacity_gbps": "Gb",
    },
    unitless_fields={
        "oversub_ratio", "min_delivered_ratio",
        # DCI-106 and DCI-109: queue and completion-time factors, x an idle link.
        "link_queue_mult", "keep_cost_mean", "keep_cost_max", "keep_cost",
        "drain_cost",
    },
)


class _FsumMath:
    """``math`` for one module, with a unit-aware ``fsum``.

    HARNESS: twinkit's math shim has no ``fsum``, so ``math.fsum`` of
    quantities (rocecc.py:98, ecmp.py:135, twinkit/linkphy.py and others) falls
    through to the real ``fsum``, which calls ``float()`` on each term and
    raises. Here the terms are added as quantities (so unlike terms still
    fail) and the number is the real ``fsum``'s, so the float run is
    unchanged. Outside quantity mode (no patched ``float`` in the module) it
    is plain ``math``.
    """

    def __init__(self, module: Any) -> None:
        self._module = module

    def __getattr__(self, name: str) -> Any:
        return getattr(MATH_SHIM if "float" in vars(self._module) else math, name)

    @staticmethod
    def fsum(xs: Any) -> Any:
        xs = list(xs)
        if not any(isinstance(x, Q) for x in xs):
            return math.fsum(xs)
        total = functools.reduce(operator.add, xs)
        total.v = math.fsum(x.v if isinstance(x, Q) else x for x in xs)
        return total


@contextmanager
def _fsum_aware() -> Iterator[None]:
    mods = [importlib.import_module(m if "." in m else f"app.{m}") for m in MODULES]
    saved = [(m, m.math) for m in mods if getattr(m, "math", None) is math]
    for m, _ in saved:
        m.math = _FsumMath(m)
    try:
        yield
    finally:
        for m, original in saved:
            m.math = original


def check(scenario: Scenario, label: str = "scenario", spec: TwinUnits = SPEC, **kw: Any):
    with _fsum_aware():
        return check_engine(app=app, scenario=scenario, spec=spec, modules=MODULES,
                            label=label, **kw)


def scenarios() -> list[tuple[str, Scenario]]:
    return [(label, shortened(s)) for label, s in
            [("default", Scenario())] + [(g.id, g.scenario) for g in GUIDED_SCENARIOS]]


@pytest.mark.parametrize("label,scenario", scenarios(), ids=[s[0] for s in scenarios()])
def test_every_scenario_runs_clean_in_quantity_mode(label: str, scenario: Scenario) -> None:
    report = check(scenario, label)
    assert report.checked > 0
