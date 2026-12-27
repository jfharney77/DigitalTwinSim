"""Data models for the Alienware Pro Wireless Gaming Mouse twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, rateHz, waitMs, ...), so the React
frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): every field whose camelCase could be guessed
two ways carries an explicit ``camel(...)`` alias, so a change to the alias
generator cannot silently rename it. Checked against
``frontend/src/types.ts`` by ``tools/check_wire_keys.py``.

The subject is one button press on one mouse at one report rate, followed
from the finger to the computer's USB port. Two waits run through every
state and are never allowed to trade places: the average wait for the next
report (half the interval) and the worst one (the whole interval).
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "input",     # the optical switch under the button
    "sensor",    # the optical sensor that counts motion
    "soc",       # the mouse's controller
    "radio",     # the 2.4 GHz radio in the mouse
    "battery",   # the lithium-ion polymer cell
    "dcin",      # the mouse's USB-C port: charging, and the wired mode
    "timing",    # one report interval, drawn to scale
    "wireless",  # the USB-C dongle
    "cable",     # the 2 m cable
    "host",      # the computer's USB port
]

# The press's journey, in order. Phases never regress. ``dongle`` is the
# wireless hop and ``cable`` the wired one; a trace has one of them.
ClickPhase = Literal[
    "idle",     # the mouse reporting, nothing pressed
    "press",    # the finger lands, at a moment the report clock knows nothing of
    "switch",   # the optical switch changes state and the controller sees it
    "sample",   # the motion counted since the last report
    "report",   # the wait for the next report
    "dongle",   # the report crosses 2.4 GHz to the dongle
    "cable",    # or runs down the cable
    "host",     # the computer has it
]

#: How the report reaches the computer.
LinkMode = Literal["wireless", "wired"]

#: Whose figure a run time is.
RuntimeSource = Literal["dell", "estimate"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class MouseRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Which part of the picture the region belongs to: "mouse", "desk" or
    # "computer". The renderer outlines the mouse from this field.
    zone: str = "mouse"
    photo: Photo | None = None


class MapLink(CamelModel):
    """One drawn connection between two regions, by region id."""

    a: str
    b: str
    kind: Literal["signal", "radio", "usb", "power", "charge"]


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class MouseAnatomy(CamelModel):
    """The map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[MouseRegion]
    links: list[MapLink] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class ClickState(CamelModel):
    """One moment of the press's journey; pure data the renderer consumes."""

    step: int
    phase: ClickPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]
    # The regions the press is moving through at this step. A subset of
    # active_regions.
    flow_regions: list[str] = camel("flowRegions", default_factory=list)

    link: LinkMode
    rate_hz: int = camel("rateHz", gt=0)
    # True when Dell's page lists this rate; False for the three the twin
    # adds to draw the line.
    rate_on_dells_page: bool = camel("rateOnDellsPage")
    # True when Dell offers this rate without the cable.
    wireless_offered: bool = camel("wirelessOffered")

    # The report clock. wait_ms is the average wait for the next report and
    # is exactly half of interval_ms; worst_wait_ms is the whole interval.
    interval_ms: float = camel("intervalMs", gt=0)
    wait_ms: float = camel("waitMs", gt=0)
    worst_wait_ms: float = camel("worstWaitMs", gt=0)
    # What Dell's page calls the response time at this rate, or None where
    # the page gives none.
    dell_response_ms: float | None = camel("dellResponseMs", default=None)
    # Average wait saved against 1 kHz; negative below it.
    wait_saved_ms: float = camel("waitSavedMs")

    # The drain, in units of the drain at 1 kHz:
    #   drain_relative == fixed_drain + report_drain
    drain_relative: float = camel("drainRelative", gt=0)
    fixed_drain: float = camel("fixedDrain", ge=0)
    report_drain: float = camel("reportDrain", ge=0)
    # Drain the line cannot place. It exists to be 0.
    drain_unplaced: float = camel("drainUnplaced")
    # Hours on a full cell at this rate: Dell's at 1 and 4 kHz, the line
    # elsewhere. At 8 kHz it is what the line gives for a mode Dell does
    # not offer.
    runtime_h: float = camel("runtimeH", gt=0)
    runtime_source: RuntimeSource = camel("runtimeSource")
    # Run time given up against 1 kHz; negative below it.
    hours_given_up: float = camel("hoursGivenUp")
    # The hero counter: average wait saved per hour of run time given up,
    # against 1 kHz. 0 at 1 kHz, where nothing is traded.
    ms_bought_per_hour_of_battery: float = camel("msBoughtPerHourOfBattery", ge=0)

    # The report's width, at the hand speed and resolution the trace runs at.
    dpi: int = Field(gt=0)
    speed_ips: float = camel("speedIps", gt=0)
    counts_per_report: float = camel("countsPerReport", ge=0)
    report_field_max: int = camel("reportFieldMax", gt=0)
    clips: bool

    # The press's age on the twin's clock: 0 until the report step, then the
    # average wait. No time is added for the switch, the radio or the USB
    # port, because Dell publishes none.
    click_age_ms: float = camel("clickAgeMs", ge=0)
    # UI dwell ticks; the beat that carries the idea gets the most.
    cycle_cost: int = 1


