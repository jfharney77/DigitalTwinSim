"""Data models for the Dell XPS 14 (2026) digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, packageWatts, pCoresAwake,
batteryWhRemaining, ...), so the React frontend can consume responses
directly.

Alias gotcha (see CLAUDE.md): ``p_cores_awake`` camelizes to ``pCoresAwake``,
``e_cores_awake`` to ``eCoresAwake`` and ``lp_cores_awake`` to
``lpCoresAwake`` — all of which match ``frontend/src/types.ts``, but they are
pinned with explicit aliases anyway so a change to the alias generator cannot
silently rename the hero counter. ``battery_wh_remaining`` camelizes to
``batteryWhRemaining`` (checked by hand).

The subject is a laptop's *day*, not a power-on: the XPS 14 on Intel Core
Ultra Series 3 ("Panther Lake"), whose compute tile carries a low-power
island of four LP E-cores that sits off the ring bus. Light work runs there
while the P-cores, the E-cores, the ring and the L3 stay power-gated; the big
cores wake only for a burst. The hero counter ``pCoresAwake`` exists to be
zero in every light phase.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_serializer

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "pcore",    # Cougar Cove performance cores — the big cores
    "ecore",    # Darkmont E-core clusters on the ring
    "ring",     # the ring bus + shared L3 that the P/E cores sit on
    "lpcore",   # the low-power island: four Darkmont LP E-cores, off the ring
    "cache",    # the memory-side cache every block (island included) can use
    "npu",      # NPU 5, 50 TOPS (Intel)
    "media",    # media, display and image (camera) engines
    "gpu",      # the Arc (Xe3) graphics tile
    "io",       # the platform controller tile: Wi-Fi, Thunderbolt, PCIe
    "memory",   # LPDDR5X on the board beside the package
    "display",  # the panel: FHD+ LCD or 2.8K tandem OLED
    "battery",  # 70 Wh, 3-cell (Dell)
    "power",    # embedded controller + voltage regulators
    "cooling",  # the fans
]

# The day, in order. Phases never regress: lid opens, the machine boots, it
# idles on the island, carries a video call on the island + NPU, bursts on
# the big cores, settles back onto the island, and goes into Modern Standby.
DayPhase = Literal[
    "lid",      # lid opens; the embedded controller brings up the SoC rails
    "boot",     # firmware + Windows sign-in: a burst, every cluster awake
    "idle",     # desktop idle on the low-power island; big cores gated
    "call",     # video call: island + NPU effects + camera/media engines
    "burst",    # compile: P-cores wake at PL2, then fade to base power
    "settle",   # streaming playback, back on the island
    "standby",  # Modern Standby overnight: screen off, Wi-Fi alive
]

# Which cluster carries the foreground work at a step.
Cluster = Literal["none", "lp-island", "e-cores", "p-cores"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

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
    # Which silicon tile (or "board") the region belongs to. The renderer
    # outlines each tile from this field, so the tile boundaries are data.
    tile: str = "board"
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class LaptopAnatomy(CamelModel):
    """The board and SoC map, annotated. ``width``/``height`` set the viewBox."""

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


class DayState(CamelModel):
    """One interval of the laptop's day; pure data the renderer consumes.

    Each state describes a stretch of time ``duration_seconds`` long that
    starts at ``elapsed_seconds``, drawing ``package_watts`` +
    ``platform_watts`` from the battery the whole time.
    ``battery_wh_remaining`` is the charge left at the *end* of the stretch.
    """

    step: int
    phase: DayPhase
    label: str
    description: str
    # Region ids on the board map lit at this step.
    active_regions: list[str]
    # Awake core counts per cluster. P-cores: 0 in every light phase.
    p_cores_awake: int = camel("pCoresAwake", ge=0, le=4)
    e_cores_awake: int = camel("eCoresAwake", ge=0, le=8)
    lp_cores_awake: int = camel("lpCoresAwake", ge=0, le=4)
    # The cluster carrying the foreground work.
    foreground_cluster: Cluster
    # SoC package power, and everything else (panel, memory, Wi-Fi, SSD,
    # fans, regulator losses). Illustrative.
    package_watts: float
    platform_watts: float
    # package + platform: what the battery sees.
    system_watts: float
    # Charge left when this stretch ends (70 Wh pack, Dell figure).
    battery_wh_remaining: float
    # Runtime at this draw: battery_wh_remaining / system_watts.
    hours_remaining: float
    # When the stretch starts, and how long it lasts (illustrative).
    elapsed_seconds: int
    duration_seconds: int = Field(gt=0)
    # UI dwell ticks; the honest cost of the day (the PL2 burst) gets most.
    cycle_cost: int = 1
    # Set only on the hot-bag night's stretches, and left off the wire
    # otherwise: the stated share of the night spent in deep idle.
    deep_idle_share_pct: int | None = None

    @model_serializer(mode="wrap")
    def _omit_unset(self, handler):
        data = handler(self)
        if self.deep_idle_share_pct is None:
            data.pop("deep_idle_share_pct", None)
            data.pop("deepIdleSharePct", None)
        return data


# --- the hot-bag night (TI-027) -----------------------------------------------

class NightPoint(CamelModel):
    t_hours: float
    wh: float


class NightLine(CamelModel):
    """The pack through one night, from ``night.run_night``."""

    id: str
    label: str
    note: str = ""
    points: list[NightPoint]
    wh_left: float
    wh_spent: float
    # Set when the night ends early: the guard fired, or the pack emptied.
    stopped_after_seconds: int | None = None
    stopped_because: Literal["flat", "hibernate"] | None = None


class NightSource(CamelModel):
    label: str
    url: str


class NightSummary(CamelModel):
    scenario: str
    title: str
    summary: str
    deep_idle_share_pct: int
    night_seconds: int
    awake_watts: float
    drips_watts: float
    wh_at_lid_close: float
    # The awake share that empties the pack by morning; null if none does.
    breakeven_awake_share_pct: float | None
    guard_budget_wh: float
    guard_budget_percent: int
    lines: list[NightLine]
    this_night: NightLine
    counterfactuals: list[NightLine]
    assumptions: list[str]
    sources: list[NightSource]


class ScenarioInfo(CamelModel):
    id: str
    title: str
    summary: str


class DayResponse(CamelModel):
    trace: list[DayState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Additive; the trace is unchanged.
    viz: Viz | None = None
    battery_wh_full: float
    light_package_ceiling_watts: float
    intro_title: str = ""
    intro: str = ""
    # Present only when a scenario is asked for.
    night: NightSummary | None = None

    @model_serializer(mode="wrap")
    def _omit_night(self, handler):
        data = handler(self)
        if self.night is None:
            data.pop("night", None)
        return data


class EstimateColumn(CamelModel):
    """One averaging time's answer at the end of a stretch (DCI-375)."""

    tau_minutes: int
    # The averaged draw, and the charge left divided by it. ``hours`` is
    # null when nothing is drawn.
    draw_watts: float
    hours: float | None = None


