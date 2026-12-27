"""The voucher-missing scenario (TI-034): the device arrives before its owner
has registered it.

Same purity rule as ``engine.py`` (no FastAPI, no IO, no timers, no
randomness). Nothing fails here. One of four devices has no ownership voucher
loaded, so no owner is registered for it at the rendezvous server, and it
waits and retries until head office acts. It is not quarantined, nobody swaps
it, and the site is not visited again.

What is sourced and what is not: the FDO protocol steps (the owner registers
with the rendezvous server, TO0; the device asks it for its owner, TO1, and
gets RESOURCE_NOT_FOUND when no registration exists, then tries again; device
and owner then verify each other, TO2), the 120 s ± 30 s fallback delay when a
device's rendezvous instructions name none, Dell's public rendezvous server,
the voucher having to be uploaded before onboarding, and a token fault in 2025
that stopped Dell's voucher upload by token. The four-hour wait, every other
timing, and what the Orchestrator's console shows meanwhile are not sourced.
"""

from __future__ import annotations

from .engine import ENDPOINTS, simulate
from .leveling import L
from .models import (
    ComparisonRow,
    PlatformRegion,
    ScenarioInfo,
    SourceLink,
    VoucherState,
)

VOUCHER_MISSING = "voucher-missing"

# The unit whose voucher was never loaded. Which one is arbitrary.
LATE = "endpoint-e4"

_ALL = [f"endpoint-{e}" for e in ENDPOINTS]
_READY = [e for e in _ALL if e != LATE]

# Illustrative: when the four devices first ask, and when head office loads the
# missing voucher. The wait between them is invented; no interval is promised.
_FIRST_ASK_S = 180
_LOADED_S = 4 * 3600

# A scenario-only block of the map, between the WAN and the Orchestrator and
# above the onboarding gate. The default anatomy does not carry it.
RENDEZVOUS = PlatformRegion(
    id="rendezvous", kind="identity", label="Rendezvous",
    x=26, y=3, w=12, h=13,
    description=L(
        novice=(
            "This is the rendezvous server, a meeting point. A new device does "
            "not know which company bought it, so it asks here. The company's "
            "control system must already have left a note here saying 'this "
            "device is mine, find me at this address'. If there is no note, the "
            "answer is that no owner is known, and the device asks again later. "
            "Dell runs a public one on the internet, and a company can run its "
            "own instead."
        ),
        standard=(
            "The rendezvous server, FDO's (FIDO Device Onboard) meeting "
            "point. The owner registers each device it holds a voucher for, "
            "and a device that wakes asks here where its owner is. It answers "
            "from those registrations and from nothing else: with none, it "
            "returns an error and the device tries again later. Dell runs a "
            "public rendezvous server, and a local one is an option. It "
            "appears in this scenario only."
        ),
        expert=(
            "FDO rendezvous: TO0 registrations from owners, TO1 lookups from "
            "devices. No registration, RESOURCE_NOT_FOUND. Dell public or "
            "local."
        ),
    ),
)

COMPARISON = [
    ComparisonRow(
        case="Attestation fails",
        wrong=L(
            novice="The device, or its digital receipt, does not check out",
            standard="A bad identity: the device or its voucher does not check out",
            expert="Bad identity or voucher mismatch",
        ),
        acts=L(
            novice="Head office opens a case, and someone at the site swaps the box",
            standard="Head office, then someone on site to swap the unit",
            expert="Central case, then an on-site swap",
        ),
        goes_back=L(
            novice="Yes, in this model. One cause Dell lists is fixed from head office",
            standard="Yes in that trace; one documented cause is fixed centrally",
            expert="Yes (owner-key mismatch excepted)",
        ),
    ),
    ComparisonRow(
        case="Voucher missing",
        wrong=L(
            novice="A record is missing, and the device has not been checked at all",
            standard="A missing record: the device has not been checked yet",
            expert="No TO0 registration; unit unverified",
        ),
        acts=L(
            novice="Head office only, by loading the digital receipt",
            standard="Head office only: load the voucher",
            expert="Central: upload voucher",
        ),
        goes_back=L(
            novice="No. It stays where it is and nobody at the site does anything",
            standard="No. It stays plugged in and onboards where it is",
            expert="No",
        ),
    ),
]

