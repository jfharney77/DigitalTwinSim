"""Data models for the PowerEdge XR9700 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, insideWatts, shellWatts,
warmingWatts, ventedWatts, outsideAirThroughEnclosureCfm, ...), so the React
frontend can consume responses directly. None of the fields here camelize
ambiguously (no embedded numbers or acronyms), so no explicit aliases are
needed. If you add one that does, pin it with ``Field(alias=...)`` and check
frontend/src/types.ts by hand (see CLAUDE.md).

The subject is Dell's outdoor server for the cell site: a 15-litre, IP66,
fully enclosed box with a closed coolant loop inside it (announced February
25, 2026; Dell said globally available in the second half of 2026). Its one
idea is a seal. No outside air ever passes through the enclosure, so the
trace carries ``outside_air_through_enclosure_cfm``, which exists to be
zero, and a heat ledger with one exit: once the loop is running,
``shell_watts == inside_watts`` exactly. The honest cost is that the only
heat sink left is the weather itself, so the hottest rated afternoon is the
step with the least margin.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_serializer

from twinkit.models import CamelModel
from twinkit.flow import FlowPath
from twinkit.viz import Viz

RegionKind = Literal[
    "enclosure",   # the sealed IP66 shell: everything electronic is inside it
    "soc",         # the Intel Xeon 6 SoC with vRAN Boost
    "memory",      # DDR5 memory
    "network",     # fronthaul and backhaul Ethernet
    "storage",     # boot and data flash
    "power",       # power conversion from the site feed
    "management",  # iDRAC, the always-on management controller
    "heater",      # the heater module for cold starts
    "coldplate",   # the cold plate the hot parts are bonded to
    "pump",        # the pump that moves the coolant round the closed loop
    "exchanger",   # the outer heat exchanger: the only place heat leaves
    "ambient",     # outside air and sun: the only heat sink there is
    "seal",        # sealed cable entries, the only things that cross the wall
    "mount",       # the pole or wall bracket
]

# Heat-producing kinds: everything that turns electricity into heat inside
# the box. Every region of these kinds must lie inside the enclosure
# (tests/test_anatomy.py); the engine's heat ledger routes by that fact.
HEAT_KINDS: frozenset[str] = frozenset(
    {"soc", "memory", "network", "storage", "power", "management", "heater", "pump"}
)

# Phases, in order. The first four are a cold-morning commissioning; the
# trace then skips ahead to a mild day and to the hottest rated afternoon.
PowerOnPhase = Literal[
    "off",      # mounted, sealed, dark, cold-soaked
    "standby",  # site power arrives; the management controller wakes alone
    "preheat",  # the heater warms the board; the pump stays off
    "boot",     # the pump starts and the Xeon 6 SoC boots
    "onair",    # Cloud RAN software is up and the sectors are on air
    "load",     # a mild day: radio traffic plus edge AI inference
    "hotday",   # the hottest rated afternoon, in full sun: the long stage
    "evening",  # the sun goes down and the margin comes back
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class BoxRegion(CamelModel):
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


class BoxAnatomy(CamelModel):
    """The sealed box in cross-section. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[BoxRegion]
    # Where coolant, power or data travels on the map, and which trace
    # field says how much (twinkit.flow). Optional: empty draws the map
    # exactly as before.
    flow_paths: list[FlowPath] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PowerOnState(CamelModel):
    """One step of the box's life; pure data the renderer consumes."""

    step: int
    phase: PowerOnPhase
    label: str
    description: str
    # Region ids in the anatomy lit up at this step.
    active_regions: list[str]
    # Outside air temperature, °C. Dell rates the box from -40 to 46.
    ambient_c: float
    # True while the sun is on the shell (adds an illustrative solar rise).
    sun_on_shell: bool = False
    # Electrical power turned into heat inside the enclosure (illustrative).
    inside_watts: int = Field(ge=0)
    # Heat rejected to outside air at the outer heat exchanger.
    shell_watts: int = Field(ge=0)
    # Heat still soaking into cold metal: nonzero only before the pump runs.
    warming_watts: int = Field(ge=0)
    # Heat carried out by outside air passing through the box. Zero, always.
    vented_watts: int = Field(ge=0)
    # Outside air passing through the enclosure, cubic feet per minute. The
    # hero counter: it exists to be zero, because the box has no opening.
    outside_air_through_enclosure_cfm: float = Field(ge=0)
    # Heater module draw, W: nonzero only in the cold-start preheat.
    heater_watts: int = Field(ge=0)
    # Pump speed as a percentage of full flow (the twin's control model).
    pump_percent: int = Field(ge=0, le=100)
    # What the loop rejects heat to, °C: outside air plus the sun's rise
    # (DCI-236). With the pump off, the one temperature of the cold lump.
    sink_c: float
    # Coolant temperature in the loop, °C.
    coolant_c: float
    # Temperature of the SoC, °C.
    silicon_c: float
    # The silicon temperature the model treats as the limit, °C (illustrative).
    limit_c: float
    # Illustrative silicon limit minus silicon temperature, °C. The honest
    # cost of the seal: smallest on the hottest rated afternoon.
    headroom_c: float
    # 5G sectors this server is carrying: 0, then up to 15 (Dell's figure).
    sectors_on_air: int = Field(ge=0, le=15)
    # Illustrative seconds since site power was applied. The trace skips
    # ahead between the cold commissioning and the later days.
    elapsed_seconds: int
    # Seconds to the limit if the pump stopped now, [plate only, whole warmed
    # mass] (DCI-240, app/ridethrough.py; two assumed heat capacities).
    # Left off the wire while the pump is off.
    pump_stop_seconds: tuple[float, float] | None = None
    # UI dwell ticks; the long stage (the hot afternoon) gets the most.
    cycle_cost: int = 1
    # The shell balance behind a sunlit step (app/weather.py). Present only
    # while the sun is on the shell; left off the wire everywhere else.
    sun_watts: int | None = None       # sunlight absorbed by the shell, W
    sky_c: float | None = None         # clear-sky radiating temperature
    shell_c: float | None = None       # the shell itself
    wind_ms: float | None = None
    paint: str | None = None           # white | gray | dark
    orientation: str | None = None     # where the broad faces point: ew | ns

    @model_serializer(mode="wrap")
    def _omit_absent_weather(self, handler):
        dumped = handler(self)
        for key in ("sun_watts", "sunWatts", "sky_c", "skyC", "shell_c", "shellC",
                    "wind_ms", "windMs", "paint", "orientation",
                    "pump_stop_seconds", "pumpStopSeconds"):
            if dumped.get(key, 0) is None:
                del dumped[key]
        return dumped


