"""Pure shift engine for the Dell Pro Rugged 12 Tablet.

``simulate(policy)`` returns the deterministic trace of one field shift on a
sealed tablet: in the truck, out in the shade, into direct sun on a hot
afternoon, through a rain shower, and back to the truck. Same purity rule as
every twin in this repo: no FastAPI, no IO, no timers, no randomness.

The physics is one lumped shell at temperature ``T_s`` in air at ``T_a``
(``MODEL.md`` works one stretch by hand):

    P_cpu + P_backlight + P_platform + α·A_face·G
        = h·A·(T_s − T_a) + ε·σ·A·(T_s⁴ − T_a⁴)

The tablet is rated IP66, so no outside air passes through the electronics;
whatever the sealed blower does inside, the heat leaves through the outer
surface. Each stretch lasts at least three shell time constants
(``τ = m·c / (h·A + 4εσA·T_s³)``), so the trace reports the steady state the
shell settles to and the heat balance closes to the solver's tolerance.

The screen asks for the luminance that gives an ambient contrast ratio of 3
in the stretch's light, never less than a comfort floor and never more than
the panel's 1,200 nits. If the shell would pass the skin limit, a policy
decides what gives: ``screen-first`` cuts processor power (not below Intel's
minimum assured 8 W) to keep the brightness; ``clock-first`` dims the screen
(not below the comfort floor) to keep the processor's watts. Which one Dell
ships is not published; the twin shows both and claims neither.
"""

from __future__ import annotations

import math

from .constants import (
    ABSORPTANCE,
    ACR_NEEDED,
    BASE_CLOCK_GHZ,
    COMFORT_NITS,
    CPU_BASE_W,
    CPU_FLOOR_W,
    CPU_WANTED_W,
    DIRECT_SUN_WM2,
    EMISSIVITY,
    H_BREEZE,
    H_RAIN,
    H_STILL,
    JUNCTION_LIMIT_C,
    KELVIN,
    MASS_KG,
    NATIVE_CONTRAST,
    PACK_WH,
    PACKS,
    PANEL_AREA_M2,
    PANEL_EFFICACY,
    PANEL_MAX_NITS,
    PLATFORM_W,
    R_DIE_SHELL,
    REFLECTANCE,
    SHELL_C,
    SIGMA,
    SKIN_LIMIT_C,
    box_area_m2,
    face_area_m2,
)
from .leveling import L
from .models import ShiftState

PI = 3.141592653589793

POLICIES = ("screen-first", "clock-first")
DEFAULT_POLICY = "screen-first"

AREA_M2 = box_area_m2()
FACE_M2 = face_area_m2()
BATTERY_WH_INSTALLED = PACK_WH.value * PACKS
SKIN_C = SKIN_LIMIT_C.value

#: The shift: each stretch's surroundings. Temperatures, light and minutes are
#: illustrative; the coefficients are the labelled estimates in constants.py.
STRETCHES: tuple[dict, ...] = (
    dict(phase="cab", ambient_c=25.0, lux=1_000.0, irradiance=0.0, h=H_STILL.value, minutes=30),
    dict(phase="shade", ambient_c=25.0, lux=10_000.0, irradiance=0.0, h=H_BREEZE.value, minutes=60),
    dict(phase="sun", ambient_c=35.0, lux=100_000.0, irradiance=500.0, h=H_BREEZE.value, minutes=60),
    dict(phase="rain", ambient_c=22.0, lux=5_000.0, irradiance=50.0, h=H_RAIN.value, minutes=30),
    dict(phase="return", ambient_c=25.0, lux=1_000.0, irradiance=0.0, h=H_STILL.value, minutes=30),
)

_INSIDE = ["panel", "soc", "blower", "platform", "pack-main", "pack-second"]
_LIT = {
    "cab": ["panel", "soc", "blower", "platform", "pack-main", "back", "air"],
    "shade": ["panel", "soc", "blower", "platform", "pack-main", "face", "back", "air"],
    "sun": ["sun", "face", "panel", "soc", "blower", "platform", "pack-main", "back", "air"],
    "rain": ["face", "back", "air", "soc", "panel", "pack-main"],
    "return": ["panel", "soc", "blower", "platform", "pack-second", "back", "air"],
}


