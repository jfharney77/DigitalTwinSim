"""Validation rules — small, like the app, but honest. Pure module."""

from __future__ import annotations

from .constants import value as C
from .engine import (
    ALS_CLASSES,
    DOWNSTREAM_PORTS,
    NO_HDR_CLASSES,
    VIEWING_CLASSES,
    class_value,
    uses_seat,
)
from .models import NameplateCheck, Scenario, Validation

_PAGES = {
    "ipsblack-40": "Dell U4025QW product page (US, read 2026-12-10)",
    "ipsblack-27als": "Dell U2725QE product page (US, read 2026-12-10)",
}
_QHD = "ipsblack-27qhd"
_QHD_PAGE = "Dell U2724D product page (US, read 2026-12-17)"
# Every class whose Dell page was read and lists an edge-lit backlight.
_VA = "va-34c"
_VA_PAGE = "Dell S3425DW product page (US, read 2026-12-19)"
_EDGE_PAGES = {**_PAGES, _QHD: _QHD_PAGE, _VA: _VA_PAGE}


def nameplate_check(model: str, psu_efficiency: float | None = None,
                    hub_efficiency: float | None = None) -> NameplateCheck:
    """The most the twin can make a class draw: the laptop port and every
    downstream port at its rating, HDR content, and the speakers at rated
    output, against Dell's maximum (DCI-312). Only ``va-34c`` has the
    constants for it. The two efficiencies default to the engine's estimates;
    a test passes worse ones to see the rule fire."""
    psu = C("psu_efficiency") if psu_efficiency is None else psu_efficiency
    hub = C("hub_efficiency") if hub_efficiency is None else hub_efficiency
    ports = class_value(model, "hub") + sum(
        C(key) for key in DOWNSTREAM_PORTS[model].values())
    speakers = C("va_speakers_w")
    backlight = class_value(model, "backlight") * class_value(model, "hdr")
    electronics = class_value(model, "electronics")
    dc = electronics + backlight + ports / hub + speakers
    ac = dc / psu
    limit = C("va_max_ac_w")
    return NameplateCheck(
        model=model, ports_w=round(ports, 2), speakers_w=speakers,
        backlight_w=round(backlight, 2), electronics_w=electronics,
        dc_w=round(dc, 2), ac_w=round(ac, 2), max_ac_w=limit,
        within=ac <= limit,
    )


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
    elif cfg.model in _EDGE_PAGES and cfg.local_dimming:
        out.append(Validation(
            rule_id="dimming", level="warning",
            message=(
                "This class is edge-lit (Dell lists an 'LED Edgelight "
                "System'): there are no zones to dim, so 'local dimming' "
                "does nothing and dark content saves no backlight watts."
            ),
            source=_EDGE_PAGES[cfg.model] + " — Backlight Technology",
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
    elif cfg.model == _VA:
        # DCI-312: a 65 W USB-C port, below the 90 W the schema's default
        # classes carry.
        cap = class_value(cfg.model, "hub")
        over_cap = cfg.hub_laptop_w > cap
        out.append(Validation(
            rule_id="hub", level="error" if over_cap else "ok",
            message=(f"USB-C power delivery is capped at {cap:.0f} W on this "
                     "class; the laptop will negotiate down." if over_cap else
                     f"Hub delivery is within the port's {cap:.0f} W rating."),
            source=_VA_PAGE + " — Power Delivery up to 65 W",
        ))
    elif cfg.model == _QHD:
        # DCI-397: no power delivery to a laptop at all.
        out.append(Validation(
            rule_id="hub",
            level="warning" if cfg.hub_laptop_w > 0 else "ok",
            message=("This class delivers no power to a laptop: its USB-C "
                     "upstream port carries data only. The laptop needs its "
                     "own charger." if cfg.hub_laptop_w > 0 else
                     "No laptop power is asked of a class that delivers none."),
            source=_QHD_PAGE + " — 1 x USB-Type C upstream port (data only)",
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
            if over and cfg.model == _VA:
                # Ratings differ by port here, so each is named with its own.
                parts.append("; ".join(
                    f"{p} asked for more than the port's {C(ports[p]):g} W; "
                    f"it is held to {C(ports[p]):g} W" for p in over))
            elif over:
                parts.append(", ".join(over) + " asked for more than the "
                             "port's 15 W; it is held to 15 W")
            out.append(Validation(
                rule_id="downstream", level="warning",
                message="Downstream ports: " + "; ".join(parts) + ".",
                source=_EDGE_PAGES.get(cfg.model, "Dell U2723QE / UP3221Q class")
                + " — downstream port power",
            ))

    # Rule 2c — Auto Brightness needs an ambient light sensor (DCI-132).
    if cfg.auto_brightness and cfg.model not in ALS_CLASSES:
        out.append(Validation(
            rule_id="als", level="warning",
            message=("This class has no ambient light sensor, so Auto "
                     "Brightness does nothing; the brightness slider rules."),
            source="Dell product pages: only the U4025QW, U2725QE and U2724D "
                   "classes list an Ambient Light Sensor",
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

    # Rule 3b — HDR content on a class Dell lists as not HDR ready (DCI-397).
    if cfg.content == "hdr" and cfg.model in NO_HDR_CLASSES:
        out.append(Validation(
            rule_id="hdr", level="warning",
            message=(
                "Dell lists this monitor as not HDR ready. HDR content is "
                "shown at the brightness setting like any other picture: no "
                "overdrive, no extra watts."
            ),
            source=_QHD_PAGE + " — High Dynamic Range (HDR) Ready: No",
        ))

    # Rule 3c — the nameplate (DCI-312): every port at its rating, HDR and
    # the speakers at rated output must stay at or under Dell's maximum.
    if cfg.model == _VA:
        n = nameplate_check(cfg.model)
        sums = (f"{n.electronics_w:g} W electronics + {n.backlight_w:g} W "
                f"backlight in HDR + {n.ports_w:g} W of ports through a "
                f"{C('hub_efficiency'):.0%} stage + {n.speakers_w:g} W of "
                f"speakers, through a {C('psu_efficiency'):.0%} supply, is "
                f"{n.ac_w:g} W at the wall")
        out.append(Validation(
            rule_id="nameplate", level="ok" if n.within else "error",
            message=(f"Worst case the twin can build: {sums}, inside Dell's "
                     f"{n.max_ac_w:g} W maximum." if n.within else
                     f"The twin's estimates break Dell's nameplate: {sums}, "
                     f"over Dell's {n.max_ac_w:g} W maximum. An efficiency or "
                     "a panel wattage here is wrong."),
            source=_VA_PAGE + " — Maximum Power Consumption 175 W; the "
                   "efficiencies, the split of the 31 W and the USB-A "
                   "wattages are estimates",
        ))

    # Rule 3d — a seat on a class with no listed curvature (DCI-312).
    if uses_seat(scenario) and cfg.model not in VIEWING_CLASSES:
        out.append(Validation(
            rule_id="seat", level="warning",
            message=("This class has no curvature and viewing-angle data in "
                     "the twin, so the seat distance changes nothing here. "
                     "Only the curved 34-inch VA class answers it."),
            source="estimate — the angle law is the twin's, set up for the "
                   "S3425DW class only",
        ))
    elif uses_seat(scenario):
        out.append(Validation(
            rule_id="seat", level="ok",
            message=("The edge's viewing angle is exact geometry. The contrast "
                     "at that angle is an estimate: Dell publishes no "
                     "contrast-against-angle curve."),
            source="estimate — see GET /api/viewing",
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
