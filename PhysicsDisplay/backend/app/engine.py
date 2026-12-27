"""Pure physics engine for the UltraSharp display simulator.

``simulate(scenario)`` returns the deterministic 1 s-timestep trace of one
monitor under brightness, content, dimming, hub, and standby events. Same
purity rule as every twin: no FastAPI, no IO, no timers, no randomness.

The whole model is one honest equation and its consequences:

    backlight W = max backlight W × brightness × lit fraction

where the lit fraction is the *content's* only when the panel can dim
locally (mini-LED zones). An edge-lit strip lights the full field no
matter what the picture shows, so its lit fraction is pinned at 1.0 —
which is why dark mode saves real watts on one panel class and almost
none on the other.

A backlight also has a ceiling (TI-032): ``drive = min(requested,
ceiling / (max × lit))``. An HDR peak is therefore a figure for a window of
a given size. With local dimming off the model holds HDR at the SDR
full-field level: the model's choice, not a documented firmware behaviour.

Acoustics: this product's fan curve is a flat line at zero. There are no
fans, no pumps, and nothing to spin — the M12 module's degenerate case,
recorded here as a sentence rather than pretending to be a gauge.

Identities asserted in the tests, house style:

* **Power balance, every tick**: electronics + backlight + hub delivered
  + downstream delivered + hub loss == DC, and AC == DC ÷ PSU efficiency.
* **Heat vs delivery**: heat == DC − hub-delivered − downstream watts. Power a laptop
  through the hub and the wall meter jumps, but most of those watts leave
  over the cable instead of warming the room.
* **Carbon closure** (in the Summary): embodied + use == lifetime, and
  the shares sum to 100 — the Circular Design rule, one product at a time.
"""

from __future__ import annotations

from .als import als_brightness, lag_weight
from .contrast import NITS_PER_LUX, reflected_nits, seen_contrast
from .constants import value as C
from .viewing import contrast as angle_contrast
from .viewing import edge_angle, share_above
from .models import (
    CarbonBreakdown,
    ContentProfile,
    DisplayConfig,
    LogEntry,
    Scenario,
    SimState,
    Summary,
)

DT = 1.0  # sim timestep, seconds — playback pacing is the frontend's


def _lit_fraction(content: ContentProfile) -> float:
    return {
        "dark": C("lit_dark"),
        "mixed": C("lit_mixed"),
        "bright": C("lit_bright"),
        "hdr": C("lit_hdr"),
    }[content]