# --- physics -------------------------------------------------------------------

def convection_w(shell_c: float, ambient_c: float, h: float) -> float:
    return h * AREA_M2 * (shell_c - ambient_c)


def radiation_w(shell_c: float, ambient_c: float) -> float:
    """Net exchange with surroundings at the air temperature."""
    ts, ta = shell_c + KELVIN, ambient_c + KELVIN
    return EMISSIVITY.value * SIGMA.value * AREA_M2 * (ts ** 4 - ta ** 4)


def heat_out_w(shell_c: float, ambient_c: float, h: float) -> float:
    return convection_w(shell_c, ambient_c, h) + radiation_w(shell_c, ambient_c)


def shell_temperature_c(heat_in_w: float, ambient_c: float, h: float) -> float:
    """The shell temperature at which the outer surface sheds ``heat_in_w``.

    Heat out rises monotonically with shell temperature, so bisection on a
    200 K bracket converges to well under a microwatt of residual."""
    lo, hi = ambient_c, ambient_c + 200.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if heat_out_w(mid, ambient_c, h) > heat_in_w:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def time_constant_s(shell_c: float, h: float) -> float:
    """τ = m·c / (h·A + 4εσA·T³): convection plus linearised radiation."""
    t = shell_c + KELVIN
    g = h * AREA_M2 + 4 * EMISSIVITY.value * SIGMA.value * AREA_M2 * t ** 3
    return MASS_KG.value * SHELL_C.value / g


def solar_w(irradiance: float) -> float:
    return ABSORPTANCE.value * FACE_M2 * irradiance


def backlight_w(nits: float) -> float:
    """A Lambertian panel emits π·L·A lumens; divide by the panel efficacy."""
    return PI * nits * PANEL_AREA_M2.value / PANEL_EFFICACY.value


def nits_for_w(watts: float) -> float:
    return max(0.0, watts) * PANEL_EFFICACY.value / (PI * PANEL_AREA_M2.value)


def reflected_nits(lux: float) -> float:
    """Luminance the room's light adds off the front: R·E/π."""
    return REFLECTANCE.value * lux / PI


def ambient_contrast(nits: float, lux: float) -> float:
    """ACR = (L + R·E/π) / (L/CR + R·E/π)."""
    r = reflected_nits(lux)
    return (nits + r) / (nits / NATIVE_CONTRAST.value + r)


def nits_for_readability(lux: float) -> float:
    """The L at which ACR equals the threshold: L = (k−1)·R·E/π / (1 − k/CR)."""
    k = ACR_NEEDED.value
    return (k - 1) * reflected_nits(lux) / (1 - k / NATIVE_CONTRAST.value)


def nits_wanted(lux: float) -> float:
    return min(PANEL_MAX_NITS.value, max(COMFORT_NITS.value, nits_for_readability(lux)))


def clock_ghz(cpu_w: float) -> float:
    """All-core clock, scaled from Intel's 2.1 GHz base at 17 W by the cube
    root of power (power ∝ f³ when voltage tracks frequency). Illustrative."""
    return BASE_CLOCK_GHZ.value * (cpu_w / CPU_BASE_W.value) ** (1 / 3)


def allocate(budget_w: float, nits: float, policy: str) -> tuple[float, float, bool]:
    """Split ``budget_w`` (what the shell can shed at the skin limit, less the
    sun and the platform) between the processor and the backlight.

    Returns (cpu watts, nits given, whether the skin limit bound)."""
    cpu = CPU_WANTED_W.value
    if cpu + backlight_w(nits) <= budget_w:
        return cpu, nits, False
    if policy == "screen-first":
        cpu = max(CPU_FLOOR_W.value, budget_w - backlight_w(nits))
        if cpu + backlight_w(nits) > budget_w:
            nits = max(COMFORT_NITS.value, min(nits, nits_for_w(budget_w - cpu)))
    else:
        nits = max(COMFORT_NITS.value, min(nits, nits_for_w(budget_w - cpu)))
        if cpu + backlight_w(nits) > budget_w:
            cpu = max(CPU_FLOOR_W.value, budget_w - backlight_w(nits))
    return cpu, nits, True


