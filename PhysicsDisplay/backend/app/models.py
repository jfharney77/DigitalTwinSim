"""Data models for the UltraSharp display physics simulator.

Same conventions as every twin: snake_case in Python, camelCase over the
wire; ``POST /api/simulate`` takes a ``Scenario`` and returns the
deterministic trace (the R760Thermal pattern). This is deliberately the
smallest app in the physics suite — spec file 10 calls the display "a
small module, not a full sim" — so the model surface is one panel, one
question: where do a monitor's watts and its lifetime carbon actually go?
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, model_serializer

from twinkit.models import CamelModel, camel


# --- Constants (served to the UI so there is no second copy) -------------

class Constant(CamelModel):
    value: float
    unit: str
    source: str
    estimated: bool
    blurb: str


# --- Configuration ---------------------------------------------------------

PanelModel = Literal["edge-27", "miniled-32", "ipsblack-40", "ipsblack-27als",
                     "ipsblack-27qhd", "va-34c"]
ContentProfile = Literal["dark", "mixed", "bright", "hdr"]
AlsRange = Literal["low", "mid", "high"]
# "usba-bc" and "usba" (DCI-312): the S3425DW's two USB-A ports, one with
# Battery Charging 1.2.
DownstreamPort = Literal["tb4", "usbc1", "usbc2", "usba-bc", "usba"]

# Fields added after the first two classes (DCI-062, DCI-132) default to
# None and are left off the wire while None, so every scenario, preset and
# trace that does not use them serializes byte for byte as before.
# A serializer does it, not Field(exclude_if=...): the pydantic that ships
# with Pyodide has no exclude_if, so the hosted page served them as null.
_ABSENT = {"default": None}


class _OmitsAbsent(CamelModel):
    """Leaves every field that defaults to None off the wire while it is None."""

    @model_serializer(mode="wrap")
    def _omit_absent(self, handler):
        data = handler(self)
        for name, field in type(self).model_fields.items():
            if field.default is None and getattr(self, name) is None:
                data.pop(name, None)
                data.pop(field.alias, None)
        return data


class DisplayConfig(_OmitsAbsent):
    model: PanelModel = "edge-27"
    brightness_pct: int = Field(75, ge=0, le=100)
    content: ContentProfile = "mixed"
    # Only meaningful on the mini-LED panel; the edge-lit panel has one
    # global backlight and nothing to dim locally.
    local_dimming: bool = True
    # USB-C power delivery to a docked laptop, W. Pass-through, not panel
    # heat — but it rides the same wall cord, which is the teaching point.
    # The schema allows the largest class's rating (140 W, USB PD EPR);
    # validation refuses more than the selected class's own port rating and
    # the engine negotiates down to it.
    hub_laptop_w: int = Field(0, ge=0, le=140)
    # DCI-062: loads on the monitor's own downstream ports, W per port.
    # Each is clamped to its port's rating; a class without the port
    # delivers nothing on it (and validation says so).
    downstream_w: dict[DownstreamPort, Annotated[float, Field(ge=0, le=100)]] | None = Field(**_ABSENT)
    # DCI-132: the room's light and the ambient light sensor. Only classes
    # whose Dell page lists an ambient light sensor follow it.
    ambient_lux: float | None = Field(ge=0, le=100000, **_ABSENT)
    auto_brightness: bool | None = Field(**_ABSENT)
    als_range: AlsRange | None = Field(**_ABSENT)
    # DCI-312: how far the viewer's eyes are from the centre of the screen,
    # cm, on the screen's axis. Absent, the trace carries no viewing fields.
    # Only a class with a listed curvature and contrast answers it.
    seat_cm: float | None = Field(ge=30, le=200, **_ABSENT)


class Lifecycle(CamelModel):
    """The use-phase assumptions the carbon arithmetic integrates over."""

    hours_per_day: float = Field(8, ge=0, le=24)
    days_per_year: int = Field(230, ge=1, le=366)
    service_years: float = Field(6, ge=1, le=12)
    grid_kgco2_per_kwh: float = Field(0.4, ge=0.0, le=1.5)


EventAction = Literal[
    "set-brightness",   # value = %
    "set-content",      # content = profile
    "set-dimming",      # value = 0/1
    "hub-plug",         # value = W drawn by the laptop
    "hub-unplug",
    "standby",          # display sleeps
    "wake",
    "set-ambient",          # value = lux in the room (DCI-132)
    "set-auto-brightness",  # value = 0/1 (DCI-132)
    "set-seat",             # value = cm from the screen's centre (DCI-312)
]


class SimEvent(CamelModel):
    at_s: int = Field(ge=0)
    action: EventAction
    value: float | None = None
    content: ContentProfile | None = None


class Scenario(CamelModel):
    config: DisplayConfig = DisplayConfig()
    lifecycle: Lifecycle = Lifecycle()
    duration_s: int = Field(300, ge=10, le=3600)
    events: list[SimEvent] = Field(default_factory=list)


# --- Validation ------------------------------------------------------------

RuleLevel = Literal["ok", "warning", "error"]


class Validation(CamelModel):
    rule_id: str
    level: RuleLevel
    message: str
    source: str


# --- Simulation output ------------------------------------------------------

class SimState(_OmitsAbsent):
    """One sim tick. The power identity asserted every tick in the tests:
    electronics + backlight + hub_out + downstream + hub_loss == dc,
    ac == dc / η (downstream is 0 when absent)."""

    t: int
    on: bool
    brightness_pct: int
    content: ContentProfile
    # Component powers (W).
    electronics_w: float
    backlight_w: float
    hub_out_w: float     # delivered to the laptop — leaves over the cable
    hub_loss_w: float    # conversion loss of that delivery — stays as heat
    dc_power_w: float
    ac_power_w: float
    heat_w: float        # dc − hub_out: what actually warms the room
    # Backlight state the renderer paints.
    lit_fraction: float  # share of the backlight actually driven, 0–1
    zones_lit: int       # mini-LED zones above threshold (0 on edge-lit)
    # Running energy for this trace, Wh at the wall.
    cumulative_wh: float
    # Present only when the scenario uses them (left off the wire otherwise).
    downstream_w: float | None = Field(**_ABSENT)   # DCI-062: leaves over cables
    ambient_lux: float | None = Field(**_ABSENT)    # DCI-132: the room
    auto_brightness_pct: float | None = Field(**_ABSENT)  # sensor-set drive
    # TI-032: only when HDR is held below the class's peak.
    peak_nits: float | None = Field(**_ABSENT)   # cd/m2 achieved
    limited: bool | None = Field(**_ABSENT)
    # DCI-397: what the viewer sees, on a class with a listed native contrast.
    # Luminances in cd/m2; the contrasts are white over black, as N in "N:1".
    white_nits: float | None = Field(**_ABSENT)      # the panel's white
    reflected_nits: float | None = Field(**_ABSENT)  # the room, on every pixel
    black_nits: float | None = Field(**_ABSENT)      # panel black + reflected
    contrast_seen: float | None = Field(**_ABSENT)
    # The same at the two ends of the reflectance band (an estimate).
    contrast_seen_low: float | None = Field(**_ABSENT)    # most reflective
    contrast_seen_high: float | None = Field(**_ABSENT)   # least reflective
    # An ordinary IPS panel (an estimate) at the same white in the same room.
    contrast_ordinary_ips: float | None = Field(**_ABSENT)
    # DCI-312: only when the scenario names a seat, on a class with a listed
    # curvature. Angles are degrees off the screen's normal at its left or
    # right edge; contrasts are dark-room figures from the angle law (an
    # estimate); the share is the part of the width at 1,500:1 or better.
    # ``flat_*`` is a flat panel of the same width from the same seat.
    seat_cm: float | None = Field(**_ABSENT)
    edge_angle_deg: float | None = Field(**_ABSENT)
    edge_contrast: float | None = Field(**_ABSENT)
    share_above_1500: float | None = camel("shareAbove1500", **_ABSENT)
    flat_edge_angle_deg: float | None = Field(**_ABSENT)
    flat_edge_contrast: float | None = Field(**_ABSENT)
    flat_share_above_1500: float | None = camel("flatShareAbove1500", **_ABSENT)


# --- Where you sit (DCI-312) --------------------------------------------------

class ViewingRow(CamelModel):
    seat_cm: float
    flat_angle_deg: float
    curved_angle_deg: float
    vertical_angle_deg: float
    flat_contrast: float
    curved_contrast: float
    other_flat_contrast: float
    other_curved_contrast: float
    flat_share: float
    curved_share: float


class ViewingProfile(CamelModel):
    seat_cm: float
    curved: list[int]
    flat: list[int]


class ViewingResponse(CamelModel):
    estimated: bool
    equation: str
    note: str
    model: PanelModel
    product: str
    width_mm: float
    height_mm: float
    radius_mm: float
    half_angle_deg: float
    sagitta_mm: float
    native_contrast: float
    phi_half_deg: float
    other_contrast: float
    other_phi_half_deg: float
    threshold: float
    columns: int
    table: list[ViewingRow]
    profiles: list[ViewingProfile]


class NameplateCheck(CamelModel):
    """Every port at its rating, HDR, speakers at rated output: the worst
    case the twin can build, against Dell's maximum."""

    model: PanelModel
    ports_w: float
    speakers_w: float
    backlight_w: float
    electronics_w: float
    dc_w: float
    ac_w: float
    max_ac_w: float
    within: bool


