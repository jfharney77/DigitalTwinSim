"""A fanless box: natural convection, radiation, spreading and a chimney (DCI-213).

Pure stdlib. Four pieces, each textbook:

- **Outside faces.** Churchill and Chu for a vertical face, the McAdams
  correlations for a heated plate facing up or down, and grey-body
  radiation to surroundings at the air temperature.
- **Spreading.** Heat enters a shell through a small pad and has to travel
  sideways before the face can lose it: an annular fin with an adiabatic
  rim, solved with Bessel functions (computed here by quadrature, checked
  against a finite-difference solve in ``tests/test_passive.py``).
- **Vents.** Two equal openings in series and a stack-driven flow, with the
  air density taken at the mean inside temperature. Wall losses are left
  out, so a vented result is conservative.
- **Transient.** One lumped capacitance on the steady conductance.

Only ``faces[0]``, the face the heat source is under, takes part in the
solid-shell solve: the other faces are left out, which also errs warm. The
whole-surface figure (:func:`isothermal_rise`) uses every face.

No constant about a product lives here. Air properties are standard table
values for dry air at 1 atm (the table usually printed as Incropera A.4),
entered from memory and not re-read from the book.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from functools import lru_cache

SIGMA = 5.670374419e-8  # W/m2K4
G = 9.81  # m/s2

#: (T K, density kg/m3, cp J/kgK, kinematic viscosity m2/s, conductivity W/mK,
#: thermal diffusivity m2/s, Prandtl)
AIR = (
    (250.0, 1.3947, 1006.0, 11.44e-6, 0.0223, 15.9e-6, 0.720),
    (300.0, 1.1614, 1007.0, 15.89e-6, 0.0263, 22.5e-6, 0.707),
    (350.0, 0.9950, 1009.0, 20.92e-6, 0.0300, 29.9e-6, 0.700),
    (400.0, 0.8711, 1014.0, 26.41e-6, 0.0338, 38.3e-6, 0.690),
    (450.0, 0.7740, 1021.0, 32.39e-6, 0.0373, 47.2e-6, 0.686),
)


def air(t_k: float) -> dict[str, float]:
    """Air properties at ``t_k``, interpolated (held at the table's ends)."""
    t = min(max(t_k, AIR[0][0]), AIR[-1][0])
    for lo, hi in zip(AIR, AIR[1:]):
        if t <= hi[0]:
            break
    f = (t - lo[0]) / (hi[0] - lo[0])
    rho, cp, nu, k, alpha, pr = (a + f * (b - a) for a, b in zip(lo[1:], hi[1:]))
    return {"rho": rho, "cp": cp, "nu": nu, "k": k, "alpha": alpha, "pr": pr}


@dataclass(frozen=True)
class Face:
    area_m2: float
    orientation: str  # "up" | "down" | "vertical"
    length_m: float  # height if vertical, area / perimeter if horizontal
    emissivity: float


@dataclass(frozen=True)
class Shell:
    k_w_mk: float
    thickness_m: float
    pad_radius_m: float  # equal-area disc of the contact pad
    outer_radius_m: float  # equal-area disc of the face


@dataclass(frozen=True)
class Vents:
    area_m2: float  # each of the two openings
    spacing_m: float  # vertical distance between them
    discharge_coeff: float = 0.6


@dataclass(frozen=True)
class PassiveBox:
    faces: tuple[Face, ...]
    shell: Shell
    vents: Vents | None
    r_int_k_w: float  # die to pad (solid) or die to internal heatsink (vented)
    g_hs_w_k: float  # internal heatsink to the inside air; vented boxes only
    capacity_j_k: float


@dataclass(frozen=True)
class Steady:
    hotspot_c: float
    mean_skin_c: float
    junction_c: float
    vent_outlet_c: float | None
    #: Watts by path: conv, rad, vent. They add to the input power.
    split: dict[str, float]
    conductance_w_k: float  # input power over the hotspot's rise


def disc_radius(area_m2: float) -> float:
    return math.sqrt(area_m2 / math.pi)


# --- outside faces -------------------------------------------------------------

def h_conv(face: Face, ts_c: float, ta_c: float) -> float:
    dt = ts_c - ta_c
    if dt <= 0:
        return 0.0
    film = (ts_c + ta_c) / 2 + 273.15
    p = air(film)
    length = face.length_m
    ra = G * (1.0 / film) * dt * length**3 / (p["nu"] * p["alpha"])
    if face.orientation == "vertical":
        nu = 0.68 + 0.670 * ra**0.25 / (1 + (0.492 / p["pr"]) ** (9 / 16)) ** (4 / 9)
    elif face.orientation == "up":
        nu = 0.54 * ra**0.25 if ra < 1e7 else 0.15 * ra ** (1 / 3)
    elif face.orientation == "down":
        nu = 0.52 * ra**0.2
    else:
        raise ValueError(f"unknown orientation {face.orientation!r}")
    return nu * p["k"] / length


def h_rad(emissivity: float, ts_c: float, ta_c: float) -> float:
    ts, ta = ts_c + 273.15, ta_c + 273.15
    return emissivity * SIGMA * (ts * ts + ta * ta) * (ts + ta)


def isothermal_rise(faces: tuple[Face, ...], power_w: float, ta_c: float) -> tuple[float, float]:
    """``(rise K, radiated share)`` if the whole surface were at one temperature."""
    def flows(dt: float) -> tuple[float, float]:
        ts = ta_c + dt
        conv = sum(f.area_m2 * h_conv(f, ts, ta_c) for f in faces) * dt
        rad = sum(f.area_m2 * h_rad(f.emissivity, ts, ta_c) for f in faces) * dt
        return conv, rad

    rise = _bisect(lambda dt: sum(flows(dt)) - power_w, 0.0, 2000.0)
    conv, rad = flows(rise)
    return rise, rad / (conv + rad)


# --- Bessel functions and the annular fin --------------------------------------

_N = 100


@lru_cache(maxsize=65536)
def bessel_i(n: int, x: float) -> float:
    """I_n(x) = (1/pi) integral_0^pi exp(x cos t) cos(n t) dt."""
    step = math.pi / _N
    total = 0.5 * (math.exp(x) + math.exp(-x) * math.cos(n * math.pi))
    for i in range(1, _N):
        t = i * step
        total += math.exp(x * math.cos(t)) * math.cos(n * t)
    return total * step / math.pi


@lru_cache(maxsize=65536)
def bessel_k(n: int, x: float) -> float:
    """K_n(x) = integral_0^inf exp(-x cosh t) cosh(n t) dt, x > 0."""
    if x <= 0:
        raise ValueError("K_n needs x > 0")
    step = math.acosh(1 + 60.0 / x) / _N
    total = 0.5 * math.exp(-x)
    for i in range(1, _N + 1):
        t = i * step
        total += math.exp(-x * math.cosh(t)) * math.cosh(n * t)
    return total * step


def fin_m(h: float, shell: Shell) -> float:
    """1/m is how far heat travels sideways before the face has lost it."""
    return math.sqrt(h / (shell.k_w_mk * shell.thickness_m))


def fin_conductance(h: float, shell: Shell) -> float:
    """W/K into the annulus from the pad's rim; the outer rim is adiabatic."""
    m = fin_m(h, shell)
    a, b = m * shell.pad_radius_m, m * shell.outer_radius_m
    num = bessel_k(1, a) * bessel_i(1, b) - bessel_i(1, a) * bessel_k(1, b)
    den = bessel_k(0, a) * bessel_i(1, b) + bessel_i(0, a) * bessel_k(1, b)
    return 2 * math.pi * shell.pad_radius_m * shell.k_w_mk * shell.thickness_m * m * num / den


def fin_theta_ratio(h: float, shell: Shell, r_m: float) -> float:
    """Excess temperature at radius ``r_m`` over the excess at the pad."""
    if r_m <= shell.pad_radius_m:
        return 1.0
    m = fin_m(h, shell)
    a, b = m * shell.pad_radius_m, m * shell.outer_radius_m
    x = m * min(r_m, shell.outer_radius_m)
    num = bessel_i(0, x) * bessel_k(1, b) + bessel_k(0, x) * bessel_i(1, b)
    den = bessel_i(0, a) * bessel_k(1, b) + bessel_k(0, a) * bessel_i(1, b)
    return num / den


def spreading_conductance(h: float, shell: Shell) -> float:
    """The annulus plus the pad's own face, W/K."""
    return fin_conductance(h, shell) + h * math.pi * shell.pad_radius_m**2


def efficiency(h: float, shell: Shell) -> float:
    """The face's loss over what it would lose if it were all at pad temperature."""
    return spreading_conductance(h, shell) / (h * math.pi * shell.outer_radius_m**2)


# --- the solid shell -----------------------------------------------------------

def _solid(box: PassiveBox, theta: float, ta_c: float) -> tuple[float, float, float, float]:
    """``(G W/K, eta, h_conv, h_rad)`` with the pad ``theta`` above the room.

    h depends on the fin's mean temperature and the fin's efficiency on h,
    so the two are iterated together.
    """
    face = box.faces[0]
    eta = 1.0
    for _ in range(60):
        ts = ta_c + eta * theta
        hc, hr = h_conv(face, ts, ta_c), h_rad(face.emissivity, ts, ta_c)
        h = hc + hr
        new = efficiency(h, box.shell)
        done = abs(new - eta) < 1e-6
        eta = new
        if done:
            break
    return spreading_conductance(h, box.shell), eta, hc, hr


# --- the vented box ------------------------------------------------------------

def chimney_rise(vents: Vents, power_w: float, ta_c: float) -> float:
    """Outlet air minus room, K: dT = (Q / (rho cp A_eff))^(2/3) (Ta / gH)^(1/3)."""
    if power_w <= 0:
        return 0.0
    a_eff = vents.discharge_coeff * vents.area_m2 / math.sqrt(2)
    ta = ta_c + 273.15
    rise = 20.0
    for _ in range(100):
        p = air(ta + rise / 2)
        new = (power_w / (p["rho"] * p["cp"] * a_eff)) ** (2 / 3) * (ta / (G * vents.spacing_m)) ** (1 / 3)
        if abs(new - rise) < 1e-9:
            return new
        rise = new
    return rise


# --- the box -------------------------------------------------------------------

def _bisect(f, lo: float, hi: float) -> float:
    """Root of an increasing ``f``."""
    for _ in range(60):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            hi = mid
        else:
            lo = mid
        if hi - lo < 1e-7:
            break
    return (lo + hi) / 2


def steady(box: PassiveBox, power_w: float, room_c: float) -> Steady:
    """The settled temperatures at ``power_w`` in a ``room_c`` room.

    A vented box reports the outlet air as its hotspot (the wall over the
    top opening can be no hotter than the air washing it) and the mean
    inside air as its skin.
    """
    if power_w < 0:
        raise ValueError("power_w must not be negative")
    if box.vents is not None:
        rise = chimney_rise(box.vents, power_w, room_c)
        sink = room_c + rise / 2 + power_w / box.g_hs_w_k
        return Steady(
            hotspot_c=room_c + rise,
            mean_skin_c=room_c + rise / 2,
            junction_c=sink + power_w * box.r_int_k_w,
            vent_outlet_c=room_c + rise,
            split={"conv": 0.0, "rad": 0.0, "vent": power_w},
            conductance_w_k=power_w / rise if rise > 0 else 0.0,
        )
    if power_w == 0:
        return Steady(room_c, room_c, room_c, None, {"conv": 0.0, "rad": 0.0, "vent": 0.0}, 0.0)
    theta = _bisect(lambda t: _solid(box, t, room_c)[0] * t - power_w, 1e-6, 4000.0)
    g, eta, hc, hr = _solid(box, theta, room_c)
    return Steady(
        hotspot_c=room_c + theta,
        mean_skin_c=room_c + eta * theta,
        junction_c=room_c + theta + power_w * box.r_int_k_w,
        vent_outlet_c=None,
        split={"conv": power_w * hc / (hc + hr), "rad": power_w * hr / (hc + hr), "vent": 0.0},
        conductance_w_k=g,
    )


def max_power(box: PassiveBox, room_c: float, limit_c: float, limit: str = "hotspot") -> float:
    """Sustained watts that hold ``limit`` ("hotspot" or "junction") at ``limit_c``."""
    if limit not in ("hotspot", "junction"):
        raise ValueError(f"unknown limit {limit!r}")
    if limit_c <= room_c:
        return 0.0
    if box.vents is None:
        if limit == "hotspot":
            theta = limit_c - room_c
        else:
            theta = _bisect(
                lambda t: t + _solid(box, t, room_c)[0] * t * box.r_int_k_w - (limit_c - room_c),
                1e-6, limit_c - room_c,
            )
        return _solid(box, theta, room_c)[0] * theta
    key = f"{limit}_c"
    return _bisect(lambda p: getattr(steady(box, p, room_c), key) - limit_c, 0.0, 500.0)


def transient(box: PassiveBox, power_w: float, room_c: float, t_s: float) -> float:
    """Hotspot ``t_s`` after a cold start: one capacitance, the settled conductance."""
    end = steady(box, power_w, room_c)
    if end.conductance_w_k <= 0:
        return room_c
    tau = box.capacity_j_k / end.conductance_w_k
    return end.hotspot_c + (room_c - end.hotspot_c) * math.exp(-t_s / tau)


def time_to_limit(box: PassiveBox, power_w: float, room_c: float, limit_c: float) -> float | None:
    """Seconds from a cold start until the hotspot reaches ``limit_c``, or
    ``None`` if it never does. The conductance is held at its value at the
    limit, which is what the box loses as it arrives there."""
    if limit_c <= room_c:
        return 0.0
    theta = limit_c - room_c
    if box.vents is None:
        g = _solid(box, theta, room_c)[0]
    else:
        g = max_power(box, room_c, limit_c) / theta
    if power_w <= g * theta:
        return None
    return -box.capacity_j_k / g * math.log(1 - theta * g / power_w)


def with_spacing(box: PassiveBox, spacing_m: float) -> PassiveBox:
    assert box.vents is not None
    return replace(box, vents=replace(box.vents, spacing_m=spacing_m))
