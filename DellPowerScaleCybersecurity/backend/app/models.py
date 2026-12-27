"""Data models for the PowerScale Cybersecurity Suite digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, deniedUsers, filesEncrypted,
unaffectedUsersInterrupted, regionIds, ...), so the React frontend can consume
responses directly.

The subject is the Dell PowerScale Cybersecurity Suite (Dell blog, August
2025): three software bundles for PowerScale scale-out NAS — a Cybersecurity
bundle that watches user and file-access behaviour and locks the offending
account, an Airgap Vault, and a Disaster Recovery bundle. The trace is one
ransomware incident on a live cluster: a stolen account starts encrypting,
the detector sees the behaviour in the audit stream, and that one account is
denied on every share while everyone else keeps working.

The one idea is the hero counter ``unaffected_users_interrupted``, which
exists to be 0 and is computed from the per-step ``denied_users`` list. The
honest cost is beside it: ``files_encrypted`` is not zero, because the
detector reads the audit log after the fact and is not in the data path.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "user",       # an identity doing file I/O: a person or a service account
    "share",      # an SMB share / NFS export: the door an identity comes through
    "namespace",  # the OneFS cluster: one file system under every share
    "audit",      # the protocol audit stream the cluster emits
    "detector",   # the Cybersecurity bundle: behaviour analytics, off the data path
    "snapshot",   # OneFS snapshots: scheduled, and the ones the detector takes
    "siem",       # the security team's tooling the detector reports to
    "dr",         # the Disaster Recovery bundle's failover cluster
    "gap",        # the air gap: a replication link that is normally closed
    "vault",      # the Airgap Vault cluster
]

# Phases, in order: one ransomware incident on a serving cluster.
IncidentPhase = Literal[
    "steady",      # six identities working; the audit stream is being read
    "intrusion",   # a stolen account signs in; nothing looks wrong
    "encrypt",     # it starts encrypting; the detector has not noticed yet
    "signal",      # the behaviour crosses the first threshold: an event opens
    "snapshot",    # the event escalates; protective snapshots are taken
    "lockout",     # the account is denied on every share — the signature step
    "vaulthold",   # the vault's replication window arrives and stays shut
    "triage",      # people read the event: which account, which files, when
    "restore",     # the touched files are put back from snapshots — the long stage
    "reinstate",   # the account is cleaned and given its access back
    "vaultsync",   # the event is closed; the air gap opens for one sync
    "resumed",     # steady again
]

Severity = Literal["none", "warning", "major", "critical"]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class PlatformRegion(CamelModel):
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


class PlatformAnatomy(CamelModel):
    """The map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[PlatformRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class IncidentState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: IncidentPhase
    label: str
    description: str
    # Region ids on the map lit up at this step.
    active_regions: list[str]
    # Who is cut off. Everything about access is derived from this list.
    denied_users: list[str]
    users_total: int = Field(ge=0)
    users_with_access: int = Field(ge=0)
    # The hero counter: identities other than the compromised one that have
    # lost access. It exists to be 0, and the model refuses any other value.
    unaffected_users_interrupted: int = Field(ge=0, le=0)
    # The cluster serves files on every step; there is no step where it does not.
    cluster_serving: bool
    # The detector's view of the event.
    severity: Severity
    event_open: bool
    # The honest cost: files the stolen account encrypted before it was denied.
    files_encrypted: int = Field(ge=0)
    # Snapshots the detector took on the shares that account can reach.
    protective_snapshots: int = Field(ge=0)
    # The cleanup ledger: every encrypted file comes back from one of two places.
    files_restored_from_event_snapshot: int = Field(ge=0)
    files_restored_from_scheduled_snapshot: int = Field(ge=0)
    files_awaiting_restore: int = Field(ge=0)
    # The vault: replication is held while an event is open, and the link is
    # open only for the one sync after it closes.
    vault_replication_held: bool
    vault_link_open: bool
    # Illustrative seconds since the start of the trace.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (the restore) gets the most.
    cycle_cost: int = 1


class Timing(CamelModel):
    """The engine's own clock and rates, sent once so the page draws the file
    strip and its lag bracket from them instead of copying constants."""

    # Seconds since the start of the trace, by phase.
    t: dict[str, int]
    first_encrypted: int
    encrypt_files_per_second: int
    scheduled_snapshot_age_hours: int


class OwnerProfile(CamelModel):
    """One identity's own writes, as the reader may edit them. Estimates."""

    singles_per_h_day: float = Field(default=120, ge=1, le=600)
    bursts_per_h_day: float = Field(default=1, ge=0.1, le=4)
    burst_mean: float = Field(default=200, ge=10, le=500)
    singles_per_h_night: float = Field(default=2, ge=0, le=30)
    day_hours: float = Field(default=8, ge=4, le=12)


class SlowRequest(CamelModel):
    profile: OwnerProfile = Field(default_factory=OwnerProfile)


class WindowRow(CamelModel):
    window_s: int
    threshold: int
    one_window_threshold: int
    night_files: int
    day_files: int
    silent_night_files: int


class DetectorOption(CamelModel):
    id: Literal["rate", "by-period", "daily-total"]
    name: str
    summary: str
    night_files: int
    day_files: int
    files_per_day: int
    days_to_reach: int | None
    false_lockouts_per_year_budget: int


class TraceImplied(CamelModel):
    threshold: int
    window_s: int
    false_day_share: float
    false_lockouts_per_year: int
    working_days: int


class SlowReport(CamelModel):
    """What a counts-only detector can and cannot see (``slow.py``)."""

    profile: OwnerProfile
    # True when the thresholds were corrected for a sliding window by the
    # seeded simulation; an edited profile gets the one-window figures.
    calibrated: bool
    seed: int
    days: int
    reach_files: int
    windows: list[WindowRow]
    night_threshold: int
    night_files: int
    daily_threshold: int
    daily_extra_files: int
    detectors: list[DetectorOption]
    trace_implied: TraceImplied
    notes: list[str]


class IncidentResponse(CamelModel):
    trace: list[IncidentState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    # Which identity reaches which shares (its directory groups), as data, so
    # the UI draws the paths rather than assuming them.
    access: dict[str, list[str]]
    compromised_user: str
    # The trace page's landing prose, leveled like every other block of text
    # in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # The fast incident's clock (DCI-226); absent on the slow variant.
    timing: Timing | None = None
    # What the slow variant was computed from (DCI-228); absent on the fast.
    slow: SlowReport | None = None


# The stolen-administrator variant (TI-088, ``admin.py``). Subclasses, so the
# base and slow answers keep exactly the fields they had.
AdminPhase = Literal[
    "steady", "intrusion", "delete-snapshots", "encrypt", "signal", "lockout",
    "triage", "restore",
]


class AdminState(IncidentState):
    phase: AdminPhase
    # Where a clean copy can still come from at this step.
    restore_sources: list[Literal["scheduled-snapshot", "protective-snapshots", "vault"]]
    # The attacker's request to delete the scheduled snapshot.
    snapshot_delete: Literal["not-tried", "pending", "rejected", "done"]
    # Administrator rights revoked (the share deny alone does not do this).
    account_disabled: bool
    files_restored_from_vault: int = Field(ge=0)
    # Age of the oldest copy the restore used; 0 before the restore.
    recovery_point_age_hours: int = Field(ge=0)


class AdminSummary(CamelModel):
    # Files the scheduled snapshot would supply if no protective one survived.
    scheduled_holds_all: int
    assumptions: list[str]
    sources: list[SourceLink]


class AdminIncidentResponse(IncidentResponse):
    trace: list[AdminState]
    scenario: str
    mpa: Literal["off", "on"]
    vault_age_hours: int
    admin: AdminSummary


class ScenarioInfo(CamelModel):
    id: str
    name: str
    summary: str


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to NAS security; spell
    # out jargon (SMB, audit stream, SmartLock, SyncIQ ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Map regions this category lives in (ids from anatomy.py).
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
