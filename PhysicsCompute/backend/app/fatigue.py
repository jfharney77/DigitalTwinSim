"""Pure helpers for the solder-fatigue ledger (DCI-028).

Derivations, sources, checks and what the model leaves out are in
``PhysicsCompute/MODEL.md`` section 2. The ledger is post-processing: it reads
a GPU temperature series the engine already produced and never feeds back
into the tick loop.

Three steps:

1. ``reversals`` reduces a series to its turning points, ignoring any
   movement smaller than a hysteresis gate.
2. ``rainflow`` counts cycles from the turning points by the four-point
   stack method (ASTM E1049-85, section 5.4.4 in its four-point form):
   full cycles as they close, the residue as half cycles at the end.
3. ``cycle_damage`` weighs one cycle against a reference cycle with the
   Norris-Landzberg acceleration law, and the damages add (Miner's rule).

No clock, no file, no random number.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

KELVIN = 273.15


@dataclass(frozen=True)
class SolderParams:
    """Norris-Landzberg exponents and the chosen reference cycle."""

    n: float           # temperature-range exponent
    m: float           # frequency exponent
    ea_over_k: float   # activation energy over Boltzmann's constant, K
    ref_dt: float      # reference cycle's range, K
    ref_f: float       # reference cycle's frequency, cycles per day
    ref_tmax_c: float  # reference cycle's peak, °C


@dataclass(frozen=True)
class Cycle:
    range_k: float
    mean_c: float
    peak_c: float
    weight: float  # 1.0 for a full cycle, 0.5 for a half


def _cycle(b: float, c: float, weight: float) -> Cycle:
    return Cycle(range_k=abs(c - b), mean_c=(b + c) / 2.0, peak_c=max(b, c), weight=weight)


# --- Turning points ----------------------------------------------------------

class _Reversals:
    """Streaming hysteresis filter. ``feed`` returns the turning points the
    new sample confirms (at most one); ``pending`` is the extreme of the run
    in progress, which becomes the last turning point if the series ends.

    The first sample is always a turning point. After that a turning point
    is confirmed only once the series has moved back from it by at least
    ``gate``, so every confirmed pair of neighbours differs by at least
    ``gate`` and consecutive differences alternate in sign.
    """

    def __init__(self, first: float, gate: float):
        self.gate = gate
        self.last = first
        self.direction = 0
        self.cand = first

    def feed(self, x: float) -> list[float]:
        g = self.gate
        if self.direction == 0:
            if x - self.last >= g:
                self.direction, self.cand = 1, x
            elif self.last - x >= g:
                self.direction, self.cand = -1, x
            return []
        if self.direction > 0:
            if x > self.cand:
                self.cand = x
            elif self.cand - x >= g:
                confirmed, self.cand, self.direction = self.cand, x, -1
                self.last = confirmed
                return [confirmed]
            return []
        if x < self.cand:
            self.cand = x
        elif x - self.cand >= g:
            confirmed, self.cand, self.direction = self.cand, x, 1
            self.last = confirmed
            return [confirmed]
        return []

    def pending(self) -> list[float]:
        return [self.cand] if self.direction != 0 else []


def reversals(series: list[float], gate: float) -> list[float]:
    """The series' turning points, with movements under ``gate`` ignored."""
    if not series:
        return []
    f = _Reversals(series[0], gate)
    out = [series[0]]
    for x in series[1:]:
        out.extend(f.feed(x))
    return out + f.pending()


def warmup_end(series: list[float], gate: float) -> int:
    """Index where the cold-start warm-up ends: the top of the first rise,
    if the series starts by rising by at least ``gate``; otherwise 0.

    Every scenario starts with the GPUs at the inlet or coolant temperature,
    so its first rise is a power-on, which a real job pays once per start,
    not once per simulated hour. Scaling a one-hour run to a day would count
    it 24 times, so the ledger begins at the first peak (MODEL.md 2.5).
    """
    if not series:
        return 0
    f = _Reversals(series[0], gate)
    for i, x in enumerate(series[1:], start=1):
        if f.feed(x):
            # The first confirmed turning point after the start.
            if f.direction < 0:
                # It was a peak: the run began by rising. Find its index.
                peak = f.last
                return max(j for j in range(i) if series[j] == peak)
            return 0
    # Never turned: a monotone rise is all warm-up, anything else counts.
    if f.direction > 0:
        return len(series) - 1
    return 0


# --- Counting ----------------------------------------------------------------

