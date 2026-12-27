"""The CDU's strainer as its own series element (TI-045). Pure.

The CDU's internal coolant path was one figure, 60 kPa at 340 L/min
(``manifold_feed_dp_kpa``). Here it is split into a strainer and the rest
(exchanger coolant side and internal piping), both going as flow squared, and
a clog multiplies the strainer's resistance.

Plain numbers in and out (L/min, kPa), like ``manifold.py``: the engine
crosses the boundary with its ``LPM`` and ``KPA`` carriers.

The pumps: the twin's pump curve (``spec_manifold.md``) is ``H = H₀ − a·q²``
per pump against a system ``b·Q²`` with ``a/b = r``. Adding ``x·b`` of
resistance lowers the most ``k`` pumps can push by
``√((1 + r/k²) / (1 + x + r/k²))``. With a clean strainer ``x = 0`` and the
factor is exactly one, so the twin's ``Q₁·k^0.65`` law is untouched.
"""

from __future__ import annotations

import math

from .constants import CONSTANTS, MANIFOLD_CONSTANTS, STRAINER_CONSTANTS

MIN_MULTIPLIER = 1.0
MAX_MULTIPLIER = 20.0


def _c(name: str) -> float:
    return STRAINER_CONSTANTS[name].value


def _feed_kpa() -> float:
    return MANIFOLD_CONSTANTS["manifold_feed_dp_kpa"].value


def clamp(multiplier: float) -> float:
    return max(MIN_MULTIPLIER, min(MAX_MULTIPLIER, multiplier))


def service_ratio() -> float:
    """Strainer Δp/flow², as a multiple of clean, past which the model calls
    for service."""
    return _c("strainer_service_ratio")


def rack_dp(flow_lpm: float, banks: int) -> float:
    """The rack side of the loop as ``banks`` equal branches and no header
    loss, kPa: the manifold's branch law (``manifold_branch_dp_kpa`` at its
    design flow) at an even split."""
    if banks <= 0:
        return 0.0
    q = flow_lpm / banks / MANIFOLD_CONSTANTS["manifold_bank_design_lpm"].value
    return MANIFOLD_CONSTANTS["manifold_branch_dp_kpa"].value * q * q


def drops(flow_lpm: float, multiplier: float,
          banks: int) -> tuple[float, float, float]:
    """(strainer, rest of the CDU's path, one-stream rack side), kPa."""
    s = (flow_lpm / CONSTANTS["flow_nominal_lpm"].value) ** 2
    clean = _c("strainer_clean_dp_kpa")
    return (multiplier * clean * s, (_feed_kpa() - clean) * s,
            rack_dp(flow_lpm, banks))


def feed_factor(multiplier: float) -> float:
    """The CDU's internal resistance over its clean value (for the manifold's
    pump-curve closure)."""
    return (_feed_kpa()
            + (multiplier - 1.0) * _c("strainer_clean_dp_kpa")) / _feed_kpa()


def flow_factor(multiplier: float, pumps: int, banks: int) -> float:
    """What a clogged strainer leaves of the most ``pumps`` pumps can push."""
    if pumps <= 0:
        return 1.0
    x = ((multiplier - 1.0) * _c("strainer_clean_dp_kpa")
         / (_feed_kpa()
            + rack_dp(CONSTANTS["flow_nominal_lpm"].value, banks)))
    droop = MANIFOLD_CONSTANTS["manifold_pump_ratio"].value / pumps ** 2
    return math.sqrt((1.0 + droop) / (1.0 + x + droop))
