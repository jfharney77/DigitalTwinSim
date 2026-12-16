"""Pure engine for the Dell Pro 7 Webcam 4K (WB726) twin.

One hour-long call through a sunset, in one-minute ticks. Every frame keeps
only the light that lands on a pixel during its exposure:

    E_sensor = E_scene * rho * T / (4 N^2)                       [lux]
    n        = E_sensor * A_pix * b * t_exp * PHI * QE           [e- per output pixel]
    SNR      = n / sqrt(n + b r^2)

``b`` is the number of sensor pixels behind one output pixel: 1 at 2160p, 4
at 1080p and 9 at 720p (3840 / 1920 = 2, 3840 / 1280 = 3 on each axis). Dell
does not say whether the camera bins or downscales; summing b pixels has the
same signal and the same b read-noise terms either way, so the formula does
not need to know.

Auto exposure lengthens ``t_exp`` until each sensor pixel collects its
target, or until the exposure reaches the frame time (1/fps, or the DOL-HDR
long exposure's share of it). Past that it raises gain, which multiplies
signal and noise alike, so SNR is set by light, frame rate and pixels per
output pixel and nothing else.

With Anti Flicker on, mains-driven lamps pulse at twice the mains frequency f,
so auto exposure only uses whole flicker periods:

    P     = 1 / (2 f)                        10 ms at 50 Hz, 8.33 ms at 60 Hz
    t_exp = floor(min(wanted, limit) / P) * P

If that minimum is under one period (bright light, or a frame limit shorter
than the period) no whole period fits: the exposure is left as it was and the
state says banding cannot be avoided. The floor therefore never lengthens an
exposure, and SNR with the setting on is never higher than without.

Pure: no IO, no clock, no randomness (AST-checked in ``tests/test_engine.py``).
"""

from __future__ import annotations

import math

from . import constants as C
from .leveling import L
from .models import MODES, CallState, FrameRow, ModeSwitch, Scenario

#: Output height and frame rate of each mode Dell lists (4K UHD, Full HD and
#: HD, each at 30 or 60 fps).
MODE_SPEC: dict[str, tuple[int, int]] = {
    "2160p60": (2160, 60),
    "2160p30": (2160, 30),
    "1080p60": (1080, 60),
    "1080p30": (1080, 30),
    "720p60": (720, 60),
    "720p30": (720, 30),
}
assert tuple(MODE_SPEC) == MODES

SENSOR_HEIGHT = int(C.MAX_HEIGHT_PX.value)

#: Sensor-lux per scene-lux: rho * T / (4 N^2).
OPTICS = C.FACE_REFLECTANCE.value * C.LENS_T.value / (4 * C.F_NUMBER.value ** 2)
#: Electrons per sensor pixel per (sensor lux * second).
E_PER_LUX_S = C.pixel_area_m2() * C.PHOTONS_PER_LUX.value * C.QE.value


def bin_factor(mode: str) -> int:
    height, _ = MODE_SPEC[mode]
    side = SENSOR_HEIGHT // height
    return side * side


def fps(mode: str) -> int:
    return MODE_SPEC[mode][1]


def exposure_limit_s(mode: str, hdr: bool = False) -> float:
    frame = 1.0 / fps(mode)
    return frame * C.HDR_LONG_SHARE.value if hdr else frame


def flicker_period_s(anti_flicker: str) -> float | None:
    """The period lamps pulse at for this setting; ``None`` when it is off."""
    return None if anti_flicker == "off" else 1.0 / (2 * float(anti_flicker))


def whole_periods_s(t_s: float, period_s: float) -> float:
    """``t_s`` cut down to a whole number of periods (``t_s`` itself when it
    already is one, to the last bit)."""
    whole = math.floor(t_s / period_s + 1e-9) * period_s
    return t_s if abs(whole - t_s) < 1e-12 else whole


def exposure_cap_s(mode: str, hdr: bool = False, period_s: float | None = None) -> float:
    """The longest exposure auto exposure may use: the frame limit, or with
    Anti Flicker on the whole periods that fit inside it (the frame limit
    again if not even one does)."""
    limit = exposure_limit_s(mode, hdr)
    if period_s is None or limit < period_s * (1 - 1e-9):
        return limit
    return whole_periods_s(limit, period_s)