SOURCES = [
    SourceLink(
        label=(
            "FIDO Device Onboard spec v1.1: TO0 registration, TO1 lookup and "
            "its RESOURCE_NOT_FOUND error, retry delays"
        ),
        url=(
            "https://fidoalliance.org/specs/FDO/FIDO-Device-Onboard-PS-v1.1-"
            "20220419/FIDO-Device-Onboard-PS-v1.1-20220419.html"
        ),
    ),
    SourceLink(
        label=(
            "Dell NativeEdge Orchestrator User's Guide: secure device onboard "
            "with FDO (the voucher is uploaded before onboarding)"
        ),
        url=(
            "https://www.dell.com/support/manuals/en-us/native-edge-or-solutions/"
            "nativeedge-orchestrator-ug/secure-device-onboard-with-fdo?guid=guid-"
            "b41dfbd8-b3b3-46e4-9ccc-5ff29d366545&lang=en-us"
        ),
    ),
    SourceLink(
        label="Dell KB 000319166: connectivity to the Dell public rendezvous server",
        url="https://www.dell.com/support/kbdoc/en-us/000319166/dell-nativeedge-how-to-verify-connectivity-to-dell-public-rendezvous-server",
    ),
    SourceLink(
        label=(
            "Dell KB 000333293: a 2025 access-token fault stopped voucher "
            "upload by token; manual upload was the workaround"
        ),
        url="https://www.dell.com/support/kbdoc/en-us/000333293/dell-nativeedge-upload-token-with-cannot-decode-token-error",
    ),
]

VOUCHER_INFO = ScenarioInfo(
    id=VOUCHER_MISSING,
    title="The device arrives before its voucher",
    summary=(
        "One of the four is genuine, powered and connected, but head office "
        "never loaded its ownership voucher. It waits while the other three "
        "serve, and onboards where it stands once the voucher is loaded."
    ),
    hero_label="waiting for an owner",
    intro=L(
        novice=(
            "The same four devices arrive at the same site. Nothing is broken "
            "this time. Before a new device can be set up, head office has to "
            "load its digital receipt, called an ownership voucher, so that the "
            "meeting point on the network knows who owns it. For one device "
            "that was not done. Watch it sit there with its lights on while the "
            "other three go to work. Nobody at the shop can fix this, and "
            "nobody there needs to: when head office loads the receipt, the "
            "waiting device finishes on its own. The shop manager still does "
            "one thing all day, which is plugging the devices in."
        ),
        standard=(
            "Zero touch has a precondition: the owner registered the device "
            "before the crate was opened. Here one of four ownership vouchers "
            "was never loaded. The device is powered and connected, the "
            "rendezvous server has no owner for it, and it retries. No "
            "attestation fails, nothing is quarantined and nothing goes back. "
            "Three devices onboard on the usual clock; the fourth waits for "
            "head office and then onboards with no second site visit."
        ),
        expert=(
            "Three of four vouchers registered (TO0). The fourth unit's TO1 "
            "gets RESOURCE_NOT_FOUND and loops until the voucher is uploaded "
            "centrally. No quarantine, no RMA, no second visit."
        ),
    ),
    sources=SOURCES,
    illustrative=(
        "Sourced: the owner registers with the rendezvous server and the "
        "device asks it for its owner (FDO), the error when there is no "
        "registration, that the device tries again, the 120 s ± 30 s fallback "
        "delay when its instructions name none, the voucher having to be "
        "uploaded before onboarding, Dell's public rendezvous server. "
        "Illustrative: that a voucher was missed, the four-hour wait and every "
        "other timing. Not known: what NativeEdge's console shows for a device "
        "that is asking and has no voucher, and what retry delay Dell sets. "
        "Dell can fetch vouchers into the Orchestrator with an access token, "
        "which should make this rare. It can still happen when that fetch "
        "fails (a token fault in 2025 did that for a while), or when vouchers "
        "are uploaded by hand, as at sites cut off from the internet, and one "
        "is left out."
    ),
)


def _state(step: int, *, trusted: list[str], online: int, deployed: list[str],
           waiting: bool, central: int, progress: int, elapsed: int,
           operator: int = 1, waited_until: int | None = None,
           **kw) -> VoucherState:
    waited = 0 if elapsed < _FIRST_ASK_S else (waited_until or elapsed) - _FIRST_ASK_S
    return VoucherState(
        step=step,
        operator_actions=operator,
        endpoints_online=online,
        endpoint_trust={e: e in trusted for e in _ALL},
        trust_established=bool(trusted),
        deployed_to=list(deployed),
        waiting_endpoints=[LATE] if waiting else [],
        central_actions=central,
        waiting_seconds=waited,
        progress_percent=progress,
        elapsed_seconds=elapsed,
        **kw,
    )


