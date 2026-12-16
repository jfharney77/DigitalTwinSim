"""Data models for the Dell Cyber Detect ransomware-detection twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, snapshotsCorrupted, metadataAlerts,
lastCleanSnapshot, regionIds, ...), so the React frontend consumes responses
directly. None of the fields here camelize ambiguously (no embedded
numbers/acronyms), so no explicit aliases are needed — if you add one that
does, pin it with ``Field(alias=...)`` and check frontend/src/types.ts by
hand (see CLAUDE.md).

The twist versus the PowerProtect twin already here: that one is about
*isolation*. Put a copy of the data somewhere the attacker cannot reach,
seal it, and you have somewhere to recover from. It is a good answer and it
leaves one question conspicuously open — recover from *which* copy? A vault
full of faithfully replicated, immutably locked, thoroughly corrupted
snapshots has protected exactly nothing. Restoring from an already-infected
backup is not a hypothetical failure mode; it is the common one.

Cyber Detect answers that question, and the way it answers it is the reason
for this twin. Conventional detection watches metadata and behaviour: file
extensions changing, entropy spiking, mass renames, unusual I/O rates.
Attackers have spent years learning to defeat exactly that — encrypt
slowly, preserve extensions, mimic the I/O profile of ordinary work. So
Cyber Detect opens the files and reads the bytes, running content analysis
trained on thousands of ransomware variants directly against snapshots on
the array. You can disguise how data was written. You cannot disguise
whether it is still intelligible.

``metadata_alerts`` is on every state and stays at zero while corruption is
actively spreading — that is not a bug in the model, it is the premise, and
``tests/test_engine.py`` asserts it.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, SerializerFunctionWrapHandler, model_serializer

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "array",       # the production volume being written to
    "snapshot",    # one point-in-time copy on the array's timeline
    "inspect",     # content inspection: opening files and reading bytes
    "classifier",  # the trained model scoring what the inspection found
    "models",      # the variant corpus the classifier was trained against
    "verdict",     # the forensic report — and the date it names
    "recovery",    # restoring from the copy the verdict identified
]

# The life of an attack and its detection. Note where the first six phases
# put the reader: inside an incident that nothing has noticed yet.
DetectPhase = Literal[
    "clean",      # normal operations; snapshots on schedule
    "adminuse",   # snapshot-flood only: a stolen storage credential
    "intrusion",  # the attacker is inside, doing nothing visible
    "encrypt",    # corruption begins, deliberately shaped to look ordinary
    "blind",      # metadata and behaviour detection see nothing at all
    "flood",      # snapshot-flood only: new copies push the old ones out
    "inspect",    # content inspection reads the actual bytes in each snapshot
    "classify",   # the trained model scores every snapshot
    "verdict",    # the deliverable: the last provably clean copy, by name
    "recover",    # restore from that specific copy
    "restored",   # back to a known-good baseline
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class DetectRegion(CamelModel):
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


class DetectAnatomy(CamelModel):
    """The detection map. ``width``/``height`` set the viewBox.

    The middle band is a *timeline* — snapshots left to right, oldest to
    newest — because the product's whole output is a point on it.
    """

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[DetectRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


#: Wire keys that exist only in the slow-start scenario (DCI-153). Dropped
#: when unset, so every earlier answer serializes byte-for-byte as before.
_RESTORE_ONLY = {
    "flagged_files", "flaggedFiles",
    "p_dirty", "pDirty",
    "restore_advice", "restoreAdvice",
    "restore",
    # intermittent scenario only (DCI-223).
    "ruined_files", "ruinedFiles",
    "file_entropy_bits", "fileEntropyBits",
    "intermittent",
    # snapshot-flood scenario only (app/scenario_flood.py).
    "snapshot_interval_minutes", "snapshotIntervalMinutes",
    "locked_copies", "lockedCopies",
    "locked",
}


class _DropUnsetRestoreFields:
    @model_serializer(mode="wrap")
    def _drop_unset(self, handler: SerializerFunctionWrapHandler):
        data = handler(self)
        if isinstance(data, dict):
            for key in [k for k in data if k in _RESTORE_ONLY and data[k] is None]:
                del data[key]
        return data


class RestoreAdvice(CamelModel):
    """The cheapest copy to restore at one cost of restoring the attack."""

    snapshot: int
    expected_cost_hours: float
    naive_snapshot: int | None = None
    break_even_r: float | None = None
    r_cost: float


class DetectState(_DropUnsetRestoreFields, CamelModel):
    """One step in the life of an attack; pure data the renderer consumes.

    ``metadata_alerts`` exists to be zero. Everything the industry
    conventionally detects with — extension changes, entropy spikes, mass
    renames, I/O anomalies — is silent throughout this incident, because
    the attack was built to keep it silent. That silence is the argument
    for reading content instead.

    ``last_clean_snapshot`` is the deliverable. It is ``-1`` until the
    verdict, because a detection product that produces an alert rather than
    a date has not finished its job: knowing you were attacked is not the
    same as knowing what to restore.
    """

    step: int
    phase: DetectPhase
    label: str
    description: str
    # Region ids in the detection map lit up at this step.
    active_regions: list[str]
    # Snapshots on the array's timeline so far.
    snapshots_taken: int = Field(ge=0)
    # How many of them contain corrupted data.
    snapshots_corrupted: int = Field(ge=0)
    # Alerts raised by metadata and behaviour analysis. Stays at zero.
    metadata_alerts: int = 0
    # Confidence from content inspection, percent. Zero until bytes are
    # actually read; there is no shortcut to it.
    content_confidence_percent: int = Field(ge=0, le=100)
    # Index of the last snapshot proven clean; -1 before the verdict.
    last_clean_snapshot: int = -1
    # When the named copy was taken, on the same illustrative clock as
    # ``elapsed_hours``. ``None`` until a copy is named: the deliverable is a
    # date, so the trace carries one.
    last_clean_taken_at_hours: int | None = None
    # Illustrative hours since the intrusion began.
    elapsed_hours: int
    # UI dwell ticks; reading every byte of every snapshot is the long one.
    cycle_cost: int = 1
    # --- Additive fields (failure scenarios). Defaults keep every earlier
    # --- field of the baseline trace exactly as it was.
    # Snapshots no longer on the array: deleted by the retention policy, or
    # (after an incident) exported for forensics and removed. Retained copies
    # are ``snapshots_taken - snapshots_expired``; the array keeps a fixed
    # window, and what falls off the old end is gone for good.
    snapshots_expired: int = Field(default=0, ge=0)
    # What the analysis concluded: "" before the verdict, then either
    # "clean-copy-named" or "no-clean-copy-on-array". The second is an
    # answer too — the honest one when every retained copy is ruined.
    verdict: str = ""
    # Where recovery reads from: "" before recovery, "array-snapshot" when
    # the verdict named a copy on this array, "powerprotect-vault" when the
    # array had none and the restore comes from the isolated vault.
    recovery_source: str = ""
    # Illustrative age, in hours, of the data being restored — the recovery
    # point objective (RPO) actually achieved. Zero before recovery.
    recovery_point_age_hours: int = Field(default=0, ge=0)
    # Regions that cannot do their job at this step (drawn in the error
    # colour). Ids from anatomy.py.
    failed_regions: list[str] = Field(default_factory=list)
    # --- slow-start scenario only (DCI-153, app/restore.py); absent elsewhere.
    # Flagged files per snapshot, oldest first.
    flagged_files: list[int] | None = None
    # P(snapshot r is dirty | counts), oldest first.
    p_dirty: list[float] | None = None
    restore_advice: RestoreAdvice | None = None
    # --- intermittent scenario only (DCI-223, app/intermittent.py).
    # Files ruined so far in the newest snapshot (ground truth of the model).
    ruined_files: int | None = None
    # Whole-file byte entropy of an attacked file, bits per byte.
    file_entropy_bits: float | None = None
    # --- snapshot-flood scenario only (app/scenario_flood.py).
    # The interval the snapshot schedule is set to at this step.
    snapshot_interval_minutes: int | None = None
    # Copies locked until an expiry date; set only in the locked branch.
    locked_copies: int | None = None


class AdviceRow(CamelModel):
    early_prior: float
    r_cost: float
    snapshot: int
    expected_cost_hours: float


class DirtyByPrior(CamelModel):
    early_prior: float
    p_dirty: list[float]


class RestorePanel(CamelModel):
    """Everything the restore-point panel draws (DCI-153): per-snapshot
    counts and P(dirty), and the advised copy for a grid of R and of the
    early-onset prior, so the sliders need no computation in the page."""

    snapshots: list[int]
    ages_at_restore_hours: list[int]
    flagged_files: list[int]
    clean_mean: float
    threshold: int
    log10_bayes_factors: list[float]
    p_dirty: list[float]
    p_dirty_monotone: list[float]
    p_dirty_by_prior: list[DirtyByPrior]
    advice: list[AdviceRow]
    naive_snapshot: int
    r_floor_hours: float
    break_even_r: float | None = None
    default_r: float
    default_early_prior: float
    note: str


class AttackOption(CamelModel):
    id: str
    label: str
    blocks_encrypted: int
    work: float  # share of the work of encrypting each whole file
    entropy_bits: float


class ScanOption(CamelModel):
    id: str
    label: str
    reads: int  # clean-corpus block reads per snapshot


class ScanRow(CamelModel):
    """One attack pattern under one scan policy (app/intermittent.py)."""

    pattern: str
    policy: str
    p_file: float
    threshold: int
    files_to_alarm: int | None  # None: this test never alarms
    p_alarm: list[float]  # per snapshot, oldest first
    first_alarm: int | None
    threshold_pick: int  # newest snapshot whose expected count is under the line
    p_dirty: list[float]  # DCI-153's posterior fed with this scan's p_file


class DripRow(CamelModel):
    new_files: int
    p_alarm: float


class SweepRow(CamelModel):
    fb: float
    sample: int
    full: int
    changed: int


class IntermittentPanel(CamelModel):
    """What the scan panel draws: every number is computed here, the page only
    picks a row."""

    snapshots: list[int]
    ruined_by_snapshot: list[int]
    patterns: list[AttackOption]
    policies: list[ScanOption]
    rows: list[ScanRow]
    drip: list[DripRow]
    sweep: list[SweepRow]
    default_pattern: str
    default_policy: str
    note: str


class DetectResponse(_DropUnsetRestoreFields, CamelModel):
    trace: list[DetectState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    # Which scenario this trace is; "baseline" is the original incident.
    scenario: str = "baseline"
    # The restore-point panel, slow-start scenario only (DCI-153).
    restore: RestorePanel | None = None
    # The scan-policy panel, intermittent scenario only (DCI-223).
    intermittent: IntermittentPanel | None = None
    # Whether the clean copies are locked; snapshot-flood scenario only.
    locked: bool | None = None


class ScenarioInfo(CamelModel):
    """One selectable incident. The baseline ends with a named clean copy;
    failure scenarios end some other honest way."""

    id: str
    name: str
    summary: str
    # The one number to watch, and the value it must reach.
    hero_label: str
    hero_value: str
    # The array's snapshot retention window, illustrative hours.
    retention_hours: int
    sources: list[SourceLink] = Field(default_factory=list)
    # Page copy for the incident page while this scenario is selected, so
    # the intro and the two notes describe the trace beside them and carry
    # reading levels like the rest of the prose.
    heading: str = ""
    intro: str = ""
    map_note: str = ""
    counters_note: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to cyber recovery;
    # spell out jargon (entropy, dwell time, indicators of compromise,
    # immutability, RPO, false positive, forensic report) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str  # e.g. "99.99% detection accuracy"
    # Detection-map regions this category slots into (ids from anatomy.py).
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
