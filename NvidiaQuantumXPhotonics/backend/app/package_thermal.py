"""How the ring's temperature answers the ASIC beside it (DCI-238). Pure.

Two paths in parallel, each a first-order lag: sideways through the package
(the same in both builds) and through the shared cooler (which is what
liquid changes). After a power step dP,

    dT(t) = dP [ R_near (1 - e^(-t/tau_near)) + R_sink (1 - e^(-t/tau_sink)) ]

so the swing is dP (R_near + R_sink) and the steepest ramp, at t = 0, is
dP (R_near/tau_near + R_sink/tau_sink). The supply's own swing (coolant or
inlet air) adds to the band and not to the ramp.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

from .engine import ASIC_PACKAGES, CPO_PATH, PORTS, SWITCH_WATTS, optics_watts
from .ring_constants import value


def asic_watts() -> float:
    """The most one ASIC can be drawing: Lambda's whole-switch figure less
    the optics, over four packages. An upper bound, because the fans,
    converters and management are in it too."""
    return (SWITCH_WATTS - optics_watts(CPO_PATH, PORTS)) / ASIC_PACKAGES


def traffic_step_watts(share: float = value("dynamic_share")) -> float:
    """What an ASIC sheds when all traffic stops."""
    return asic_watts() * share


@dataclass(frozen=True)
class Package:
    name: str
    sink: float
    sink_tau: float
    base_swing: float
    near: float = value("near_k_per_w")
    near_tau: float = value("near_tau_s")
    step_watts: float = traffic_step_watts()

    def with_(self, **changes) -> "Package":
        return replace(self, **changes)


LIQUID = Package(
    "Liquid, cold plate",
    value("sink_k_per_w_liquid"), value("sink_tau_s_liquid"),
    value("base_swing_k_liquid"),
)
AIR = Package(
    "Air, heat sink",
    value("sink_k_per_w_air"), value("sink_tau_s_air"),
    value("base_swing_k_air"),
)


def swing(p: Package) -> float:
    """Kelvin the ring moves for a full traffic step, settled."""
    return p.step_watts * (p.near + p.sink)


def band(p: Package) -> float:
    """Coldest to hottest the ring gets: traffic and supply together."""
    return swing(p) + p.base_swing


def risen(p: Package, seconds: float) -> float:
    """Kelvin moved ``seconds`` after a full traffic step."""
    return p.step_watts * (
        p.near * -math.expm1(-seconds / p.near_tau)
        + p.sink * -math.expm1(-seconds / p.sink_tau)
    )


def ramp(p: Package, seconds: float = 0.0) -> float:
    """K/s at ``seconds`` after the step; steepest at zero."""
    return p.step_watts * (
        p.near / p.near_tau * math.exp(-seconds / p.near_tau)
        + p.sink / p.sink_tau * math.exp(-seconds / p.sink_tau)
    )


def sink_for_band(p: Package, kelvin: float) -> float:
    """The cooler resistance at which the band equals ``kelvin``."""
    return (kelvin - p.base_swing) / p.step_watts - p.near