def settle(stretch: dict, policy: str) -> dict:
    """One stretch's steady state under ``policy``."""
    ta, h, lux = stretch["ambient_c"], stretch["h"], stretch["lux"]
    sun = solar_w(stretch["irradiance"])
    platform = PLATFORM_W.value
    want = nits_wanted(lux)
    budget = heat_out_w(SKIN_C, ta, h) - sun - platform
    cpu, nits, skin_bound = allocate(budget, want, policy)
    limit = "skin" if skin_bound else "none"
    bl = backlight_w(nits)
    heat_in = cpu + bl + platform + sun
    ts = shell_temperature_c(heat_in, ta, h)
    tj = ts + R_DIE_SHELL.value * cpu
    if tj > JUNCTION_LIMIT_C.value:
        # Bisect the processor's watts down until the die is at its limit.
        lo, hi = 0.0, cpu
        for _ in range(100):
            mid = (lo + hi) / 2
            t = shell_temperature_c(mid + bl + platform + sun, ta, h)
            if t + R_DIE_SHELL.value * mid > JUNCTION_LIMIT_C.value:
                hi = mid
            else:
                lo = mid
        cpu, limit = lo, "junction"
        heat_in = cpu + bl + platform + sun
        ts = shell_temperature_c(heat_in, ta, h)
        tj = ts + R_DIE_SHELL.value * cpu
    conv = convection_w(ts, ta, h)
    rad = radiation_w(ts, ta)
    return dict(
        solar=sun, cpu=cpu, backlight=bl, platform=platform, heat_in=heat_in,
        conv=conv, rad=rad, shell=ts, junction=tj, want=want, nits=nits,
        acr=ambient_contrast(nits, lux), limit=limit,
        tau=time_constant_s(ts, h),
    )


# --- turning the tablet out of the sun -------------------------------------------

#: The stretch the tilt acts on, and the face irradiance the trace gives it.
SUN_STRETCH = next(s for s in STRETCHES if s["phase"] == "sun")
AS_HELD_WM2 = SUN_STRETCH["irradiance"]
DIRECT_WM2 = DIRECT_SUN_WM2.value


def face_irradiance(angle_deg: float, direct: float = DIRECT_WM2) -> float:
    """What lands on the face when its normal is ``angle_deg`` off the sun:
    direct x cos(angle). Direct sunlight only; sky and ground light are not
    modelled."""
    if not 0.0 <= angle_deg <= 90.0:
        raise ValueError(f"angle {angle_deg!r} is outside 0 to 90 degrees")
    if direct < 0:
        raise ValueError("direct irradiance cannot be negative")
    return direct * math.cos(math.radians(angle_deg))


def sun_angle(angle_deg: float, policy: str = DEFAULT_POLICY, direct: float = DIRECT_WM2) -> dict:
    """The sun stretch settled with the face ``angle_deg`` off the sun.

    ``over_limit`` is true when even both floors (8 W and the comfort
    brightness) leave the shell past the skin limit; ``limit`` then reads
    ``over-limit`` rather than ``skin``, because no policy is holding it."""
    if policy not in POLICIES:
        raise ValueError(f"unknown policy {policy!r}")
    irradiance = face_irradiance(angle_deg, direct)
    s = settle(dict(SUN_STRETCH, irradiance=irradiance), policy)
    over = s["shell"] > SKIN_C + 1e-6
    return dict(
        s,
        angle_deg=angle_deg,
        irradiance=irradiance,
        over_limit=over,
        limit="over-limit" if over else s["limit"],
        readable=s["acr"] >= ACR_NEEDED.value - 1e-9,
    )


def _first_angle(holds) -> float | None:
    """The smallest angle in 0..90 at which ``holds`` is true, by bisection.
    Tilting away only removes heat, so ``holds`` never turns false again."""
    if holds(0.0):
        return 0.0
    if not holds(90.0):
        return None
    lo, hi = 0.0, 90.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if holds(mid):
            hi = mid
        else:
            lo = mid
    return hi


