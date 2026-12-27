"""The narrated tour of the PowerEdge MX7000 narrative twin: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera across the chassis map, peel it from the parts you can
touch to the cards inside a sled and then to the records that are not parts
at all, pin the trace at the moments that carry the story, and narrate each
one. The frontend player owns the clock; nothing here knows about time, IO
or the web (AST-checked in ``tests/test_tour.py``, the same rule as
``engine.py``).

The signature beat is ``identity-stays-with-the-slot``: a different sled
logs in to the fabrics with the addresses the failed one used. Every claim
the scripts make is one the engine, the anatomy or ``tests/test_engine.py``
already makes; the trace index named in each beat is the step whose
description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  what you can touch from outside: sleds, I/O modules, management
       modules, fans, power supplies, the external array
    1  inside: a sled's mezzanine cards, the main distribution board
    2  not hardware: the slot profiles and the identity pool
"""

from __future__ import annotations

from twinkit.tour import (
    TourChoice,
    TourQuestion,
    CameraTarget,
    Tour,
    TourPhoto,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import ChassisAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "identity-stays-with-the-slot"

_OUTSIDE = 0
_INSIDE = 1
_LOGICAL = 2

_SLOTS = (1, 2, 3, 4)
_PROFILES = [f"profile-s{i}" for i in _SLOTS]
_MEZZ = [f"mezz-s{i}" for i in _SLOTS]
_FABRIC_A = ["iom-a1", "iom-a2"]
#: Everything the replacement's logins travel through, sled to array.
_LOGIN_PATH = [
    "profile-s3", "sled-s3", "mezz-s3", *_FABRIC_A,
    "main-db", "iom-c1", "iom-c2", "san",
]
#: The neighbours, and what each has lit while slot 3 is down.
_NEIGHBOURS = [f"{part}-s{i}" for i in (1, 2, 4) for part in ("sled", "mezz")]


def layer_map(anatomy: ChassisAnatomy) -> dict[str, int]:
    """Region id -> layer, derived from region kinds so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"profile", "pool"}:
            layers[region.id] = _LOGICAL
        elif region.kind in {"mezzanine", "distribution"}:
            layers[region.id] = _INSIDE
        else:
            layers[region.id] = _OUTSIDE
    return layers


#: What each tour photo shows, as region ids: a step may show a photo only
#: while it lights at least one of them (checked in ``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {
    "m1000e-blades": ("sled-s1", "sled-s2", "sled-s3", "sled-s4"),
}


def _photos() -> list[TourPhoto]:
    """Licensed photographs, locked in ``photos.lock.json``; the strings are
    literals copied from ``scripts/fetch_images.py --show`` (docs/IMAGE_PIPELINE.md)."""
    return [
        TourPhoto(
            id="m1000e-blades",
            url="/photos/m1000e-blades-1494.webp",
            caption="A Dell PowerEdge M1000e full of blade servers in 2008: the chassis generation the MX7000 replaced, not the MX7000 itself. The idea carried over: servers slide into numbered slots of a shared chassis and can be pulled out and replaced.",
            credit="ChrisDag · CC BY 2.0 · Wikimedia Commons",
        ),
    ]


def build_tour(anatomy: ChassisAnatomy) -> Tour:
    """The eight beats, in order."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="eight-bays-one-chassis",
            title="Eight bays, one chassis",
            script=L(
                novice=(
                    "This is a map of a Dell server chassis called the "
                    "MX7000. The real thing is a metal box about as tall "
                    "as seven pizza boxes, with eight slots at the front "
                    "for server computers on trays, called sleds. The map "
                    "shows four of the slots, one per row. Each row reads "
                    "from left to right: the slot's saved settings, the "
                    "sled, and the sled's connector cards. The tall bars "
                    "on the right are network and storage switches at the "
                    "back of the box. Fans and power supplies run along "
                    "the bottom and serve everyone. Four sleds are "
                    "working. In a moment one will break, and we will "
                    "watch what the box does about it."
                ),
                standard=(
                    "The PowerEdge MX7000 is a 7U modular chassis with "
                    "eight sled bays; the map draws four as lanes. Read a "
                    "lane left to right: the profile attached to the "
                    "slot, the sled seated in it, and the sled's "
                    "mezzanine cards. The tall strips are I/O modules at "
                    "the rear: two Ethernet fabrics, then the storage "
                    "fabric and an external array. Management modules "
                    "and the identity pool are above, shared fans and "
                    "power supplies below. Four sleds are running. This "
                    "tour follows one of them being replaced."
                ),
                expert=(
                    "MX7000, four of eight bays as lanes: profile, sled, "
                    "mezzanine. Fabrics A, B, C at right. Four sleds up."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="no-midplane",
            title="Cards meet switches with nothing between",
            script=L(
                novice=(
                    "Look at where a sled meets the switches. In most "
                    "chassis of this kind, sleds plug into a big circuit "
                    "board in the middle of the box, and the switches "
                    "plug into the other side of it. That board fixes how "
                    "fast the connections can ever be, and if it fails "
                    "the whole box is down. This chassis leaves it out "
                    "for its network connections. Each sled's connector "
                    "card reaches all the way back and plugs straight "
                    "into the network switches, like a plug into a "
                    "socket. So faster cards and faster switches can be "
                    "fitted later without replacing the box. The storage "
                    "connections further right are the exception: they "
                    "do cross a board."
                ),
                standard=(
                    "The chassis's best-known property. Each sled's "
                    "Fabric A mezzanine card mates directly with both "
                    "Fabric A I/O modules through right-angle connectors "
                    "that Dell calls direct orthogonal connectors: the "
                    "sled stands vertically, the module lies "
                    "horizontally, and no midplane sits between. Dell's "
                    "claim is that the fabric can therefore be upgraded "
                    "by changing cards and modules, not the chassis. The "
                    "map draws nothing between the cards and Fabrics A "
                    "and B, and a test keeps it that way. Fabric C, the "
                    "storage fabric, does run across the main "
                    "distribution board, so the accurate statement is no "
                    "midplane for Ethernet."
                ),
                expert=(
                    "Fabrics A and B: direct orthogonal connectors, "
                    "mezzanine to I/O module, no midplane. Fabric C "
                    "crosses the main distribution board."
                ),
            ),
            camera=frame(*_MEZZ, *_FABRIC_A, "iom-b2", pad=2.0),
            region_ids=[*_MEZZ, *_FABRIC_A],
            layer_reveal=_INSIDE,
            trace_cursor=0,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-slot-owns-the-profile",
            title="The slot owns the profile",
            script=L(
                novice=(
                    "Now the part you cannot touch. On the left of each "
                    "row is the slot's profile. It is a saved record, "
                    "kept by the chassis's own management computers, of "
                    "how the server in that slot should be set up and "
                    "which network addresses it should use. An address "
                    "works like a phone number: the network and the "
                    "storage system reach a server by it and have a list "
                    "of numbers they trust. The addresses come from a "
                    "stock called the identity pool, at the top. Each "
                    "slot holds four of them. Notice that the profile is "
                    "drawn beside the sled, not inside it. It belongs to "
                    "the slot."
                ),
                standard=(
                    "OpenManage Enterprise Modular, running on the "
                    "management modules, stores a profile for each slot. "
                    "A profile is made from a template of server "
                    "settings and reserves virtual identities from the "
                    "identity pool: here two MAC addresses and two WWPNs "
                    "per slot, sixteen in all. Dell's guide says a slot "
                    "profile makes the slot the owner of the profile and "
                    "its identities. The sleds present those addresses "
                    "in place of their own. The map draws each profile "
                    "in its lane but outside the sled, which is the "
                    "whole of the idea in one picture."
                ),
                expert=(
                    "Slot profiles on the management modules: template "
                    "settings plus 2 vMAC and 2 vWWPN per slot from the "
                    "identity pool. The slot is the owner."
                ),
            ),
            camera=frame(*_PROFILES, "identity-pool", "mm-1", pad=1.5),
            region_ids=[*_PROFILES, "identity-pool"],
            layer_reveal=_LOGICAL,
            trace_cursor=0,
            duration_ms=30_000,
        ),
        TourStep(
            id="one-sled-fails",
            photo_id="m1000e-blades",
            title="One sled fails; three keep working",
            script=L(
                novice=(
                    "The sled in slot 3 has broken. Its row is outlined "
                    "in red and has gone dark, and its connections to "
                    "the switches are quiet. The other three rows are "
                    "lit exactly as they were. Their sleds are still "
                    "working and still connected. The chassis has sent "
                    "an alert. It has not moved the broken sled's work "
                    "anywhere; other software would have to do that."
                ),
                standard=(
                    "The sled in slot 3 halts on a hardware fault. Its "
                    "links drop and its WWPNs log out of the array. "
                    "Slots 1, 2 and 4 keep their state and their logins: "
                    "the neighbours-disturbed counter is computed across "
                    "every transition and reads zero. The chassis does "
                    "not fail the workload over. That is for a cluster "
                    "running on the sleds."
                ),
                expert=(
                    "Slot 3 down, links and logins dropped. Slots 1, 2, "
                    "4 unchanged. No failover by the chassis."
                ),
            ),
            camera=frame("sled-s1", "mezz-s1", "sled-s4", "mezz-s4", pad=2.0),
            region_ids=_NEIGHBOURS,
            layer_reveal=_LOGICAL,
            trace_cursor=1,
            duration_ms=24_000,
        ),
        TourStep(
            id="empty-slot-keeps-its-profile",
            title="An empty slot that still has an identity",
            script=L(
                novice=(
                    "A technician has pulled the broken sled out. Slot "
                    "3 is empty. Look at the left end of its row: the "
                    "profile is still lit. The settings and the four "
                    "addresses did not leave with the sled, because "
                    "they were never the sled's to take. The chassis is "
                    "holding them for whatever arrives next. In a "
                    "simpler server box, a pulled server takes its "
                    "addresses and settings away with it."
                ),
                standard=(
                    "The failed sled is pulled from the running "
                    "chassis. Its service tag leaves the inventory. The "
                    "profile stays attached to slot 3, and the pool "
                    "still shows sixteen identities reserved, four for "
                    "an empty bay; they are reclaimed only if someone "
                    "detaches the profile. Compare the C6600 twin, "
                    "where a pulled sled leaves a blank and takes its "
                    "identity with it."
                ),
                expert=(
                    "Slot 3 empty. Profile attached, 16 identities "
                    "still reserved; reclaim is on detach only."
                ),
            ),
            camera=frame("profile-s3", "sled-s3", "mezz-s3", pad=4.0),
            region_ids=["profile-s3"],
            layer_reveal=_LOGICAL,
            trace_cursor=2,
            duration_ms=26_000,
        ),
        TourStep(
            id="profile-deployed-on-insert",
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The new sled is a different machine, with its own serial "
                        "number and its own addresses set at the factory. Slot 3 has "
                        "four addresses that the network and the storage know it by. "
                        "Once the new sled has restarted and connected, how many of "
                        "those four do you think will be different from what the "
                        "failed sled showed?"
                    ),
                    standard=(
                        "The replacement has a new service tag and its own factory "
                        "addresses. When it comes out of its reboot and logs in to "
                        "the fabrics, how many of slot 3's four identities will "
                        "differ from the ones the failed sled presented?"
                    ),
                    expert=(
                        "After the replacement's fabric login, how many of slot 3's "
                        "four identities differ from step 0?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "All four. It is new hardware, so it shows its own factory "
                            "addresses, and the profile only brings back settings"
                        ),
                        standard=(
                            "All four: new hardware presents its own factory addresses, "
                            "and the profile restores settings only"
                        ),
                        expert=(
                            "Four; factory identities, profile is settings only"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Two. The Ethernet addresses come from the slot, but the "
                            "storage addresses are fixed in the card and cannot be "
                            "replaced"
                        ),
                        standard=(
                            "Two: the Ethernet MACs follow the slot, but the Fibre "
                            "Channel WWPNs are fixed in the card"
                        ),
                        expert=(
                            "Two; MACs virtual, WWPNs burned in"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "None of them. Both Ethernet addresses and both storage "
                            "addresses are the slot's, the same ones the failed sled "
                            "showed"
                        ),
                        standard=(
                            "None: both MACs and both WWPNs are slot 3's, exactly as the "
                            "failed sled presented them"
                        ),
                        expert=(
                            "Zero; slot 3's MACs and WWPNs unchanged"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The new sled restarts and connects to the chassis's "
                        "networks. On Fabric A, the Ethernet network, its two ports "
                        "show slot 3's virtual MAC addresses on the same switch ports "
                        "as before. On Fabric C, the storage network, its two ports "
                        "log in with slot 3's virtual WWPNs, and the storage array's "
                        "list of permitted names matches as it was written. The "
                        "serial number is new, but every address is the one the "
                        "failed sled showed. The trace works this out by comparing "
                        "each slot's addresses with step 0, and the count of changed "
                        "identities reads zero. The tests show that a sled coming up "
                        "without the profile would have scored four. The identity "
                        "belonged to the slot."
                    ),
                    standard=(
                        "On Fabric A its two ports present slot 3's virtual MACs on "
                        "the same switch ports; on Fabric C its two ports log in with "
                        "slot 3's virtual WWPNs and the array's access list matches "
                        "as written. The service tag is new and every address is old. "
                        "Identities changed is a comparison with step 0 and reads "
                        "zero; the tests show a sled without the profile would have "
                        "scored four."
                    ),
                    expert=(
                        "Fabric A: slot 3's virtual MACs on the same ports. Fabric C: "
                        "slot 3's virtual WWPNs, access list matches. Identities "
                        "changed versus step 0 is zero; without the profile, four."
                    ),
                ),
            ),
            title="The profile is deployed without being asked",
            script=L(
                novice=(
                    "A new sled is in slot 3. It is a different machine "
                    "with a different serial number and its own factory "
                    "addresses. The chassis notices that the slot has a "
                    "profile and that this sled has never received it, "
                    "and starts copying the profile in without anyone "
                    "asking. The sled is switched on, its settings are "
                    "written, the slot's four addresses replace its "
                    "factory ones, and it restarts. (Dell documents the "
                    "automatic copying; the switching on and restarting "
                    "are this simulation's reading of how it is done.) "
                    "This is the slowest "
                    "part of the whole repair, several minutes, and the "
                    "tour waits here because the real thing does. Nobody "
                    "types anything."
                ),
                standard=(
                    "A replacement with a new service tag is seated, "
                    "and the management module finds a sled the slot's "
                    "profile has not been deployed to. Dell's guide: "
                    "inserting a server will automatically deploy the "
                    "profile attached to the slot, including the MACs "
                    "and WWNs. The job runs through the sled's iDRAC: "
                    "BIOS attributes, boot order, network card "
                    "settings, virtual identities, then a reboot; that "
                    "the job powers the host on and reboots it through "
                    "the iDRAC is this twin's reading, not Dell's "
                    "wording. It is "
                    "the trace's longest stage. Rip and replace removes "
                    "the typing, not the wait; ten minutes is this "
                    "twin's illustrative figure."
                ),
                expert=(
                    "New service tag in a profiled slot triggers "
                    "automatic deployment; via iDRAC with a reboot "
                    "(twin's reading). Longest stage; "
                    "duration illustrative."
                ),
            ),
            camera=frame("profile-s3", "sled-s3", "identity-pool", "mm-1", pad=1.5),
            region_ids=["profile-s3", "sled-s3", "identity-pool", "mm-1"],
            layer_reveal=_LOGICAL,
            trace_cursor=5,
            duration_ms=34_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="A different sled, the same identity",
            script=L(
                novice=(
                    "This is the moment the tour was built for. The new "
                    "sled has restarted, and its connector cards "
                    "introduce themselves to the switches. The "
                    "addresses they give are the same four the broken "
                    "sled used. The network switch sees a familiar "
                    "address on the same socket and carries on. (That "
                    "the switch's settings for that socket were never "
                    "touched is this simulation's reading of Dell's "
                    "documentation.) The "
                    "storage system sees a name already on its trusted "
                    "list and offers the same disk volume as before. "
                    "Nothing outside the chassis can tell that the "
                    "machine is a different one. The serial number "
                    "changed and the identity did not. The counter of "
                    "addresses changed is worked out by comparing each "
                    "address with the start of the story, and it reads "
                    "zero. So does the counter of settings typed in "
                    "again, and the counter of neighbours bothered."
                ),
                standard=(
                    "The replacement comes out of its reboot and logs "
                    "in to the fabrics. On Fabric A its two ports "
                    "present slot 3's virtual MAC addresses on the same "
                    "switch ports. On Fabric C, across the main "
                    "distribution board, its two ports log in with slot "
                    "3's virtual WWPNs, and the array's access list "
                    "matches as written. The service tag is new; every "
                    "address is the one the failed sled presented. The "
                    "trace computes that: identities changed is a "
                    "comparison with step 0 and reads zero, and the "
                    "tests show a sled without the profile would have "
                    "scored four. Settings re-entered and neighbours "
                    "disturbed are zero as well. The identity belonged "
                    "to the slot, so replacing the sled replaced only "
                    "the sled."
                ),
                expert=(
                    "Link-up and FLOGI with slot 3's vMACs and vWWPNs "
                    "from new hardware. Zoning and masking match "
                    "untouched; VLANs unchanged (twin's reading). "
                    "identitiesChanged = 0, computed."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=_LOGIN_PATH,
            layer_reveal=_LOGICAL,
            trace_cursor=6,
            duration_ms=40_000,
        ),
        TourStep(
            id="four-running-again",
            title="Four running; one service tag changed",
            script=L(
                novice=(
                    "The new sled has started the old sled's software "
                    "from the storage system and is back at work. Four "
                    "sleds are running, as at the beginning. One thing "
                    "is different: the serial number in slot 3. A "
                    "person touched the chassis twice, once to pull and "
                    "once to push. The chassis did not keep the work "
                    "going while the sled was broken. What it did was "
                    "turn the repair into swapping a single part."
                ),
                standard=(
                    "The replacement has booted the same SAN volume and "
                    "the workload is back. The state matches the first "
                    "step in everything but slot 3's service tag. Two "
                    "hands-on actions, no settings re-entered, no "
                    "address changed, no neighbour disturbed. The claim "
                    "is narrower than high availability: no change to "
                    "the network, none to the storage, no settings "
                    "sheet. For what these sleds share in watts and "
                    "air, see the PhysicsMX7000 app."
                ),
                expert=(
                    "Steady. Differs from step 0 by one service tag. "
                    "Two hands-on actions; three counters at 0."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=8,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="mx7000-tour",
        title="Inside an MX7000: a sled is replaced and its identity stays",
        intro=L(
            novice=(
                "A guided walk through the chassis while one of its "
                "server sleds breaks and is swapped for a new one, "
                "narrated beat by beat. Sit back and watch, or pause and "
                "click anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through the chassis while the sled in "
                "slot 3 fails and is replaced. Watch it play, or pause "
                "and explore; Resume tour brings the camera back."
            ),
            expert="Narrated slot-profile replacement walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ChassisAnatomy) -> TourResponse:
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
