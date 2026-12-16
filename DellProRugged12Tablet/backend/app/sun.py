"""The tilt control's answer: the engine's sun-angle readings with leveled
captions. No physics here; every number is read from ``engine.py``."""

from __future__ import annotations

from .constants import CPU_FLOOR_W, CPU_WANTED_W
from .engine import (
    DIRECT_WM2,
    SKIN_C,
    as_held_angle,
    floors_angle,
    release_angle,
    sun_angle,
)
from .leveling import L
from .models import SunReading, SunResponse, SunZones

SLIDER_MAX_DEG = 80


def _reading(angle: float, policy: str, direct: float) -> SunReading:
    s = sun_angle(angle, policy, direct)
    return SunReading(
        angle_deg=angle,
        irradiance_wm2=s["irradiance"],
        solar_w=s["solar"],
        cpu_w=s["cpu"],
        backlight_w=s["backlight"],
        platform_w=s["platform"],
        heat_in_w=s["heat_in"],
        nits_wanted=s["want"],
        nits_given=s["nits"],
        acr=s["acr"],
        readable=s["readable"],
        shell_c=s["shell"],
        limit=s["limit"],
        over_limit=s["over_limit"],
    )


def _summary(direct: float, release: float | None, held: float | None) -> str:
    sun = f"{direct:,.0f} W/m²"
    if not release:
        return L(
            novice=f"With a sun of {sun}, nothing has to give however the tablet is held.",
            standard=f"A {sun} sun never takes the shell to its limit: nothing binds at any tilt.",
            expert=f"{sun}: unbound at all angles.",
        )
    at = f"{release:.0f}"
    if held is None or held < 0.5:
        return L(
            novice=(
                f"Lean the screen away from the sun. Once it is turned about {at} degrees "
                f"from facing the sun head on, less sunlight lands on it, and the tablet "
                f"gives back everything it had taken from the processor or the screen."
            ),
            standard=(
                f"Sunlight on the face falls with the cosine of its angle to the sun. In a "
                f"{sun} sun the skin limit stops binding about {at} degrees off square-on, "
                f"and the full processor request and the readable brightness both return."
            ),
            expert=f"{sun}: skin releases at about {at}° off normal (G·cos θ).",
        )
    return L(
        novice=(
            f"The trace holds the tablet so that the sun is {held:.0f} degrees off head on. "
            f"Leaning it only about {release - held:.0f} degrees further, to about {at}, "
            f"gives back everything it had taken from the processor or the screen. Held "
            f"square to this sun it would be too hot however the settings were chosen."
        ),
        standard=(
            f"Sunlight on the face falls with the cosine of its angle to the sun. In a "
            f"{sun} sun the trace's 500 W/m² is the face {held:.0f} degrees off square-on, "
            f"and the skin limit stops binding at about {at} degrees: "
            f"{release - held:.0f} degrees more tilt returns the full processor request "
            f"and the readable brightness."
        ),
        expert=f"{sun}: as held {held:.0f}°, skin releases at about {at}° (G·cos θ).",
    )


def _zones(policy: str, direct: float) -> SunZones:
    want = f"{CPU_WANTED_W.value:.0f}"
    floor = f"{CPU_FLOOR_W.value:.0f}"
    limit = f"{SKIN_C:.0f}"
    over = L(
        novice=(
            f"Too hot: even with the processor at its lowest and the screen dimmed all the "
            f"way to its comfort setting, the sunlight alone keeps the skin of the tablet "
            f"above {limit} °C. Neither setting can fix this; turning the tablet can."
        ),
        standard=(
            f"Over the limit: with both floors reached ({floor} W and the 200-nit comfort "
            f"brightness) the shell still settles above {limit} °C. No policy holds it."
        ),
        expert=f"Over {limit} °C at both floors.",
    )
    if policy == "screen-first":
        skin = L(
            novice=(
                f"The skin is at its {limit} °C limit. The screen is kept as bright as it "
                f"can be and the processor gets less than the {want} watts it asks for."
            ),
            standard=(
                f"The skin limit binds. Screen-first takes it out of the processor, below "
                f"its {want} W request, and dims only once the processor is at {floor} W."
            ),
            expert=f"Skin-bound, screen-first: CPU below {want} W.",
        )
    else:
        skin = L(
            novice=(
                f"The skin is at its {limit} °C limit. The processor is kept at full power "
                f"where it can be, and the screen is dimmer than it needs to be."
            ),
            standard=(
                f"The skin limit binds. Clock-first takes it out of the backlight, and "
                f"cuts the processor only once the screen is at its 200-nit floor."
            ),
            expert="Skin-bound, clock-first: nits below wanted.",
        )
    free = L(
        novice=(
            f"Nothing has to give: the processor has its {want} watts and the screen is "
            f"bright enough to read."
        ),
        standard=(
            f"Nothing binds: the processor has its {want} W and the screen the brightness "
            f"readability asks for, with the shell under {limit} °C."
        ),
        expert=f"Unbound: {want} W, ACR at threshold.",
    )
    return SunZones(over=over, skin=skin, free=free)


def sun_response(policy: str, angle: float | None = None, direct: float = DIRECT_WM2) -> SunResponse:
    held = as_held_angle(direct)
    if angle is None:
        angle = min(float(SLIDER_MAX_DEG), round(held or 0.0, 6))
    release = release_angle(direct)
    return SunResponse(
        policy=policy,
        direct_wm2=direct,
        skin_limit_c=SKIN_C,
        release_angle_deg=release,
        floors_angle_deg=floors_angle(direct),
        as_held_angle_deg=held,
        reading=_reading(angle, policy, direct),
        sweep=[_reading(float(a), policy, direct) for a in range(SLIDER_MAX_DEG + 1)],
        summary=_summary(direct, release, held),
        zones=_zones(policy, direct),
        note=L(
            novice=(
                "This counts only the sunlight coming straight from the sun. Light from the "
                "sky and the ground also warms the tablet and does not drop as you turn it, "
                "so in real life you would have to lean it further. The angle is an "
                "estimate, because the numbers behind it are estimates."
            ),
            standard=(
                "Direct sun only. Sky light and ground reflection do not fall with the "
                "cosine and are left out, so the real release angle is larger. Screen glare "
                "is held at 100,000 lux and the face's absorptance is held fixed, although "
                "tilting changes what the glass reflects. The absorptance, the sun's "
                "strength, convection and the 48 °C limit are estimates, so the angle is too."
            ),
            expert=(
                "Direct beam only (diffuse and albedo omitted: true release angle larger). "
                "Lux and absorptance fixed against tilt. Inputs estimated."
            ),
        ),
    )
