"""Flash write amplification and endurance (DCI-023). Pure arithmetic.

One log-structured layer cleaned oldest-first (FIFO) under uniform random
overwrites. The derivation, its sources and its limits are in
``PhysicsStorage/spec_flash_wear.md``; this file is the arithmetic only.

* ``victim_valid_fraction(alpha)`` solves ``x = exp(-(1 - x) / alpha)`` for
  the fraction of a block still valid when the cleaner reaches it.
* ``wa_fifo(alpha)`` is ``1 / (1 - x)``: flash pages programmed per host page.
* ``write_cost_factor`` and ``ceiling_factor`` carry that into the queueing
  knee as a relative cost per write.
* ``endurance`` turns delivered writes into program/erase cycles and years.

Nothing here reads a constant: every number arrives as an argument, so the
engine decides which constants apply and the tests can drive the functions
directly. No I/O, no clock, no randomness.
"""

from __future__ import annotations

from math import exp
from typing import NamedTuple

#: Newton stops when a step would raise x by less than this. The climb is
#: monotone (see ``_solve``), so a step that is not upward is rounding noise.
_TOL = 1e-13
#: Far more than the solver ever needs (see ``newton_iterations``).
_MAX_ITER = 200


def clamp_alpha(alpha: float, lo: float, hi: float) -> float:
    return lo if alpha < lo else hi if alpha > hi else alpha


def _solve(alpha: float) -> tuple[float, int]:
    """The non-trivial root of f(x) = x - exp(-(1 - x)/alpha), 0 < alpha < 1.

    f(0) < 0, f(1) = 0 and f'' < 0 everywhere, so f is concave with exactly
    one root x* below 1, and f' > 0 on [0, x*]. Newton started at 0 therefore
    climbs monotonically to x* and cannot pass it (the tangent of a concave
    function lies above the function), which is why it cannot land on the
    trivial root x = 1.
    """
    x = 0.0
    for n in range(1, _MAX_ITER + 1):
        e = exp(-(1.0 - x) / alpha)
        slope = 1.0 - e / alpha
        if slope <= 0.0:          # unreachable for alpha < 1; a guard, not a path
            return x, n
        rise = (e - x) / slope
        if rise < _TOL:
            return x, n
        x += rise
    return x, _MAX_ITER


def victim_valid_fraction(alpha: float, lo: float = 0.05, hi: float = 0.98) -> float:
    """x: the fraction of a block's pages still valid when FIFO cleans it.

    ``alpha`` is the live fraction of physical flash, clamped to [lo, hi].
    """
    return _solve(clamp_alpha(alpha, lo, hi))[0]


def newton_iterations(alpha: float, lo: float = 0.05, hi: float = 0.98) -> int:
    """How many Newton steps the solve took. For the convergence test."""
    return _solve(clamp_alpha(alpha, lo, hi))[1]


def wa_fifo(alpha: float, lo: float = 0.05, hi: float = 0.98) -> float:
    """Write amplification under FIFO cleaning: flash pages programmed per
    host page written. 1 on an empty log, rising without bound as the live
    fraction nears 1 (hence the clamp)."""
    return 1.0 / (1.0 - victim_valid_fraction(alpha, lo, hi))


def live_fraction(used_pct: float, overprovision: float) -> float:
    """alpha = D / P. ``used_pct`` is live data against advertised capacity;
    the log also owns ``overprovision`` times that capacity in spare flash."""
    return (used_pct / 100.0) / (1.0 + overprovision)


def write_cost_factor(wa: float, wa_reference: float) -> float:
    """g: what a host write costs the back end, relative to the reference
    fill the per-unit ceilings were stated at."""
    return wa / wa_reference


def ceiling_factor(write_fraction: float, g: float) -> float:
    """Ceiling relative to the reference fill for an I/O mix.

    A read costs one unit of back-end budget and a write costs g, so a mix
    with write fraction w spends (1 - w) + w * g units per I/O and the
    ceiling is the reference ceiling divided by that."""
    return 1.0 / ((1.0 - write_fraction) + write_fraction * g)


def protection_write_multiplier(overhead: float) -> float:
    """m: flash bytes written per data byte, parity or mirror included.
    An n+k stripe writes (n+k)/n = 1/(1 - k/(n+k)); a mirror writes 2."""
    return 1.0 / (1.0 - overhead)


class Endurance(NamedTuple):
    host_tb_day: float           # what the hosts wrote, before reduction
    flash_tb_day: float          # what the flash was asked to program
    cycles_per_day: float        # program/erase cycles of the whole pool
    wear_pct_per_year: float     # share of rated cycles used per year
    years_to_rated_wear: float | None   # None when nothing is being written


def host_write_tb_day(delivered_k: float, write_fraction: float, block_kb: float) -> float:
    """Delivered write IOPS as TB per day (kB = 1024 bytes, TB = 1e12 bytes)."""
    return delivered_k * 1000.0 * write_fraction * block_kb * 1024.0 * 86400.0 / 1e12


def endurance(
    host_tb_day: float,
    *,
    protection_multiplier: float,
    wa: float,
    reduction_ratio: float,
    physical_flash_tb: float,
    pe_cycles: float,
) -> Endurance:
    """Host writes to flash wear.

    flash_tb_day = host_tb_day * m * WA / r
    cycles_per_day = flash_tb_day / physical_flash_tb
    years_to_rated_wear = PE / (365 * cycles_per_day)
    """
    flash_tb_day = host_tb_day * protection_multiplier * wa / reduction_ratio
    cycles = flash_tb_day / physical_flash_tb if physical_flash_tb > 0 else 0.0
    wear_pct_per_year = 100.0 * 365.0 * cycles / pe_cycles
    years = pe_cycles / (365.0 * cycles) if cycles > 0 else None
    return Endurance(host_tb_day, flash_tb_day, cycles, wear_pct_per_year, years)


def rated_wa(dwpd: float, warranty_years: float, pe_cycles: float, overprovision: float) -> float:
    """The cross-check, not a constant: which WA a drive rating assumes.

    A drive rated DWPD drive-writes a day for Y years programs
    DWPD * 365 * Y * WA advertised capacities, over (1 + o) capacities of
    flash rated PE cycles each. So WA_rated = PE * (1 + o) / (DWPD * 365 * Y).
    """
    return pe_cycles * (1.0 + overprovision) / (dwpd * 365.0 * warranty_years)
