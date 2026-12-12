"""Harmonic currents on a three-phase wye feed: spectra, the neutral, true RMS,
the split of power factor, and the K-factor (DCI-088).

Pure: no I/O, nothing but ``math`` and ``cmath``. A ``Spectrum`` maps an odd
harmonic order ``h`` (1 = the 50/60 Hz fundamental) to an RMS current in
amperes. Every phase is assumed to feed the same kind of supply, so each
order has the same angle on every phase, and the neutral can be summed one
order at a time:

    I_N,h = | I_A,h + I_B,h e^(-j h 2pi/3) + I_C,h e^(-j h 4pi/3) |

Different orders are orthogonal over a cycle, so RMS values add in squares:
``I_rms = sqrt(sum_h I_h^2)``, for a phase and for the neutral alike.

Three facts follow and are tested in ``twinkit/tests/test_harmonics.py``:

1. **Triplens add.** For h = 3m every term has angle 2 pi m x, so the neutral
   carries I_A,h + I_B,h + I_C,h, and three times one phase when balanced.
2. **The rest cancel when balanced.** For h not a multiple of 3 the three
   unit phasors are the cube roots of unity (permuted), which sum to zero.
   Unbalanced, the neutral at that order is the fundamental closed form
   applied to the h-th amplitudes.
3. **How far it climbs.** i_N = i_A + i_B + i_C in the time domain. Pulses
   narrower than 60 degrees, two per phase per cycle, never overlap across the
   three phases, so the cross terms vanish and I_N = sqrt(3) x I_phase.

The Class D table (``CLASS_D_MA_PER_W``) is IEC 61000-3-2's limit for a
small supply, the most a compliant one may draw. It is not any product's
spectrum.
"""

from __future__ import annotations

import cmath
import math

__all__ = [
    "Spectrum",
    "ORDERS",
    "CLASS_D_MA_PER_W",
    "CLASS_D_MAX_A",
    "CLASS_D_SCOPE_W",
    "class_d_limit",
    "class_d_shape",
    "scaled",
    "rms",
    "thd",
    "true_pf",
    "k_factor",
    "neutral",
    "neutral_rms",
    "synth",
    "pulse_wave",
    "scale_for_pf",
]

Spectrum = dict[int, float]

#: Odd orders 1..39. Half-wave symmetric supplies draw no even harmonics, and
#: the standard's tables stop at the 40th.
ORDERS: tuple[int, ...] = tuple(range(1, 40, 2))

#: IEC 61000-3-2 Class D limits, mA per watt of input power, orders 3 to 39,
#: as the Wikipedia article "IEC 61000-3-2" tabulates them (two decimals; the
#: standard writes 3.85/h for 13 <= h <= 39, which the article rounds down).
#: The article states its tables are from the 2005 edition with amendments
#: A1 and A2, since superseded. See PhysicsRackPower/spec_harmonics.md.
CLASS_D_MA_PER_W: dict[int, float] = {
    3: 3.40, 5: 1.90, 7: 1.00, 9: 0.50, 11: 0.35, 13: 0.29, 15: 0.25,
    17: 0.22, 19: 0.20, 21: 0.18, 23: 0.16, 25: 0.15, 27: 0.14, 29: 0.13,
    31: 0.12, 33: 0.11, 35: 0.11, 37: 0.10, 39: 0.09,
}

#: Class D's absolute caps in amperes (the Class A maxima), the lower of the
#: two applying, as the same article tabulates them (two decimals).
CLASS_D_MAX_A: dict[int, float] = {
    3: 2.30, 5: 1.14, 7: 0.77, 9: 0.40, 11: 0.33, 13: 0.21, 15: 0.15,
    17: 0.13, 19: 0.11, 21: 0.10, 23: 0.09, 25: 0.09, 27: 0.08, 29: 0.07,
    31: 0.07, 33: 0.06, 35: 0.06, 37: 0.06, 39: 0.05,
}

#: The power range Class D is usually quoted for (75 W to 600 W). Estimate:
#: the article read does not state it. Below 530 W the rounded absolute caps do
#: not bind, so the per-watt table is the whole limit for one small supply.
CLASS_D_SCOPE_W: tuple[float, float] = (75.0, 600.0)


def class_d_limit(watts: float) -> Spectrum:
    """The Class D limit for one supply drawing ``watts``: per order, the lower
    of the per-watt limit and the absolute cap. Harmonics only (no h = 1)."""
    return {
        h: min(ma * watts / 1000.0, CLASS_D_MAX_A[h])
        for h, ma in CLASS_D_MA_PER_W.items()
    }


