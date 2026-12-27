"""Data models for the PowerProtect Data Domain + Cyber Recovery twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, logicalTb, storedTb, regionIds,
...), so the React frontend can consume responses directly. None of the
fields here camelize ambiguously (no embedded numbers/acronyms), so no
explicit aliases are needed — if you add one that does, pin it with
``Field(alias=...)`` and check frontend/src/types.ts by hand (see CLAUDE.md).

The twist versus the hardware twins: the subject is a **data path across
two sites**, not one box. The anatomy is a left→right map (the way the
CloudIQ twin drew its pipeline): the production estate and its
PowerProtect Data Domain appliance on the left, the air gap in the middle,
and the Cyber Recovery vault — a second Data Domain, CyberSense analytics,
and a clean-room recovery host — on the right. The "power-on" trace is the
lifecycle of the data itself: backed up, deduplicated, replicated through
a briefly-open gap, locked immutable, scanned, attacked, and recovered.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "workload",   # the protected estate — VMs, databases, file shares
    "backup",     # the backup software/server (PowerProtect Data Manager)
    "appliance",  # PowerProtect Data Domain systems — production and vault
    "gap",        # the operational air gap between production and vault
    "analytics",  # CyberSense — ML integrity analytics inside the vault
    "recovery",   # the clean-room recovery host in the vault
    "mgmt",       # management planes (DDMC / PPDM console)
]

# Data-lifecycle phases, in order. Production hums, data is backed up and
# deduplicated, a copy crosses the briefly-open air gap into the vault and
# is locked immutable, CyberSense scans it — and then ransomware strikes
# production, and the vault is why the story ends well.
LifecyclePhase = Literal[
    "idle",       # the protected estate humming; nothing backed up yet
    "backup",     # first backup — clients stream to Data Domain via Boost
    "dedupe",     # weeks of backups accumulate; dedupe does its arithmetic
    "replicate",  # the air gap opens; deduplicated data crosses to the vault
    "airgap",     # the gap closes; Retention Lock arms — the copy is immutable
    "scan",       # CyberSense analyzes the vaulted copy for corruption patterns
    "attack",     # ransomware detonates in production — the vault is unreachable
    "recover",    # the vault opens on its own terms; a clean copy restores
    "restored",   # the estate is back, from data the attacker never touched
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class SiteRegion(CamelModel):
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


class SiteAnatomy(CamelModel):
    """The two-site data-path map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[SiteRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class LifecycleState(CamelModel):
    """One step of the data lifecycle; pure data the renderer consumes.

    The telemetry pair is dedupe's arithmetic: ``logical_tb`` is the data
    the estate believes it has protected, ``stored_tb`` is the physical
    flash actually consumed. Their ratio is the number Data Domain is
    famous for.
    """

    step: int
    phase: LifecyclePhase
    label: str
    description: str
    # Region ids in the site map lit up at this step.
    active_regions: list[str]
    # Logical data protected so far, terabytes (monotonic).
    logical_tb: int
    # Physical capacity consumed after dedupe/compression, terabytes.
    stored_tb: int
    # Illustrative wall-clock hours since the first backup was scheduled.
    elapsed_hours: int
    # UI dwell ticks; long stages (the CyberSense scan) get more.
    cycle_cost: int = 1
    # CyberSense's verdicts so far: vaulted copies it has scanned, and how
    # many of those it flagged as damaged. Zero until the scan step; recovery
    # needs at least one scanned copy that was not flagged. (The cleaning
    # scenario does not tell this story and leaves both at zero.)
    copies_scanned: int = 0
    copies_flagged: int = 0


class LifecycleResponse(CamelModel):
    trace: list[LifecycleState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None


# --- Failure scenario: cleaning / garbage collection -----------------------
#
# A second trace served beside the happy path (``?scenario=cleaning-gc``).
# It extends ``LifecycleState`` by subclassing, so the happy path's wire
# format does not gain a single key.

CleaningPhase = Literal[
    "steady",   # weeks in, the production appliance comfortably under its limit
    "expire",   # retention expires old backups; nothing physical comes back
    "ingest",   # new backups keep landing; used space keeps climbing
    "alert",    # the space-usage alert fires
    "clean",    # the scheduled cleaning (garbage collection) cycle runs
    "pinned",   # cleaning returned less than the estimate; find what holds the rest
    "release",  # drain replication lag, expire the stale snapshot; the lock stays
    "reclean",  # a second clean returns what was released
    "settled",  # steady again; locked data waits out its lock
]


class CleaningState(LifecycleState):
    """One step of the cleaning scenario. The extra fields are a capacity
    ledger that closes on every step:

    ``stored_tb == live_tb + reclaimable_tb + held_by_replication_tb
    + held_by_snapshot_tb + held_by_lock_tb``
    """

    phase: CleaningPhase  # type: ignore[assignment]
    # Usable capacity of the production appliance's active tier, terabytes.
    capacity_tb: int
    # Physical space still referenced by backups the catalog retains.
    live_tb: int
    # Dead space the next cleaning cycle can really return.
    reclaimable_tb: int
    # Dead to the backup catalog, but still referenced on the appliance:
    held_by_replication_tb: int  # by a replication snapshot not yet synced
    held_by_snapshot_tb: int     # by a snapshot nobody expired
    held_by_lock_tb: int         # by Retention Lock; the delete was refused
    # What the appliance reports as "Cleanable" - an estimate, per Dell.
    cleanable_tb: int
    # Physical space cleaning has returned so far (cumulative).
    reclaimed_tb: int
    # Days until the Retention Lock on the held copies ends.
    lock_days_left: int
    clean_running: bool = False
    # Regions in an alert condition at this step; drawn in the error colour.
    failed_regions: list[str] = Field(default_factory=list)
    # Alert text the administrator would see: Dell's space-usage alert
    # wording, carrying this scenario's illustrative threshold.
    alerts: list[str] = Field(default_factory=list)


class CleaningResponse(CamelModel):
    scenario: str
    trace: list[CleaningState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None


# --- Failure scenario: encrypted source data -------------------------------

EncryptedPhase = Literal[
    "attack",  # ransomware has encrypted part of the estate; the policy is on
    "night",   # one night's backup lands
    "full",    # the night does not fit; the operator pauses the policy
    "held",    # the operator pauses the policy while there is still room
]


class EncryptedState(LifecycleState):
    """One step of the encrypted-backups scenario. The ledger closes:

    ``stored_tb == locked_tb + encrypted_tb + new_tb``
    ``free_tb == capacity_tb - stored_tb``
    """

    phase: EncryptedPhase  # type: ignore[assignment]
    capacity_tb: int       # usable capacity of the production appliance
    free_tb: int
    night: int             # nights of backup run since the attack
    locked_tb: int         # pre-attack restore points under Retention Lock
    encrypted_tb: int      # ciphertext written since the attack
    new_tb: int            # ordinary new data written since the attack
    ratio: float           # logical over stored
    fills_on_night: int    # first night that would not fit, never pausing
    policy_paused: bool = False
    failed_regions: list[str] = Field(default_factory=list)
    alerts: list[str] = Field(default_factory=list)


class EncryptedResponse(CamelModel):
    scenario: str
    trace: list[EncryptedState]
    viz: Viz | None = None


class EncryptedRequest(CamelModel):
    """The scenario's knobs. The defaults are the GET endpoint's trace."""

    encrypted_share: float = Field(0.25, ge=0.05, le=1.0)
    usable_tb: int = Field(100, ge=30, le=200)
    nights: int = Field(3, ge=1, le=14)
    re_encrypt: bool = False


# --- Scenario: the vault replication window (DCI-395) ----------------------

WindowPhase = Literal[
    "ready",    # production holds a deduplicated month; the vault is empty
    "seed",     # the first copy crosses: every unique terabyte, once
    "sealed",   # the gap is closed again and the copy is locked
    "daily",    # an ordinary day's sync: only that day's new data crosses
    "steady",   # the gap closed for the rest of the day
    "normal",   # (big change) an ordinary day's sync, for comparison
    "change",   # a large part of the estate is rewritten in one day
    "sync",     # that day's sync: run to the end, or stopped at the window
    "catchup",  # a later day's sync while the vault's copy is behind
    "settled",  # an ordinary day again
    "behind",   # the trace ends with the vault still behind
]

OverrunPolicy = Literal["extend", "stop"]


class WindowState(LifecycleState):
    """One step of a replication-window trace. Two ledgers close:

    ``waiting_tb == stored_tb - vault_tb``
    ``gap_open_hours == transfer_hours + setup_min / 60`` on a step that syncs
    """

    phase: WindowPhase  # type: ignore[assignment]
    elapsed_hours: float  # type: ignore[assignment]
    # The inputs, echoed so the page can show each beside the result.
    link_gbps: float       # the replication link's line rate
    eta: float             # share of it that carries data (estimate)
    setup_min: float       # minutes to open, verify and close (estimate)
    window_h: float        # the window the operator allows (estimate)
    on_overrun: OverrunPolicy
    # The latest sync, carried on the steps after it until the next one.
    gap_open_hours: float   # how long the gap was open
    transfer_hours: float   # the part of that spent moving data
    exposure_pct: float     # gap_open_hours as a share of the 24 h period
    unique_tb_sent: float   # what crossed in it
    sync_stopped: bool = False  # the window stopped it before the end
    # Where the copy stands at this step.
    vault_tb: float         # unique data the vault holds
    waiting_tb: float       # unique data on production not yet in the vault
    window_carries_tb: float  # the most one window carries on this link
    syncs_stopped: int = 0  # syncs the window has stopped so far


class WindowResponse(CamelModel):
    scenario: str
    trace: list[WindowState]
    viz: Viz | None = None


class WindowRequest(CamelModel):
    """The replication-window knobs. The defaults are the GET presets."""

    preset: Literal["ten-gig-vault", "big-change"] = "ten-gig-vault"
    link_gbps: float = Field(10.0, ge=1.0, le=100.0)
    eta: float = Field(0.9, ge=0.5, le=1.0)
    setup_min: float = Field(5.0, ge=0.0, le=30.0)
    window_h: float = Field(1.0, ge=0.5, le=24.0)
    change_pct: float = Field(10.0, ge=1.0, le=100.0)
    on_overrun: OverrunPolicy = "extend"


class ScenarioInfo(CamelModel):
    """One selectable trace on the lifecycle endpoint."""

    id: str
    title: str
    summary: str
    hero: str  # the number to watch
    is_failure: bool
    # Page prose for the lifecycle page, leveled like everything else: the
    # paragraph under the heading, and the note under the counters. Empty
    # means the page keeps its own wording.
    intro: str = ""
    counters_note: str = ""
    sources: list[SourceLink] = Field(default_factory=list)


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to data protection;
    # spell out jargon (dedupe, Boost, Retention Lock, air gap, CyberSense,
    # RPO/RTO, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str  # e.g. "up to 65:1 data reduction on the all-flash appliance"
    # Site regions this category slots into (ids from anatomy.py).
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