def _push(stack: list[float], r: float, closed: list[Cycle]) -> None:
    """Push one turning point and close every full cycle it completes.

    With the last four points a, b, c, d: if the inner range |c - b| is no
    larger than either neighbour, (b, c) is a closed hysteresis loop. It is
    recorded as a full cycle and b and c leave the stack.
    """
    stack.append(r)
    while len(stack) >= 4:
        a, b, c, d = stack[-4:]
        inner = abs(c - b)
        if inner <= abs(b - a) and inner <= abs(d - c):
            closed.append(_cycle(b, c, 1.0))
            del stack[-3:-1]
        else:
            break


def _residue(stack: list[float]) -> list[Cycle]:
    """Each adjacent pair left on the stack is a half cycle."""
    return [_cycle(stack[i], stack[i + 1], 0.5) for i in range(len(stack) - 1)]


def rainflow(points: list[float]) -> list[Cycle]:
    """Full cycles in the order they close, then the residual half cycles."""
    stack: list[float] = []
    closed: list[Cycle] = []
    for r in points:
        _push(stack, r, closed)
    return closed + _residue(stack)


def count(series: list[float], gate: float) -> list[Cycle]:
    return rainflow(reversals(series, gate))


# --- Damage ------------------------------------------------------------------

def cycle_damage(cyc: Cycle, f_per_day: float, p: SolderParams) -> float:
    """This cycle's damage in reference cycles (Miner weight included):

        w (dT / dT_ref)^n (f_ref / f)^m exp[(Ea/k)(1 / Tmax_ref - 1 / Tmax)]

    temperatures in kelvin. The reference cycle itself gives exactly w.
    """
    if cyc.range_k <= 0.0 or f_per_day <= 0.0:
        return 0.0
    return (
        cyc.weight
        * (cyc.range_k / p.ref_dt) ** p.n
        * (p.ref_f / f_per_day) ** p.m
        * math.exp(p.ea_over_k * (1.0 / (p.ref_tmax_c + KELVIN) - 1.0 / (cyc.peak_c + KELVIN)))
    )


def equivalent_cycles(cycles: list[Cycle]) -> float:
    return sum(c.weight for c in cycles)


def frequency_per_day(cycles: list[Cycle], duration_s: float) -> float:
    """One frequency for the whole run: equivalent full cycles (a half cycle
    counts one half) per day of simulated time."""
    if duration_s <= 0.0:
        return 0.0
    return equivalent_cycles(cycles) * 86400.0 / duration_s


def prefix_damage(
    series: list[float], gate: float, f_per_day: float, p: SolderParams,
) -> tuple[list[float], list[float]]:
    """For every sample, the damage of the cycles closed so far and of the
    residue (the half cycles still open, ending at the run in progress).

    The closed part never decreases. The open part can shrink when a later
    turning point turns two half cycles into one full one. At the last
    sample, closed plus open equals the damage of ``count(series, gate)``
    exactly, because both run the same pushes in the same order.

    Linear in the series length times the residue's depth, which stays small
    (the residue of a rainflow count is a few turning points deep).
    """
    if not series:
        return [], []
    filt = _Reversals(series[0], gate)
    stack: list[float] = []
    closed: list[Cycle] = []
    _push(stack, series[0], closed)
    closed_sum = 0.0
    seen = 0
    out_closed: list[float] = []
    out_open: list[float] = []
    for i, x in enumerate(series):
        if i:
            for r in filt.feed(x):
                _push(stack, r, closed)
        for cyc in closed[seen:]:
            closed_sum += cycle_damage(cyc, f_per_day, p)
        seen = len(closed)
        # Provisional end: the run in progress as the last turning point.
        trial = list(stack)
        extra: list[Cycle] = []
        for r in filt.pending():
            _push(trial, r, extra)
        open_sum = sum(cycle_damage(c, f_per_day, p) for c in extra + _residue(trial))
        out_closed.append(closed_sum)
        out_open.append(open_sum)
    return out_closed, out_open


# --- Closed forms (used by the tests and MODEL.md) -------------------------------

def closed_form_swing(dt_ss: float, period_s: float, stall_s: float, tau_s: float) -> float:
    """Peak-to-peak swing of a first-order node driven by a square wave
    between two steady states ``dt_ss`` apart, in continuous time."""
    a = math.exp(-stall_s / tau_s)
    b = math.exp(-(period_s - stall_s) / tau_s)
    return dt_ss * (1.0 - a) * (1.0 - b) / (1.0 - a * b)


def discrete_swing(dt_ss: float, period_s: int, stall_s: int, tau_s: float) -> float:
    """The same swing for the engine's explicit 1 s update, where e^(-k/tau)
    becomes (1 - 1/tau)^k."""
    q = 1.0 - 1.0 / tau_s
    a = q ** stall_s
    b = q ** (period_s - stall_s)
    return dt_ss * (1.0 - a) * (1.0 - b) / (1.0 - a * b)
