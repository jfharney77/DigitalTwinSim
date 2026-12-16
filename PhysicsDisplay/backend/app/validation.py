"""Validation rules — small, like the app, but honest. Pure module."""

from __future__ import annotations

from .constants import value as C
from .engine import ALS_CLASSES, DOWNSTREAM_PORTS, class_value
from .models import Scenario, Validation

_PAGES = {
    "ipsblack-40": "Dell U4025QW product page (US, read 2026-12-10)",
    "ipsblack-27als": "Dell U2725QE product page (US, read 2026-12-10)",
}


def validate(scenario: Scenario) -> list[Validation]:
    cfg = scenario.config
    life = scenario.lifecycle
    out: list[Validation] = []

    # Rule 1 — local dimming on a panel that has no zones.
    if cfg.model == "edge-27" and cfg.local_dimming:
        out.append(Validation(
            rule_id="dimming", level="warning",
            message=(
                "The 27-inch class is edge-lit: there are no zones to dim, "
                "so 'local dimming' does nothing here. The simulator runs "
                "the strip at full field regardless — dark content will "
                "not save the watts you might expect."
            ),
            source="Dell U2723QE class — edge-lit backlight (no FALD)",
        ))
    elif cfg.model in _PAGES and cfg.local_dimming:
        out.append(Validation(
            rule_id="dimming", level="warning",
            message=(
                "This class is edge-lit (Dell lists an 'LED Edgelight "
                "System'): there are no zones to dim, so 'local dimming' "
                "does nothing and dark content saves no backlight watts."
            ),
            source=_PAGES[cfg.model] + " — Backlight Technology",
        ))
    else:
        out.append(Validation(
            rule_id="dimming", level="ok",
            message="Backlight architecture and dimming setting are consistent.",
            source="Dell UltraSharp class spec pages",
        ))

    # Rule 2 — hub delivery within the port's rating (per class since DCI-062).
    if cfg.model in _PAGES:
        cap = class_value(cfg.model, "hub")
        if cfg.hub_laptop_w > cap:
            out.append(Validation(
                rule_id="hub", level="error",
                message=(f"Thunderbolt 4 power delivery is capped at {cap:.0f} W "
                         "on this class; the laptop will negotiate down."),
                source=_PAGES[cfg.model] + " — up to 140W EPR",
            ))
        else:
            out.append(Validation(
                rule_id="hub", level="ok",
                message=f"Hub delivery is within the port's {cap:.0f} W rating.",
                source=_PAGES[cfg.model] + " — up to 140W EPR",
            ))
        if cfg.hub_laptop_w > 100:
            out.append(Validation(
                rule_id="epr", level="warning",
                message=(
                    "Above 100 W, USB Power Delivery needs its Extended Power "
                    "Range (a 28 V contract) on both ends. Dell's page says "
                    "'up to 140W EPR'; a laptop that cannot negotiate EPR "
                    "charges at less. The twin assumes the laptop can."
                ),
                source=(_PAGES[cfg.model] + " — '140W EPR'; the 100 W limit "
                        "without EPR is the USB PD standard's, not read from "
                        "a Dell page"),
            ))
    elif cfg.hub_laptop_w > C("hub_max_w"):
        out.append(Validation(
            rule_id="hub", level="error",
            message=(
                f"USB-C power delivery is capped at {C('hub_max_w'):.0f} W "
                "on this class; the laptop will negotiate down."
            ),
            source="Dell U2723QE — 90 W USB-C PD",
        ))
    else:
        out.append(Validation(
            rule_id="hub", level="ok",
            message="Hub delivery is within the port's 90 W rating.",
            source="Dell U2723QE — 90 W USB-C PD",
        ))

    # Rule 2b — downstream port loads (DCI-062).
    if cfg.downstream_w:
        ports = DOWNSTREAM_PORTS[cfg.model]
        missing = sorted(p for p in cfg.downstream_w if p not in ports)
        over = sorted(p for p, w in cfg.downstream_w.items()
                      if p in ports and w > C(ports[p]))
        if missing or over:
            parts = []
            if missing:
                parts.append("this class has no rated " + ", ".join(missing)
                             + " port, so it delivers nothing there")
            if over:
                parts.append(", ".join(over) + " asked for more than the "
                             "port's 15 W; it is held to 15 W")
            out.append(Validation(
                rule_id="downstream", level="warning",
                message="Downstream ports: " + "; ".join(parts) + ".",
                source=_PAGES.get(cfg.model, "Dell U2723QE / UP3221Q class")
                + " — downstream port power",
            ))

    # Rule 2c — Auto Brightness needs an ambient light sensor (DCI-132).
    if cfg.auto_brightness and cfg.model not in ALS_CLASSES:
        out.append(Validation(
            rule_id="als", level="warning",
            message=("This class has no ambient light sensor, so Auto "
                     "Brightness does nothing; the brightness slider rules."),
            source="Dell product pages: only the U4025QW and U2725QE classes "
                   "list an Ambient Light Sensor",
        ))
    elif cfg.auto_brightness:
        out.append(Validation(
            rule_id="als", level="ok",
            message=("Auto Brightness follows the room's light. Dell publishes "
                     "no curve: the lux-to-brightness law is this twin's "
                     "estimate."),
            source="estimate — see GET /api/als",
        ))

    # Rule 3 — HDR mastering with dimming off is a contradiction worth flagging.
    if cfg.content == "hdr" and cfg.model == "miniled-32" and not cfg.local_dimming:
        out.append(Validation(
            rule_id="hdr", level="warning",
            message=(
                "HDR content with local dimming disabled lights the whole "
                "2,000-zone array. The model holds it at the SDR full-field "
                "level (about 400 nits, not 1000) and contrast suffers. "
                "Dell's user's guide lists no local dimming switch."
            ),
            source="estimate — HDR requires local dimming for its contrast claim",
        ))

    # Rule 4 — implausible duty cycle advisory.
    if life.hours_per_day >= 20:
        out.append(Validation(
            rule_id="duty", level="warning",
            message=(
                f"{life.hours_per_day:.0f} h/day is signage duty, not desk "
                "duty. The carbon split will tilt hard toward use-phase — "
                "which is the point of trying it."
            ),
            source="estimate — desk monitors average far less",
        ))

    return out