class EstimateRow(CamelModel):
    step: int
    phase: DayPhase
    label: str
    system_watts: float
    duration_seconds: int
    battery_wh_remaining: float
    columns: list[EstimateColumn]


class EstimateResponse(CamelModel):
    """Time remaining two ways across the day. All estimates."""

    machine: str
    battery_wh_full: float
    # The averaging time shown as "typical", and every column's.
    typical_tau_minutes: int
    taus_minutes: list[int]
    rows: list[EstimateRow]
    # The standby stretch as days at its own draw; null when the day asked
    # for has no single standby stretch.
    standby_days: float | None = None
    # Hours of runtime at the playback draw that the compile burst spent.
    burst_cost_hours: float | None = None
    basis: str = "estimate"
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


# --- the second machine and the claim ledger (DCI-182) -----------------------

class MachineFact(CamelModel):
    """One figure about a laptop and the document it was read from."""

    label: str
    value: str
    source: SourceLink


class MachinePorts(CamelModel):
    processor: str
    ports: str
    source: SourceLink


class MachineInfo(CamelModel):
    id: str
    name: str
    model: str
    battery_wh: float
    claim_hours: float
    # battery_wh / claim_hours: the average draw the claim implies.
    claim_watts: float
    p_cores: int = camel("pCores")
    e_cores: int = camel("eCores")
    lp_cores: int = camel("lpCores")
    facts: list[MachineFact]
    ports: list[MachinePorts]
    # Board-map region ids this machine's chip does not have (or none was
    # read for); the renderer fades them.
    absent_regions: list[str] = Field(default_factory=list)
    # Board-map labels that differ from the XPS 14 drawing, by region id.
    region_labels: dict[str, str] = Field(default_factory=dict)


class ClaimMachine(CamelModel):
    id: str
    name: str
    battery_wh: float
    claim_hours: float
    claim_nits: int
    draw_watts: float
    conditions: str
    source: SourceLink


class ClaimLedgerRow(CamelModel):
    id: str
    label: str
    watts: float
    # "arithmetic" (Dell's figures only), "estimate" or "unexplained".
    basis: Literal["arithmetic", "estimate", "unexplained"]
    note: str


class ProcessorFacts(CamelModel):
    name: str
    cores: str
    power: str
    other: str
    source: SourceLink


class ClaimsResponse(CamelModel):
    machines: list[ClaimMachine]
    gap_watts: float
    draw_ratio: float
    xps13_hours_at_xps14_draw: float = camel("xps13HoursAtXps14Draw")
    xps14_hours_at_xps13_draw: float = camel("xps14HoursAtXps13Draw")
    rows: list[ClaimLedgerRow]
    panel_coefficient_note: str
    conflicts: list[str]
    processors: list[ProcessorFacts]