# --- Contrast in a lit room (DCI-397) -----------------------------------------

class ContrastRow(CamelModel):
    lux: float
    reflected_nits: float
    black_nits: float
    contrast: float
    ordinary: float
    advantage: float
    contrast_low_reflectance: float
    contrast_high_reflectance: float


class ContrastClass(CamelModel):
    model: PanelModel
    white_nits: float
    native_contrast: float
    half_advantage_lux: float
    half_advantage_lux_low_reflectance: float
    half_advantage_lux_high_reflectance: float
    table: list[ContrastRow]
    curve: list[ContrastRow]


class ContrastResponse(CamelModel):
    estimated: bool
    equation: str
    note: str
    reflectance: float
    reflectance_low: float
    reflectance_high: float
    ordinary_contrast: float
    classes: list[ContrastClass]


# --- HDR window curve (TI-032) ----------------------------------------------

class HdrWindowPoint(CamelModel):
    lit_pct: int
    nits: float
    backlight_w: float
    limited: bool


class HdrWindowClass(_OmitsAbsent):
    model: PanelModel
    peak_nits: float
    ceiling_w: float
    dimming_on: list[HdrWindowPoint]
    # The mini-LED class only: an edge strip has nothing to switch off.
    dimming_off: list[HdrWindowPoint] | None = Field(**_ABSENT)