def expose(
    scene_lux: float, mode: str, hdr: bool = False, period_s: float | None = None
) -> dict[str, float | bool]:
    """One frame at ``scene_lux`` in ``mode``: exposure, gain, electrons, SNR.
    ``period_s`` is the flicker period when Anti Flicker is on."""
    b = bin_factor(mode)
    sensor_lux = scene_lux * OPTICS
    per_pixel_rate = sensor_lux * E_PER_LUX_S  # e- per sensor pixel per second
    limit = exposure_limit_s(mode, hdr)
    wanted = C.AE_TARGET_E.value / per_pixel_rate if per_pixel_rate > 0 else math.inf
    t = free = min(wanted, limit)
    banding = False
    if period_s is not None:
        if free < period_s * (1 - 1e-9):
            banding = True
        else:
            t = whole_periods_s(free, period_s)
        limit = exposure_cap_s(mode, hdr, period_s)
    limited = wanted >= limit
    per_pixel = per_pixel_rate * t
    n = per_pixel * b
    read_var = b * C.READ_NOISE_E.value ** 2
    snr = n / math.sqrt(n + read_var) if n > 0 else 0.0
    gain_db = 20 * math.log10(C.AE_TARGET_E.value / per_pixel) if (limited or t < free) and per_pixel > 0 else 0.0
    return {
        "sensor_lux": sensor_lux,
        "exposure_s": t,
        "limit_s": limit,
        "limited": limited,
        "gain_db": max(0.0, gain_db),
        "electrons": n,
        "shot": math.sqrt(n),
        "read": math.sqrt(read_var),
        "snr": snr,
        "banding": banding,
    }


def lux_for_snr(
    target: float, mode: str, hdr: bool = False, period_s: float | None = None
) -> float:
    """Scene lux at which ``mode`` reaches ``target`` SNR, exposure at its cap."""
    b = bin_factor(mode)
    r2 = b * C.READ_NOISE_E.value ** 2
    n = (target ** 2 + math.sqrt(target ** 4 + 4 * target ** 2 * r2)) / 2
    per_lux = OPTICS * E_PER_LUX_S * exposure_cap_s(mode, hdr, period_s) * b
    return n / per_lux


#: The spec's ten-row table (DCI-092), reproduced from the engine.
TABLE_ROWS: list[tuple[float, str]] = [
    (300, "2160p60"), (300, "2160p30"), (300, "1080p30"),
    (100, "2160p60"), (100, "2160p30"), (100, "1080p30"),
    (30, "2160p60"), (30, "1080p30"),
    (10, "2160p60"), (10, "1080p30"),
]


def table() -> list[FrameRow]:
    rows = []
    for lux, mode in TABLE_ROWS:
        f = expose(lux, mode)
        rows.append(FrameRow(lux=lux, mode=mode, exposure_ms=f["exposure_s"] * 1000,
                             electrons=f["electrons"], snr=f["snr"]))
    return rows


def room_lux(minute: int) -> float:
    """Sunset on the face: exponential from 400 to 15 lux over the hour."""
    start, end, span = C.ROOM_START_LUX.value, C.ROOM_END_LUX.value, C.CALL_MINUTES.value
    return start * (end / start) ** (minute / span)


def phase_of(minute: int, last: int) -> str:
    if minute == 0:
        return "join"
    if minute == last and last >= 41:
        return "end"
    if minute <= 20:
        return "daylight"
    if minute <= 40:
        return "dusk"
    return "evening"


_REGIONS = {
    "join": ["room", "face", "lens", "sensor", "isp", "usb", "host"],
    "daylight": ["room", "face", "lens", "sensor", "isp"],
    "dusk": ["room", "lens", "sensor", "isp"],
    "evening": ["room", "lens", "sensor", "isp", "host"],
    "end": ["sensor", "isp", "usb", "host"],
}

#: The scenarios served by ``GET /api/call``. Each changes nothing before
#: minute 30, so the first half is the same call in all of the first four. The
#: two ``-50hz`` ones are two of those calls with Anti Flicker set to 50 Hz
#: from the first minute.
SCENARIOS: dict[str, Scenario] = {
    "sunset-2160p60": Scenario(),
    "switch-1080p30": Scenario(switches=[ModeSwitch(minute=30, mode="1080p30")]),
    "lamp-on": Scenario(lamp_on_minute=30),
    "hdr-on": Scenario(hdr_on_minute=30),
    "sunset-50hz": Scenario(anti_flicker="50"),
    "lamp-on-50hz": Scenario(lamp_on_minute=30, anti_flicker="50"),
}
DEFAULT_SCENARIO = "sunset-2160p60"


def _mode_at(sc: Scenario, minute: int) -> str:
    mode = sc.mode
    for sw in sorted(sc.switches, key=lambda s: s.minute):
        if sw.minute <= minute:
            mode = sw.mode
    return mode