class RateRow(CamelModel):
    """One report rate, on the line through Dell's two run times."""

    rate_hz: int = camel("rateHz")
    # The scenario id that plays this rate, or None for the default trace.
    scenario: str | None = None
    link: LinkMode
    on_dells_page: bool = camel("onDellsPage")
    wireless_offered: bool = camel("wirelessOffered")
    interval_ms: float = camel("intervalMs")
    wait_ms: float = camel("waitMs")
    dell_response_ms: float | None = camel("dellResponseMs", default=None)
    drain_relative: float = camel("drainRelative")
    runtime_h: float = camel("runtimeH")
    runtime_source: RuntimeSource = camel("runtimeSource")
    wait_saved_ms: float = camel("waitSavedMs")
    hours_given_up: float = camel("hoursGivenUp")
    ms_bought_per_hour_of_battery: float = camel("msBoughtPerHourOfBattery")
    # Counts per report at Dell's top speed and resolution.
    counts_per_report_at_max: float = camel("countsPerReportAtMax")
    clips_at_max: bool = camel("clipsAtMax")


class MotionCell(CamelModel):
    """One hand speed at one resolution: can a report at each rate hold it?"""

    dpi: int
    speed_ips: float = camel("speedIps")
    counts_per_second: float = camel("countsPerSecond")
    # The rate below which a 16-bit report cannot hold this motion.
    min_rate_hz: float = camel("minRateHz")
    # Counts per report at each of the twin's rates, in RateRow order.
    counts_per_report: list[float] = camel("countsPerReport")
    clips: list[bool]


class MouseFigures(CamelModel):
    """The line and the report format the trace runs on."""

    runtime_ratio: float = camel("runtimeRatio")
    fixed_share: float = camel("fixedShare")
    report_share: float = camel("reportShare")
    # a / b: the fixed draw as the report rate that would cost the same.
    fixed_as_rate_hz: float = camel("fixedAsRateHz")
    report_bits: int = camel("reportBits")
    report_field_max: int = camel("reportFieldMax")
    max_dpi: int = camel("maxDpi")
    max_speed_ips: float = camel("maxSpeedIps")
    min_rate_no_clip_hz: float = camel("minRateNoClipHz")
    reflex_saved_ms: float = camel("reflexSavedMs")


class ClickResponse(CamelModel):
    # None for the default trace (4 kHz wireless); a scenario id otherwise.
    scenario: str | None = None
    trace: list[ClickState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    figures: MouseFigures
    rates: list[RateRow]
    motion: list[MotionCell]
    intro_title: str = ""
    intro: str = ""
    estimate_note: str = camel("estimateNote", default="")
    width_note: str = camel("widthNote", default="")


class ScenarioInfo(CamelModel):
    """One report rate that can be played instead of the default."""

    id: str
    title: str
    summary: str
    rate_hz: int = camel("rateHz")
    link: LinkMode
    on_dells_page: bool = camel("onDellsPage")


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


# The figures page (``app/claims.py``): Dell's sentences and what each one
# implies. Separate from the trace.


class DellFactRow(CamelModel):
    id: str
    label: str
    text: str


class CapacityRow(CamelModel):
    """What the fast-charge sentence allows the cell to be."""

    id: str
    label: str
    # Share of Dell's 1.50 W taken to reach the cell.
    eta: float
    estimated: bool
    charge_wh: float = camel("chargeWh")
    draw_1khz_mw: float = camel("draw1khzMw")
    capacity_wh: float = camel("capacityWh")
    capacity_mah: float = camel("capacityMah")
    fixed_mw: float = camel("fixedMw")
    per_report_uj: float = camel("perReportUj")


class ConstantRow(CamelModel):
    id: str
    label: str
    value: str
    estimated: bool
    # Whose figure it is: Dell's page, a definition, the twin's estimate,
    # or another twin's illustrative figure.
    origin: Literal["dell", "definition", "estimate", "twin"]
    reason: str


class ClaimsResponse(CamelModel):
    title: str
    intro: str
    facts: list[DellFactRow]
    rates: list[RateRow]
    figures: MouseFigures
    line_note: str = camel("lineNote")
    response_note: str = camel("responseNote")
    wired_note: str = camel("wiredNote")
    capacity: list[CapacityRow]
    capacity_note: str = camel("capacityNote")
    motion: list[MotionCell]
    width_note: str = camel("widthNote")
    reflex_share: float = camel("reflexShare")
    reflex_note: str = camel("reflexNote")
    not_stated: list[str] = camel("notStated")
    constants: list[ConstantRow]
    source_label: str = camel("sourceLabel")
    source_url: str = camel("sourceUrl")
    read_on: str = camel("readOn")
