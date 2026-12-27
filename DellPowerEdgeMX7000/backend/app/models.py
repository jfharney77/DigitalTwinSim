"""Data models for the PowerEdge MX7000 narrative twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, slotStates, sledTags,
slotIdentities, identitiesChanged, settingsReEntered, ...), so the React
frontend can consume responses directly. None of the fields here camelize
ambiguously, so no explicit aliases are needed. If you add one that does,
pin it with ``Field(alias=...)`` and check frontend/src/types.ts by hand.

The subject is the Dell PowerEdge MX7000: a 7U modular chassis with eight
sled bays, shared fans and pooled power supplies, two management modules
running OpenManage Enterprise Modular, and three I/O fabrics. This twin is
the narrative companion of the PhysicsMX7000 simulator. That app covers what
the sleds share physically (the fan tax, the redundancy arithmetic). This
one covers what a slot owns logically: a profile and its network and storage
identities, which a replacement sled inherits.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "profile",        # the profile attached to one slot (logical, not a part)
    "compute",        # the sled in one slot: processors, memory, its iDRAC
    "mezzanine",      # that sled's mezzanine cards (its fabric connectors)
    "fabric",         # Fabric A and B I/O modules: Ethernet, mated directly
    "distribution",   # the main distribution board: power, and Fabric C's path
    "storagefabric",  # Fabric C I/O modules: Fibre Channel or SAS
    "external",       # the storage array outside the chassis
    "management",     # the two MX9002m management modules (OME-Modular)
    "pool",           # the identity pool: virtual MACs and WWNs
    "cooling",        # the chassis fans: shared
    "power",          # the pooled power supplies: shared
]

#: Kinds that belong to one slot's lane. Everything else is chassis-wide.
SLOT_KINDS = ("profile", "compute", "mezzanine")

# Chassis-level phases, in order.
ReplacePhase = Literal[
    "attached",   # four sleds running, a profile attached to every slot
    "fault",      # the sled in slot 3 halts on a hardware fault
    "pulled",     # the dead sled is pulled; the slot keeps its profile
    "inserted",   # a replacement sled is seated; its iDRAC wakes
    "inventory",  # the management module sees a sled the profile has not met
    "deploy",     # the slot's profile is written to the new sled: the long stage
    "fabric",     # the new sled logs in to the fabrics with the old identities
    "boot",       # it boots the same operating system from the same SAN volume
    "steady",     # four sleds running again
]

#: What the sled in one slot is doing. Each slot has its own value per step.
SlotState = Literal[
    "running", "failed", "empty", "standby", "deploying", "post", "booting",
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class ChassisRegion(CamelModel):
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


class ChassisAnatomy(CamelModel):
    """The chassis map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ChassisRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class ReplaceState(CamelModel):
    """One step of the sled replacement; pure data the renderer consumes."""

    step: int
    phase: ReplacePhase
    label: str
    description: str
    # Region ids in the chassis map lit up at this step.
    active_regions: list[str]
    # What the sled in each drawn slot is doing, slot 1 first.
    slot_states: list[SlotState] = Field(min_length=4, max_length=4)
    # The service tag of the hardware in each slot (illustrative), or None
    # when the slot is empty. Slot 3's changes; that is the hardware moving.
    sled_tags: list[str | None] = Field(min_length=4, max_length=4)
    # The MAC addresses and WWPNs each slot presents to the fabrics, empty
    # while its links are down. Slot 3's are the same after as before.
    slot_identities: list[list[str]] = Field(min_length=4, max_length=4)
    # Slots with a profile attached, and the pool identities those profiles
    # hold. Counted from the engine's reservations; neither falls when the
    # slot is emptied.
    profiles_attached: int = Field(ge=0, le=4)
    identities_reserved: int = Field(ge=0)
    # Identities on the wire that differ from the ones the same slot
    # presented before the fault. Counted. Exists to be zero.
    identities_changed: int = Field(ge=0)
    # Settings the replacement needs that nothing supplies, so a person
    # would type them in. Counted from the settings tables. Exists to be zero.
    settings_re_entered: int = Field(ge=0)
    # Other slots whose state or identities moved on this step. Counted from
    # the trace. Exists to be zero.
    neighbours_disturbed: int = Field(ge=0)
    # Physical actions by a person: one pull, one insert.
    hands_on_actions: int = Field(ge=0)
    sleds_running: int = Field(ge=0, le=4)
    # Slots whose mezzanine cards are logged in to the fabrics.
    fabric_logins: int = Field(ge=0, le=4)
    # Illustrative wall-clock seconds since the story starts.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (the profile deployment) gets more.
    cycle_cost: int = 1


class ReplaceResponse(CamelModel):
    trace: list[ReplaceState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Additive; the trace is unchanged.
    viz: Viz | None = None
    # The landing page's prose, leveled like every other block of text in
    # the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


# --- scenario: test-by-swapping ----------------------------------------------

SwapPhase = Literal[
    "attached", "fault", "pulled",
    "borrowed",   # the healthy sled in slot 4 is pulled
    "moved",      # it is seated in bay 3
    "deploy",     # slot 3's profile is written to it
    "fabric",     # it logs in with slot 3's addresses
    "tested",     # it runs, on slot 3's volume
    "returned",   # it is pulled out of bay 3
    "redeploy",   # seated in bay 4 again: slot 4's profile is written back
    "restored",   # it runs on slot 4's volume again
    "replacing",  # the replacement is seated in bay 3 and deployed
    "steady",
]


class SwapState(ReplaceState):
    """A replacement step plus what a moved sled changes. A subclass, so the
    default trace carries none of these fields."""

    phase: SwapPhase
    # The healthy sled while a person is holding it, in neither bay.
    sled_in_hand: str | None = None
    # Boot volumes (numbered by slot) with a booted sled on them.
    volumes_served: list[int]
    workloads_running: int = Field(ge=0, le=4)
    # Sleds presenting the addresses of a slot they did not start in.
    sleds_wearing_another_identity: int = Field(ge=0, le=4)


class SwapResponse(CamelModel):
    trace: list[SwapState]
    viz: Viz | None = None
    scenario: str
    intro_title: str = ""
    intro: str = ""


class ScenarioInfo(CamelModel):
    id: str
    title: str
    summary: str


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to modular servers;
    # spell out Dell jargon on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Chassis regions this category slots into (ids from anatomy.py).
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


class AddressesResponse(CamelModel):
    """What each slot holds and what each sled's own cards carry (DCI-306,
    ``app/addresses.py``). Served beside the trace, never inside it."""

    # Slot 1 first: the pool identities the slot's profile reserved.
    reserved: list[list[str]]
    # One per line of a slot's list: "vmac" or "vwwpn".
    roles: list[str]
    # Service tag to that sled's own factory addresses.
    factory: dict[str, list[str]]
    # Scenario id to, per step, whether each slot's sled carries the profile.
    profile_on_sled: dict[str, list[list[bool]]]
    illustrative: bool = True