# Per-class constant names. The two original classes keep their original
# constants (and so their original numbers); DCI-062 and DCI-132 add the
# U4025QW and U2725QE classes, both edge-lit per Dell's own pages.
CLASS_KEYS: dict[str, dict[str, str]] = {
    "edge-27": {
        "electronics": "edge_electronics_w", "backlight": "edge_backlight_max_w",
        "hdr": "hdr_boost_edge", "hub": "hub_max_w", "standby": "standby_w",
        "ceiling": "edge_backlight_ceiling_w", "nits": "edge_hdr_peak_nits",
        "embodied": "embodied_edge_kg",
    },
    "miniled-32": {
        "electronics": "mini_electronics_w", "backlight": "mini_backlight_max_w",
        "hdr": "hdr_boost", "hub": "hub_max_w", "standby": "standby_w",
        "ceiling": "mini_backlight_ceiling_w", "nits": "mini_hdr_peak_nits",
        "embodied": "embodied_mini_kg",
    },
    # Embodied carbon: Dell's PCF datasheets for these two SKUs could not be
    # read (HTTP 403, 2026-12-10), so each uses the nearest published class —
    # the P3424WE (34-inch curved ultrawide) for the 40-inch curved panel,
    # the S2722QC (27-inch 4K) for the 27-inch.
    "ipsblack-40": {
        "electronics": "u40_electronics_w", "backlight": "u40_backlight_max_w",
        "hdr": "ipsblack_hdr_boost", "hub": "u40_hub_max_w",
        "standby": "u40_standby_w", "embodied": "embodied_mini_kg",
        "ceiling": "u40_backlight_ceiling_w", "nits": "ipsblack_hdr_peak_nits",
    },
    "ipsblack-27als": {
        "electronics": "als_electronics_w", "backlight": "als_backlight_max_w",
        "hdr": "ipsblack_hdr_boost", "hub": "als_hub_max_w",
        "standby": "als_standby_w", "embodied": "embodied_edge_kg",
        "ceiling": "als_backlight_ceiling_w", "nits": "ipsblack_hdr_peak_nits",
    },
    # DCI-397: the U2724D. Dell's PCF datasheet for it was not read; the
    # S2722QC (27-inch) is the nearest published class. "contrast" and "white"
    # exist only where a Dell page read for this twin lists both figures.
    "ipsblack-27qhd": {
        "electronics": "qhd_electronics_w", "backlight": "qhd_backlight_max_w",
        "hdr": "qhd_hdr_boost", "hub": "qhd_hub_max_w",
        "standby": "qhd_standby_w", "embodied": "embodied_edge_kg",
        "ceiling": "qhd_backlight_ceiling_w", "nits": "qhd_white_nits",
        "contrast": "qhd_native_contrast", "white": "qhd_white_nits",
    },
    # DCI-312: the S3425DW, a curved VA panel. Dell's PCF datasheet for it was
    # not read; the P3424WE (a 34-inch curved ultrawide) is the nearest
    # published class. "width", "radius" and "phi_half" exist only where a
    # Dell page read for this twin lists a curvature.
    "va-34c": {
        "electronics": "va_electronics_w", "backlight": "va_backlight_max_w",
        "hdr": "va_hdr_boost", "hub": "va_hub_max_w",
        "standby": "va_standby_w", "embodied": "embodied_mini_kg",
        "ceiling": "va_backlight_ceiling_w", "nits": "va_white_nits",
        "contrast": "va_native_contrast", "white": "va_white_nits",
        "width": "va_panel_width_mm", "radius": "va_curve_radius_mm",
        "phi_half": "va_phi_half_deg",
    },
}

# Downstream ports with a published power budget, per class (DCI-062).
DOWNSTREAM_PORTS: dict[str, dict[str, str]] = {
    "edge-27": {},
    "miniled-32": {},
    "ipsblack-40": {"tb4": "u40_downstream_tb_w", "usbc1": "u40_downstream_usbc_w",
                    "usbc2": "u40_downstream_usbc_w"},
    "ipsblack-27als": {"tb4": "als_downstream_tb_w"},
    "ipsblack-27qhd": {"usbc1": "qhd_downstream_usbc_w"},
    "va-34c": {"usbc1": "va_downstream_usbc_w", "usba-bc": "va_usba_bc_w",
               "usba": "va_usba_w"},
}

# Classes whose Dell product page lists an ambient light sensor (DCI-132).
ALS_CLASSES = ("ipsblack-40", "ipsblack-27als", "ipsblack-27qhd")
# Classes Dell lists as not HDR ready (DCI-397): HDR content is shown at the
# brightness setting and the HDR window curve leaves them out.
NO_HDR_CLASSES = ("ipsblack-27qhd",)
# Classes with a listed native contrast and white luminance (DCI-397): their
# traces carry the room and the contrast the viewer sees.
CONTRAST_CLASSES = tuple(m for m, keys in CLASS_KEYS.items() if "contrast" in keys)
DEFAULT_LUX = 300.0  # an office, when the scenario names no room
# Classes with a listed curvature (DCI-312): a scenario that names a seat gets
# the edge's viewing angle and the contrast there.
VIEWING_CLASSES = tuple(m for m, keys in CLASS_KEYS.items() if "radius" in keys)
MM_PER_CM = 10.0
SEAT_MIN_CM = 30.0
SEAT_MAX_CM = 200.0


