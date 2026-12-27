"""Data models for the Connectrix DS-7710B digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire.

The subject is a small Fibre Channel switch, and the story is that it is not
the thing that is redundant. Dell's page describes one integrated power and
fan unit, so a DS-7710B that loses it stops. The SAN is redundant instead:
two switches on two fabrics that never talk to each other, every host and
every array with one port on each, and host multipathing choosing between
them. The second story is the licence: ports 9 to 24 are cabled and dark
until a Ports on Demand kit enables them, eight at a time.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "host",     # a server with a two-port Fibre Channel HBA, one port per fabric
    "switch",   # one DS-7710B: 24 port cells, 8 enabled by the base licence
    "power",    # the switch's single integrated power and fan unit
    "license",  # Ports on Demand: ports 9-24, dark until a kit enables them
    "ghost",    # the link that is deliberately not there: fabrics A and B never meet
    "storage",  # an array with one front-end port on each fabric
]

Build = Literal["one-switch", "two-fabric", "isl"]

# Phases, in order, on the two-fabric build.
FabricPhase = Literal[
    "off",       # racked and cabled, dark
    "boot",      # both switches boot Fabric OS, on two separate fabrics
    "login",     # every licensed, cabled port logs in to its own fabric
    "zoning",    # each fabric is zoned on its own: one host, one array port
    "io",        # every host has two paths to its LUN, one per fabric
    "grow",      # a seventh host is cabled: the ninth device, past the licence
    "pod",       # a Ports on Demand kit enables ports 9-16; the port lights
    "io2",       # seven hosts, two paths each
    "unitfail",  # switch A's power-and-fan unit fails: switch A stops
    "hostdown",  # half-zoned scenario only: one host has no path at all
    "zonefix",   # half-zoned scenario only: the missing zone is added on B
    "failover",  # multipathing carries every host on its fabric-B path
    "steady",    # the unit replaced, switch A back, two paths again
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class FabricRegion(CamelModel):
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


class OpenQuestion(CamelModel):
    """Dell statements that disagree or are missing, shown and not resolved."""

    title: str
    detail: str


class FabricAnatomy(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[FabricRegion]
    stats: list[Stat]
    open_questions: list[OpenQuestion] = Field(default_factory=list)
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PortAssignment(CamelModel):
    """Which device is cabled to which port number. The same on both
    switches: every device has one port on each fabric."""

    device: str
    port: int = Field(ge=1, le=24)


class BuildOutcome(CamelModel):
    """One row of the three-build table, computed by the engine."""

    build: Build
    switches: int
    ports_lost_per_host: int
    paths_left_per_lun: int
    hosts_without_a_path_on_switch_failure: int
    hosts_without_a_path_on_fabric_event: int


class FabricState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: FabricPhase
    label: str
    description: str
    active_regions: list[str]
    # Switches running Fabric OS (their power-and-fan unit is up).
    switches_up: list[str]
    # Per switch, and the same on both: ports the licence enables, ports with
    # a device cabled, and kits applied.
    ports_licensed: int = Field(ge=0, le=24)
    ports_cabled: int = Field(ge=0, le=24)
    pod_kits: int = Field(ge=0, le=2)
    # Kits the cabled devices need, from ``pod_needed``.
    pod_needed: int = Field(ge=0, le=2)
    # Port numbers online on each switch.
    online_ports_a: list[int]
    online_ports_b: list[int]
    # Devices logged in, across both fabrics (a device logs in once per port).
    logins: int = Field(ge=0)
    zones_a: int = Field(ge=0)
    zones_b: int = Field(ge=0)
    # Hosts carrying I/O, and hosts cabled but waiting for a licence.
    hosts_in_service: int = Field(ge=0)
    hosts_waiting: int = Field(ge=0)
    # Online paths summed over in-service hosts, and the fewest any one has.
    paths_up: int = Field(ge=0)
    min_paths_per_lun: int = Field(ge=0, le=2)
    # The hero counter: in-service hosts with no path left. It exists to be 0.
    hosts_without_a_path: int = Field(ge=0)
    # The counterfactual: one DS-7710B with every host dual-cabled to it,
    # and it is the one whose unit fails.
    hosts_without_a_path_one_switch: int = Field(ge=0)
    elapsed_seconds: int
    cycle_cost: int = 1


class Arithmetic(CamelModel):
    base_ports: int
    max_ports: int
    kit_ports: int
    speeds_gbps: list[int]
    line_rates_gbps: list[float]
    hosts: int
    arrays: int
    port_map: list[PortAssignment]
    builds: list[BuildOutcome]


class FabricResponse(CamelModel):
    trace: list[FabricState]
    viz: Viz | None = None
    arithmetic: Arithmetic
    intro_title: str = ""
    intro: str = ""


# One fabric's cell of the path check: a working path, a zoned path whose
# switch is down, or nothing usable (no zone, or the port is not online).
PathStatus = Literal["path", "switch-down", "none"]


class PathCheck(CamelModel):
    """One row of the path check table: one host, one cell per fabric."""

    host: str
    fabric_a: PathStatus
    fabric_b: PathStatus


class ScenarioState(FabricState):
    """A step of a failure scenario: the trace step plus what each switch's
    own zone database holds, whether or not that switch is running."""

    zones_configured_a: int = Field(ge=0)
    zones_configured_b: int = Field(ge=0)
    path_checks: list[PathCheck]


class ScenarioResponse(FabricResponse):
    trace: list[ScenarioState]
    scenario: str


class ScenarioInfo(CamelModel):
    """One scenario of ``/api/fabric``. The counts are read off its own run."""

    id: str
    title: str
    summary: str
    hosts_without_a_path_at_unit_failure: int = Field(ge=0)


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
