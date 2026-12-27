"""Data models for the Alienware 39 5K OLED (AW3926QW) digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, backlightWatts, emissionWatts,
zoneNits, zoneWear, ...), so the React frontend can consume responses
directly.

Alias gotcha (see CLAUDE.md): no field name here carries an embedded digit or
acronym, so the alias generator is safe, but the hero counter
``backlight_watts`` is pinned with an explicit ``camel("backlightWatts")``
anyway so a change to the generator cannot silently rename it. The keys of
``zone_nits`` and ``zone_wear`` are region ids (``px-r1c1`` ...), which are
data and are not camelized.

The subject is a gaming *session*, not a power-on. The panel is an OLED: each
of its 11,059,200 pixels is its own light source and there is no backlight
behind them. So a black pixel draws nothing, panel power follows what is on
screen, and each pixel wears with the light it has emitted. The hero counter
``backlightWatts`` exists to be zero.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "pixels",   # a zone of the self-emitting pixel array (12 drawn, of 11 million pixels)
    "drive",    # the row and column drivers along the panel's edge
    "tcon",     # timing controller: turns frames into per-pixel drive
    "care",     # the panel-care logic: wear ledger, pixel shift, compensation
    "scaler",   # the scaler: input resolution and refresh mode
    "input",    # DisplayPort 2.1, HDMI 2.1, USB-C video inputs
    "hub",      # USB hub, KVM and USB-C power delivery
    "power",    # the internal AC power supply
]

# The session, in order. Phases never regress.
SessionPhase = Literal[
    "off",         # plugged in, soft-off: nothing emits
    "dark",        # a dark game scene with one small bright highlight
    "bright",      # a full-field white scene: the brightness limiter steps in
    "fast",        # the 330 Hz mode: a quarter of the pixels addressed, twice as often
    "hud",         # a long stretch with a static HUD: one zone wears fastest
    "standby",     # the screen goes dark; the panel waits
    "compensate",  # the compensation cycle runs on the dark panel
]

# The scan-out mode. "5k-165" is 5120 x 2160 at 165 Hz; "fhd-330" is
# 2560 x 1080 at 330 Hz.
Mode = Literal["off", "5k-165", "fhd-330"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class PanelRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class MonitorAnatomy(CamelModel):
    """The monitor map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[PanelRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class SessionState(CamelModel):
    """One stretch of the session; pure data the renderer consumes.

    Each state describes a stretch ``duration_seconds`` long that starts at
    ``elapsed_seconds`` with constant content on screen. The cumulative
    fields (``zone_wear``, ``emission_wh``, ``wall_wh``) are the totals at
    the *end* of the stretch.
    """

    step: int
    phase: SessionPhase
    label: str
    description: str
    # Region ids on the monitor map lit at this step. A pixel zone is in the
    # list exactly when it is emitting light.
    active_regions: list[str]

    mode: Mode
    refresh_hz: int
    # Pixels the source addresses per frame, and how many physical emitters
    # show each one (1 at 5K, a 2 x 2 block of 4 in the 330 Hz mode).
    addressed_pixels: int
    emitters_per_addressed_pixel: int
    # addressed_pixels x refresh_hz, in millions of pixels per second.
    pixel_rate_mpps: float

    # The hero counter. An OLED has no backlight; the field is constrained
    # to zero so a nonzero value cannot be constructed at all.
    backlight_watts: float = camel("backlightWatts", ge=0, le=0)
    # Light-making power, summed zone by zone from what each zone shows.
    emission_watts: float
    # Everything that is not light: scaler, timing controller, drivers,
    # supply losses. Excludes power passed through USB-C to a laptop.
    electronics_watts: float
    # emission + electronics + backlight (which is zero).
    panel_watts: float

    # Screen-average luminance asked for by the content, and delivered.
    requested_average_nits: float
    average_nits: float
    # The brightest any pixel was asked to go, and the brightest any went.
    requested_peak_nits: float
    peak_nits: float
    # The limiter's ceiling for this picture, and whether it cut anything.
    limiter_ceiling_nits: float
    limiter_active: bool

    # Delivered average luminance per pixel zone, in nits.
    zone_nits: dict[str, float]
    # Cumulative light emitted per zone, in nit-hours: the wear ledger.
    zone_wear: dict[str, float]
    # The most-worn zone, or None while nothing has emitted.
    lead_zone: str | None
    # Most-worn minus least-worn zone since the last compensation cycle.
    uncompensated_spread: float
    pixel_shift_active: bool
    compensation_running: bool
    compensation_cycles: int

    # DCI-143 (app/aging.py): the wear *judgement*. The nit-hour ledger above
    # stays as the record of light delivered. Equivalent damage D per zone
    # that has emitted (absent means zero);
    # the share of the compensation headroom each zone has left (1 = none
    # spent); the luminance deficit once headroom is gone, listed only for
    # zones that have one (so empty on the session).
    zone_damage: dict[str, float] = Field(default_factory=dict)
    zone_headroom_left: dict[str, float] = Field(default_factory=dict)
    zone_deficit: dict[str, float] = Field(default_factory=dict)
    # Exists to be False on the session.
    visible_burn_in: bool = False
    # Years until the lead zone's headroom runs out if it is held at this
    # step's luminance AGING_HOURS_PER_DAY a day; None when it is dark.
    years_to_limit: float | None = None

    # Energy turned into light so far, and energy drawn from the wall so far.
    emission_wh: float
    wall_wh: float

    elapsed_seconds: int
    duration_seconds: int = Field(gt=0)
    # UI dwell ticks; the compensation cycle gets the most.
    cycle_cost: int = 1


class LimiterPoint(CamelModel):
    """One point of the brightness limiter: a white window covering
    ``window_percent`` of the screen may reach ``ceiling_nits``."""

    window_percent: float
    ceiling_nits: float
    basis: str


class SessionResponse(CamelModel):
    trace: list[SessionState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    physical_pixels: int
    peak_nits: float
    full_field_nits: float
    watts_per_average_nit: float
    electronics_floor_watts: float
    wear_budget_nit_hours: float
    limiter: list[LimiterPoint]
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    region_ids: list[str] = Field(default_factory=list)
    options: list[CatalogOption]


class UseCaseItem(CamelModel):
    category_id: str
    option_id: str
    qty: int
    rationale: str


class UseCase(CamelModel):
    id: str
    title: str
    summary: str
    narrative: list[str]
    config: list[UseCaseItem]
    outcomes: list[Stat] = Field(default_factory=list)


class AgingZoneStep(CamelModel):
    """One moment of the ``years-of-hud`` scenario (DCI-143)."""

    step: int
    years: float
    label: str
    # "year" for a calendar tick, "limit" when the HUD zone's compensation
    # runs out, "visible" when its deficit passes the threshold.
    event: Literal["start", "year", "limit", "visible"]
    zone_nits: dict[str, float]
    zone_damage: dict[str, float]
    zone_headroom_left: dict[str, float]
    zone_deficit: dict[str, float]
    zone_drive: dict[str, float]
    # Linear ledger for comparison: nit-hours over the 3,000,000 budget.
    zone_ledger_fraction: dict[str, float]
    visible_burn_in: bool
    first_limit_zone: str | None
    cycle_cost: int = 1


class AgingLifeRow(CamelModel):
    nits: float
    linear_hours: float
    # Compensated life (hours to the headroom limit) at n = 1.5, 1.7, 1.9.
    hours_n15: float
    hours_n17: float
    hours_n19: float


class AgingParamRow(CamelModel):
    name: str
    value: float
    low: float
    high: float
    unit: str
    source: str


class AgingSweepRow(CamelModel):
    """The HUD lesson across each estimate's range, others at default."""

    param: str
    value: float
    hud_scene_ratio: float
    hud_years_to_limit: float
    hud_years_to_visible: float
    # Life of a zone 5 °C warmer than the reference, as a fraction.
    warm_life_factor: float


class AgingPowerStripStep(AgingZoneStep):
    """One moment of the ``power-strip`` scenario (TI-008)."""

    event: Literal["start", "month", "visible", "visible-shift", "restored"]
    months: float
    compensated: bool


class AgingCurvePoint(CamelModel):
    """The HUD zone's deficit at one time, both ways."""

    years: float
    deficit_compensated: float
    deficit_uncompensated: float


class AgingPowerStrip(CamelModel):
    """The same picture with the power cut after each session, so that the
    compensation cycle never runs (TI-008). An upper bound."""

    id: str
    title: str
    months_to_visible: float
    months_to_visible_with_shift: float
    sooner_ratio: float
    sooner_ratio_with_shift: float
    # The smallest ratio over every swept estimate, one at a time.
    sooner_ratio_min: float
    visible_deficit: float
    steps: list[AgingPowerStripStep]
    curve: list[AgingCurvePoint]
    summary: str
    dell_behaviour: str


class AgingResponse(CamelModel):
    """``GET /api/aging``: the ``years-of-hud`` scenario and the model's
    tables. Every constant is an estimate."""

    id: str
    title: str
    hours_per_day: float
    hud_zone: str
    hud_nits: float
    scene_nits: float
    panel_c: float
    hud_scene_ratio: float
    linear_hud_scene_ratio: float
    hud_years_to_limit: float
    hud_years_to_visible: float
    hud_years_to_visible_with_shift: float
    scene_years_to_limit: float
    linear_hud_years: float
    post_limit_hours: float
    compensation_cost: float
    warm_life_factor: float
    tandem_factor: float
    steps: list[AgingZoneStep]
    life_table: list[AgingLifeRow]
    sweep: list[AgingSweepRow]
    params: list[AgingParamRow]
    left_out: list[str]
    summary: str
    power_strip: AgingPowerStrip


# --- DCI-259: an office day, light theme against dark -----------------------


class OfficePatch(CamelModel):
    label: str
    fraction: float
    nits: float


class OfficeDay(CamelModel):
    theme: str
    asked_nits: float
    peak_nits: float
    limiter_ceiling_nits: float
    limiter_active: bool
    average_nits: float
    emission_watts: float
    panel_watts: float
    kwh_per_year: float
    nit_hours_per_day: float
    years_to_budget: float
    patches: list[OfficePatch]


class OfficeResponse(CamelModel):
    title: str
    page_nits: float
    page_percent: int
    hours_per_day: float
    days_per_year: int
    electronics_watts: float
    wear_budget_nit_hours: float
    light: OfficeDay
    dark: OfficeDay
    limited_light: OfficeDay
    watts_saved: float
    kwh_saved_per_year: float
    wear_ratio: float
    aging_ratio: float
    assumptions: list[str]
