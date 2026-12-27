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
import math
import operator
from contextlib import contextmanager
from typing import Any, Iterator

import pytest

import sys

import app
import twinkit.durability as durability
from app.models import Scenario
from app.presets import GUIDED_SCENARIOS
from twinkit.units import MATH_SHIM, Q, TwinUnits, check_engine, shortened

MODULES = ("engine", "durability")

SPEC = TwinUnits(
    scenario_units={
        # A storage block's KB is 1024 bytes (the engine divides by 1024 to
        # get the throughput it labels MB/s).
        "block_kb": "KiB",
    },
    # AFR is the probability a drive fails within one year: durability.py
    # takes it inside log1p, so it is a pure fraction there and the year is
    # carried by the window (HOURS_PER_YEAR at twinkit/durability.py's failure_rate_per_hour).
    constant_units={"hdd_afr_pct": "%", "ssd_afr_pct": "%", "read_cache_max_tb": "TB"},
    literal_units={
        "engine": [
            # One drive's rebuild time in hours: TB * 1000 is GB, and GB over
            # MB/s is 1000 s, so the 3.6 is 3600 s/h over 1000 MB/GB.
            ("rebuild_mbps(cfg.drive_type) * 3.6", 3.6, "GB·s/(MB·h)"),
            ("gb_left / (rate * 3.6)", 3.6, "GB·s/(MB·h)"),
            # The same conversion where the risk gauge prices a queued
            # rebuild, and in the unloaded window (DCI-089).
            ("rebuild_total_gb / (rebuild_rate(0.0) * 3.6)", 3.6, "GB·s/(MB·h)"),
            ("rebuild_gb(cfg) / (rate * 3.6)", 3.6, "GB·s/(MB·h)"),
            # DCI-094: the read cache's promotion budget in bytes per second
            # and back, and the minutes since the flush in seconds.
            ('C("cache_promote_mbps") * 1e6', 1e6, "B/MB"),
            ("cache.budget_bps / 1e6", 1e6, "B/MB"),
            ("(t - cache_flushed_at) * 60.0", 60.0, "s/min"),
            # TI-141: the write cache's size in bytes, the host write rate in
            # bytes per second (a block's KB is 1024 bytes) and the tick in
            # seconds.
            ('C("write_cache_gb") * 1e9', 1e9, "B/GB"),
            ("wl.block_kb * 1024.0", 1024.0, "B/KiB"),
            ("tick * 60.0", 60.0, "s/min"),
        ],
    },
    # HARNESS: HOURS_PER_YEAR plays two roles. At twinkit/durability.py's failure_rate_per_hour it is the
    # one-year AFR window in hours (so the failure rate comes out per hour,
    # like the repair rate it is summed with); at :273-275 it converts hours
    # to years. A module number takes one unit, and the first role is the
    # one the Markov chain's rate sums need, so the MTTDL "years" below are
    # checked as multiples of that window (pure numbers), and the loss
    # horizons passed to loss_probability stay plain.
    module_units={"durability": {"HOURS_PER_YEAR": "h"}, "engine": {"MIB": "B/MiB"}},
    field_units={
        "t": "min",
        "rebuild_hours_total": "h",
        "rebuild_hours_remaining": "h",
        # KiB x IOPS / 1024: mebibytes per second, shown as "MB/s".
        "throughput_mbps": "MiB/s",
        # See the HOURS_PER_YEAR note above.
        "mttdl_years": "1",
        # DCI-089 / DCI-094: megabytes per second, not megabits.
        "per_drive_mbps": "MB/s", "rate_mbps": "MB/s",
        "promote_mbps": "MB/s", "cache_promote_mbps": "MB/s",
    },
    unitless_fields={"risk_index", "read_cost"},
)


class _FsumMath:
    """``math`` for twinkit/durability.py with a unit-aware ``fsum``.

    HARNESS: twinkit's math shim has no ``fsum``, so ``math.fsum`` of
    transition rates (``absorb`` in twinkit/durability.py) falls through to the
    real ``fsum``, which calls ``float()`` on each quantity and raises.
    Here the terms are added as quantities (so unlike rates still fail) and
    the number is the real ``fsum``'s, so the float run is unchanged. The
    module is swapped for the duration of each check; outside quantity mode
    (no patched ``float`` in the module) it is plain ``math``.
    """

    def __getattr__(self, name: str) -> Any:
        return getattr(MATH_SHIM if "float" in vars(durability) else math, name)

    @staticmethod
    def fsum(xs: Any) -> Any:
        xs = list(xs)
        qs = [x for x in xs if isinstance(x, Q)]
        if not qs:
            return math.fsum(xs)
        total = functools.reduce(operator.add, xs)
        total.v = math.fsum(x.v if isinstance(x, Q) else x for x in xs)
        return total


@contextmanager
def _fsum_aware() -> Iterator[None]:
    # The durability arithmetic lives in ``twinkit/durability.py`` since it
    # was lifted out of this app (DCI-008). ``check_engine`` patches modules
    # by their name under ``app``, so the shared module is offered under
    # that name for the duration of the check, and the patch lands on the
    # module the engine actually calls.
    saved = sys.modules.get("app.durability")
    sys.modules["app.durability"] = durability
    original = durability.math
    durability.math = _FsumMath()
    try:
        yield
    finally:
        durability.math = original
        if saved is None:
            sys.modules.pop("app.durability", None)
        else:
            sys.modules["app.durability"] = saved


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