def release_angle(direct: float = DIRECT_WM2) -> float | None:
    """The tilt at which the skin limit stops binding. Both policies release
    at the same angle: it is where the full request fits the shell."""
    return _first_angle(lambda a: sun_angle(a, DEFAULT_POLICY, direct)["limit"] == "none")


def floors_angle(direct: float = DIRECT_WM2) -> float | None:
    """The tilt from which the two floors can hold the shell at the limit."""
    return _first_angle(lambda a: not sun_angle(a, DEFAULT_POLICY, direct)["over_limit"])


def as_held_angle(direct: float = DIRECT_WM2) -> float | None:
    """The angle at which a sun of this strength puts the trace's 500 W/m² on
    the face. None when the sun is weaker than that."""
    if direct < AS_HELD_WM2:
        return None
    return math.degrees(math.acos(AS_HELD_WM2 / direct))


# --- prose -----------------------------------------------------------------------

def _f(x: float, nd: int = 1) -> str:
    return f"{x:,.{nd}f}"


def _describe(phase: str, s: dict, policy: str, stretch: dict, energy: float) -> tuple[str, str]:
    ta = _f(stretch["ambient_c"], 0)
    shell, cpu, nits = _f(s["shell"]), _f(s["cpu"]), _f(s["nits"], 0)
    acr = _f(s["acr"], 2)
    if phase == "cab":
        return (
            "In the truck: nothing binds",
            L(
                novice=(
                    f"The worker is in the truck with the tablet on, before walking out. "
                    f"The air is {ta} °C and the light inside the cab is dim, so the "
                    f"screen only needs {nits} nits, its comfortable indoor setting. "
                    f"This tablet is sealed against dust and water jets, so no outside "
                    f"air flows through it: every watt it uses turns into heat that has "
                    f"to leave through its outer skin. Here that is easy. The skin settles "
                    f"at {shell} °C, well under the {_f(SKIN_C, 0)} °C the twin treats as "
                    f"the most a hand should hold, and the processor gets all the "
                    f"{cpu} watts it asks for."
                ),
                standard=(
                    f"Before the walk-out, in the cab at {ta} °C. The tablet is IP66, "
                    f"so the electronics see no outside air and every watt leaves "
                    f"through the outer surface by convection and radiation. In dim cab "
                    f"light the screen needs only its {nits}-nit comfort setting, the "
                    f"processor gets the {cpu} W the field application asks for, and the "
                    f"shell settles at {shell} °C, well inside the {_f(SKIN_C, 0)} °C skin "
                    f"limit (an estimate). Nothing binds."
                ),
                expert=(
                    f"Cab, {ta} °C, h = {_f(stretch['h'], 0)} W/m²K. {cpu} W CPU, {nits} nits. "
                    f"T_s {shell} °C < {_f(SKIN_C, 0)} °C. Unbound."
                ),
            ),
        )
    if phase == "shade":
        return (
            "Outside in the shade: full clock, readable screen",
            L(
                novice=(
                    f"Out of the truck and into the shade of a building, still at {ta} °C. "
                    f"Daylight in the shade is about ten times brighter than the cab, but "
                    f"the screen only needs {nits} nits to stay easy to read: the light "
                    f"bouncing off its glass is still far dimmer than the picture. A "
                    f"light breeze carries heat off the skin a little faster than the "
                    f"still air in the cab, so the skin sits at {shell} °C. The processor "
                    f"has all its {cpu} watts. With no sun on the tablet, nothing has "
                    f"to give."
                ),
                standard=(
                    f"In shade at {ta} °C and about 10,000 lux. Readability needs an "
                    f"ambient contrast ratio of 3, which here takes less than the "
                    f"{nits}-nit comfort floor, so the screen sits at {nits} nits with an "
                    f"ACR of {acr}. A light breeze raises the convection coefficient, the "
                    f"shell settles at {shell} °C, and the processor holds its full "
                    f"{cpu} W. In the shade the default workload binds nothing."
                ),
                expert=(
                    f"Shade, {ta} °C, 10 klx, h = {_f(stretch['h'], 0)}. {nits} nits, ACR {acr}. "
                    f"{cpu} W. T_s {shell} °C. Unbound."
                ),
            ),
        )
    if phase == "sun":
        sun = _f(s["solar"])
        left = _f(s["cpu"])
        if policy == "screen-first":
            return (
                "Into the sun: the screen keeps its brightness, the processor gives",
                L(
                    novice=(
                        f"Now the worker walks into direct sun on a {ta} °C afternoon. "
                        f"Three things now heat the same skin. The sun lands on the "
                        f"tablet's face and puts about {sun} watts into it, more than the "
                        f"processor ever uses. To be readable against the glare, the "
                        f"screen has to run at {nits} nits, close to its 1,200 maximum, "
                        f"and its backlight turns {_f(s['backlight'])} watts into heat. The "
                        f"skin reaches the {_f(SKIN_C, 0)} °C limit, so something has to "
                        f"give. In this run the screen is kept bright, so the processor "
                        f"is cut from {_f(CPU_WANTED_W.value, 0)} watts to {left}. That "
                        f"{left} watts is what the sun and the screen leave it."
                    ),
                    standard=(
                        f"Direct sun at {ta} °C and about 100,000 lux. Three sources now "
                        f"share one surface: the sun puts {sun} W into the face "
                        f"(absorptance and face irradiance are estimates), the screen "
                        f"needs {nits} nits for an ACR of 3 and its backlight turns "
                        f"{_f(s['backlight'])} W into heat, and the platform takes "
                        f"{_f(s['platform'])} W. At the {_f(SKIN_C, 0)} °C skin limit the "
                        f"shell can shed {_f(s['heat_in'])} W in all, and under the "
                        f"screen-first policy the processor gets what is left: {left} W "
                        f"of the {_f(CPU_WANTED_W.value, 0)} W it asks for, about "
                        f"{_f(clock_ghz(s['cpu']), 2)} GHz all-core. The screen stays "
                        f"readable at ACR {acr}."
                    ),
                    expert=(
                        f"Sun: {ta} °C, 100 klx, {sun} W solar. Skin binds at "
                        f"{_f(SKIN_C, 0)} °C; screen-first: {nits} nits (ACR {acr}), CPU "
                        f"{left} W of {_f(CPU_WANTED_W.value, 0)}."
                    ),
                ),
            )
        return (
            "Into the sun: the processor keeps its watts, the screen dims",
            L(
                novice=(
                    f"Now the worker walks into direct sun on a {ta} °C afternoon. The "
                    f"sun puts about {sun} watts into the tablet's face, and the skin "
                    f"reaches the {_f(SKIN_C, 0)} °C limit. In this run the processor is "
                    f"kept at its full {cpu} watts, so the screen has to give: it dims "
                    f"to {nits} nits. Against the glare that is not enough. The picture "
                    f"is only {acr} times brighter than the reflections on the glass, "
                    f"below the 3 the twin uses as the line for readable."
                ),
                standard=(
                    f"Direct sun at {ta} °C and about 100,000 lux, with {sun} W of sun "
                    f"on the face. The skin limit binds as before, but under the "
                    f"clock-first policy the processor keeps its {cpu} W and the "
                    f"backlight takes the cut: {nits} nits where readability needed "
                    f"{_f(s['want'], 0)}. The ambient contrast ratio falls to {acr}, "
                    f"under the threshold of 3, so the worker has a fast tablet with a "
                    f"screen that is hard to read."
                ),
                expert=(
                    f"Sun, clock-first: CPU {cpu} W held; {nits} of {_f(s['want'], 0)} "
                    f"nits, ACR {acr} < 3. Skin binds."
                ),
            ),
        )
    if phase == "rain":
        return (
            "A rain shower: convection up, sun down, both come back",
            L(
                novice=(
                    f"Clouds come over and it rains. The air drops to {ta} °C, very "
                    f"little sunlight reaches the tablet, and the wind and the water on "
                    f"the skin carry heat away much faster. The tablet is sealed against "
                    f"powerful water jets, so the rain is no danger to it. The screen "
                    f"needs only {nits} nits again, the processor has its full {cpu} "
                    f"watts back, and the skin cools to {shell} °C."
                ),
                standard=(
                    f"A shower: {ta} °C, overcast, and a wetted shell in wind, which the "
                    f"twin models as a convection coefficient of "
                    f"{_f(stretch['h'], 0)} W/m²K (an estimate). The IP66 rating covers "
                    f"powerful water jets. With the sun mostly gone and the surface "
                    f"shedding heat easily, the screen and the processor both come "
                    f"back: {nits} nits and {cpu} W, shell at {shell} °C. Nothing binds."
                ),
                expert=(
                    f"Rain: {ta} °C, h = {_f(stretch['h'], 0)}, {_f(s['solar'])} W solar. "
                    f"{cpu} W, {nits} nits, T_s {shell} °C. Unbound."
                ),
            ),
        )
    return (
        "Back in the truck",
        L(
            novice=(
                f"Back in the truck at {ta} °C. The shift outside used "
                f"{_f(energy, 1)} watt-hours of the two batteries' "
                f"{_f(BATTERY_WH_INSTALLED, 1)}. Over the whole shift, the only time "
                f"anything had to give was in direct sun, and there the reason was not "
                f"the battery or the processor itself but the skin: one surface "
                f"carrying the sun, the screen and the chip at once."
            ),
            standard=(
                f"Back in the cab at {ta} °C: shell {shell} °C, full {cpu} W, nothing "
                f"binds. The shift drew {_f(energy, 1)} Wh of the {_f(BATTERY_WH_INSTALLED, 1)} "
                f"Wh the two packs hold. The only binding limit all shift was the skin, "
                f"and only in direct sun."
            ),
            expert=(
                f"Cab: T_s {shell} °C, unbound. {_f(energy, 1)} Wh of "
                f"{_f(BATTERY_WH_INSTALLED, 1)} Wh used; skin bound only in sun."
            ),
        ),
    )