def simulate_voucher_missing() -> list[VoucherState]:
    """Four crates, three vouchers, as pure data.

    The crate step is the happy path's, verbatim. The plug-in step is the same
    act at the same second, with its own words: the happy path says every
    voucher was loaded, which is what is not true here.
    """
    crated = VoucherState(**simulate()[0].model_dump(), endpoint_trust={e: False for e in _ALL})
    claimed_at = _LOADED_S + 240
    everything = ["network", "identity", "orchestrator", "blueprint",
                  "catalog", "policy", "observability"]
    return [
        crated,
        _state(
            1, phase="power",
            label="Power and a network cable, on all four",
            description=L(
                novice=(
                    "The shop manager plugs all four devices into power and the "
                    "network, which is the whole on-site job. The counter goes "
                    "from zero to one. What the manager cannot know is that "
                    "head office loaded the digital receipts for only three of "
                    "the four boxes. All four look the same and all four light "
                    "up."
                ),
                standard=(
                    "Someone on site plugs in all four devices: one on-site "
                    "act, as on the happy path. Centrally, only three of the "
                    "four ownership vouchers were loaded into the Orchestrator, "
                    "so only three have an owner registered at the rendezvous "
                    "server. Nothing on site shows which box is the fourth."
                ),
                expert=(
                    "Plug-in as usual. Three of four vouchers uploaded and "
                    "registered; no on-site indication of which is missing."
                ),
            ),
            active_regions=_ALL + ["network"],
            trusted=[], online=0, deployed=[], waiting=False, central=0,
            progress=5, elapsed=120,
        ),
        _state(
            2, phase="looking",
            label="All four ask for their owner; three get an answer",
            description=L(
                novice=(
                    "Each new device first asks the meeting point, the "
                    "rendezvous server, who owns it. Three are told where to "
                    "find the company's control system. The fourth is told that "
                    "no owner is known for it. That is not a failed security "
                    "check. No check has happened yet, because there is nobody "
                    "to check it with. The device keeps its lights on and will "
                    "ask again."
                ),
                standard=(
                    "Each device asks the rendezvous server where its owner is "
                    "(FDO's TO1 exchange). Three were registered when their "
                    "vouchers were loaded, and get an address. For the fourth "
                    "there is no registration, so the server returns an error, "
                    "'owner connection info for GUID is not found', and the "
                    "device will try again. Nothing has been verified and "
                    "nothing has been refused."
                ),
                expert=(
                    "TO1: three resolve an owner; the fourth gets "
                    "RESOURCE_NOT_FOUND and schedules a retry."
                ),
            ),
            active_regions=_ALL + ["network", "rendezvous"],
            trusted=[], online=0, deployed=[], waiting=True, central=0,
            progress=10, elapsed=_FIRST_ASK_S, cycle_cost=2,
        ),
        _state(
            3, phase="attest",
            label="Three prove what they are; the fourth has nobody to tell",
            description=L(
                novice=(
                    "The three devices that found their owner now prove they "
                    "are the machines Dell built, and check in turn that they "
                    "are talking to the right owner. The fourth cannot start "
                    "this step. It may be perfectly good, but nobody is "
                    "listening for it yet."
                ),
                standard=(
                    "The three go to their owner and the two verify each other "
                    "(FDO's TO2). It is the longest stage, as before. The "
                    "fourth cannot reach it: attestation is a conversation with "
                    "an owner, and it has none. It holds its factory software "
                    "and no secrets."
                ),
                expert=(
                    "TO2 for three. The fourth never reaches TO2: unverified, "
                    "not failed."
                ),
            ),
            active_regions=_READY + ["network", "identity", "orchestrator"],
            trusted=[], online=0, deployed=[], waiting=True, central=0,
            progress=20, elapsed=300, cycle_cost=5,
        ),
        _state(
            4, phase="onboard",
            label="The Orchestrator claims three",
            description=L(
                novice=(
                    "The control system takes the three checked devices into "
                    "the company's collection, at the same time as it would on "
                    "a good day. The online counter goes to three. It does not "
                    "hold them back for the fourth."
                ),
                standard=(
                    "The Orchestrator claims the three that attested, at the "
                    "same second as on the happy path. Each claim depends on "
                    "that device's own proof, so none waits for the fourth."
                ),
                expert="Three claimed on the happy path's clock.",
            ),
            active_regions=_READY + ["network", "identity", "orchestrator"],
            trusted=_READY, online=3, deployed=[], waiting=True, central=0,
            progress=35, elapsed=360, cycle_cost=2,
        ),
        _state(
            5, phase="waiting",
            label="Three serving, one still asking",
            description=L(
                novice=(
                    "The three claimed devices download their software and get "
                    "to work; this model shows that in one step. The fourth "
                    "still has its lights on and is still asking every so "
                    "often. The shop manager sees a box that looks fine and "
                    "does nothing. No alarm in this story names it as broken, "
                    "because it is not broken. What the control system's screen "
                    "shows about it is not something Dell has published."
                ),
                standard=(
                    "The three take OS, blueprint and workloads and are "
                    "managed; this trace compresses those stages into one. The "
                    "fourth keeps retrying. When a device's rendezvous "
                    "instructions name no delay, FDO has it wait 120 s, give or "
                    "take 30, before the next round; what Dell configures is "
                    "not published, and neither is what the console shows for "
                    "such a device. Dell's guide has the serial listed once the "
                    "voucher is uploaded, so there is no reason to expect an "
                    "entry for this one."
                ),
                expert=(
                    "Three managed. Fourth in the TO1 retry loop (FDO fallback "
                    "120 ± 30 s); console presentation unpublished."
                ),
            ),
            active_regions=_ALL + ["rendezvous", *everything],
            trusted=_READY, online=3, deployed=_READY, waiting=True, central=0,
            progress=75, elapsed=780,
        ),
        _state(
            6, phase="registered",
            label="Head office loads the missing voucher",
            description=L(
                novice=(
                    "Hours later (an invented figure) someone at head office "
                    "notices that the site is one device short and loads the "
                    "missing digital receipt. The control system then leaves "
                    "its note at the meeting point. That is one action at head "
                    "office. Nobody at the shop is called, and the count of "
                    "on-site actions stays at one."
                ),
                standard=(
                    "About four hours on (illustrative), an administrator loads "
                    "the fourth voucher and the Orchestrator registers it with "
                    "the rendezvous server (FDO's TO0). One central action; "
                    "operator actions stays at one. The device does not know "
                    "yet. It will find out the next time it asks."
                ),
                expert=(
                    "Voucher uploaded centrally, TO0 registers it. Device "
                    "learns at its next TO1."
                ),
            ),
            active_regions=["orchestrator", "rendezvous"],
            trusted=_READY, online=3, deployed=_READY, waiting=True, central=1,
            progress=75, elapsed=_LOADED_S, cycle_cost=2,
        ),
        _state(
            7, phase="proving",
            label="The next try finds an owner, and the fourth attests",
            description=L(
                novice=(
                    "The fourth device asks again, and this time the meeting "
                    "point has an answer. It now goes through the same security "
                    "check the other three did. Waiting did not earn it any "
                    "trust: it still has to prove what it is, and until it has, "
                    "it gets nothing."
                ),
                standard=(
                    "The device's next retry gets an owner address, and it "
                    "attests exactly as the others did. The voucher only says "
                    "who may claim it; the device is trusted when the check "
                    "passes and not before, and no blueprint or workload has "
                    "been sent to it."
                ),
                expert="TO1 resolves; TO2 runs. No payload before the verdict.",
            ),
            active_regions=[LATE, "network", "rendezvous", "identity", "orchestrator"],
            trusted=_READY, online=3, deployed=_READY, waiting=True, central=1,
            progress=80, elapsed=_LOADED_S + 180, cycle_cost=5,
        ),
        _state(
            8, phase="claimed",
            label="The fourth joins the estate where it stands",
            description=L(
                novice=(
                    "The check passes and the control system takes the fourth "
                    "device in. It is on the same shelf, on the same cables. "
                    "Nothing was unplugged, sent back or replaced."
                ),
                standard=(
                    "The check passes and the Orchestrator claims the fourth "
                    "device: endpoints online reaches four. It onboards from "
                    "where it has been all along, with no return and no second "
                    "visit."
                ),
                expert="Fourth claimed in place: online 4.",
            ),
            active_regions=[LATE, "network", "identity", "orchestrator"],
            trusted=_ALL, online=4, deployed=_READY, waiting=False, central=1,
            waited_until=claimed_at, progress=85, elapsed=claimed_at, cycle_cost=2,
        ),
        _state(
            9, phase="managed",
            label="Managed: four online, one visit, one call to head office",
            description=L(
                novice=(
                    "The fourth device has its software and its work. The site "
                    "ends where the good day ends, with four devices running. "
                    "The difference is that it took hours longer for one of "
                    "them, and that someone at head office had to act once."
                ),
                standard=(
                    "The fourth takes OS, blueprint and workloads, and the site "
                    "ends where the happy path ends: four online, fully brought "
                    "up, one on-site act. The cost was the hours the device "
                    "waited and one central action."
                ),
                expert="End state equals the happy path; plus one central action.",
            ),
            active_regions=_ALL + everything,
            trusted=_ALL, online=4, deployed=_ALL, waiting=False, central=1,
            waited_until=claimed_at, progress=100,
            elapsed=claimed_at + 420,
        ),
    ]