def _describe(minute: int, phase: str, s: dict, event: str, notable: bool) -> tuple[str, str]:
    m, lux, snr = s["mode"], s["scene_lux"], s["snr"]
    e, exp_ms, lim_ms = s["electrons"], s["exposure_ms"], s["limit_ms"]
    if phase == "join":
        label = "The call starts in a sunlit room"
    elif phase == "end":
        label = "The last minute of the call"
    elif event:
        label = event
    elif notable:
        label = notable  # type: ignore[assignment]
    else:
        label = f"Minute {minute}: {lux:.0f} lux on the face"
    base = (
        f"{lux:.0f} lux on the face; {m} exposes for {exp_ms:.1f} ms of a {lim_ms:.1f} ms limit "
        f"and collects {e:.0f} electrons per output pixel, SNR {snr:.1f}."
    )
    if s["limited"]:
        tail = f" The exposure is at its limit, so auto exposure adds {s['gain_db']:.1f} dB of gain, which lifts noise with the signal."
    else:
        tail = " The exposure is still under its limit: auto exposure has light to spare."
    standard = base + tail
    if not (notable or event or phase in ("join", "end")):
        return label, standard
    desc = L(
        standard=standard,
        novice=(
            f"The room is getting darker: {lux:.0f} lux now reaches the face. In {m} each frame "
            f"lets light in for {exp_ms:.1f} thousandths of a second, and a frame cannot let light in "
            f"for longer than {lim_ms:.1f}. Each picture element catches about {e:.0f} electrons. "
            f"The picture's clarity score, signal against noise, is {snr:.1f}; above 20 looks clean, "
            f"below 10 looks grainy."
            + (" The camera has run out of time to collect light, so it turns the brightness up "
               "instead, and that turns the grain up too." if s["limited"] else "")
        ),
        expert=f"{lux:.0f} lx, {m}: t {exp_ms:.1f}/{lim_ms:.1f} ms, n {e:.0f} e-, SNR {snr:.1f}"
        + (f", +{s['gain_db']:.1f} dB." if s["limited"] else "."),
    )
    return label, desc


def _describe_flicker(phase: str, s: dict, event: str, notable: str) -> str:
    """The minute's prose with Anti Flicker on."""
    m, lux, snr, hz = s["mode"], s["scene_lux"], s["snr"], s["hz"]
    e, exp_ms, frame_ms = s["electrons"], s["exposure_ms"], s["frame_ms"]
    period, off = s["period_ms"], s["snr_off"]
    if s["banding"]:
        how = (f"{m} exposes for {exp_ms:.1f} ms of a {frame_ms:.1f} ms frame, shorter than one "
               f"{period:.2f} ms flicker period, so banding cannot be avoided")
        short = f"t {exp_ms:.1f} ms < {period:.2f} ms period, banding"
    else:
        count = round(exp_ms / period)
        how = (f"{m} exposes for {exp_ms:.1f} ms of a {frame_ms:.1f} ms frame, "
               f"{count} whole flicker period{'s' if count != 1 else ''} of {period:.2f} ms")
        short = f"t {exp_ms:.1f} ms = {count} x {period:.2f} ms"
    standard = (
        f"Anti-flicker {hz} Hz: {lux:.0f} lux on the face; {how}. It collects {e:.0f} electrons "
        f"per output pixel, SNR {snr:.1f}; with the setting off, {off:.1f}."
    )
    gain = s["gain_db"] > 0.05
    if gain:
        standard += (f" Auto exposure adds {s['gain_db']:.1f} dB of gain, so the picture stays "
                     "as bright and the shortfall shows as noise, not darkness.")
    if not (notable or event or phase in ("join", "end")):
        return standard
    return L(
        standard=standard,
        novice=(
            f"The camera is told that the room lights pulse with {hz} Hz mains power. To avoid "
            f"stripes it lets light in only for whole pulses of {period:.1f} thousandths of a "
            f"second. Here each frame collects light for {exp_ms:.1f} thousandths, and {lux:.0f} lux "
            f"reaches the face. The clarity score is {snr:.1f}; with the setting off it would be "
            f"{off:.1f}."
            + (" The frame is too short to hold one whole pulse, so stripes can still appear."
               if s["banding"] else "")
            + (" The camera turns the brightness up to make up for it, so you see grain rather "
               "than a darker picture." if gain else "")
        ),
        expert=f"AF {hz} Hz, {lux:.0f} lx, {m}: {short}, n {e:.0f} e-, SNR {snr:.1f} (off {off:.1f})"
        + (f", +{s['gain_db']:.1f} dB." if gain else "."),
    )


