"""One laptop charge model, in pack-relative rates (DCI-305).

Two twins charge a laptop pack at a fixed number of watts (90 W in
``PhysicsClient`` and in ``DellAlienware``), so a small pack fills too fast:
90 W is 1.32 C on a 68 Wh pack and 2 C on a 45 Wh one. Dell states its charge
modes as a time to a state of charge, which does not depend on the pack's
size. This module holds the rule in those terms:

    from twinkit import charge

    pack = charge.Pack(wh=68)
    charge.charge_power_w(pack, soc_pct=40, mode=charge.MODES["express"],
                          available_w=200)            # 54.4 W: 0.8 C of 68 Wh
    charge.time_to_pct(pack, 0, 80, charge.MODES["express"], 200)   # 60.0 min

**The model.** Below the mode's knee the pack takes a constant power,
``cc_c_rate x Wh x health`` (constant current, written as power because the
twins keep their books in watts and none models cell voltage). Above the knee
the power falls so that the current decays as ``exp(-t / tau)``, with ``tau``
chosen so the current at 100 % is ``termination_frac`` of the constant
current. In state of charge that is a straight line from the full rate at the
knee to the termination rate at 100 %, and the time from the knee to any level
has a closed form (:func:`time_to_pct`), which ends at a definite time. A
linear taper to zero never ends.

A caller's ``available_w`` (the adapter's surplus over the system's draw) caps
the power at every level; the model never asks the adapter for more than is
left. Charging stops outside the temperature window (:func:`inhibited`).

**Where the rates come from.** The express and boost rates are the two times
the DellAlienware twin cites from Dell KB 000123069 turned into C-rates:
"about 80 % in an hour" is 0.80 C to 80 %, and "0 to 35 % in roughly 20
minutes" is 1.05 C to 35 %. Dell's support site refused a request for that
article on 2026-12-19 (HTTP 403), so both figures are quoted from the twin's
citation and were not re-read; ``ChargeMode.source`` says so. Dell gives the
times with the computer off and as typical. Read since, on 2026-12-29: that
article says ExpressCharge reaches 80 % in about an hour and gives no Boost
time; the Alienware 16 Aurora (AC16250) Owner's Manual gives Boost 0 to 35 %
in about 20 minutes, the figure used here; the WD19 dock guide gives 80 % in
about one hour and Boost 35 % in 15 minutes, a faster claim for another set of
machines. The standard rate, the
termination fraction and the temperature window are estimates.

Pure: no I/O, no clock, no randomness. It imports only ``math`` and
``typing``, so an engine may import it and still pass
``assert_engine_is_pure``.
"""

from __future__ import annotations

import math
from typing import NamedTuple

__all__ = [
    "ChargeMode", "Pack", "MODES", "KB_NOTE", "CHARGE_MIN_C", "CHARGE_MAX_C",
    "CHARGE_RESUME_C", "TEMPERATURE_SOURCE", "capacity_wh", "active_mode",
    "stage", "requested_power_w", "charge_power_w", "surplus_w", "inhibited",
    "cv_tau_min", "time_to_pct", "fixed_watt_minutes", "c_rate_at",
]

KB_NOTE = (
    "Dell KB 000123069 as the DellAlienware twin cites it; dell.com/support "
    "returned HTTP 403 on 2026-12-19, so the wording was not re-read"
)


class ChargeMode(NamedTuple):
    name: str
    #: Constant-current rate as a multiple of the pack's capacity per hour.
    cc_c_rate: float
    #: State of charge, %, where the constant rate ends.
    knee_pct: float
    #: The mode that takes over at the knee; None hands over to the taper.
    then: str | None
    source: str
    estimated: bool


class Pack(NamedTuple):
    wh: float
    health_pct: float = 100.0
    #: The taper ends when the current has fallen to this share of the
    #: constant current.
    termination_frac: float = 0.05


MODES: dict[str, ChargeMode] = {
    "standard": ChargeMode(
        "standard", 0.5, 80.0, None,
        "estimate: half the pack's capacity per hour; no Dell figure read", True,
    ),
    "express": ChargeMode(
        "express", 0.8, 80.0, None,
        "fitted to 'about 80 % in an hour' with the computer off: " + KB_NOTE, False,
    ),
    "boost": ChargeMode(
        "boost", 1.05, 35.0, "express",
        "fitted to '0 to 35 % in roughly 20 minutes', then the express rate: " + KB_NOTE,
        False,
    ),
}

#: The window a pack is charged in, and where charging resumes after a pack
#: has been too hot. The DellAlienware twin's figures (45 C inhibit, 42 C
#: resume); the lower bound is the usual lithium-ion rule. None was re-read.
CHARGE_MIN_C = 0.0
CHARGE_MAX_C = 45.0
CHARGE_RESUME_C = 42.0
TEMPERATURE_SOURCE = (
    "estimate: the DellAlienware twin's charge-inhibit figures (45 C, resume "
    "at 42 C) and the common 0 C lower bound for lithium-ion; not re-read"
)


def capacity_wh(pack: Pack) -> float:
    """What the pack holds today: rated energy times health."""
    return pack.wh * pack.health_pct / 100.0


