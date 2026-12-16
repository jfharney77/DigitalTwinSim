"""Data models for the Dell Pro Rugged 12 Tablet twin.

Same conventions as the other twins: snake_case in Python, camelCase on the
wire. The subject is a field shift on a sealed tablet: every stretch is a
steady state of one lumped shell, and the trace carries the heat ledger
(what goes in, what leaves by convection and by radiation), the screen's
readability, and which limit binds.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "environment",  # outside the tablet: the sun above, the air around
    "shell",        # the sealed outer surface: the sunlit face and the back
    "seal",         # sealed edges, with the ports behind gasketed doors
    "display",      # the 1,200-nit panel and its backlight
    "cpu",          # the Intel Core Ultra processor
    "fan",          # the sealed blower that carries heat to the shell
    "battery",      # a 35.6 Wh pack
    "platform",     # memory, SSD and radios
]

ShiftPhase = Literal[
    "cab",     # in the truck before the walk-out
    "shade",   # outside, in shade
    "sun",     # walked into direct sun on a hot afternoon
    "rain",    # a rain shower: convection up, solar down
    "return",  # back in the truck
]

Policy = Literal["screen-first", "clock-first"]
Limit = Literal["none", "skin", "junction", "battery"]


class Photo(CamelModel):
    url: str
    caption: str
    credit: str


class BoardRegion(CamelModel):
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


class TabletAnatomy(CamelModel):
    """The heat map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[BoardRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class ShiftState(CamelModel):
    """One stretch of the shift, at the steady state it settles to.

    Every stretch lasts at least three shell time constants, so the values
    are the ones the shell reaches by the end of it; ``heat_in_w`` equals
    ``heat_out_w`` to the solver's tolerance.
    """

    step: int
    phase: ShiftPhase
    label: str
    description: str
    active_regions: list[str]
    policy: Policy
    # The stretch's surroundings.
    ambient_c: float
    scene_lux: float
    solar_irradiance_wm2: float
    convection_wm2k: float
    # What the shell must shed, by where it comes from (W).
    solar_w: float
    cpu_w: float
    backlight_w: float
    platform_w: float
    heat_in_w: float
    # How it leaves (W).
    convection_w: float
    radiation_w: float
    heat_out_w: float
    # The shell and the die.
    shell_c: float
    skin_limit_c: float
    junction_c: float
    # The screen.
    nits_wanted: float
    nits_given: float
    acr: float
    readable: bool
    # The processor.
    cpu_wanted_w: float
    cpu_given_up_w: float
    clock_ghz: float
    # What binds, and the battery.
    limit: Limit
    battery_wh_left: float
    energy_wh_total: float
    shell_time_constant_s: float
    elapsed_seconds: int
    duration_seconds: int = Field(gt=0)
    cycle_cost: int = 1


class ScenarioInfo(CamelModel):
    id: str
    title: str
    summary: str


class ShiftResponse(CamelModel):
    trace: list[ShiftState]
    viz: Viz | None = None
    scenario: str = "screen-first"
    skin_limit_c: float
    panel_max_nits: float
    battery_wh_installed: float
    intro_title: str = ""
    intro: str = ""


SunLimit = Literal["none", "skin", "junction", "over-limit"]


class SunReading(CamelModel):
    """The sun stretch settled with the face at one angle to the sun."""

    angle_deg: float
    irradiance_wm2: float
    solar_w: float
    cpu_w: float
    backlight_w: float
    platform_w: float
    heat_in_w: float
    nits_wanted: float
    nits_given: float
    acr: float
    readable: bool
    shell_c: float
    limit: SunLimit
    over_limit: bool


class SunZones(CamelModel):
    """One caption for each state a reading can be in."""

    over: str
    skin: str
    free: str


class SunResponse(CamelModel):
    policy: Policy
    direct_wm2: float
    skin_limit_c: float
    #: Where the skin limit stops binding, and from where the two floors can
    #: hold it. Both are found by bisection; 0 means at every angle.
    release_angle_deg: float | None
    floors_angle_deg: float | None
    #: The angle that puts the trace's 500 W/m² on the face.
    as_held_angle_deg: float | None
    #: The angle asked for, and every whole degree from 0 to 80.
    reading: SunReading
    sweep: list[SunReading]
    summary: str
    zones: SunZones
    note: str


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