def simulate_scenario(sc: Scenario) -> list[CallState]:
    """The reader's call, minute by minute."""
    last = sc.call_minutes
    states: list[CallState] = []
    min_snr = math.inf
    crossed20 = crossed10 = False
    prev_mode = sc.mode
    period = flicker_period_s(sc.anti_flicker)
    for minute in range(0, last + 1):
        mode = _mode_at(sc, minute)
        lamp = sc.lamp_on_minute is not None and minute >= sc.lamp_on_minute
        hdr = sc.hdr_on_minute is not None and minute >= sc.hdr_on_minute
        room = room_lux(minute)
        scene = room + (C.LAMP_LUX.value if lamp else 0.0)
        f = expose(scene, mode, hdr, period)
        snr = f["snr"]
        min_snr = min(min_snr, snr)
        phase = phase_of(minute, last)
        event = ""
        if minute > 0 and mode != prev_mode:
            event = f"Switch to {mode}"
        elif minute > 0 and lamp and sc.lamp_on_minute == minute:
            event = "The lamp goes on"
        elif minute > 0 and hdr and sc.hdr_on_minute == minute:
            event = "DOL-HDR goes on"
        notable = ""
        # With Anti Flicker on, the cap can sit below the frame limit.
        flicker_capped = f["limit_s"] < exposure_limit_s(mode, hdr)
        cap_label = "Anti-flicker caps the light" if flicker_capped else "The frame time caps the light"
        if not crossed20 and snr < 20:
            crossed20 = True
            notable = cap_label
        elif not crossed10 and snr < 10:
            crossed10 = True
            notable = "Below SNR 10: more noise than detail"
        s = {
            "mode": mode, "scene_lux": scene, "snr": snr, "electrons": f["electrons"],
            "exposure_ms": f["exposure_s"] * 1000, "limit_ms": f["limit_s"] * 1000,
            "limited": f["limited"], "gain_db": f["gain_db"],
        }
        label, desc = _describe(minute, phase, s, event, notable)
        flicker: dict = {}
        if period is not None:
            snr_off = expose(scene, mode, hdr)["snr"]
            desc = _describe_flicker(phase, {
                **s, "hz": sc.anti_flicker, "frame_ms": 1000.0 / fps(mode),
                "period_ms": period * 1000, "snr_off": snr_off, "banding": f["banding"],
            }, event, notable)
            flicker = {
                "anti_flicker": sc.anti_flicker,
                "flicker_period_ms": period * 1000,
                "banding": f["banding"],
                "snr_flicker_off": snr_off,
            }
        regions = list(_REGIONS[phase])
        if lamp and "lamp" not in regions:
            regions.append("lamp")
        height, rate = MODE_SPEC[mode]
        width = height * 16 // 9
        curves = {m: expose(scene, m, hdr, period)["snr"] for m in ("2160p60", "2160p30", "1080p30", "720p30")}
        states.append(CallState(
            step=minute,
            phase=phase,
            label=label,
            description=desc,
            active_regions=regions,
            minute=minute,
            mode=mode,
            fps=rate,
            output_height_px=height,
            sensor_pixels_per_output=bin_factor(mode),
            hdr=hdr,
            lamp=lamp,
            room_lux=room,
            scene_lux=scene,
            sensor_lux=f["sensor_lux"],
            frame_time_ms=1000.0 / rate,
            exposure_ms=f["exposure_s"] * 1000,
            exposure_limit_ms=f["limit_s"] * 1000,
            frame_time_limited=f["limited"],
            gain_db=f["gain_db"],
            electrons=f["electrons"],
            shot_noise_e=f["shot"],
            read_noise_e=f["read"],
            snr=snr,
            snr_2160p60=curves["2160p60"],
            snr_2160p30=curves["2160p30"],
            snr_1080p30=curves["1080p30"],
            snr_720p30=curves["720p30"],
            min_snr_so_far=min_snr,
            output_megapixels=width * height / 1e6,
            elapsed_seconds=minute * 60,
            cycle_cost=6 if notable == cap_label else (3 if (notable or event) else 1),
            **flicker,
        ))
        prev_mode = mode
    return states


def simulate(scenario: str = DEFAULT_SCENARIO) -> list[CallState]:
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario {scenario!r}")
    return simulate_scenario(SCENARIOS[scenario])


def summary(trace: list[CallState]) -> dict[str, float]:
    """What the lab measures, read from the trace only."""
    last = trace[-1]
    return {
        "callMinutes": float(last.minute),
        "minSnr": min(s.snr for s in trace),
        "endSnr": last.snr,
        "lampMinutes": float(sum(1 for s in trace if s.lamp and s.minute > 0)),
        "meanMegapixels": sum(s.output_megapixels for s in trace) / len(trace),
        "minFps": float(min(s.fps for s in trace)),
    }
