"""Scenario ``test-by-swapping``: the same slot rule, met the other way round.

The sled in slot 3 faults. To see whether the fault stays with the bay, the
operator pulls it and moves healthy sled 4 into bay 3. The chassis deploys
slot 3's profile to it, so it logs in with slot 3's WWPNs and boots volume 3.
Volume 4 then has no server: one server down has become a different server
down. The operator moves the sled back, and only a replacement seated in bay 3
brings the count to four.

Pure, like ``engine.py``, and every count is computed by a function there.

What rests on a source and what does not (README, "Test by swapping"): that the
slot's profile is deployed to a server inserted in it, and that moving a sled
needs its local storage remapped, come from Dell's guide as read through
search excerpts. That the host stays off until the profile is written, that it
is powered and rebooted by the deployment without anyone being asked, and that
slot 4's profile is applied again when the sled goes back, are this twin's
assumptions. Tags and timings are illustrative.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .engine import (
    LINKED_STATES,
    ORIGINAL_TAGS,
    REPLACEMENT_TAG,
    SLOTS,
    count_disturbed,
    count_identities_changed,
    count_settings_re_entered,
    count_wearing_another_identity,
    presented_identities,
    regions_for,
    reserved_identities,
    volumes_served,
)
from .leveling import L
from .models import ScenarioInfo, SwapState

#: ``?scenario=replacement`` is the default trace.
BASELINE = "replacement"
TAG_3 = ORIGINAL_TAGS[3]
TAG_4 = ORIGINAL_TAGS[4]
HOME = {tag: slot for slot, tag in ORIGINAL_TAGS.items()}

SCENARIOS = [
    ScenarioInfo(
        id=BASELINE,
        title="Replace the failed sled",
        summary=L(
            novice="A broken computer is swapped for a new one, which takes over the slot's saved settings and addresses.",
            standard="The failed sled in slot 3 is replaced, and the slot's identity passes to the new one.",
            expert="Slot-3 rip and replace.",
        ),
    ),
    ScenarioInfo(
        id="test-by-swapping",
        title="Move a healthy sled to test the bay",
        summary=L(
            novice="To find out what is broken, a working computer is moved into the broken one's slot. It turns into that slot's computer, and its own job stops.",
            standard="Healthy sled 4 is moved into bay 3 to see whether the fault stays with the bay. It becomes slot 3's server, and slot 4's workload is served by nobody.",
            expert="Swap test on slot profiles: sled 4 inherits slot 3's vWWPNs and volume; volume 4 unserved.",
        ),
    ),
]

SWAP_INTRO_TITLE = L(
    novice="Move a working computer to another slot and it becomes a different computer",
    standard="Move a healthy sled to test the bay, and it becomes that bay's server",
    expert="Swap test against slot-owned identity",
)

SWAP_INTRO = L(
    novice=(
        "A natural way to find a fault is to swap parts around. Here the sled "
        "in slot 3 breaks, and a technician moves the working sled from slot 4 "
        "into bay 3 to see whether bay 3 itself is at fault. The settings and "
        "addresses belong to the slot, so the moved sled takes over slot 3's "
        "and starts slot 3's system. Now nothing is running slot 4's job. "
        "Nothing has been erased; it just has no computer. A test that costs "
        "nothing: put the new replacement sled, or a spare one, in bay 3 "
        "instead."
    ),
    standard=(
        "The slot owns the profile, so the usual swap test does not move one "
        "server between bays: it turns one server into another. Healthy sled "
        "4, moved into bay 3, receives slot 3's addresses and boots slot 3's "
        "volume, and slot 4's workload is served by nobody. Its volume is "
        "intact, only unserved. The test that costs nothing: put the "
        "replacement, or a spare sled, in bay 3 instead."
    ),
    expert=(
        "Sled 4 into bay 3 inherits slot 3's profile: volume 4 unserved, "
        "identitiesChanged still 0. Test the bay with the replacement or a spare."
    ),
)


def _script() -> list[dict]:
    """Per step: slots 3 and 4 as (state, tag, profile of that bay deployed)."""
    up4 = ("running", TAG_4, True)
    empty = ("empty", None, False)
    return [
        dict(
            phase="attached", elapsed=0,
            s3=("running", TAG_3, True), s4=up4,
            label="Four sleds running, four workloads",
            description=L(
                novice=(
                    "Four server computers, called sleds, work in four "
                    "numbered slots. Each slot keeps its own saved settings "
                    "and network addresses, and each set of addresses leads "
                    "to one stored copy of a system on a storage unit "
                    "outside the chassis. Call those copies volume 1 to "
                    "volume 4. Four volumes each have a computer running "
                    "them, so four jobs are being done."
                ),
                plain=(
                    "Four sleds run in slots 1 to 4. Each slot's profile holds "
                    "the addresses that the storage array matches to one boot "
                    "volume, numbered here by slot. Four volumes have a booted "
                    "sled: four workloads running. No sled presents another "
                    "slot's addresses."
                ),
                standard=(
                    "Four sleds run with a profile attached to every slot. The "
                    "array admits each volume by the WWPNs in one slot's "
                    "profile, so volume 4 belongs to whoever presents slot 4's "
                    "addresses. Workloads running counts the volumes with a "
                    "booted sled: four. Sleds wearing another identity: none."
                ),
                technical=(
                    "Slot profiles attached; volume n masked to slot n's "
                    "vWWPNs. workloadsRunning = 4, "
                    "sledsWearingAnotherIdentity = 0."
                ),
                expert="Four profiles, four LUNs, four workloads.",
            ),
        ),
        dict(
            phase="fault", elapsed=60,
            s3=("failed", TAG_3, True), s4=up4,
            label="The sled in slot 3 halts",
            description=L(
                novice=(
                    "The sled in slot 3 stops working, and volume 3 has no "
                    "computer. Three jobs are still being done. The technician "
                    "does not yet know whether the fault is in the sled or in "
                    "the bay it sits in."
                ),
                plain=(
                    "The sled in slot 3 halts. Its links drop and volume 3 is "
                    "unserved: three workloads running. The open question is "
                    "whether the fault is in the sled or in bay 3."
                ),
                standard=(
                    "The sled in slot 3 halts on a hardware fault. Three "
                    "workloads remain. The operator wants to know whether the "
                    "fault follows the sled or stays with the bay."
                ),
                technical="Slot 3 sled down, WWPNs logged out. workloadsRunning = 3.",
                expert="Slot 3 down; fault domain unknown.",
            ),
        ),
        dict(
            phase="pulled", elapsed=900,
            s3=empty, s4=up4,
            label="The failed sled is pulled",
            description=L(
                novice=(
                    "The broken sled is slid out. Bay 3 is empty, but slot 3 "
                    "still remembers its settings and addresses. They stay "
                    "with the slot whatever is put into it next."
                ),
                plain=(
                    "The failed sled is pulled. Slot 3 keeps its profile and "
                    "its four reserved addresses. Whatever is seated in the "
                    "bay next will be given them."
                ),
                standard=(
                    "The failed sled leaves bay 3. The profile stays attached "
                    "to the slot, and any server seated there gets it deployed. "
                    "That rule does not ask where the server came from."
                ),
                technical="Bay 3 empty; slot 3 profile and reservations held.",
                expert="Slot 3 profile attached, bay empty.",
            ),
        ),
        dict(
            phase="borrowed", elapsed=1080,
            s3=empty, s4=empty, in_hand=TAG_4,
            label="The healthy sled in slot 4 is shut down and pulled",
            description=L(
                novice=(
                    "To test bay 3, the technician turns off the good sled in "
                    "slot 4 and pulls it out. Its job stops, so now only two "
                    "jobs are being done. Slot 4 keeps its saved settings and "
                    "addresses, and nothing is using them. A test that costs "
                    "nothing would have been to use the new replacement sled, "
                    "or a spare one, for this."
                ),
                plain=(
                    "Sled 4 is shut down and pulled, to be tried in bay 3. "
                    "Volume 4 is unserved: two workloads running. A neighbour "
                    "has now been disturbed, and all sixteen addresses stay "
                    "reserved. The replacement or a spare sled could have "
                    "tested bay 3 without this."
                ),
                standard=(
                    "The operator shuts down healthy sled 4, tag MXA1004, and "
                    "pulls it. None of slot 4's addresses is on the wire, all "
                    "sixteen identities stay reserved, and two workloads are "
                    "running. The neighbours-disturbed counter counts slot 4 "
                    "on this step."
                ),
                technical=(
                    "MXA1004 out. Slot 4 presents nothing; 16 reserved; "
                    "workloadsRunning = 2; neighboursDisturbed = 1."
                ),
                expert="Borrowed sled 4: two workloads, one neighbour disturbed.",
            ),
        ),
        dict(
            phase="moved", elapsed=1140,
            s3=("standby", TAG_4, False), s4=empty,
            label="Sled MXA1004 is seated in bay 3",
            description=L(
                novice=(
                    "The good sled goes into bay 3. The chassis looks at the "
                    "slot, not at where the sled has been. Slot 3 has saved "
                    "settings, and this sled does not carry them: it still "
                    "carries slot 4's. So the chassis will copy slot 3's "
                    "settings into it, without asking. Sleds from two "
                    "different slot setups must be laid out alike, or the "
                    "copy fails."
                ),
                plain=(
                    "Sled MXA1004 is seated in bay 3. It still holds slot 4's "
                    "settings, so OME-Modular sees a server without slot 3's "
                    "profile and starts deploying it. Dell's guide adds a "
                    "condition: if the two profiles have different partition "
                    "counts, the deployment fails. Here both come from one "
                    "template. That the host stays off until then is this "
                    "twin's assumption."
                ),
                standard=(
                    "MXA1004 is seated in bay 3 carrying slot 4's profile. To "
                    "slot 3 it is a server without the slot's profile, so the "
                    "deployment starts by itself. Dell's guide says it fails "
                    "if the two profiles' partition counts differ; these two "
                    "come from one template. This twin assumes the host stays "
                    "off until the profile is written, and that nobody is "
                    "asked first: no confirmation step was found in what was "
                    "read."
                ),
                technical=(
                    "MXA1004 in bay 3; slot 3 profile deployment queued. "
                    "Fails on partition-count mismatch (not the case). No "
                    "prompt and host off until written: assumed."
                ),
                expert="Moved sled meets slot 3's profile; deploy queued.",
            ),
        ),
        dict(
            phase="deploy", elapsed=1920, cycle=6,
            s3=("deploying", TAG_4, False), s4=empty,
            label="Slot 3's profile is written over the healthy sled",
            description=L(
                novice=(
                    "The chassis writes slot 3's settings and addresses into "
                    "the sled and restarts it. This is the slow part. When it "
                    "finishes, nothing about this sled's old job will be left "
                    "on it: not its addresses, and not the path to volume 4."
                ),
                plain=(
                    "Slot 3's profile is deployed to MXA1004: settings, boot "
                    "target and slot 3's four addresses. The sled's old "
                    "identity is replaced. The restart is this twin's reading "
                    "of the documentation."
                ),
                standard=(
                    "The deployment writes slot 3's vMACs, vWWPNs and boot "
                    "target to MXA1004, replacing slot 4's. Volume 4 is not "
                    "touched and not served. Drives mapped from a storage sled "
                    "would not follow either: Dell's guide says a sled moved "
                    "to another slot needs its storage remapped."
                ),
                technical=(
                    "Slot 3 profile applied to MXA1004; boot target now "
                    "volume 3. Power cycle assumed."
                ),
                expert="Rewriting MXA1004 with slot 3's identity.",
            ),
        ),
        dict(
            phase="fabric", elapsed=2100,
            s3=("post", TAG_4, True), s4=empty,
            label="The moved sled logs in with slot 3's addresses",
            description=L(
                novice=(
                    "The moved sled starts up and introduces itself to the "
                    "network with slot 3's addresses. The network and the "
                    "storage unit believe it is slot 3's computer. One sled is "
                    "now wearing another one's identity."
                ),
                plain=(
                    "MXA1004 logs in with slot 3's two WWPNs and two MACs. The "
                    "identities-changed counter still reads zero, because slot "
                    "3 presents what it always did. A new counter reads one: "
                    "sleds wearing another identity."
                ),
                standard=(
                    "MXA1004 presents exactly slot 3's four addresses. "
                    "Identities changed compares each slot with its own past, "
                    "so it reads zero and cannot see that a server has moved. "
                    "Sleds wearing another identity reads one."
                ),
                technical=(
                    "MXA1004 logs in with slot 3 vWWPNs. identitiesChanged = "
                    "0 (per slot); sledsWearingAnotherIdentity = 1."
                ),
                expert="Slot 3 identity on MXA1004; per-slot delta 0.",
            ),
        ),
        dict(
            phase="tested", elapsed=2400,
            s3=("running", TAG_4, True), s4=empty,
            label="It boots volume 3; nobody is running volume 4",
            description=L(
                novice=(
                    "The moved sled starts slot 3's system and runs it without "
                    "trouble. So the bay is fine, and the fault was in the old "
                    "sled. But count the jobs: three, the same as just after "
                    "the breakdown. One computer is still missing from work. "
                    "It is now a different one. Volume 4's files are all "
                    "still there; no computer is running them."
                ),
                plain=(
                    "MXA1004 boots volume 3 and runs. Bay 3 is good, so the "
                    "fault left with the old sled. Workloads running is back "
                    "to three, and no higher: slot 3's is served and slot 4's "
                    "is not. The volume is intact, only unserved."
                ),
                standard=(
                    "MXA1004 boots volume 3: the bay passes. Workloads running "
                    "reads three, exactly as after the fault, because one "
                    "server down has become a different server down. Volume 4 "
                    "is intact and unserved. Every per-slot counter is content."
                ),
                technical=(
                    "Volume 3 served by MXA1004; volume 4 unserved. "
                    "workloadsRunning = 3, identitiesChanged = 0."
                ),
                expert="Bay exonerated; outage moved from slot 3 to slot 4.",
            ),
        ),
        dict(
            phase="returned", elapsed=2700,
            s3=empty, s4=empty, in_hand=TAG_4,
            label="The sled is shut down and pulled out of bay 3",
            description=L(
                novice=(
                    "The test is over, so the technician turns the sled off "
                    "and takes it out again. Both bays are empty, and two "
                    "jobs are being done."
                ),
                plain=(
                    "MXA1004 is pulled from bay 3 to go home. Both slots keep "
                    "their profiles; volumes 3 and 4 are unserved."
                ),
                standard=(
                    "MXA1004 comes out of bay 3 still holding slot 3's "
                    "profile. Two workloads are running while it is between "
                    "bays."
                ),
                technical="MXA1004 out of bay 3; workloadsRunning = 2.",
                expert="In transit home; two workloads.",
            ),
        ),
        dict(
            phase="redeploy", elapsed=3480, cycle=6,
            s3=empty, s4=("deploying", TAG_4, False),
            label="Back in bay 4, slot 4's profile is written again",
            description=L(
                novice=(
                    "Back in bay 4, the sled still carries slot 3's settings, "
                    "so the chassis copies slot 4's in again. Undoing the test "
                    "takes the same long wait a second time."
                ),
                plain=(
                    "The sled returns to bay 4 holding slot 3's settings, so "
                    "slot 4's profile is deployed to it again: a second long "
                    "wait. That it redeploys is this twin's reading of Dell's "
                    "rule."
                ),
                standard=(
                    "Dell's guide skips redeployment only for a server that "
                    "already has the slot's profile. MXA1004 now has slot 3's, "
                    "so this twin reads that slot 4's is deployed again, and "
                    "the way back costs another full deployment."
                ),
                technical="Slot 4 profile redeployed to MXA1004 (twin's reading).",
                expert="Second deployment to undo the swap.",
            ),
        ),
        dict(
            phase="restored", elapsed=3960,
            s3=empty, s4=up4,
            label="Sled 4 is itself again; bay 3 is still empty",
            description=L(
                novice=(
                    "The good sled is back at its own job with its own "
                    "addresses. Three jobs are being done. The broken sled's "
                    "job has been waiting all this time."
                ),
                plain=(
                    "MXA1004 runs volume 4 with slot 4's addresses. Three "
                    "workloads. Slot 3 still needs a sled."
                ),
                standard=(
                    "Volume 4 is served again and no sled wears another "
                    "identity. Three workloads: the chassis is where it stood "
                    "when the failed sled was pulled, after two deployments "
                    "and an outage in slot 4."
                ),
                technical="Slot 4 restored; workloadsRunning = 3.",
                expert="Swap undone; slot 3 still empty.",
            ),
        ),
        dict(
            phase="replacing", elapsed=4800, cycle=6,
            s3=("deploying", REPLACEMENT_TAG, False), s4=up4,
            label="The replacement is seated in bay 3 and deployed",
            description=L(
                novice=(
                    "Now the new replacement sled goes into bay 3, and the "
                    "chassis copies slot 3's settings into it. This is the "
                    "one copy that had to happen."
                ),
                plain=(
                    "The replacement, MXB2077, is seated in bay 3 and slot 3's "
                    "profile is deployed to it. No other slot is involved."
                ),
                standard=(
                    "MXB2077 is seated in bay 3 and receives slot 3's profile, "
                    "the same deployment the replacement trace shows. Seated "
                    "first, it would have tested the bay and repaired the "
                    "server in one move."
                ),
                technical="MXB2077 in bay 3; slot 3 profile deploying.",
                expert="Replacement deploying in slot 3.",
            ),
        ),
        dict(
            phase="steady", elapsed=5400,
            s3=("running", REPLACEMENT_TAG, True), s4=up4,
            label="Four workloads again; the free test was the replacement",
            description=L(
                novice=(
                    "All four jobs are being done. The test that costs nothing "
                    "was available from the start: put the replacement sled, "
                    "or a spare one, into bay 3 instead. An empty bay has no "
                    "job to stop."
                ),
                plain=(
                    "Four workloads are running. The test that costs nothing: "
                    "put the replacement, or a spare sled, in bay 3 instead of "
                    "a working neighbour. It answers the same question and "
                    "stops no other workload."
                ),
                standard=(
                    "Workloads running reaches four only now, with a "
                    "replacement seated. The test that costs nothing: put the "
                    "replacement, or a spare sled, in bay 3 instead. It takes "
                    "slot 3's identity, which is what bay 3 needs, and no "
                    "other slot loses its server."
                ),
                technical=(
                    "workloadsRunning = 4. Test a suspect bay with a sled that "
                    "has no slot identity to abandon: replacement or spare."
                ),
                expert="Test bays with spares, never with a serving neighbour.",
            ),
        ),
    ]


def simulate_swap() -> list[SwapState]:
    known = {r.id for r in ANATOMY.regions}
    trace: list[SwapState] = []
    baseline: list[list[str]] | None = None
    prev_states: list[str] | None = None
    prev_ids: list[list[str]] | None = None
    hands_on = 0

    for i, beat in enumerate(_script()):
        states = ["running"] * len(SLOTS)
        tags: list[str | None] = [ORIGINAL_TAGS[s] for s in SLOTS]
        deployed = [True] * len(SLOTS)
        for slot, key in ((3, "s3"), (4, "s4")):
            states[slot - 1], tags[slot - 1], deployed[slot - 1] = beat[key]

        identities = [
            presented_identities(s, states[s - 1], tags[s - 1], deployed[s - 1])
            for s in SLOTS
        ]
        if baseline is None:
            baseline = identities

        disturbed = 0
        if prev_states is not None and prev_ids is not None:
            disturbed = count_disturbed(prev_states, prev_ids, states, identities)
            # A bay emptying or filling is one pull or one insert.
            hands_on += sum(
                (before == "empty") != (after == "empty")
                for before, after in zip(prev_states, states)
            )

        # The deployment stages light the identity pool, as in the replacement.
        lit_as = "deploy" if "deploying" in states else beat["phase"]
        active = regions_for(lit_as, states)
        assert set(active) <= known, set(active) - known
        served = volumes_served(states, identities)

        trace.append(
            SwapState(
                step=i,
                phase=beat["phase"],
                label=beat["label"],
                description=beat["description"],
                active_regions=active,
                slot_states=states,
                sled_tags=tags,
                slot_identities=identities,
                profiles_attached=len(SLOTS),
                identities_reserved=len(reserved_identities(SLOTS)),
                identities_changed=count_identities_changed(baseline, identities),
                settings_re_entered=count_settings_re_entered(),
                neighbours_disturbed=disturbed,
                hands_on_actions=hands_on,
                sleds_running=sum(1 for s in states if s == "running"),
                fabric_logins=sum(1 for s in states if s in LINKED_STATES),
                elapsed_seconds=beat["elapsed"],
                cycle_cost=beat.get("cycle", 1),
                sled_in_hand=beat.get("in_hand"),
                volumes_served=served,
                workloads_running=len(served),
                sleds_wearing_another_identity=count_wearing_another_identity(
                    tags, identities, HOME
                ),
            )
        )
        prev_states, prev_ids = states, identities
    return trace