def active_mode(mode: ChargeMode, soc_pct: float) -> ChargeMode:
    """The mode whose rule applies at ``soc_pct``: a mode with a successor
    (boost) hands over to it at its knee."""
    seen = 0
    while mode.then is not None and soc_pct >= mode.knee_pct:
        mode = MODES[mode.then]
        seen += 1
        if seen > len(MODES):
            raise ValueError("charge modes hand over in a loop")
    return mode


def stage(soc_pct: float, mode: ChargeMode) -> str:
    """``"cc"`` below the knee, ``"cv"`` above it, ``"done"`` at 100 %."""
    if soc_pct >= 100.0:
        return "done"
    return "cc" if soc_pct < active_mode(mode, soc_pct).knee_pct else "cv"


def requested_power_w(pack: Pack, soc_pct: float, mode: ChargeMode) -> float:
    """What the model asks for at ``soc_pct`` with an ample adapter, W."""
    if soc_pct >= 100.0:
        return 0.0
    m = active_mode(mode, soc_pct)
    cc_w = m.cc_c_rate * capacity_wh(pack)
    if soc_pct < m.knee_pct:
        return cc_w
    span = 100.0 - m.knee_pct
    return cc_w * (1.0 - (1.0 - pack.termination_frac) * (soc_pct - m.knee_pct) / span)


def surplus_w(adapter_w: float, system_w: float, standby_w: float = 0.0) -> float:
    """What an adapter has left for the pack once the system is fed."""
    return max(0.0, adapter_w - system_w - standby_w)


def inhibited(temp_c: float, was_inhibited: bool = False) -> bool:
    """Whether charging is held off at this pack temperature. A pack that
    stopped for heat resumes only once it is back under the resume figure."""
    if temp_c < CHARGE_MIN_C or temp_c > CHARGE_MAX_C:
        return True
    return was_inhibited and temp_c > CHARGE_RESUME_C


def charge_power_w(pack: Pack, soc_pct: float, mode: ChargeMode,
                   available_w: float, temp_c: float = 25.0,
                   was_inhibited: bool = False) -> float:
    """Watts into the pack: the model's ask, never more than ``available_w``,
    and nothing outside the temperature window."""
    if inhibited(temp_c, was_inhibited):
        return 0.0
    return max(0.0, min(available_w, requested_power_w(pack, soc_pct, mode)))


def cv_tau_min(pack: Pack, mode: ChargeMode) -> float:
    """The taper's time constant, minutes, for the mode that reaches it."""
    m = active_mode(mode, 100.0 - 1e-9)
    span = (100.0 - m.knee_pct) / 100.0
    return 60.0 * span / (m.cc_c_rate * (1.0 - pack.termination_frac))


def _segment_min(pack: Pack, a: float, b: float, m: ChargeMode, available_w: float) -> float:
    """Minutes from ``a`` to ``b`` %, both inside one stage of mode ``m``."""
    cap = capacity_wh(pack)
    cc_w = m.cc_c_rate * cap
    wh_per_pct = cap / 100.0
    if b <= m.knee_pct:
        return 60.0 * (b - a) * wh_per_pct / min(available_w, cc_w)
    slope = cc_w * (1.0 - pack.termination_frac) / (100.0 - m.knee_pct)   # W per %

    def ask(s: float) -> float:
        return cc_w - slope * (s - m.knee_pct)

    minutes = 0.0
    if available_w < ask(a):
        # The adapter binds first: constant power until the ask falls to it.
        meet = min(b, m.knee_pct + (cc_w - available_w) / slope)
        minutes += 60.0 * (meet - a) * wh_per_pct / available_w
        a = meet
    if b > a:
        minutes += 60.0 * (wh_per_pct / slope) * math.log(ask(a) / ask(b))
    return minutes


def time_to_pct(pack: Pack, start_pct: float, target_pct: float, mode: ChargeMode,
                available_w: float) -> float:
    """Minutes from ``start_pct`` to ``target_pct`` with ``available_w`` on
    offer throughout. Infinite when nothing is on offer."""
    if not 0.0 <= start_pct <= target_pct <= 100.0:
        raise ValueError("need 0 <= start <= target <= 100")
    if target_pct == start_pct:
        return 0.0
    if available_w <= 0:
        return math.inf
    # Stage boundaries: each mode's knee along the hand-over chain.
    cuts = []
    m: ChargeMode | None = mode
    while m is not None:
        cuts.append(m.knee_pct)
        m = MODES[m.then] if m.then is not None else None
    points = [start_pct] + [c for c in sorted(set(cuts)) if start_pct < c < target_pct] + [target_pct]
    total = 0.0
    for a, b in zip(points, points[1:]):
        total += _segment_min(pack, a, b, active_mode(mode, a), available_w)
    return total


def c_rate_at(wh: float, watts: float) -> float:
    """The C-rate a fixed wattage is on a pack of ``wh``."""
    return watts / wh


def fixed_watt_minutes(wh: float, watts: float, target_pct: float = 80.0) -> float:
    """Minutes from empty to ``target_pct`` at a fixed wattage: the rule this
    module replaces, kept so the difference can be shown."""
    return 60.0 * wh * target_pct / 100.0 / watts