# --- the trace -------------------------------------------------------------------

def simulate(policy: str = DEFAULT_POLICY) -> list[ShiftState]:
    """The shift as pure data under ``policy``."""
    if policy not in POLICIES:
        raise ValueError(f"unknown policy {policy!r}")
    states: list[ShiftState] = []
    battery = BATTERY_WH_INSTALLED
    energy = 0.0
    elapsed = 0
    for i, stretch in enumerate(STRETCHES):
        s = settle(stretch, policy)
        seconds = stretch["minutes"] * 60
        drawn = (s["cpu"] + s["backlight"] + s["platform"]) * seconds / 3600.0
        limit = s["limit"]
        if drawn > battery:
            drawn, limit = battery, "battery"
        battery -= drawn
        energy += drawn
        label, description = _describe(stretch["phase"], s, policy, stretch, energy)
        states.append(
            ShiftState(
                step=i,
                phase=stretch["phase"],
                label=label,
                description=description,
                active_regions=list(_LIT[stretch["phase"]]),
                policy=policy,
                ambient_c=stretch["ambient_c"],
                scene_lux=stretch["lux"],
                solar_irradiance_wm2=stretch["irradiance"],
                convection_wm2k=stretch["h"],
                solar_w=s["solar"],
                cpu_w=s["cpu"],
                backlight_w=s["backlight"],
                platform_w=s["platform"],
                heat_in_w=s["heat_in"],
                convection_w=s["conv"],
                radiation_w=s["rad"],
                heat_out_w=s["conv"] + s["rad"],
                shell_c=s["shell"],
                skin_limit_c=SKIN_C,
                junction_c=s["junction"],
                nits_wanted=s["want"],
                nits_given=s["nits"],
                acr=s["acr"],
                readable=s["acr"] >= ACR_NEEDED.value - 1e-9,
                cpu_wanted_w=CPU_WANTED_W.value,
                cpu_given_up_w=CPU_WANTED_W.value - s["cpu"],
                clock_ghz=clock_ghz(s["cpu"]),
                limit=limit,
                battery_wh_left=battery,
                energy_wh_total=energy,
                shell_time_constant_s=s["tau"],
                elapsed_seconds=elapsed,
                duration_seconds=seconds,
                cycle_cost=4 if stretch["phase"] == "sun" else 2,
            )
        )
        elapsed += seconds
    return states

