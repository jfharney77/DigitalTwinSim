"""Liquid-crystal pixel response from the director equation (DCI-313).

A vertically aligned (VA) cell in one dimension. ``theta(z, t)`` is the
director's tilt from the cell normal, held at the pretilt on both plates. The
material has negative dielectric anisotropy, so a field along the normal tilts
the director away from it::

    gamma1 dtheta/dt = d/dz( K(theta) dtheta/dz ) - (1/2) K'(theta) (dtheta/dz)^2
                       + eps0 |d_eps| E(z)^2 sin(theta) cos(theta)

    K(theta) = K33 cos^2(theta) + K11 sin^2(theta)      # bend at rest, splay when tilted

With ``K11 == K33`` this is the one-constant equation. Linearised about
``theta = 0``::

    Vth  = pi sqrt(K33 / (eps0 |d_eps|))         # threshold voltage
    tau0 = gamma1 d^2 / (K33 pi^2)               # elastic relaxation time
    rate = (V^2 / Vth^2 - 1) / tau0              # growth of the first mode

The last line is why a grey just above threshold is slow: its rate is close
to zero.

Three refinements, each off by default so the one-constant model is the
baseline:

* ``k11_pn != k33_pn``: two elastic constants.
* ``redistribute_field=True``: the permittivity along the normal,
  ``eps_zz = eps_par cos^2 + eps_perp sin^2``, changes through the cell, and
  what is uniform is the displacement, not the field:
  ``E(z) = V / (eps_zz(z) I)`` with ``I = integral dz / eps_zz``. (In one
  dimension ``d/dz(eps_zz dphi/dz) = 0`` integrates to this; no matrix solve
  is needed.)
* ``hold="charge"`` in :func:`transition`: an active-matrix pixel is charged
  once a frame and then isolated. Its charge is fixed, its capacitance
  ``eps0 / I`` rises as the director tilts, and the voltage sags until the
  next frame. ``storage_ratio`` is the storage capacitor as a multiple of the
  cell's capacitance at rest.

Optics: crossed polarisers, director azimuth at 45 degrees,
``T = sin^2(delta / 2)``, ``delta = (2 pi / lambda) integral dn_eff dz``,
``dn_eff = n_o n_e / sqrt(n_e^2 cos^2 + n_o^2 sin^2) - n_o``. Grey levels
follow gamma 2.2 of white.

Left out: backflow, ions, the in-plane structure of a multi-domain pixel,
anchoring of finite strength, temperature. Every default below is an
**estimate** typical of published VA mixtures; see ``DEFAULT_SOURCES``.

Numerics: explicit finite differences on half the cell (the profile is
symmetric about the mid-plane), ``layers`` layers across the whole gap.
Stable for ``dt < gamma1 dz^2 / (2 K)``. Steady states by backward-Euler
pseudo-time steps that grow until the residual vanishes.

Pure: imports ``math`` and ``dataclasses`` only.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

EPS0 = 8.8541878128e-12  # F/m

#: Where the default constants' ranges were read (2026-12-19). The defaults
#: themselves are round estimates inside these ranges, not any one mixture.
MDPI_VA_URL = "https://www.mdpi.com/2073-4352/3/3/483"
SID_P265_URL = "https://sid.org/Portals/sid/Files/SID-Digest/docs/P-265.pdf"
DEFAULT_SOURCES = (MDPI_VA_URL, SID_P265_URL)


@dataclass(frozen=True)
class CellParams:
    """One VA cell. Every default is an estimate (see the module docstring)."""

    gamma1_pa_s: float = 0.12      # rotational viscosity, Pa s
    k33_pn: float = 14.0           # bend elastic constant, pN
    k11_pn: float = 14.0           # splay elastic constant, pN (equal: one-constant)
    delta_eps: float = -4.0        # dielectric anisotropy, eps_par - eps_perp
    eps_perp: float = 7.6          # permittivity across the director (estimate)
    n_o: float = 1.485             # ordinary index
    n_e: float = 1.585             # extraordinary index
    gap_um: float = 3.5            # cell gap, micrometres
    wavelength_nm: float = 550.0   # light, nanometres
    pretilt_deg: float = 1.5       # tilt from the normal at both plates
    v_max: float = 6.0             # drive limit, volts
    redistribute_field: bool = False
    storage_ratio: float = 1.0     # storage capacitor / cell capacitance at rest
    gamma: float = 2.2             # display gamma

    @property
    def eps_par(self) -> float:
        return self.eps_perp + self.delta_eps


BASELINE = CellParams()


def threshold_v(p: CellParams) -> float:
    """``Vth = pi sqrt(K33 / (eps0 |d_eps|))``, volts."""
    return math.pi * math.sqrt(p.k33_pn * 1e-12 / (EPS0 * abs(p.delta_eps)))


def tau0_s(p: CellParams) -> float:
    """``tau0 = gamma1 d^2 / (K33 pi^2)``, seconds."""
    d = p.gap_um * 1e-6
    return p.gamma1_pa_s * d * d / (p.k33_pn * 1e-12 * math.pi ** 2)


def first_mode_rate(p: CellParams, volts: float) -> float:
    """Growth rate of a small tilt at ``volts``, 1/s (negative below Vth)."""
    return ((volts / threshold_v(p)) ** 2 - 1) / tau0_s(p)


def max_stable_dt(p: CellParams, layers: int = 24) -> float:
    """The explicit scheme's stability limit, seconds."""
    dz = p.gap_um * 1e-6 / layers
    return p.gamma1_pa_s * dz * dz / (2 * max(p.k11_pn, p.k33_pn) * 1e-12)