class HdrWindow(CamelModel):
    estimated: bool
    note: str
    classes: list[HdrWindowClass]


class LogEntry(CamelModel):
    t: int
    severity: Literal["info", "warning", "critical"]
    message: str


class CarbonBreakdown(CamelModel):
    """Lifetime carbon, closed by construction and asserted in tests:
    embodied + use == lifetime, and the shares sum to 100."""

    embodied_kg: float       # manufacturing + transport + end-of-life
    use_kg: float            # computed from this scenario's lifecycle
    lifetime_kg: float
    embodied_pct: float
    use_pct: float
    annual_kwh: float
    avg_on_power_w: float


class Summary(CamelModel):
    peak_ac_w: float
    steady_ac_w: float
    standby_w: float
    carbon: CarbonBreakdown


class SimResponse(CamelModel):
    validations: list[Validation]
    trace: list[SimState]
    log: list[LogEntry]
    summary: Summary


# --- Panel map (the "anatomy" — a front view plus the electronics shelf) ---

RegionKind = Literal["panel", "backlight", "electronics", "hub", "power", "chassis"]


class PanelRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str


class PanelMap(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[PanelRegion]
    overview: str
    sources: list[dict[str, str]] = Field(default_factory=list)


# --- Presets & teaching layer ----------------------------------------------

class ModelPreset(CamelModel):
    id: str
    name: str
    blurb: str
    config: DisplayConfig


class GuidedScenario(CamelModel):
    id: str
    title: str
    narration: list[str]
    question: str
    scenario: Scenario


class Explain(CamelModel):
    id: str
    title: str
    equation: str
    inputs: list[str]
    explanation: str


# --- GET /api/response (DCI-313, app/response.py) --------------------------

class ResponseCell(CamelModel):
    """One grey-to-grey step in one overdrive setting, on the director
    model's estimated VA cell. ``ms`` is the 10 to 90 % time; the percentages
    are of the step."""

    start: int
    end: int
    volts: float
    ms: float | None
    overshoot_percent: float
    # Of the step still to go when the first 120 Hz frame ends.
    residual_percent: float


class ResponseMode(CamelModel):
    key: Literal["normal", "fast", "extreme"]
    label: str
    # Dell's figure for the setting, as Dell words it.
    dell_ms: float
    dell_words: str
    # Estimate: the fraction of the one-frame boost the setting applies.
    strength: float
    fastest_ms: float
    median_ms: float
    slowest_ms: float
    # Steps on target (within 0.5 % of the step) when the first frame ends.
    landed: int
    # Dell's one number against the model's spread, worded for the panel.
    summary: str
    # The table as the panel prints it: rows by start grey, columns by end
    # grey, each cell [time, share left after the first frame], "" for none.
    rows: list[list[list[str]]]
    cells: list[ResponseCell]


class ResponseMatrix(CamelModel):
    """``GET /api/response``: the va-34c class's grey-to-grey matrix in the
    three response settings Dell lists. Estimates throughout."""

    estimated: bool
    model: PanelModel
    title: str
    note: str
    limits: str
    frame_hz: int
    levels: list[int]
    level_percent_of_white: list[float]
    modes: list[ResponseMode]
    caption: str
    dell_source: str
    sources: list[dict[str, str]]
