"""Data models for the Dell SafeBIOS digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, tamperedBytes, offHostVerdict,
verdictsDecidedOnHost, ...), so the React frontend can consume responses
directly. None of the fields here camelize ambiguously, so no explicit
aliases are needed. If you add one that does, pin it with
``Field(alias=...)`` and check frontend/src/types.ts by hand (see CLAUDE.md).

The subject is Dell SafeBIOS on a commercial PC, and in particular the
off-host BIOS verification the Dell Trusted Device application performs. The
subject is a decision, not a chassis, so the map is drawn the way the iDRAC
and Fort Zero twins draw theirs: as the parts that take part in the decision.
The device is on the left, with its firmware drawn below its operating system.
Dell's cloud, which holds the known-good measurements and does the comparing,
is on the right, and one strip between them marks the edge of the device.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, SerializerFunctionWrapHandler, model_serializer

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "os",         # Windows, the layer the agent runs in
    "agent",      # the Dell Trusted Device application
    "record",     # where a result is written on the device: registry, event log
    "capture",    # the folder a captured BIOS image is saved to
    "firmware",   # the BIOS image in flash: the thing being judged
    "selfcheck",  # the firmware's own checks and its own report of them
    "me",         # Intel ME / AMD Security Processor firmware
    "link",       # the edge of the device: everything that leaves crosses it
    "reference",  # the known-good measurements, held in Dell's cloud
    "verifier",   # the comparison, done in Dell's cloud
    "console",    # the customer's fleet console
]

#: Kinds that are part of the device. Everything else is outside it.
DEVICE_KINDS = frozenset(
    {"os", "agent", "record", "capture", "firmware", "selfcheck", "me"}
)
#: Device kinds that sit below the operating system.
FIRMWARE_KINDS = frozenset({"firmware", "selfcheck", "me"})
#: Kinds that are off the device.
OFF_HOST_KINDS = frozenset({"reference", "verifier", "console"})

# Phases, in order. Two checks run: one against clean firmware, one after
# the firmware has been altered. Between them is the stretch the twin dwells
# on, when the alteration is present and nothing on the device says so.
VerifyPhase = Literal[
    "idle",        # a managed PC, agent installed, nothing checked yet
    "measure",     # the agent measures the BIOS image
    "send",        # the measurement leaves the device
    "compare",     # Dell's cloud compares it with the known-good measurement
    "verdict",     # a pass comes back and is written down
    "tamper",      # the firmware is altered
    "selfreport",  # the machine reports itself healthy; the last verdict is stale
    "offline",     # offline-laptop scenario only: the scheduled check ends in code 13
    "remeasure",   # the next scheduled check measures and sends again
    "mismatch",    # the comparison fails, off the device
    "capture",     # the altered image is saved for forensics
    "notify",      # the fleet console is told
]

SelfReport = Literal["healthy", "unhealthy"]
Verdict = Literal["none", "pass", "fail"]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class TrustRegion(CamelModel):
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


class TrustMap(CamelModel):
    """The map of the decision, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[TrustRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class VerifyState(CamelModel):
    """One step of the verification story; pure data the renderer consumes."""

    step: int
    phase: VerifyPhase
    label: str
    description: str
    # Region ids in the map lit up at this step.
    active_regions: list[str]
    # Ground truth: bytes of the modelled BIOS image that differ from the
    # image Dell released. Computed from the image on every step.
    tampered_bytes: int = Field(ge=0)
    # What the firmware's own status code says about itself. Computed by
    # running the modelled image's own reporter.
    local_self_report: SelfReport
    # The measurement the agent last took (first 12 hex digits of a real
    # SHA-512 over the modelled image), or "" before the first one.
    measured_digest: str
    # The known-good measurement Dell holds for this BIOS version.
    reference_digest: str
    # The latest verdict issued, and where it was decided (a region id).
    off_host_verdict: Verdict
    verdict_decided_by: str | None = None
    # The command-line return code Dell documents for that verdict
    # (0 pass, 1 fail), or None before any verdict.
    result_code: int | None = None
    # Minutes since the latest verdict was issued.
    verdict_age_minutes: int = Field(ge=0)
    measurements_sent: int = Field(ge=0)
    verdicts_issued: int = Field(ge=0)
    # Verdicts decided by anything on the device. Exists to be zero.
    verdicts_decided_on_host: int = Field(ge=0)
    images_captured: int = Field(ge=0)
    console_alerts: int = Field(ge=0)
    # Minutes the alteration has been present without a failed verdict.
    undetected_tamper_minutes: int = Field(ge=0)
    # Illustrative minutes since the trace began.
    elapsed_minutes: int
    # UI dwell ticks; the long stage (the wait for the next check) gets more.
    cycle_cost: int = 1


class VerifyResponse(CamelModel):
    trace: list[VerifyState]
    # The scenario id (DCI-155); omitted for the default trace so its answer
    # is byte-for-byte what it was before scenarios existed.
    scenario: str | None = None

    @model_serializer(mode="wrap")
    def _drop_unset_scenario(self, handler: SerializerFunctionWrapHandler):
        data = handler(self)
        if isinstance(data, dict) and data.get("scenario", "") is None:
            del data["scenario"]
        return data

    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    # The trace page's landing prose, leveled like every other block of
    # text in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product;
    # spell out jargon (BIOS, UEFI, ME, SIEM, SOC, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Regions this category maps onto (ids from anatomy.py).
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


class ScenarioInfo(CamelModel):
    """One selectable trace for ``GET /api/verify?scenario=``."""

    id: str
    name: str
    summary: str


class WindowRequest(CamelModel):
    """The blind-window panel's three levers (DCI-155, ``app/window.py``)."""

    interval_h: float = Field(24.0, ge=1, le=168)
    boots_per_day: float = Field(0.0, ge=0, le=24)
    offline_share: float = Field(0.0, ge=0, le=0.9)


class WindowSummary(CamelModel):
    interval_h: float
    boots_per_day: float
    offline_share: float
    mean_h: float
    p95_h: float
    p99_h: float
    checks_per_device_per_day: float


class WindowAnswer(CamelModel):
    """The blind window for one setting, beside the trace's own worst case."""

    summary: WindowSummary
    trace_worst_case_h: float
    # Mean for each whole-hour interval 1..24 at these boots and offline
    # share, so the panel can draw the curve without asking 24 times.
    mean_by_interval_h: list[float]
    documented: dict[str, str]
    note: str


class WindowTable(CamelModel):
    """The worked table and what is documented, for GET /api/window."""

    rows: list[WindowSummary]
    trace_worst_case_h: float
    documented: dict[str, str]
    note: str


# --- the design comparison (TI-089, app/challenge.py) ---------------------------

class ChallengeOutcome(CamelModel):
    """One attacker's answer under one design, as the cloud judged it."""

    attacker: str
    attacker_name: str
    sent_digest: str
    verdict: Literal["pass", "fail"]
    differing_bytes: int
    false_passes: int  # 1 when an altered image passed
    verdicts_decided_on_host: int
    why: str


class ChallengeDesign(CamelModel):
    id: str
    name: str
    summary: str
    outcomes: list[ChallengeOutcome]
    false_passes: int


class ChallengeSource(CamelModel):
    """One thing read about the product, and how it was read."""

    text: str
    how_read: str
    url: str


class ChallengeAnswer(CamelModel):
    title: str
    assumption: str
    designs: list[ChallengeDesign]
    sources: list[ChallengeSource]
    reach_region_ids: list[str]


# --- the hash drawn on the map (DCI-336, app/evidence.py) -----------------------

class BlockChange(CamelModel):
    """One block of the modelled image and the byte offsets that differ from
    the released image."""

    name: str
    size: int
    changed: list[int]


class StepEvidence(CamelModel):
    """What the map draws about the hash at one trace step."""

    step: int
    phase: VerifyPhase
    block_changes: list[BlockChange]
    image_bytes: int
    bytes_changed: int
    # The whole 128-character digests; "" before the first measurement.
    measured_digest_full: str
    reference_digest_full: str
    digest_cells: int
    digest_bits: int
    digest_cells_differing: int
    digest_bits_differing: int


class EvidenceResponse(CamelModel):
    steps: list[StepEvidence]
    note: str
