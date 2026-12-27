"""Data models for the Dell PowerEdge R760xd2 digital twin.

snake_case in Python, camelCase over the wire, like every twin here.

The subject is a 2U, two-socket storage server: twelve 3.5-inch drives at
the front, twelve more in a middle row behind them, an optional rear drive
module, and two Xeon processors that breathe the air the drives have already
warmed. The one idea is that **the drives stand in front of the
processors**: Dell's tables stop the processors at 185 W and bar 185 W at
45 °C, and in the twin's airflow a disk, not a processor, can be the part
that sets the fan speed.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_serializer

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "storage",     # a row of drives: front, middle or the rear module
    "cooling",     # the fan assembly: up to six standard fans
    "cpu",         # a Xeon processor under its 2U heat sink
    "dimm",        # a processor's eight DIMM slots
    "riser",       # PCIe slots and the optional GPU
    "boot",        # the BOSS-N1 boot module
    "power",       # the two power supplies
]

AirflowPhase = Literal[
    "build",       # the reader's configuration, before anything runs
    "rules",       # Dell's tables answer for the build and the room
    "front-row",   # the room air crosses the front row of disks
    "middle-row",  # the middle row breathes the front row's air
    "processors",  # the processors sit in the drives' wake
    "rear-module", # the rear drives breathe the processors' exhaust
    "fans-settle", # the controller settles: which part sets the fans
    "fan-fails",   # only with a failed fan: one stops, the rest hold their speed
    "fans-resettle",  # only with a failed fan: the rest settle again
    "exhaust",     # heat in equals heat out
]

#: The parts the fan controller protects. "floor" means none of them needs
#: more than the minimum speed.
Setter = Literal["cpu", "front-disk", "middle-disk", "rear-disk", "floor", "over-limit", ""]


class Photo(CamelModel):
    url: str
    caption: str
    credit: str


class ServerRegion(CamelModel):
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


class ServerAnatomy(CamelModel):
    """The server drawn as a side-on block map, front at the left."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ServerRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class RuleLine(CamelModel):
    """One part of the build and what Dell's tables say about it at the room's class."""

    part: str          # matrix part id
    name: str          # a reader's name
    verdict: str       # "std", "max:30", "not-supported"
    note: str          # the rule, quoted where Dell's wording was read
    table: str         # where it was read
    refused: bool


class PartMargin(CamelModel):
    part: str          # "cpu", "front-disk", "middle-disk", "rear-disk"
    name: str
    temp_c: float
    limit_c: float
    margin_k: float    # limit minus temperature; negative = over


class FanFailure(CamelModel):
    """The twin's airflow answer with a failed fan. An estimate, not a Dell limit."""

    fans_alive: int
    sets_fans: Setter
    fan_duty_pct: float
    binding_part: str
    margins: list[PartMargin]
    verdict: str
    planner: str
    # Warmest whole-degree room that holds every part, with and without the
    # rear module (the second is None when none is fitted).
    room_limit_c: int | None
    room_limit_no_rear_c: int | None
    # The same build with two fans out, at full speed.
    two_out_part: str
    two_out_temp_c: float
    two_out_margin_k: float
    two_out_room_limit_c: int | None
    note: str
    dell_note: str


class BuildSummary(CamelModel):
    """The build the trace follows and the rules' answer for it."""

    tdp_watts: int
    config: str
    config_label: str
    configuration: int
    rear_fitted: bool
    rear_label: str
    rear_kind: str
    rear_drives: int
    gpu: str
    dimm_gb: int
    boss: str
    psus: int
    room_c: int
    ashrae: str
    # The highest room the tables allow this build, and the part that sets it.
    ceiling_c: float | None
    ceiling_part: str
    ceiling_note: str
    ceiling_table: str
    lines: list[RuleLine]
    # True when Dell's tables refuse this build in this room.
    refused: bool
    reason: str
    # The twin's airflow verdict, at steady state; empty when refused.
    sets_fans: Setter
    fan_duty_pct: float
    # True when the twin's air cannot hold every part under its limit even
    # at full fan speed (the rules may still allow the build).
    over_limit: bool
    # Present only when a failed fan was asked for.
    fan_failure: FanFailure | None = None

    @model_serializer(mode="wrap")
    def _omit_absent_failure(self, handler):
        """With no failed fan the key is left out, so the default answer is
        unchanged."""
        data = handler(self)
        for key in ("fanFailure", "fan_failure"):
            if key in data and data[key] is None:
                del data[key]
        return data


class AirflowState(CamelModel):
    """One step of the trace. Temperatures not yet reached are None."""

    step: int
    phase: AirflowPhase
    label: str
    description: str
    active_regions: list[str]
    inlet_c: float
    fan_duty_pct: float
    airflow_cfm: float
    # Mass flow times specific heat of the air, W/K: the watts that raise the
    # whole air stream by one kelvin.
    m_cp_w_per_k: float
    front_air_c: float | None
    middle_air_c: float | None
    cpu_inlet_c: float | None
    cpu_case_c: float | None
    rear_air_c: float | None
    exhaust_c: float | None
    front_disk_c: float | None
    middle_disk_c: float | None
    rear_disk_c: float | None
    # Where the heat comes from, W.
    front_drives_watts: float
    middle_drives_watts: float
    cpu_watts: float
    other_watts: float
    rear_drives_watts: float
    system_watts: float
    # Margins to each protected limit, K (limit minus temperature); None until reached.
    cpu_margin_k: float | None
    disk_margin_k: float | None
    sets_fans: Setter
    elapsed_seconds: int
    cycle_cost: int = 1


class AirflowResponse(CamelModel):
    build: BuildSummary
    trace: list[AirflowState]
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""


class BuildRequest(CamelModel):
    """The body of ``POST /api/airflow``. Defaults are the default build."""

    tdp: int = 125
    config: str = "cfg1-4x35"
    rear: bool = True
    gpu: str = "none"
    dimm_gb: int = 64
    boss: str = "none"
    psus: int = 2
    room_c: int = 35


class ConfigOption(CamelModel):
    id: str
    label: str
    configuration: int
    rear: str
    figure: str


class Options(CamelModel):
    tdps: list[int]
    configs: list[ConfigOption]
    gpus: list[str]
    dimms_gb: list[int]
    boss: list[str]
    psus: list[int]
    rooms_c: list[int]
    default: BuildRequest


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
    build: BuildRequest | None = None
