"""Data models for the Dell Pro Dual Monitor Arm (MDA20) twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, monitorsDrifting, poleMomentNm, ...),
so the React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): the hero counter and every field whose
camelCase could be guessed two ways carries an explicit ``camel(...)`` alias,
so a change to the alias generator cannot silently rename it. Checked by hand
against ``frontend/src/types.ts``.

The subject is one fitting session of a two-arm monitor mount. Two things run
through every state. Each arm is a balance: a tension setting cancels one
mass, and a monitor further from it than friction can hold drifts. And the
clamp carries a moment: monitors plus arms, closed as a ledger on every step.
The hero counter ``monitorsDrifting`` exists to be 0 on every settled step.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "desk",     # the desk the arm is clamped to
    "clamp",    # the C-clamp (or grommet) that carries the moment
    "post",     # the base post the two arms turn on
    "arm",      # an arm segment: the rigid lower arm and the sprung upper arm
    "tension",  # the tension adjustment at the upper arm's shoulder
    "spring",   # the counterbalance spring inside the upper arm
    "head",     # the tilt, pan and pivot head
    "plate",    # the Quick Release and VESA plate
    "monitor",  # the load
]

# The session, in order. Phases never regress.
ArmPhase = Literal[
    "clamped",    # the arm on the desk, nothing mounted
    "mount",      # the first monitor goes on with the tension wrong
    "tension",    # the tension is set to the monitor
    "swing",      # the arm is moved to the top and bottom of its travel
    "second",     # the second monitor goes on the other arm
    "reach",      # both arms pulled fully forward
    "swap",       # a monitor at Dell's limit replaces one, tension unchanged
    "retension",  # the tension goes to the top of its range
    "limit",      # both arms at Dell's limit, fully forward
    "refused",    # a monitor outside Dell's size limits is offered
]

Drift = Literal["empty", "holds", "rises", "sinks"]

FigureStatus = Literal["read", "quoted", "estimate"]

Verdict = Literal["fits", "fits-by-one-limit", "unknown", "out"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class ArmRegion(CamelModel):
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


class ArmAnatomy(CamelModel):
    """The map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ArmRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class TorquePoint(CamelModel):
    """One point of the two torque curves across the upper arm's swing."""

    theta_deg: float = camel("thetaDeg")
    weight_nm: float = camel("weightNm", ge=0)
    spring_nm: float = camel("springNm", ge=0)


class ArmLoad(CamelModel):
    """One arm at one moment: what hangs on it and whether it stays."""

    id: Literal["left", "right"]
    label: str
    # What is mounted: a Dell model number, a description, or None.
    monitor: str | None = None
    mass_kg: float = camel("massKg", ge=0)
    # The mass the tension setting cancels, and the setting as 0..1.
    setting_kg: float = camel("settingKg", ge=0)
    setting: float = Field(ge=0, le=1)
    # The spring anchor's offset as a multiple of its shortest, 1 to 4.55.
    anchor_offset: float = camel("anchorOffset", ge=1)
    theta_deg: float = camel("thetaDeg")
    reach_m: float = camel("reachM", ge=0)
    weight_torque_nm: float = camel("weightTorqueNm", ge=0)
    spring_torque_nm: float = camel("springTorqueNm", ge=0)
    # Spring minus weight; positive lifts.
    net_torque_nm: float = camel("netTorqueNm")
    # The mismatch friction can hold at this angle, as a mass.
    hold_band_kg: float = camel("holdBandKg", ge=0)
    drift: Drift
    # The two curves over the swing, for the drawing. Empty for an empty arm.
    curve: list[TorquePoint] = Field(default_factory=list)


class FitCheck(CamelModel):
    id: Literal["size", "vesa", "weight"]
    # None: not settled (the page states nothing, or Dell's two limits differ).
    passes: bool | None = None
    text: str


class FitRow(CamelModel):
    """One monitor against the arm's limits."""

    model: str
    # Which twin in this repo models the monitor, or "" for none.
    twin: str = ""
    diagonal_in: float | None = camel("diagonalIn", default=None)
    panel_kg: float = camel("panelKg", ge=0)
    vesa: str
    verdict: Verdict
    checks: list[FitCheck]
    size_limits_disagree: bool = camel("sizeLimitsDisagree", default=False)
    source_url: str = camel("sourceUrl")
    read_on: str = camel("readOn")
    printed: str = ""
    kg_converted: bool = camel("kgConverted", default=False)


class ArmState(CamelModel):
    """One moment of the session; pure data the renderer consumes."""

    step: int
    phase: ArmPhase
    label: str
    description: str
    active_regions: list[str]
    # The arm the side elevation draws at this step.
    focus: Literal["left", "right"] = "left"
    arms: list[ArmLoad]

    # The ledger of what is mounted, closed on every step:
    #   monitors_mounted == monitors_holding + monitors_drifting
    monitors_mounted: int = camel("monitorsMounted", ge=0, le=2)
    monitors_holding: int = camel("monitorsHolding", ge=0, le=2)
    # The hero counter: 0 on every settled step, positive only on the two
    # steps where the tension is deliberately wrong.
    monitors_drifting: int = camel("monitorsDrifting", ge=0, le=2)
    # False on the two wrong-tension steps.
    settled: bool = True

    # The moment on the clamp, closed on every step:
    #   pole_moment_nm == monitor_moment_nm + arm_moment_nm
    pole_moment_nm: float = camel("poleMomentNm", ge=0)
    monitor_moment_nm: float = camel("monitorMomentNm", ge=0)
    arm_moment_nm: float = camel("armMomentNm", ge=0)
    # The couple across the clamp's top plate, on an estimated plate.
    clamp_force_n: float = camel("clampForceN", ge=0)
    desk_mm: float = camel("deskMm", gt=0)

    # A monitor offered and judged without being mounted (the last step).
    offered: FitRow | None = None

    # Illustrative clock, milliseconds since the clamp was tightened.
    elapsed_ms: int = camel("elapsedMs", ge=0)
    # UI dwell ticks; the beat that carries the idea gets the most.
    cycle_cost: int = 1


class FigureRow(CamelModel):
    """One number the twin uses, with whose it is and where it was read."""

    id: str
    label: str
    value: str
    status: FigureStatus
    source: str
    printed: str = ""


class Bound(CamelModel):
    """A closed-form result the trace's numbers can be checked against."""

    id: str
    label: str
    value: str
    formula: str


class MountResponse(CamelModel):
    trace: list[ArmState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    # Dell's range, for the tension dial.
    load_min_kg: float = camel("loadMinKg")
    load_max_kg: float = camel("loadMaxKg")
    swing_deg: float = camel("swingDeg")
    figures: list[FigureRow]
    bounds: list[Bound]
    # Every monitor with a mount record in this repo, against the arm.
    fits: list[FitRow]
    mechanism_note: str = camel("mechanismNote", default="")
    desk_note: str = camel("deskNote", default="")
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
