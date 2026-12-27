"""The shell's energy balance in sunlight and wind (DCI-188).

Pure functions, ``math`` and ``dataclasses`` only. Two nodes: the coolant,
which takes the sealed electrical load ``Q`` and passes it to the shell
through ``r_in``; and the shell, which also absorbs sunlight and gives both
away by wind-driven convection from its fins and long-wave radiation from its
envelope to a sky colder than the air:

    Q + q_sun = h_c(v) A_c (T_s - T_a) + eps sigma A_r (T_s^4 - T_sky^4)
    T_c = T_s + Q r_in

Every constant is a textbook approximation or an illustration. None is Dell's
thermal data, and the sun here is a clear-sky estimate. The equations, the
calibration and the tables are written up in ``spec_shell_balance.md`` and
reproduced independently by ``tools/xr9700_shell_tables.py``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

SIGMA_W_PER_M2_K4 = 5.670374e-8
#: McAdams flat-plate wind correlation, h = a + b v, W/m2K (v in m/s).
CONV_STILL_W_PER_M2K = 5.7
CONV_PER_MS_W_PER_M2K = 3.8
#: Swinbank clear-sky temperature: T_sky = k T_air^1.5, kelvin.
SWINBANK_K = 0.0552
#: Meinel clear-sky direct normal beam: I = I0 * 0.7^(AM^0.678), W/m2.
SOLAR_CONSTANT_W_PER_M2 = 1353.0
#: Fraction of the daily range below the day's maximum at hours 1..24 of
#: solar time: the ASHRAE default profile, as EnergyPlus hard-codes it.
ASHRAE_RANGE_FRACTION: tuple[float, ...] = (
    0.88, 0.92, 0.95, 0.98, 1.00, 0.98, 0.91, 0.74, 0.55, 0.38, 0.23, 0.13,
    0.05, 0.00, 0.00, 0.06, 0.14, 0.24, 0.39, 0.50, 0.59, 0.68, 0.75, 0.82,
)


@dataclass(frozen=True)
class DesignDay:
    """One clear summer day at the site (illustrative: a hot desert site)."""

    t_max_c: float = 46.0
    daily_range_k: float = 14.0
    latitude_deg: float = 33.4
    declination_deg: float = 23.45  # June solstice
    wind_ms: float = 1.0
    diffuse_wm2: float = 100.0
    albedo: float = 0.2
    profile: str = "ashrae"  # or "cosine", the shape DCI-188's tables used


@dataclass(frozen=True)
class Face:
    area_m2: float
    azimuth_deg: float  # from north through east
    tilt_deg: float     # from horizontal: 0 up, 90 vertical, 180 down


@dataclass(frozen=True)
class Shell:
    faces: tuple[tuple[str, Face], ...]
    absorptance: float
    emissivity: float = 0.9
    a_conv_m2: float = 1.0
    r_in_k_per_w: float = 0.01
    heat_capacity_j_per_k: float = 8000.0

    @property
    def radiating_area_m2(self) -> float:
        return sum(f.area_m2 for _, f in self.faces)


def pole_mounted_faces(orientation: str) -> tuple[tuple[str, Face], ...]:
    """A 0.40 x 0.30 x 0.125 m envelope (15 L), standing on its pole.
    ``orientation`` is where the two broad faces point: ``ew`` or ``ns``."""
    broad, side = {"ew": ((90, 270), (0, 180)), "ns": ((0, 180), (90, 270))}[orientation]
    return (
        ("broad-a", Face(0.12, broad[0], 90)),
        ("broad-b", Face(0.12, broad[1], 90)),
        ("side-a", Face(0.0375, side[0], 90)),
        ("side-b", Face(0.0375, side[1], 90)),
        ("top", Face(0.05, 0, 0)),
        ("bottom", Face(0.05, 0, 180)),
    )


def air_temperature_c(day: DesignDay, solar_hour: float) -> float:
    if day.profile == "cosine":
        swing = 1 - math.cos(2 * math.pi * (solar_hour - 15) / 24)
        return day.t_max_c - day.daily_range_k / 2 * swing
    hour = solar_hour % 24
    low = int(math.floor(hour))
    before = ASHRAE_RANGE_FRACTION[(low - 1) % 24]
    after = ASHRAE_RANGE_FRACTION[low % 24]
    return day.t_max_c - day.daily_range_k * (before + (after - before) * (hour - low))


def sun_position(day: DesignDay, solar_hour: float) -> tuple[float, float] | None:
    """(zenith, azimuth from north through east) in degrees; ``None`` at night."""
    lat, dec = math.radians(day.latitude_deg), math.radians(day.declination_deg)
    angle = math.radians(15 * (solar_hour - 12))
    east = -math.cos(dec) * math.sin(angle)
    north = math.cos(lat) * math.sin(dec) - math.sin(lat) * math.cos(dec) * math.cos(angle)
    up = math.sin(lat) * math.sin(dec) + math.cos(lat) * math.cos(dec) * math.cos(angle)
    if up <= 0:
        return None
    return (math.degrees(math.acos(min(1.0, up))),
            math.degrees(math.atan2(east, north)) % 360)


def face_irradiance(day: DesignDay, face: Face, solar_hour: float) -> float:
    """Sunlight on one face, W/m2: beam, sky diffuse and ground-reflected."""
    position = sun_position(day, solar_hour)
    if position is None:
        return 0.0
    zenith, azimuth = (math.radians(a) for a in position)
    beam = SOLAR_CONSTANT_W_PER_M2 * 0.7 ** ((1 / math.cos(zenith)) ** 0.678)
    tilt = math.radians(face.tilt_deg)
    cos_incidence = (
        math.cos(zenith) * math.cos(tilt)
        + math.sin(zenith) * math.sin(tilt)
        * math.cos(azimuth - math.radians(face.azimuth_deg))
    )
    horizontal = beam * math.cos(zenith) + day.diffuse_wm2
    return (beam * max(0.0, cos_incidence)
            + day.diffuse_wm2 * (1 + math.cos(tilt)) / 2
            + day.albedo * horizontal * (1 - math.cos(tilt)) / 2)


def absorbed_sun_w(day: DesignDay, shell: Shell, solar_hour: float) -> float:
    return shell.absorptance * sum(
        f.area_m2 * face_irradiance(day, f, solar_hour) for _, f in shell.faces
    )


def sky_temperature_c(t_air_c: float) -> float:
    return SWINBANK_K * (t_air_c + 273.15) ** 1.5 - 273.15


def convection_w_per_m2k(wind_ms: float) -> float:
    return CONV_STILL_W_PER_M2K + CONV_PER_MS_W_PER_M2K * wind_ms


def heat_out_w(t_shell_c: float, t_air_c: float, wind_ms: float, shell: Shell) -> float:
    """Convection plus radiation leaving a shell at ``t_shell_c``."""
    t_s = t_shell_c + 273.15
    t_sky = sky_temperature_c(t_air_c) + 273.15
    return (convection_w_per_m2k(wind_ms) * shell.a_conv_m2 * (t_shell_c - t_air_c)
            + shell.emissivity * SIGMA_W_PER_M2_K4 * shell.radiating_area_m2
            * (t_s ** 4 - t_sky ** 4))


def shell_temperature(q_w: float, t_air_c: float, day: DesignDay, shell: Shell) -> float:
    """Newton on the quartic. The derivative is always positive and the
    function convex, so there is one root and the iteration reaches it."""
    t = t_air_c + 10.0
    conv = convection_w_per_m2k(day.wind_ms) * shell.a_conv_m2
    rad = shell.emissivity * SIGMA_W_PER_M2_K4 * shell.radiating_area_m2
    for _ in range(50):
        slope = conv + 4 * rad * (t + 273.15) ** 3
        step = (heat_out_w(t, t_air_c, day.wind_ms, shell) - q_w) / slope
        t -= step
        if abs(step) < 1e-9:
            break
    return t


def calibrate_a_conv(r_shell_ref: float, q_ref: float, t_ref: float, v_ref: float,
                     shell: Shell) -> float:
    """The effective finned area that puts the coolant ``r_shell_ref * q_ref``
    above the air, with no sun, at ``t_ref`` and ``v_ref``. Bisection."""
    t_shell = t_ref + q_ref * (r_shell_ref - shell.r_in_k_per_w)
    day = DesignDay(wind_ms=v_ref)
    low, high = 0.01, 50.0
    for _ in range(80):
        mid = (low + high) / 2
        trial = Shell(shell.faces, shell.absorptance, shell.emissivity, mid,
                      shell.r_in_k_per_w, shell.heat_capacity_j_per_k)
        if heat_out_w(t_shell, t_ref, day.wind_ms, trial) > q_ref:
            high = mid
        else:
            low = mid
    return (low + high) / 2


@dataclass(frozen=True)
class Peak:
    solar_hour: float
    air_c: float
    sun_w: float
    shell_c: float
    silicon_c: float


def day_point(q_w: float, soc_w: float, r_plate: float, day: DesignDay, shell: Shell,
              solar_hour: float, sun: bool = True) -> Peak:
    """The quasi-steady state at one hour, pump at full flow. Quasi-steady is
    close enough: the box's time constant is about seven minutes."""
    air = air_temperature_c(day, solar_hour)
    q_sun = absorbed_sun_w(day, shell, solar_hour) if sun else 0.0
    t_shell = shell_temperature(q_w + q_sun, air, day, shell)
    return Peak(solar_hour, air, q_sun, t_shell,
                t_shell + q_w * shell.r_in_k_per_w + soc_w * r_plate)


def design_day(q_w: float, soc_w: float, r_plate: float, day: DesignDay, shell: Shell,
               step_minutes: int = 15, sun: bool = True) -> list[Peak]:
    return [
        day_point(q_w, soc_w, r_plate, day, shell, i * step_minutes / 60, sun)
        for i in range(24 * 60 // step_minutes)
    ]


def design_day_peak(q_w: float, soc_w: float, r_plate: float, day: DesignDay,
                    shell: Shell, step_minutes: int = 15, sun: bool = True) -> Peak:
    """The worst quarter-hour of the day."""
    return max(design_day(q_w, soc_w, r_plate, day, shell, step_minutes, sun),
               key=lambda p: p.silicon_c)