def class_value(model: str, key: str) -> float:
    """One per-class constant: ``class_value("ipsblack-40", "hub")``."""
    return C(CLASS_KEYS[model][key])


def downstream_total_w(cfg: DisplayConfig) -> float:
    """Watts the downstream ports hand out, each clamped to its rating;
    a port the class does not have delivers nothing."""
    if not cfg.downstream_w:
        return 0.0
    ports = DOWNSTREAM_PORTS[cfg.model]
    total = 0.0
    for port, w in sorted(cfg.downstream_w.items()):
        if port in ports:
            total += max(0.0, min(C(ports[port]), w))
    return total


def held_drive(model: str, requested: float, lit: float) -> float:
    """The drive the backlight can deliver over ``lit`` of the field without
    passing the class's ceiling."""
    return min(requested, class_value(model, "ceiling")
               / (class_value(model, "backlight") * lit))


def hdr_drive(model: str, lit: float, dimming: bool) -> float:
    """HDR drive achieved, as a multiple of the SDR full-field maximum."""
    requested = class_value(model, "hdr")
    if model == "miniled-32" and not dimming:
        # The model's choice: with every zone lit there is no highlight to
        # spend the overdrive on, so HDR is held at the SDR ceiling.
        requested = min(requested, 1.0)
    return held_drive(model, requested, lit)


def hdr_limit(model: str, lit: float, dimming: bool) -> tuple[float, bool]:
    """(peak nits achieved, whether that falls short of the class's peak).
    Nits are taken as proportional to LED power: the model's assumption."""
    boost = class_value(model, "hdr")
    drive = hdr_drive(model, lit, dimming)
    return class_value(model, "nits") * drive / boost, drive < boost - 1e-9


def _driven_lit(model: str, content: ContentProfile, dimming: bool) -> float:
    """Share of the backlight field actually driven."""
    if model == "miniled-32" and dimming:
        return max(C("zone_floor_fraction"), _lit_fraction(content))
    # One global strip (or dimming off): the whole field is driven.
    return 1.0


def backlight_w(cfg: DisplayConfig, content: ContentProfile,
                brightness_pct: float, dimming: bool) -> tuple[float, float]:
    """(backlight watts, effective lit fraction) for the current frame."""
    mini = cfg.model == "miniled-32"
    lit = _driven_lit(cfg.model, content, dimming)
    if content == "hdr" and cfg.model not in NO_HDR_CLASSES:
        # HDR overdrives whatever is lit, regardless of the SDR brightness
        # slider — highlights are mastered to the panel's peak.
        drive = hdr_drive(cfg.model, lit, dimming)
    else:
        drive = held_drive(cfg.model, brightness_pct / 100.0, lit)
    return (class_value(cfg.model, "backlight") * drive * lit,
            (_lit_fraction(content) if (mini and dimming) else 1.0))


def hdr_window(model: str, lit_pct: float, dimming: bool) -> tuple[float, float, bool]:
    """(nits, backlight watts, limited) for an HDR window of ``lit_pct``
    percent of the screen. An edge-lit strip lights the whole field whatever
    the window's size."""
    lit = (max(C("zone_floor_fraction"), lit_pct / 100.0)
           if model == "miniled-32" and dimming else 1.0)
    nits, limited = hdr_limit(model, lit, dimming)
    watts = class_value(model, "backlight") * hdr_drive(model, lit, dimming) * lit
    return nits, watts, limited


def _electronics_w(cfg: DisplayConfig) -> float:
    return class_value(cfg.model, "electronics")


def uses_als(scenario: Scenario) -> bool:
    """True when the scenario opts into the room and the sensor (DCI-132);
    only then does the trace carry ``ambientLux`` / ``autoBrightnessPct``."""
    cfg = scenario.config
    return (cfg.ambient_lux is not None or cfg.auto_brightness is not None
            or cfg.als_range is not None
            or any(e.action in ("set-ambient", "set-auto-brightness")
                   for e in scenario.events))


