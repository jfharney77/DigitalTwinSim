"""The narrated tour of PowerProtect One — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats that
start on the whole map, go down through the control plane into the two
engines it spans, follow one policy as it makes its own storage, and come
back out. The frontend player owns the clock; nothing here knows about time,
IO or the web (AST-checked in ``tests/test_tour.py``, the same rule as
``engine.py``).

The signature beat is ``policy-makes-its-storage``: saving a policy creates
its storage unit, with both engines lit under the one control plane and no
value carried between consoles. Every claim the scripts make is one the
engine, the anatomy or ``tests/test_engine.py`` already makes; the trace
index named in each beat is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``PlatformAnatomy`` is unchanged:

    0  the control plane, its services, and the ghost of the second console
    1  what the control plane governs: both engines, DD Boost, the assets,
       the third-party tool and the appliance
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import PlatformAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "policy-makes-its-storage"

_CONTROL = 0
_GOVERNED = 1

_CONTROL_KINDS = {"ghost", "control", "access", "insight", "lifecycle"}
_ASSETS = ["assets-vm", "assets-db", "assets-nas"]
_STORE = ["protection-store", "retention-lock"]


def layer_map(anatomy: PlatformAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {
        r.id: (_CONTROL if r.kind in _CONTROL_KINDS else _GOVERNED)
        for r in anatomy.regions
    }


def build_tour(anatomy: PlatformAnatomy) -> Tour:
    """The PowerProtect One tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="one-console-two-engines",
            title="One band over two engines",
            script=L(
                novice=(
                    "This map shows a backup system, Dell's PowerProtect One. "
                    "Backing up data has usually taken two products. One is "
                    "software that knows what to protect and when; you can "
                    "see its three boxes on the left. The other is storage "
                    "that keeps the copies, on the right. Across the top runs "
                    "a single long band. That is the one place both are "
                    "managed from, which engineers call a control plane. "
                    "Above it, drawn with a dashed outline, is a second "
                    "screen that separate products would need and this one "
                    "does not have. Nothing is switched on yet."
                ),
                standard=(
                    "PowerProtect One on one map. Left, the orchestration "
                    "half, what PowerProtect Data Manager does: inventory, "
                    "policy engine, scheduler. Right, the protection storage "
                    "half, what PowerProtect Data Domain does: the store, "
                    "retention lock, storage units, DD Boost. One band spans "
                    "both, the control plane, and nothing else does. The "
                    "dashed box above the storage side is the console a "
                    "separate Data Domain would have. Dark for now."
                ),
                expert=(
                    "PPDM half left, DD half right, one control plane across. "
                    "Dashed: the DD console that is not here. Dark."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_CONTROL,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="identity-once",
            title="Set up once, sign in once",
            script=L(
                novice=(
                    "The system is on and has been set up, which took one "
                    "reviewer under ten minutes. Now the administrator "
                    "decides who may sign in. Staff use their normal company "
                    "accounts, plus a six-digit code from a phone app as a "
                    "second check. This is done one time and covers the whole "
                    "machine. Look at the dashed box: it has lit up. With two "
                    "separate products, all of this would be done again on a "
                    "second screen, and an account removed from one product "
                    "could be forgotten on the other. That is the first of "
                    "six such repeats this tour will count."
                ),
                standard=(
                    "Day one is done; StorageReview had its unit usable in "
                    "under ten minutes. Identity is now set once for both "
                    "halves: single sign-on to the company's identity "
                    "provider, multi-factor authentication, roles and an "
                    "audit log. The ghost console lights because the "
                    "two-product counterfactual crosses its first seam here, "
                    "identity configured twice. One sign-in now reaches "
                    "policies and storage alike, so the second factor "
                    "matters more than it did."
                ),
                expert=(
                    "SSO, MFA, RBAC, audit: once. Ghost lit: cf seam 1, "
                    "identity twice."
                ),
            ),
            camera=frame("second-console", "control-plane", "access", "dashboard", "updater"),
            region_ids=["second-console", "control-plane", "access"],
            layer_reveal=_CONTROL,
            trace_cursor=2,
            duration_ms=24_000,
        ),
        TourStep(
            id="found-not-protected",
            title="Found is not protected",
            script=L(
                novice=(
                    "We have moved down into the left-hand half, the part "
                    "that decides what to back up. It has just been told "
                    "where the company's computing lives and has built a "
                    "list: virtual machines, databases and shared file "
                    "storage, 240 items in this made-up example. Each item is "
                    "called an asset. The list shows something useful and a "
                    "little uncomfortable. All 240 have been found and none "
                    "is protected, because no rule covers them yet. Finding "
                    "something and protecting it are two separate steps."
                ),
                standard=(
                    "Down into the orchestration half. Assets have been "
                    "added to the inventory: 240 in this illustrative "
                    "estate, across virtual machines, databases and NAS. "
                    "assetsDiscovered is 240 and assetsProtected is 0. "
                    "Nothing on the storage side exists for them yet. The "
                    "discovery mechanics are Data Manager's; the review of "
                    "PowerProtect One says only that assets are added before "
                    "a policy is assigned."
                ),
                expert="Inventory: 240 assets, 0 protected, no storage object yet.",
            ),
            camera=frame("asset-inventory", "policy-engine", "scheduler", *_ASSETS),
            region_ids=["asset-inventory", *_ASSETS],
            layer_reveal=_GOVERNED,
            trace_cursor=3,
            duration_ms=22_000,
        ),
        TourStep(
            id="one-policy",
            title="The policy is written once",
            script=L(
                novice=(
                    "Here the administrator writes the rule, which backup "
                    "people call a policy. It lists the assets it covers, how "
                    "often they are copied, during which hours, and how long "
                    "each copy is kept. It can also demand that copies be "
                    "locked so that nobody can delete them early, not even "
                    "someone with full administrator rights. That lock is "
                    "what saves the backups if an attacker steals a password. "
                    "Everything is written in one form. For the rest of this "
                    "tour, watch what the machine does with that one form."
                ),
                standard=(
                    "The policy: which assets, backup type and frequency, "
                    "synthetic-full schedule, execution window, retention "
                    "period and retention lock, with replication, vaulting, "
                    "cloud tiering and archiving as options. It is the only "
                    "place in the trace where protection intent is written "
                    "down. policiesDefined is 1, revision 1, and it has not "
                    "yet been acted on."
                ),
                expert="Policy r1: assets, schedule, window, retention, lock. Not yet acted on.",
            ),
            camera=frame("control-plane", "asset-inventory", "policy-engine", "scheduler"),
            region_ids=["control-plane", "asset-inventory", "policy-engine"],
            layer_reveal=_GOVERNED,
            trace_cursor=4,
            question=TourQuestion(
                prompt=L(
                    novice="The backup rules have been written down as one policy, but nothing has acted on them yet. The copies will need a space of their own on the storage half of the product. Who do you think makes that space?",
                    standard="The policy is written and not yet acted on. Its copies need a storage unit on the Data Domain half. Who creates it?",
                    expert="Policy defined. Who creates its storage unit?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="A storage administrator makes it on a separate storage screen, and then types its address and login details into the backup software",
                        standard="A storage administrator creates it in the storage console, then enters its address and credentials into the policy side",
                        expert="A storage admin, in the storage console, then credentials are entered",
                    )),
                    TourChoice(text=L(
                        novice="Nobody makes it yet. The space only appears later, when the first backup job runs and has data to put there",
                        standard="Nobody yet: it is created when the first backup job runs and has data to write",
                        expert="Deferred to the first backup job",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="Nobody has to. Saving the policy creates its storage unit by default, with the limits and the lock that the policy asked for",
                        standard="Saving the policy creates its storage unit by default, with the retention lock the policy asked for",
                        expert="Saving the policy creates its storage unit by default",
                    )),
                ],
                explanation=L(
                    novice="Saving the policy creates its storage unit by default, although an existing one can be chosen. The unit comes with its size limits, its cap on simultaneous jobs and the lock the policy asked for. Both halves of the product light up, and the only thing between them is the control plane. With two separate products this is the first gap everyone meets. An account for the backup software is made on the storage, and its address and login details are typed into the backup software by hand. Here the count of manual hand-offs is 0, and for the two-product way it is 2.",
                    standard="Saving the policy creates its storage unit by default (an existing unit can be chosen), with quotas, stream limits and the retention lock the policy asked for. Both engines are lit and only the control plane is between them. On separately deployed products a DD Boost user is created on the Data Domain and its address and credentials are entered into Data Manager. manualHandoffs is 0; the counterfactual is at 2.",
                    expert="Created by default on save (an existing unit can be chosen): quotas, stream limits, requested retention lock. Two-product seam: DD Boost user on the Data Domain, credentials into Data Manager. manualHandoffs 0, counterfactual 2.",
                ),
            ),
            duration_ms=22_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The policy makes its own storage",
            script=L(
                novice=(
                    "This is the moment the product exists for. The rule has "
                    "been saved, and on the right the storage half has "
                    "immediately set aside a space for its copies, called a "
                    "storage unit, with a size limit and the lock the rule "
                    "asked for. Both halves are lit, and the only thing "
                    "joining them is the band across the top. Nobody opened "
                    "a second screen. Nobody copied an address or a password "
                    "from one product to the other. With separate products "
                    "that copying is a real task, and the dashed box is lit "
                    "to mark it. Here the count of hand-offs is still zero."
                ),
                standard=(
                    "One control plane. Saving the policy has created its "
                    "storage unit by default: quotas, stream limits, and the "
                    "retention lock the policy asked for, on the Data Domain "
                    "half. Both engines are lit and the only thing between "
                    "them is the control plane. On separately deployed "
                    "products this is the seam everyone meets first: a DD "
                    "Boost user is created on the Data Domain and its "
                    "address and credentials are entered into Data Manager. "
                    "The ghost console is lit for that. manualHandoffs is 0; "
                    "the counterfactual is at 2."
                ),
                expert=(
                    "Policy save provisions the SU. Both engines lit under "
                    "one control plane. manualHandoffs 0; cf 2 (register DD "
                    "in PPDM)."
                ),
            ),
            camera=frame(
                "second-console", "control-plane", "policy-engine", "su-policy", *_STORE,
            ),
            region_ids=[
                "second-console", "control-plane", "policy-engine", "su-policy", *_STORE,
            ],
            layer_reveal=_GOVERNED,
            trace_cursor=5,
            duration_ms=30_000,
        ),
        TourStep(
            id="first-full-still-slow",
            title="The first backup is as slow as ever",
            script=L(
                novice=(
                    "Now the rule runs for the first time. Every one of the "
                    "240 assets is read in full and sent across to the "
                    "storage, through a method called DD Boost that avoids "
                    "sending anything the storage already holds. On a first "
                    "run it holds nothing, so nearly everything is sent. In "
                    "this example it takes about nine hours. It is the "
                    "longest step in the whole story, and it would be exactly "
                    "as long with two separate products. A single screen "
                    "saves people's time setting things up. It does not make "
                    "data travel faster."
                ),
                standard=(
                    "The first full backup, the longest stage in the trace: "
                    "the scheduler starts the job, agents read all 240 "
                    "assets and write through DD Boost into the policy's "
                    "storage unit, and the copies are locked. About nine "
                    "hours here, illustrative. The counterfactual spends the "
                    "same nine hours. One control plane removed hand-offs "
                    "before this step and takes nothing off it."
                ),
                expert="First full: ~9 h, max dwell, identical in the counterfactual.",
            ),
            camera=frame("scheduler", *_ASSETS, "dd-boost", "su-policy", *_STORE),
            region_ids=["scheduler", *_ASSETS, "dd-boost", "su-policy", *_STORE],
            layer_reveal=_GOVERNED,
            trace_cursor=6,
            duration_ms=24_000,
        ),
        TourStep(
            id="open-to-other-tools",
            title="Other backup tools can write here too",
            script=L(
                novice=(
                    "We are now looking only at the storage half. Many "
                    "companies already use backup software from another "
                    "maker and want to keep it. So a second storage unit has "
                    "been made and opened through DD Boost, and that other "
                    "software, such as Veeam, Commvault or HYCU, is writing "
                    "its copies into it. Dell's own job-running part on the "
                    "left is not involved at all. There is an honest limit "
                    "here: the other software still has its own screen for "
                    "its own jobs. The single band covers Dell's two halves, "
                    "not every product a company owns."
                ),
                standard=(
                    "The storage side is open. A second storage unit, "
                    "created from the Infrastructure tab, is exposed "
                    "externally through DD Boost, and a third-party backup "
                    "application writes to it with no change to its own "
                    "stack; Commvault, Veeam and HYCU are named. No "
                    "orchestration region is lit. The third-party tool keeps "
                    "its own console for its own jobs, which is the edge of "
                    "the one-control-plane claim; the storage it fills is "
                    "managed here."
                ),
                expert=(
                    "Second SU over DD Boost to a third-party app. PPDM "
                    "engine dark; that tool keeps its own console."
                ),
            ),
            camera=frame("third-party", "appliance", "dd-boost", "su-policy", "su-open", *_STORE),
            region_ids=["third-party", "dd-boost", "su-open", *_STORE],
            layer_reveal=_GOVERNED,
            trace_cursor=7,
            duration_ms=24_000,
        ),
        TourStep(
            id="one-edit-storage-follows",
            title="One edit, and storage follows",
            script=L(
                novice=(
                    "Some time has passed. An auditor wants copies kept for "
                    "60 days instead of 30, and locked for all of it. The "
                    "administrator opens the rule and changes one number. "
                    "The storage half now keeps new copies for 60 days and "
                    "will not delete them early. No new storage space was "
                    "made and nothing lost its protection. With two products "
                    "the number of days sits in one and the lock is switched "
                    "on in the other, so every change means checking that "
                    "they still agree. The dashed box is lit again; it is "
                    "the fifth of the six."
                ),
                standard=(
                    "A policy outlives its first draft. Retention goes from "
                    "30 to 60 days and the lock with it, edited once in the "
                    "policy; the storage unit enforces it on new copies. "
                    "policyRevision is 2 and storageUnits has not moved. In "
                    "the counterfactual the period is a Data Manager setting "
                    "and the lock mode a Data Domain one, changed in one and "
                    "verified in the other: seam 5. The update that follows "
                    "is seam 6, one package where there were two."
                ),
                expert="Policy r2, 60 d, same SU. cf seam 5: period in PPDM, lock mode on DD.",
            ),
            camera=frame(
                "second-console", "control-plane", "policy-engine", "su-policy", *_STORE,
            ),
            region_ids=[
                "second-console", "control-plane", "policy-engine", "su-policy",
                "retention-lock",
            ],
            layer_reveal=_GOVERNED,
            trace_cursor=9,
            duration_ms=24_000,
        ),
        TourStep(
            id="one-control-plane",
            title="One control plane, zero hand-offs",
            script=L(
                novice=(
                    "Back to the whole picture, now running its nightly "
                    "routine. The rule copies what changed, the copies are "
                    "locked, and the other maker's software writes alongside. "
                    "From start to finish there was one screen, and nobody "
                    "carried a setting from one product to another. The same "
                    "story on two separate products has two screens and, by "
                    "this twin's count, six hand-offs. Dell says the saving "
                    "is half the management work; that number is Dell's own. "
                    "Two things are unchanged: the time the copying takes, "
                    "and the need to guard the one screen that now controls "
                    "it all."
                ),
                standard=(
                    "Steady state. Nightly jobs under policy revision 2, "
                    "copies locked, a third-party tool on its own storage "
                    "unit. controlPlanes 1 and manualHandoffs 0, against 2 "
                    "consoles and 6 seams in the counterfactual. Six is this "
                    "twin's reading, not Dell's figure; Dell claims 50% less "
                    "management overhead from an internal analysis. What "
                    "unification did not change is how long data takes to "
                    "move, and it made the one console the thing most worth "
                    "protecting."
                ),
                expert=(
                    "Steady. 1 console / 0 hand-offs vs 2 / 6 (twin's "
                    "count). Dell: 50% less overhead, internal analysis."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[
                "control-plane", "scheduler", *_ASSETS, "third-party", "dd-boost",
                "su-policy", "su-open", *_STORE,
            ],
            layer_reveal=_CONTROL,
            trace_cursor=11,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="powerprotect-one-tour",
        title="One control plane",
        intro=L(
            novice=(
                "A guided walk through the life of one backup rule, narrated "
                "beat by beat. Sit back and watch, or pause and click "
                "anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through one protection policy's life on "
                "PowerProtect One. Watch it play, or pause and explore; "
                "Resume tour brings the camera back."
            ),
            expert="Narrated policy-lifecycle walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: PlatformAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
