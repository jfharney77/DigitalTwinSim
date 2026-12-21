"""Data models for the Dell SafeID with ControlVault twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire, so the React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): the hero counter and every multi-word field
carries an explicit ``camel(...)`` alias, so a change to the alias generator
cannot silently rename it. Checked by hand against ``frontend/src/types.ts``.

The subject is one enrolment and one sign-in, followed by a compromised host.
The map has two sides and a boundary between them: the host (everything the
operating system can read) and the ControlVault security chip with the readers
wired to it. Every byte the trace mentions is a ``Holding`` that sits in one
region, and the hero counter ``credentialBytesOnHost`` is the sum of the
credential holdings that sit in a host-side region. It exists to be 0.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "application",  # the sign-in screen: what asks "is this the user?"
    "os",           # the operating system's biometric service and the chip's driver
    "hostmemory",   # host RAM: readable by anything with full host privileges
    "hostdrive",    # the host drive: likewise
    "tpm",          # the discrete TPM: the other SafeID option, holds keys
    "link",         # the internal USB link: the boundary, and the only way across
    "processor",    # ControlVault's own processor
    "firmware",     # the ControlVault firmware it runs
    "securestore",  # ControlVault's own storage: templates and keys
    "fingerprint",  # fingerprint reader, wired to the chip
    "smartcard",    # contacted smart-card reader, wired to the chip
    "nfc",          # contactless (NFC) reader, wired to the chip
]

# Which side of the boundary a region is on. "host" is what software running
# on the laptop can read; "tpm" is a separate chip on the host's board;
# "boundary" is the link; "vault" is the ControlVault chip and its readers.
Zone = Literal["host", "tpm", "boundary", "vault"]

# The trace, in order. Phases never regress.
SignInPhase = Literal[
    "idle",        # laptop on, nothing enrolled
    "enrol",       # a finger is enrolled: captured by the reader, into the chip
    "store",       # template sealed in the chip; a handle goes to the host
    "capture",     # sign-in: a finger touches the sensor
    "match",       # compared inside the chip against the stored template
    "assert",      # the host gets an answer; the TPM-held key signs
    "compromise",  # malware with full host privileges reads memory and drive
    "limits",      # what the boundary does not promise: ReVault
    "aftermath",   # what was taken, and what was not
]

# What kind of thing a holding is.
#   credential: a secret that proves who the user is and outlives a session
#               (biometric sample, template, private key, the chip's own keys)
#   reference:  a pointer or an answer that is useless without the chip
#               (object handle, match result)
#   session:    a short-lived token minted after a successful sign-in
HoldingClass = Literal["credential", "reference", "session"]

MatchResult = Literal["none", "match"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class VaultRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    zone: Zone = "host"
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class SafeIdAnatomy(CamelModel):
    """The credential map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[VaultRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class Holding(CamelModel):
    """Some bytes, and the one region they sit in at this step."""

    id: str
    label: str
    region_id: str = camel("regionId")
    size_bytes: int = camel("sizeBytes", ge=0)
    klass: HoldingClass


class Crossing(CamelModel):
    """One message that crosses the link at this step."""

    direction: Literal["to-vault", "to-host"]
    label: str
    size_bytes: int = camel("sizeBytes", ge=0)
    klass: Literal["command", "reference", "credential"]


class SignInState(CamelModel):
    """One moment of the trace; pure data the renderer consumes."""

    step: int
    phase: SignInPhase
    label: str
    description: str
    active_regions: list[str] = camel("activeRegions")

    # Everything the trace says exists at this step, and where it is.
    holdings: list[Holding]
    # What crossed the link during this step.
    crossings: list[Crossing]

    # The hero counter: credential bytes in a host-side region. Computed from
    # the holdings and the anatomy's zones; exists to be 0.
    credential_bytes_on_host: int = camel("credentialBytesOnHost", ge=0)
    # Running total of credential bytes sent across the link towards the
    # host. Also computed, also exists to be 0.
    credential_bytes_crossed_to_host: int = camel("credentialBytesCrossedToHost", ge=0)
    credential_bytes_in_vault: int = camel("credentialBytesInVault", ge=0)
    credential_bytes_in_tpm: int = camel("credentialBytesInTpm", ge=0)
    # What the host does hold: handles and answers (useless without the
    # chip), and after sign-in a session token (useful to a thief, for a
    # while). Neither is hidden by SafeID.
    reference_bytes_on_host: int = camel("referenceBytesOnHost", ge=0)
    session_bytes_on_host: int = camel("sessionBytesOnHost", ge=0)

    templates_enrolled: int = camel("templatesEnrolled", ge=0)
    handles_on_host: int = camel("handlesOnHost", ge=0)
    match_result: MatchResult = camel("matchResult")
    signed_in: bool = camel("signedIn")

    # The compromised-host steps: malware running with full host privileges,
    # and how much host memory and drive it has read (illustrative sizes).
    host_compromised: bool = camel("hostCompromised")
    malware_read_gb: float = camel("malwareReadGb", ge=0)
    # Bytes of credential-class data the malware found. Computed as the
    # credential bytes inside the regions it can read.
    credential_bytes_found: int = camel("credentialBytesFound", ge=0)

    # Illustrative clock, milliseconds since the start.
    elapsed_ms: int = camel("elapsedMs", ge=0)
    # UI dwell ticks; the longest stage gets the most.
    cycle_cost: int = camel("cycleCost", default=1)


class DesignRow(CamelModel):
    """The same enrolled fingerprint under a different design."""

    id: str
    label: str
    template_region: str = camel("templateRegion")
    matcher_region: str = camel("matcherRegion")
    credential_bytes_on_host: int = camel("credentialBytesOnHost", ge=0)
    basis: str


class SignInResponse(CamelModel):
    trace: list[SignInState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    designs: list[DesignRow]
    host_memory_gb: float = camel("hostMemoryGb")
    host_drive_gb: float = camel("hostDriveGb")
    intro_title: str = camel("introTitle", default="")
    intro: str = ""


# --- retiring the laptop (app/retire.py) -----------------------------------

# How far a removal or a survival is supported.
#   read:    a page opened for this twin says it
#   reading: the twin's inference from what the pages say, or a choice to
#            count data as still there where nothing read says otherwise
#   excerpt: an assumption; the source was seen only as a search excerpt
SourceState = Literal["read", "reading", "excerpt"]


class RetireEffect(CamelModel):
    """One thing one action takes off the laptop, and how well that is known."""

    holding_id: str = camel("holdingId")
    state: SourceState
    basis: str


class RetireAction(CamelModel):
    id: str
    label: str
    summary: str
    removes: list[RetireEffect]
    # What a reader might expect it to remove, and why the planner does not.
    leaves: str
    leaves_state: SourceState = camel("leavesState")


class RetireKept(CamelModel):
    """A holding still on the laptop after the chosen actions."""

    holding_id: str = camel("holdingId")
    # Actions that would remove it; empty means no listed action does.
    removable_by: list[str] = camel("removableBy")
    reason: str
    state: SourceState


class RetireImplant(CamelModel):
    """Altered ControlVault firmware, shown only if the reader supposes it.
    Not part of the trace's ledger and not counted in any byte total."""

    label: str
    region_id: str = camel("regionId")
    removable_by: list[str] = camel("removableBy")
    note: str
    state: SourceState
    fixed_versions: str = camel("fixedVersions")


class RetireOrderStep(CamelModel):
    # None for the step taken away from the laptop.
    action_id: str | None = camel("actionId", default=None)
    title: str
    why: str
    state: SourceState


class RetireResponse(CamelModel):
    actions: list[RetireAction]
    applied: list[str]
    # The trace's final ledger, and what is left of it.
    start: list[Holding]
    remaining: list[Holding]
    kept: list[RetireKept]
    credential_bytes_remaining: int = camel("credentialBytesRemaining", ge=0)
    user_credential_bytes: int = camel("userCredentialBytes", ge=0)
    factory_key_bytes: int = camel("factoryKeyBytes", ge=0)
    session_bytes_remaining: int = camel("sessionBytesRemaining", ge=0)
    credential_bytes_on_host: int = camel("credentialBytesOnHost", ge=0)
    implant: RetireImplant
    order: list[RetireOrderStep]
    intro: str
    order_note: str = camel("orderNote")
    sources: list[SourceLink]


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


# --- fingers, tries and the false-accept budget (DCI-290) ---------------------


class BiometricSensor(CamelModel):
    """One of Microsoft's reader classes. The rates are certification limits."""

    id: str
    label: str
    definition: str
    far_limit: float
    frr_limit: float


class ImpostorRow(CamelModel):
    sensor: str
    fingers: int
    tries: int
    probability: float
    one_in: float


class PinRow(CamelModel):
    digits: int
    tries: int
    probability: float
    one_in: float


class FleetCase(CamelModel):
    """A day of sign-ins for the fleet under one set of reject rates."""

    id: str
    label: str
    frr_good: float
    frr_bad: float
    bad_day: float
    average_frr: float
    first_try_failures: float
    fallbacks_clustered: float
    fallbacks_independent: float
    ratio: float


class BiometricSource(CamelModel):
    label: str
    url: str
    supports: str


class BiometricsResponse(CamelModel):
    sensors: list[BiometricSensor]
    default_sensor: str
    default_fingers: int
    default_tries: int
    max_fingers: int
    max_tries: int
    impostor: list[ImpostorRow]
    pins: list[PinRow]
    tpm_lock_failures: int
    tpm_forget_minutes: int
    pin_challenge_after: int
    tpm_burst: PinRow
    users: int
    signins_per_day: int
    fleet: list[FleetCase]
    finding: str
    floor: str
    lockout: str
    fleet_note: str
    sources: list[BiometricSource]