def class_d_shape(volts: float, cos_phi1: float = 1.0) -> Spectrum:
    """The Class D limit as ratios to the fundamental, h = 1 included (1.0).

    I_1 = P / (V cos phi_1) and I_h = (mA/W) x P / 1000, so the ratio
    (mA/W) x V x cos phi_1 / 1000 does not depend on P. Valid for supplies in
    Class D's scope, where the absolute caps do not bind."""
    out: Spectrum = {1: 1.0}
    for h, ma in CLASS_D_MA_PER_W.items():
        out[h] = ma * volts * cos_phi1 / 1000.0
    return out


def scaled(spec: Spectrum, s: float) -> Spectrum:
    """Every harmonic multiplied by ``s``; the fundamental is left alone."""
    return {h: (i if h == 1 else s * i) for h, i in spec.items()}


def rms(spec: Spectrum) -> float:
    """True RMS: the square root of the sum of the squares (Parseval)."""
    return math.sqrt(sum(i * i for i in spec.values()))


def thd(spec: Spectrum) -> float:
    """Total harmonic distortion of current, as a fraction of the fundamental."""
    i1 = spec.get(1, 0.0)
    if i1 <= 0.0:
        return 0.0
    return math.sqrt(sum(i * i for h, i in spec.items() if h != 1)) / i1


def true_pf(spec: Spectrum, cos_phi1: float) -> float:
    """Total power factor = displacement factor x distortion factor
    = cos phi_1 x I_1 / I_rms = cos phi_1 / sqrt(1 + THD^2)."""
    return cos_phi1 / math.sqrt(1.0 + thd(spec) ** 2)


def scale_for_pf(shape: Spectrum, pf: float, cos_phi1: float = 1.0) -> float:
    """The factor s on ``shape``'s harmonics that makes the total power factor
    ``pf`` at displacement ``cos_phi1``: s x THD(shape) = sqrt((cos/pf)^2 - 1)."""
    base = thd(shape)
    target = math.sqrt(max(0.0, (cos_phi1 / pf) ** 2 - 1.0))
    return target / base if base > 0 else 0.0


def k_factor(spec: Spectrum) -> float:
    """K = sum_h (I_h / I_rms)^2 h^2, the transformer-derating index of UL 1561
    and IEEE C57.110 usage. A pure sine gives 1."""
    total = rms(spec)
    if total <= 0.0:
        return 1.0
    return sum((i / total) ** 2 * h * h for h, i in spec.items())


def neutral(spectra: tuple[Spectrum, Spectrum, Spectrum]) -> Spectrum:
    """Per-order neutral current for phases A, B, C at 0, 120 and 240 degrees,
    each order's phasors added with complex arithmetic."""
    orders = sorted(set(spectra[0]) | set(spectra[1]) | set(spectra[2]))
    out: Spectrum = {}
    for h in orders:
        total = 0j
        for x, spec in enumerate(spectra):
            total += spec.get(h, 0.0) * cmath.exp(-1j * h * 2.0 * math.pi * x / 3.0)
        out[h] = abs(total)
    return out


def neutral_rms(spectra: tuple[Spectrum, Spectrum, Spectrum]) -> float:
    return rms(neutral(spectra))


def synth(spec: Spectrum, theta: float, n: int, phases: dict[int, float] | None = None) -> list[float]:
    """``n`` evenly spaced samples over one fundamental cycle of
    i(t) = sum_h sqrt(2) I_h sin(h (wt - theta) - phi_h). ``phases`` gives
    phi_h (default 0). For the Parseval check and a waveform drawing."""
    phi = phases or {}
    out = []
    for k in range(n):
        wt = 2.0 * math.pi * k / n
        out.append(sum(
            math.sqrt(2.0) * i * math.sin(h * (wt - theta) - phi.get(h, 0.0))
            for h, i in spec.items()
        ))
    return out


def pulse_wave(width_deg: float, theta_deg: float, n: int) -> list[float]:
    """A capacitor-input rectifier's current, idealised: a unit positive pulse
    of ``width_deg`` centred on 90 degrees of its own voltage and a negative one
    centred on 270, shifted by ``theta_deg``. ``n`` samples over one cycle,
    sampled at bin centres so a pulse edge never falls on a sample."""
    out = []
    half = width_deg / 2.0
    for k in range(n):
        a = ((k + 0.5) * 360.0 / n - theta_deg) % 360.0
        if abs(a - 90.0) < half:
            out.append(1.0)
        elif abs(a - 270.0) < half:
            out.append(-1.0)
        else:
            out.append(0.0)
    return out