# --- the discretised cell ----------------------------------------------------
# A profile is the list of tilts at nodes 0..H on half the cell (H = layers/2);
# node 0 is the plate, node H the mid-plane, and node H+1 mirrors node H-1.

def _rest(p: CellParams, layers: int) -> list[float]:
    return [math.radians(p.pretilt_deg)] * (layers // 2 + 1)


def _inv_eps_integral(p: CellParams, th: list[float], dz: float) -> float:
    """``I = integral dz / eps_zz`` over the whole gap (trapezoid), metres."""
    ep, de = p.eps_par, -p.delta_eps
    inv = [1.0 / (ep + de * math.sin(t) ** 2) for t in th]
    return 2 * dz * (sum(inv) - 0.5 * (inv[0] + inv[-1]))


def retardation(p: CellParams, th: list[float], layers: int) -> float:
    """``delta`` in radians for a profile."""
    dz = p.gap_um * 1e-6 / layers
    no, ne = p.n_o, p.n_e
    f = [no * ne / math.sqrt((ne * math.cos(t)) ** 2 + (no * math.sin(t)) ** 2) - no
         for t in th]
    return 2 * math.pi / (p.wavelength_nm * 1e-9) * 2 * dz * (sum(f) - 0.5 * (f[0] + f[-1]))


def transmission(p: CellParams, th: list[float], layers: int) -> float:
    return math.sin(retardation(p, th, layers) / 2) ** 2


def _rates(p: CellParams, th: list[float], volts: float, dz: float,
           inv_i: float | None = None) -> list[float]:
    """``dtheta/dt`` at nodes 1..H for a profile at ``volts``."""
    h = len(th) - 1
    g = p.gamma1_pa_s
    k33 = p.k33_pn * 1e-12
    dk = (p.k11_pn - p.k33_pn) * 1e-12
    de = -p.delta_eps
    sn = [math.sin(t) for t in th]
    cs = [math.cos(t) for t in th]
    if p.redistribute_field:
        if inv_i is None:
            inv_i = _inv_eps_integral(p, th, dz)
        ep = p.eps_par
        scale = EPS0 * de * (volts / inv_i) ** 2
        tq = [scale * sn[i] * cs[i] / (ep + de * sn[i] * sn[i]) ** 2 for i in range(h + 1)]
    else:
        scale = EPS0 * de * (volts / (2 * h * dz)) ** 2
        tq = [scale * sn[i] * cs[i] for i in range(h + 1)]
    inv = 1.0 / (dz * dz)
    out = []
    if dk == 0.0:
        a = k33 * inv
        for i in range(1, h + 1):
            right = th[i + 1] if i < h else th[h - 1]
            out.append((a * (th[i - 1] - 2 * th[i] + right) + tq[i]) / g)
        return out
    kn = [k33 + dk * s * s for s in sn]
    for i in range(1, h + 1):
        j = i + 1 if i < h else h - 1
        right = th[j]
        flux = (0.5 * (kn[i] + kn[j]) * (right - th[i])
                - 0.5 * (kn[i] + kn[i - 1]) * (th[i] - th[i - 1])) * inv
        grad = (right - th[i - 1]) / (2 * dz) if i < h else 0.0
        out.append((flux - dk * sn[i] * cs[i] * grad * grad + tq[i]) / g)
    return out


def steady_profile(p: CellParams, volts: float, layers: int = 24) -> list[float]:
    """The tilted steady state at ``volts`` (the branch that tilts the way the
    pretilt leans). Backward-Euler pseudo-time steps on a tridiagonal
    approximation of the Jacobian, growing until the residual is gone."""
    h = layers // 2
    dz = p.gap_um * 1e-6 / layers
    g = p.gamma1_pa_s
    tp = math.radians(p.pretilt_deg)
    kmax = max(p.k11_pn, p.k33_pn) * 1e-12
    de = -p.delta_eps
    # Start tilted, so above threshold the march falls to the tilted branch.
    th = [tp + 0.6 * math.sin(math.pi * i / layers) for i in range(h + 1)]
    dt = 2e-4
    for _ in range(4000):
        f = _rates(p, th, volts, dz)            # 1/s
        worst = max(abs(x) for x in f)
        if worst < 1e-9:
            break
        # (1/dt - J) delta = f, J ~ tridiagonal: elastic part with the larger
        # constant, plus the torque's own slope where it is destabilising.
        a = kmax / (g * dz * dz)
        e2 = EPS0 * de * (volts / (2 * h * dz)) ** 2 / g
        diag, lower, upper = [], [], []
        for i in range(1, h + 1):
            slope = e2 * math.cos(2 * th[i])
            diag.append(1.0 / dt + 2 * a - min(slope, 0.0))
            lower.append(-a)
            upper.append(-a if i < h else 0.0)
        lower[-1] = -2 * a                      # the mirror at the mid-plane
        # Thomas algorithm.
        n = h
        cp, dp = [0.0] * n, [0.0] * n
        cp[0] = upper[0] / diag[0]
        dp[0] = f[0] / diag[0]
        for i in range(1, n):
            m = diag[i] - lower[i] * cp[i - 1]
            cp[i] = upper[i] / m
            dp[i] = (f[i] - lower[i] * dp[i - 1]) / m
        delta = [0.0] * n
        delta[-1] = dp[-1]
        for i in range(n - 2, -1, -1):
            delta[i] = dp[i] - cp[i] * delta[i + 1]
        th = [tp] + [th[i + 1] + delta[i] for i in range(n)]
        dt = min(dt * 1.5, 1e3)
    return th


def steady(p: CellParams, volts: float, layers: int = 24) -> float:
    """Steady transmission at ``volts``."""
    return transmission(p, steady_profile(p, volts, layers), layers)


def white_voltage(p: CellParams, layers: int = 24) -> float:
    """The voltage of grey 255: where the retardation reaches a half wave, or
    the drive limit if it never does."""
    if retardation(p, steady_profile(p, p.v_max, layers), layers) <= math.pi:
        return p.v_max
    lo, hi = threshold_v(p), p.v_max
    for _ in range(22):
        mid = (lo + hi) / 2
        if retardation(p, steady_profile(p, mid, layers), layers) < math.pi:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def level_luminance(p: CellParams, level: int) -> float:
    """Grey ``level`` (0..255) as a fraction of white."""
    return (level / 255) ** p.gamma


def grey_voltages(p: CellParams, levels: tuple[int, ...] = (0, 63, 127, 191, 255),
                  layers: int = 24) -> dict[int, float]:
    """The steady voltage of each grey level. Grey 0 is 0 V (the pretilt
    leaks a little light; the level is defined, not solved)."""
    vw = white_voltage(p, layers)
    tw = steady(p, vw, layers)
    out: dict[int, float] = {}
    for g in levels:
        if g == 0:
            out[g] = 0.0
            continue
        if g == 255:
            out[g] = vw
            continue
        want = level_luminance(p, g) * tw
        lo, hi = 0.0, vw
        for _ in range(22):
            mid = (lo + hi) / 2
            if steady(p, mid, layers) < want:
                lo = mid
            else:
                hi = mid
        out[g] = (lo + hi) / 2
    return out


# --- dynamics ----------------------------------------------------------------

def march(p: CellParams, th: list[float], drive: list[tuple[float, float]],
          hold: str = "voltage", layers: int = 24, dt: float = 1e-5,
          stop=None) -> tuple[list[float], list[tuple[float, float]]]:
    """Run a profile through ``drive``, a list of ``(volts, seconds)``.

    ``hold="voltage"`` keeps each voltage for its whole segment.
    ``hold="charge"`` charges the pixel to the voltage at the start of the
    segment and then isolates it. Returns the final profile and
    ``(seconds, transmission)`` samples, one a step, the first at time zero.
    ``stop(t, T)`` may end the run early.
    """
    if hold not in ("voltage", "charge"):
        raise ValueError(f"hold must be 'voltage' or 'charge', not {hold!r}")
    dz = p.gap_um * 1e-6 / layers
    c_store = p.storage_ratio * EPS0 * p.eps_par / (p.gap_um * 1e-6)
    th = list(th)
    t = 0.0
    samples = [(0.0, transmission(p, th, layers))]
    for volts, seconds in drive:
        steps = max(1, math.ceil(seconds / dt - 1e-9))
        step = seconds / steps
        charge = None
        if hold == "charge":
            charge = volts * (EPS0 / _inv_eps_integral(p, th, dz) + c_store)
        for _ in range(steps):
            v, inv_i = volts, None
            if charge is not None or p.redistribute_field:
                inv_i = _inv_eps_integral(p, th, dz)
            if charge is not None:
                v = charge / (EPS0 / inv_i + c_store)
            r = _rates(p, th, v, dz, inv_i)
            for i, x in enumerate(r):
                th[i + 1] += step * x
            t += step
            now = transmission(p, th, layers)
            samples.append((t, now))
            if stop is not None and stop(t, now):
                return th, samples
    return th, samples


def transition(p: CellParams, a_volts: float, drive: list[tuple[float, float]],
               hold: str = "voltage", layers: int = 24,
               dt: float = 1e-5) -> list[tuple[float, float]]:
    """Transmission samples from the steady state at ``a_volts`` through
    ``drive``."""
    return march(p, steady_profile(p, a_volts, layers), drive, hold, layers, dt)[1]


def _crossing(samples: list[tuple[float, float]], level: float, rising: bool) -> float | None:
    for (t0, y0), (t1, y1) in zip(samples, samples[1:]):
        if (y0 < level <= y1) if rising else (y0 > level >= y1):
            return t0 + (t1 - t0) * (level - y0) / (y1 - y0)
    return None


@dataclass(frozen=True)
class Response:
    """One transition, measured. Times in milliseconds; the rest in percent
    of the step except ``reached_of_white``."""

    t10_90_ms: float | None
    overshoot_percent: float
    residual_percent: float | None    # of the step still to go at ``frame_s``
    reached_of_white: float | None    # level at ``frame_s``, percent of white


def measure(samples: list[tuple[float, float]], t_from: float, t_to: float,
            frame_s: float | None = None, white: float = 1.0) -> Response:
    """10 to 90 % time, overshoot past the target and what is left at the end
    of the first frame."""
    step = t_to - t_from
    rising = step > 0
    t10 = _crossing(samples, t_from + 0.1 * step, rising)
    t90 = _crossing(samples, t_from + 0.9 * step, rising)
    peak = max(y for _, y in samples) if rising else min(y for _, y in samples)
    over = max(0.0, (peak - t_to) / step) * 100
    residual = reached = None
    if frame_s is not None:
        at = min(samples, key=lambda s: abs(s[0] - frame_s))[1]
        residual = (t_to - at) / step * 100
        reached = at / white * 100
    return Response(
        t10_90_ms=None if t10 is None or t90 is None else (t90 - t10) * 1e3,
        overshoot_percent=over,
        residual_percent=residual,
        reached_of_white=reached,
    )


class Panel:
    """A cell with its grey voltages and steady states worked out once."""

    def __init__(self, params: CellParams = BASELINE,
                 levels: tuple[int, ...] = (0, 63, 127, 191, 255),
                 layers: int = 24, dt: float = 1e-5, hold: str = "voltage",
                 refresh_s: float = 1 / 120):
        self.p, self.levels, self.layers, self.dt = params, levels, layers, dt
        self.hold = hold
        #: Under charge hold a held voltage is re-applied this often.
        self.refresh_s = refresh_s
        self.volts = grey_voltages(params, levels, layers)
        self.profile = {g: steady_profile(params, v, layers) for g, v in self.volts.items()}
        self.t = {g: transmission(params, th, layers) for g, th in self.profile.items()}
        self.white = self.t[max(levels)]

    def _held(self, volts: float, seconds: float) -> list[tuple[float, float]]:
        if self.hold == "voltage":
            return [(volts, seconds)]
        n = max(1, round(seconds / self.refresh_s))
        return [(volts, seconds / n)] * n

    def _run(self, a: int, drive, stop=None):
        return march(self.p, self.profile[a], drive, self.hold, self.layers, self.dt, stop)[1]

    def plain(self, a: int, b: int, max_s: float = 1.5) -> Response:
        """``a`` to ``b`` with no overdrive: the target voltage and nothing
        else."""
        ta, tb = self.t[a], self.t[b]
        edge = ta + 0.9 * (tb - ta)
        stop = (lambda t, y: y >= edge) if tb > ta else (lambda t, y: y <= edge)
        samples = self._run(a, self._held(self.volts[b], max_s), stop)
        return measure(samples, ta, tb)

    def end_of_frame(self, a: int, volts: float, frame_s: float) -> float:
        """Transmission one frame after driving ``a`` at ``volts``."""
        return self._run(a, [(volts, frame_s)])[-1][1]

    def end_retardation(self, a: int, volts: float, frame_s: float) -> float:
        """Retardation one frame after driving ``a`` at ``volts``, radians."""
        th = march(self.p, self.profile[a], [(volts, frame_s)], self.hold,
                   self.layers, self.dt)[0]
        return retardation(self.p, th, self.layers)

    def overdrive_voltage(self, a: int, b: int, frame_s: float) -> tuple[float, bool]:
        """The voltage that lands ``a`` on ``b`` at the end of one frame, and
        whether one exists inside 0..v_max. When none does the nearer limit is
        returned. Bisection on the end-of-frame **retardation**, which rises
        with the voltage; the transmission does not once the retardation
        passes a half wave, which a drive above the white voltage can do (see
        ``spec_lc_response.md`` for where the rise is proved and where only
        tested)."""
        want = retardation(self.p, self.profile[b], self.layers)
        lo, hi = 0.0, self.p.v_max
        if self.end_retardation(a, lo, frame_s) >= want:
            return lo, False
        if self.end_retardation(a, hi, frame_s) <= want:
            return hi, False
        for _ in range(16):
            mid = (lo + hi) / 2
            if self.end_retardation(a, mid, frame_s) < want:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2, True

    def overdriven(self, a: int, b: int, volts: float, frame_s: float,
                   after_s: float = 0.0) -> Response:
        """``a`` driven at ``volts`` for one frame, then at ``b``'s own
        voltage for ``after_s``."""
        drive = [(volts, frame_s)]
        if after_s > 0:
            drive += self._held(self.volts[b], after_s)
        samples = self._run(a, drive)
        return measure(samples, self.t[a], self.t[b], frame_s, self.white)

    def minimax_voltage(self, a: int, b: int, short_s: float, long_s: float) -> tuple[float, float]:
        """One voltage for every frame length from ``short_s`` to ``long_s``:
        the one whose worst miss is smallest. Returns ``(volts, worst miss in
        percent of white)``. A miss is short at the short frame and past at
        the long one, so the best voltage makes the two equal."""
        want = self.t[b]
        rising = want > self.t[a]

        def misses(volts: float) -> tuple[float, float]:
            samples = self._run(a, [(volts, short_s), (volts, long_s - short_s)])
            window = [y for t, y in samples if t >= short_s - 1e-12]
            return max(window) - want, want - min(window)   # past, short

        lo, hi = 0.0, self.p.v_max
        for _ in range(14):
            mid = (lo + hi) / 2
            past, short = misses(mid)
            # More voltage: more past, less short (rising or falling alike).
            if past < short:
                lo = mid
            else:
                hi = mid
        volts = (lo + hi) / 2
        past, short = misses(volts)
        return volts, max(past, short) / self.white * 100


def overdrive_table(panel: Panel, frame_s: float,
                    pairs: list[tuple[int, int]] | None = None) -> dict[tuple[int, int], tuple[float, bool]]:
    """``(a, b) -> (volts, reachable)`` for one frame length."""
    if pairs is None:
        pairs = [(a, b) for a in panel.levels for b in panel.levels if a != b]
    return {(a, b): panel.overdrive_voltage(a, b, frame_s) for a, b in pairs}


def vrr_overshoot(panel: Panel, table: dict[tuple[int, int], tuple[float, bool]],
                  frame_s: float) -> dict[tuple[int, int], float]:
    """A table made for one frame length, held for ``frame_s``: the level
    each transition is at when the next frame arrives, percent of white."""
    return {
        (a, b): panel.end_of_frame(a, volts, frame_s) / panel.white * 100
        for (a, b), (volts, _) in table.items()
    }


def with_refinements(p: CellParams, k11_pn: float | None = None,
                     redistribute_field: bool | None = None) -> CellParams:
    """A copy with a refinement switched."""
    changes = {}
    if k11_pn is not None:
        changes["k11_pn"] = k11_pn
    if redistribute_field is not None:
        changes["redistribute_field"] = redistribute_field
    return replace(p, **changes)


@dataclass(frozen=True)
class VrrRow:
    """One transition across a range of frame lengths. Misses are the worst
    distance from the target when the next frame arrives, in percent of
    white, assuming the frame length is known when the voltage is chosen."""

    a: int
    b: int
    target_of_white: float
    tuned_short_volts: float       # right for the shortest frame
    tuned_long_volts: float        # right for the longest frame
    short_table_miss: float        # the shortest frame's table, used throughout
    one_table_volts: float
    one_table_miss: float          # the best single voltage
    two_table_miss: float          # two voltages, split at the geometric mean
    interpolated_miss: float       # a straight line in refresh rate between the two ends
    interpolated3_miss: float      # the same through a third point at the split


def vrr_study(panel: Panel, a: int, b: int, short_s: float = 1 / 120,
              long_s: float = 1 / 48, probes: int = 7) -> VrrRow:
    """What one, two and interpolated overdrive tables leave over a
    variable-refresh range, for one transition."""
    white = panel.white
    want = panel.t[b]
    split_s = math.sqrt(short_s * long_s)
    v_short, _ = panel.overdrive_voltage(a, b, short_s)
    v_long, _ = panel.overdrive_voltage(a, b, long_s)
    v_split, _ = panel.overdrive_voltage(a, b, split_s)

    def miss(volts: float, frame_s: float) -> float:
        return abs(panel.end_of_frame(a, volts, frame_s) - want) / white * 100

    one_v, one_miss = panel.minimax_voltage(a, b, short_s, long_s)
    two = max(panel.minimax_voltage(a, b, short_s, split_s)[1],
              panel.minimax_voltage(a, b, split_s, long_s)[1])

    def line(hz: float, pts: list[tuple[float, float]]) -> float:
        for (h0, v0), (h1, v1) in zip(pts, pts[1:]):
            if h0 <= hz <= h1:
                return v0 + (v1 - v0) * (hz - h0) / (h1 - h0)
        return pts[-1][1]

    lo_hz, hi_hz = 1 / long_s, 1 / short_s
    rates = [lo_hz + (hi_hz - lo_hz) * i / (probes + 1) for i in range(1, probes + 1)]
    two_pt = [(lo_hz, v_long), (hi_hz, v_short)]
    three_pt = [(lo_hz, v_long), (1 / split_s, v_split), (hi_hz, v_short)]
    return VrrRow(
        a=a, b=b,
        target_of_white=want / white * 100,
        tuned_short_volts=v_short,
        tuned_long_volts=v_long,
        short_table_miss=miss(v_short, long_s),
        one_table_volts=one_v,
        one_table_miss=one_miss,
        two_table_miss=two,
        interpolated_miss=max(miss(line(hz, two_pt), 1 / hz) for hz in rates),
        interpolated3_miss=max(miss(line(hz, three_pt), 1 / hz) for hz in rates),
    )