class WeatherHour(CamelModel):
    """One quarter-hour of the design day, pump at full flow."""

    solar_hour: float
    air_c: float
    sun_w: int
    silicon_c: float


class WeatherWind(CamelModel):
    """The day's worst quarter-hour in one wind, with and without the sun."""

    wind: str
    wind_ms: float
    silicon_c: float
    shade_silicon_c: float
    sun_cost_k: float
    hottest_day_c: float


class WeatherResponse(CamelModel):
    """``GET /api/weather``: the hot step replayed for one paint, orientation
    and wind. A clear-sky estimate; no figure in it is Dell's but the rating."""

    paint: str
    absorptance: float
    orientation: str
    wind: str
    wind_ms: float
    state: PowerOnState
    peak_solar_hour: float
    rated_max_c: float
    limit_c: float
    hottest_day_c: float
    # What going from a 1 m/s breeze to still air costs, in shade.
    calm_cost_k: float
    winds: list[WeatherWind]
    day: list[WeatherHour]


class ColdStartPoint(CamelModel):
    """One instant of the preheat with a leak (app/coldstart.py)."""

    seconds: float
    temperature_c: float
    leak_watts: float  # leaving the warmed mass for the shell
    stored_joules: float
    leaked_joules: float
    supplied_joules: float  # heater plus standby


class ColdStartResponse(CamelModel):
    """``GET /api/coldstart``: the preheat with a leak to the shell. Every
    figure in it is this twin's estimate."""

    leak_w_per_k: float
    ambient_c: float
    heater_watts: int
    power_watts: int  # heater plus standby
    threshold_c: float
    heat_capacity_j_per_k: float
    verdict: Literal["lossless", "reaches", "never"]
    preheat_seconds: int | None  # None when the threshold is never reached
    lossless_seconds: int
    limit_leak_w_per_k: float | None  # at and above this it never ends
    settle_c: float | None  # where the curve levels off; None with no leak
    curve: list[ColdStartPoint]
    verdict_text: str
    note: str


class PumpStopMoment(CamelModel):
    """One second of a run with the loop stopped (app/pumpstop.py)."""

    seconds: int
    coolant_c: float
    silicon_c: float
    processor_watts: int
    sectors_on_air: int = Field(ge=0, le=15)
    throttling: bool
    switched_off: bool


class PumpStopRun(CamelModel):
    """One branch (throttle only, or sectors shed) at one end of the bracket."""

    shed: bool
    coolant_j_per_k: float
    limit_seconds: float | None  # None: not reached within the run
    off_seconds: float | None  # None: still running at the end
    points: list[PumpStopMoment]


class PumpStopResponse(CamelModel):
    """``GET /api/pumpstop``: one step replayed with the loop stopped. Every
    time in it rests on two assumed heat capacities; none is Dell's."""

    phase: str
    ambient_c: float
    headroom_c: float
    limit_c: float
    load_watts: int
    shed_at_seconds: int
    shed_to_watts: int
    throttle_only_seconds: tuple[float, float]
    shed_at_once_seconds: tuple[float, float]
    runs: list[PumpStopRun]
    note: str
    verdict: str


class PowerOnResponse(CamelModel):
    trace: list[PowerOnState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The landing page's prose, leveled like every other block of text in
    # the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # What the weather panel says about its own numbers, leveled.
    weather_note: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to outdoor telecom
    # hardware; spell out jargon (RAN, fronthaul, IP66, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Regions this category slots into (ids from anatomy.py).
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
    narrative: list[str]  # paragraphs
    config: list[UseCaseItem]
    outcomes: list[Stat] = Field(default_factory=list)