def uses_seat(scenario: Scenario) -> bool:
    """True when the scenario names a seat (DCI-312)."""
    return (scenario.config.seat_cm is not None
            or any(e.action == "set-seat" for e in scenario.events))


def viewing_fields(model: str, seat_cm: float) -> dict[str, float]:
    """The edge of the screen from ``seat_cm`` on its axis: the angle off the
    normal, the dark-room contrast the angle law gives there, and the share
    of the width at the threshold or better; then the same for a flat panel
    of the same width. Angles are exact geometry; contrasts are estimates."""
    width = class_value(model, "width")
    radius = class_value(model, "radius")
    native = class_value(model, "contrast")
    phi_half = class_value(model, "phi_half")
    threshold = C("viewing_threshold_contrast")
    seat = seat_cm * MM_PER_CM
    out: dict[str, float] = {"seat_cm": round(seat_cm, 1)}
    for prefix, r in (("", radius), ("flat_", None)):
        phi = edge_angle(width, r, seat)
        out[prefix + "edge_angle_deg"] = round(phi, 2)
        out[prefix + "edge_contrast"] = round(
            angle_contrast(phi, native, phi_half), 1)
        out[prefix + "share_above_1500"] = round(
            share_above(width, r, seat, native, phi_half, threshold), 4)
    return out


