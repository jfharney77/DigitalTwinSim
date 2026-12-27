"""An office day on the panel, light theme against dark (DCI-259).

Pure, like the engine. No new physics: two assumed office pictures go through
``engine.drive()``, the same limiter and emission sum the session uses, and
the light delivered is booked in nit-hours. The picture fractions are
assumptions, and the watts and the wear budget are the twin's illustrative
figures, so the years compare two themes and do not predict a panel's life.
"""

from __future__ import annotations

from . import aging
from .engine import (
    ELECTRONICS_ON_W,
    WEAR_BUDGET_NIT_HOURS,
    ZONES,
    Content,
    drive,
)
from .models import OfficeDay, OfficePatch, OfficeResponse

THEMES = ("light", "dark")
#: Assumed share of the light theme that is white page, in percent. The dark
#: theme is its mirror: the same share is background, the rest is lit.
PAGE_PERCENT = 85
PAGE_NITS = 200.0
#: Text and chrome on the light theme, against the page's luminance (assumed).
LIGHT_TEXT_RATIO = 0.1
#: Near-black background on the dark theme, against its text's luminance
#: (assumed): 5 nits under 200-nit text, 3 under 120.
DARK_BACKGROUND_RATIO = 0.025
HOURS_PER_DAY = 8.0
DAYS_PER_YEAR = 250
#: The brightness at which the light theme is shown meeting the limiter.
LIMITER_EXAMPLE_NITS = 400.0


def patches(theme: str, page_nits: float, page_percent: int = PAGE_PERCENT) -> list[OfficePatch]:
    """The picture as named areas with the luminance each one asks for."""
    page = page_percent / 100
    if theme == "light":
        return [
            OfficePatch(label="white page", fraction=page, nits=page_nits),
            OfficePatch(label="text and chrome", fraction=1 - page,
                        nits=page_nits * LIGHT_TEXT_RATIO),
        ]
    if theme == "dark":
        return [
            OfficePatch(label="near-black background", fraction=page,
                        nits=page_nits * DARK_BACKGROUND_RATIO),
            OfficePatch(label="light text and UI", fraction=1 - page, nits=page_nits),
        ]
    raise ValueError(f"unknown theme {theme!r}")


def office_picture(theme: str, page_nits: float, page_percent: int = PAGE_PERCENT) -> Content:
    """The same mix in every zone: windows and text are taken to move around."""
    mix = [(p.fraction, p.nits) for p in patches(theme, page_nits, page_percent)]
    return {z: list(mix) for z in ZONES}


def years_to_budget(nit_hours_per_day: float, days_per_year: int = DAYS_PER_YEAR) -> float:
    return WEAR_BUDGET_NIT_HOURS / nit_hours_per_day / days_per_year


def office_day(
    theme: str,
    page_nits: float,
    hours: float = HOURS_PER_DAY,
    page_percent: int = PAGE_PERCENT,
) -> OfficeDay:
    d = drive(office_picture(theme, page_nits, page_percent))
    panel = d["emission_watts"] + ELECTRONICS_ON_W
    nit_hours = d["average_nits"] * hours
    return OfficeDay(
        theme=theme,
        asked_nits=page_nits,
        peak_nits=d["peak_nits"],
        limiter_ceiling_nits=d["limiter_ceiling_nits"],
        limiter_active=d["limiter_active"],
        average_nits=d["average_nits"],
        emission_watts=d["emission_watts"],
        panel_watts=panel,
        kwh_per_year=panel * hours * DAYS_PER_YEAR / 1000,
        nit_hours_per_day=nit_hours,
        years_to_budget=years_to_budget(nit_hours),
        patches=patches(theme, page_nits, page_percent),
    )


def aging_ratio(light: OfficeDay, dark: OfficeDay, n: float = aging.DEFAULT.n) -> float:
    """Light over dark under the DCI-143 law, where a pixel ages with its
    luminance to the power n. Each patch is raised on its own and then
    averaged, because a pixel ages at the brightness it shows, not at the
    screen's average."""

    def rate(day: OfficeDay) -> float:
        return sum(
            p.fraction * min(p.nits, day.limiter_ceiling_nits) ** n for p in day.patches
        )

    return rate(light) / rate(dark)


def office_response(page_nits: float = PAGE_NITS, page_percent: int = PAGE_PERCENT) -> OfficeResponse:
    light, dark = (office_day(t, page_nits, page_percent=page_percent) for t in THEMES)
    return OfficeResponse(
        title="An office day, light theme or dark",
        page_nits=page_nits,
        page_percent=page_percent,
        hours_per_day=HOURS_PER_DAY,
        days_per_year=DAYS_PER_YEAR,
        electronics_watts=ELECTRONICS_ON_W,
        wear_budget_nit_hours=WEAR_BUDGET_NIT_HOURS,
        light=light,
        dark=dark,
        limited_light=office_day("light", LIMITER_EXAMPLE_NITS, page_percent=page_percent),
        watts_saved=light.panel_watts - dark.panel_watts,
        kwh_saved_per_year=light.kwh_per_year - dark.kwh_per_year,
        wear_ratio=light.nit_hours_per_day / dark.nit_hours_per_day,
        aging_ratio=aging_ratio(light, dark),
        assumptions=[
            "Both pictures are assumptions; real pages vary.",
            "The mix is the same in every zone, so wear spreads evenly. A "
            "static taskbar would concentrate it, as the HUD does.",
            "Watts and the 3,000,000 nit-hour budget are the twin's "
            "illustrative figures, not a panel rating. The years compare the "
            "themes and do not predict a lifetime.",
        ],
    )