def simulate(scenario: Scenario) -> tuple[list[SimState], list[LogEntry], Summary]:
    cfg = scenario.config
    life = scenario.lifecycle
    events = sorted(scenario.events, key=lambda e: e.at_s)

    on = True
    brightness = float(cfg.brightness_pct)
    content: ContentProfile = cfg.content
    dimming = cfg.local_dimming
    hub_max = class_value(cfg.model, "hub")
    hub_out = float(min(cfg.hub_laptop_w, hub_max))
    downstream = downstream_total_w(cfg)
    ds_on_wire = cfg.downstream_w is not None
    # The room and the sensor (DCI-132). The sensor's brightness follows its
    # target through a first-order lag, discretized backward-Euler so a
    # passing cloud does not step the backlight.
    # A class with a listed contrast always carries the room (DCI-397): what
    # the viewer sees has no value without it.
    sees = cfg.model in CONTRAST_CLASSES
    als_on_wire = uses_als(scenario) or sees
    has_sensor = cfg.model in ALS_CLASSES
    lux = float(cfg.ambient_lux) if cfg.ambient_lux is not None else DEFAULT_LUX
    auto = bool(cfg.auto_brightness) and has_sensor
    als_range = cfg.als_range or "mid"
    # A dimensionless weight (s / s), used as a plain number on the plain
    # brightness percentage.
    alpha = lag_weight(DT, C("als_tau_s")) if has_sensor else 0.0
    sensor_pct = 0.0
    # Where the viewer sits (DCI-312). The fields are constant between
    # ``set-seat`` events, so they are recomputed only when the seat moves.
    views = cfg.model in VIEWING_CLASSES and uses_seat(scenario)
    seat = cfg.seat_cm
    viewing: dict[str, float] = (viewing_fields(cfg.model, seat)
                                 if views and seat is not None else {})

    trace: list[SimState] = []
    log: list[LogEntry] = []
    cumulative_wh = 0.0
    ei = 0
    n_ticks = int(scenario.duration_s / DT)

    zones = int(C("mini_zones"))
    psu_eff = C("psu_efficiency")
    hub_eff = C("hub_efficiency")

    for tick in range(n_ticks + 1):
        t = int(tick * DT)

        while ei < len(events) and events[ei].at_s <= t:
            e = events[ei]
            ei += 1
            if e.action == "set-brightness" and e.value is not None:
                brightness = max(0.0, min(100.0, e.value))
                log.append(LogEntry(t=t, severity="info",
                                    message=f"Brightness set to {brightness:.0f}%"))
            elif e.action == "set-content" and e.content is not None:
                content = e.content
                log.append(LogEntry(t=t, severity="info",
                                    message=f"Content switched to {content}"))
            elif e.action == "set-dimming" and e.value is not None:
                dimming = bool(e.value)
                log.append(LogEntry(t=t, severity="info",
                                    message=("Local dimming on" if dimming
                                             else "Local dimming off")))
            elif e.action == "hub-plug" and e.value is not None:
                hub_out = max(0.0, min(hub_max, e.value))
                log.append(LogEntry(t=t, severity="info",
                                    message=(f"Laptop docked — {hub_out:.0f} W over USB-C"
                                             if hub_max > 0 else
                                             "Laptop connected: this class's USB-C "
                                             "upstream port carries data only, so "
                                             "it delivers no power")))
            elif e.action == "hub-unplug":
                hub_out = 0.0
                log.append(LogEntry(t=t, severity="info",
                                    message="Laptop undocked"))
            elif e.action == "standby":
                on = False
                log.append(LogEntry(t=t, severity="info",
                                    message="Display entered standby"))
            elif e.action == "wake":
                on = True
                log.append(LogEntry(t=t, severity="info", message="Display woke"))
            elif e.action == "set-ambient" and e.value is not None:
                lux = max(0.0, e.value)
                log.append(LogEntry(t=t, severity="info",
                                    message=f"Room light now {lux:.0f} lux"))
            elif e.action == "set-auto-brightness" and e.value is not None:
                auto = bool(e.value) and has_sensor
                log.append(LogEntry(
                    t=t, severity="info",
                    message=("Auto Brightness on" if auto else
                             "Auto Brightness off" if has_sensor else
                             "Auto Brightness ignored: this class has no "
                             "ambient light sensor")))
            elif e.action == "set-seat" and e.value is not None:
                seat = max(SEAT_MIN_CM, min(SEAT_MAX_CM, e.value))
                if views:
                    viewing = viewing_fields(cfg.model, seat)
                log.append(LogEntry(
                    t=t, severity="info",
                    message=(f"Seat now {seat:.0f} cm from the screen" if views else
                             "Seat ignored: this class has no listed curvature "
                             "to work a viewing angle from")))

        # The sensor's brightness chases its target with a lag; at t = 0 it
        # starts settled.
        if has_sensor:
            target = als_brightness(lux, als_range, C("als_range_shift_pct"))
            sensor_pct = (target if tick == 0
                          else sensor_pct + (target - sensor_pct) * alpha)
        drive_pct = sensor_pct if auto else brightness

        if on:
            electronics = _electronics_w(cfg)
            bl, content_lit = backlight_w(cfg, content, drive_pct, dimming)
            out = hub_out
            ds = downstream
            passed = out + ds
            hub_loss = passed / hub_eff - passed if passed > 0 else 0.0
            dc = electronics + bl + out + ds + hub_loss
            ac = dc / psu_eff
            mini_dimming = cfg.model == "miniled-32" and dimming
            lit = max(C("zone_floor_fraction"), content_lit) if mini_dimming else 1.0
            zones_lit = round(zones * lit) if cfg.model == "miniled-32" else 0
            nits, limited = (hdr_limit(cfg.model, lit, dimming)
                             if content == "hdr" and cfg.model not in NO_HDR_CLASSES
                             else (0.0, False))
        else:
            electronics = bl = out = ds = hub_loss = dc = 0.0
            ac = class_value(cfg.model, "standby")
            lit = 0.0
            zones_lit = 0
            nits, limited = 0.0, False

        # What the viewer sees (DCI-397). White follows the drive in
        # proportion (the model's assumption); the room adds the same
        # reflected luminance to white and to black.
        seen: dict[str, float] = {}
        if sees:
            native = class_value(cfg.model, "contrast")
            room = reflected_nits(lux, C("screen_reflectance"), NITS_PER_LUX)
            if on:
                white = class_value(cfg.model, "white") * (drive_pct / 100.0)
                black = white / native + room

                def at(reflectance: float, contrast: float = native) -> float:
                    return seen_contrast(
                        white, contrast,
                        reflected_nits(lux, reflectance, NITS_PER_LUX))

                seen = {
                    "white_nits": round(white, 2),
                    "reflected_nits": round(room, 4),
                    "black_nits": round(black, 4),
                    "contrast_seen": round(at(C("screen_reflectance")), 1),
                    "contrast_seen_low": round(at(C("screen_reflectance_high")), 1),
                    "contrast_seen_high": round(at(C("screen_reflectance_low")), 1),
                    "contrast_ordinary_ips": round(
                        at(C("screen_reflectance"), C("ordinary_ips_contrast")), 1),
                }
            else:
                # Asleep, the panel emits nothing: the screen is the room's
                # reflection and there is no picture to have a contrast.
                seen = {
                    "white_nits": 0.0, "reflected_nits": round(room, 4),
                    "black_nits": round(room, 4), "contrast_seen": 1.0,
                    "contrast_seen_low": 1.0, "contrast_seen_high": 1.0,
                    "contrast_ordinary_ips": 1.0,
                }

        cumulative_wh += ac * DT / 3600.0
        trace.append(SimState(
            t=t, on=on, brightness_pct=(int(round(drive_pct)) if auto else int(brightness)),
            content=content,
            electronics_w=round(electronics, 2), backlight_w=round(bl, 2),
            hub_out_w=round(out, 2), hub_loss_w=round(hub_loss, 2),
            dc_power_w=round(dc, 2), ac_power_w=round(ac, 2),
            heat_w=round(dc - out - ds, 2),
            lit_fraction=round(lit, 4), zones_lit=zones_lit,
            cumulative_wh=round(cumulative_wh, 4),
            downstream_w=round(ds, 2) if ds_on_wire else None,
            ambient_lux=round(lux, 1) if als_on_wire else None,
            auto_brightness_pct=(round(drive_pct, 2)
                                 if als_on_wire and auto else None),
            peak_nits=round(nits, 1) if limited else None,
            limited=True if limited else None,
            **seen,
            **viewing,
        ))

    # --- Lifetime carbon, from the steady on-state of this scenario --------
    on_states = [s for s in trace if s.on]
    steady = on_states[-1] if on_states else trace[-1]
    avg_on_w = (
        sum(s.ac_power_w for s in on_states) / len(on_states)
        if on_states else 0.0
    )
    on_hours = life.hours_per_day * life.days_per_year
    standby_hours = max(0.0, 24 * life.days_per_year - on_hours)
    annual_kwh = (
        avg_on_w * on_hours + class_value(cfg.model, "standby") * standby_hours
    ) / 1000.0
    use_kg = annual_kwh * life.service_years * life.grid_kgco2_per_kwh
    embodied = class_value(cfg.model, "embodied")
    lifetime = embodied + use_kg
    carbon = CarbonBreakdown(
        embodied_kg=round(embodied, 1),
        use_kg=round(use_kg, 1),
        lifetime_kg=round(embodied + round(use_kg, 1), 1),
        embodied_pct=round(100.0 * embodied / lifetime, 1),
        use_pct=round(100.0 - 100.0 * embodied / lifetime, 1),
        annual_kwh=round(annual_kwh, 1),
        avg_on_power_w=round(avg_on_w, 1),
    )

    summary = Summary(
        peak_ac_w=round(max(s.ac_power_w for s in trace), 2),
        steady_ac_w=round(steady.ac_power_w, 2),
        standby_w=class_value(cfg.model, "standby"),
        carbon=carbon,
    )
    return trace, log, summary
