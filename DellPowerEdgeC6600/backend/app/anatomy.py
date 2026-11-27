"""Enclosure-anatomy data: a PowerEdge C6600 with four C6615 sleds, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized; favor a correct mental model over exact millimetres (project scope
guardrail).

The view is a logical map, not a floorplan. In the real 2U box the four
sleds sit two high on either side of the two power supplies at the rear, and
no single camera angle shows all four. Here each sled is unrolled into its
own horizontal lane, front at the left: its drive bays, then (after the
shared column) its processor and memory, its own iDRAC, and its own network
ports. Between the drive bays and the sleds runs the shared plant, drawn as
tall strips that cross all four lanes: four fans, two power supplies, and
the midplane and power distribution boards. The chassis management board is
a small block above the lanes.

The geometry is the lesson, and tests pin it: everything that crosses a lane
boundary is power, cooling, or the boards that distribute and control them;
everything else sits inside exactly one lane; and the four lanes are
identical.
"""

from __future__ import annotations

from .leveling import L
from .models import ChassisAnatomy, ChassisRegion, Photo, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project, not a Dell product image, with an honest credit line.
CHASSIS_ILLO = Photo(
    url="/c6600-lanes.svg",
    caption=(
        "Four sleds as four lanes, schematically: the only shapes that cross "
        "from one lane into another are the fans and the power supplies."
    ),
    credit="Schematic illustration by this project, not a Dell product image",
)

SLEDS = [1, 2, 3, 4]

#: Top edge of each sled's lane and the lane height, in map units.
LANE_Y = {1: 10.0, 2: 21.0, 3: 32.0, 4: 43.0}
LANE_H = 10.0
#: The shared strips run from the top of lane 1 to the bottom of lane 4.
PLANT_Y = LANE_Y[1]
PLANT_H = LANE_Y[4] + LANE_H - LANE_Y[1]

_DRIVES_DESC = (
    "The front drive bays wired to this sled. The bays are part of the "
    "enclosure, but they are not a pool: each bay is cabled through the "
    "backplane to exactly one sled. Dell offers the C6600 with up to sixteen "
    "2.5-inch bays (SAS/SATA, NVMe, or a universal backplane that takes "
    "either), with up to eight E3.S NVMe bays (E3.S is a newer, slimmer "
    "solid-state drive shape), or with no bays at all. The map draws the "
    "sixteen-bay enclosure, four bays per sled. A sled cannot see its "
    "neighbour's drives, and pulling a sled takes its four bays offline and "
    "no others."
)

_CPU_DESC = (
    "This sled's processor and memory. The map draws the C6615: one AMD EPYC "
    "8004 processor (up to 64 cores) and six DDR5 memory slots, 576 GB at "
    "most by the configuration StorageReview tested. The Intel sled, the "
    "C6620, carries two Xeon Scalable processors (4th or 5th generation) and "
    "sixteen DDR5 slots in the same lane. Either way the processor, the "
    "memory and the boot drives (BOSS-N1, a pair of mirrored M.2 sticks on "
    "the sled) belong to this sled alone. Nothing here is visible to the "
    "other three."
)

_IDRAC_DESC = (
    "This sled's own iDRAC9 (integrated Dell Remote Access Controller): the "
    "BMC, or baseboard management controller, a small always-on computer "
    "that supervises one server. Each sled has one, with its own network "
    "port at the rear, its own address, its own logs and its own power "
    "button. There is no chassis-level console to log into; StorageReview "
    "puts it plainly: the chassis has no dedicated management. Four sleds "
    "mean four iDRACs, and each keeps its own clock."
)

_NIC_DESC = (
    "This sled's own network ports at the rear: an embedded 1 GbE port, an "
    "OCP 3.0 slot (OCP is the Open Compute Project's standard card shape "
    "for network adapters) and up to two low-profile PCIe slots. The "
    "enclosure has no switch and no shared uplink. Each sled is cabled to "
    "the rack's network as if it were a separate 1U server, so a sled with "
    "its cables pulled leaves the other three connected."
)

_FAN_DESC = (
    "One of the four hot-swap fans in the enclosure's fan cages, between "
    "the drive bays and the sleds. The sleds have no fans of their own for "
    "their processors: all four breathe the air these fans move. That makes "
    "cooling one of the two things the sleds really do share, and it has a "
    "consequence the trace shows honestly. Fan speed follows the hottest "
    "sled, so a busy neighbour costs the others fan power and noise, though "
    "never compute. How the enclosure arbitrates the four sleds' cooling "
    "requests is not published in the guide; taking the highest is this "
    "twin's reading. An empty sled slot must be fitted with a blank, by "
    "Dell's guide, or the air takes the easy path through the hole."
)

_PSU_DESC = (
    "One of the two hot-swap power supplies at the rear, between the sled "
    "stacks. Dell lists them from 1,800 W to 3,200 W, and the pair is "
    "redundant when the enclosure's draw fits within one. They feed all "
    "four sleds through the power distribution board. This is the other "
    "thing the sleds share. Dell's guide tells buyers to size the supplies "
    "with its planning tool before ordering, because four well-specified "
    "sleds can ask for more than one supply can give."
)


def _lane(idx: int) -> list[ChassisRegion]:
    y = LANE_Y[idx]
    return [
        ChassisRegion(
            id=f"drives-s{idx}", kind="storage", label=f"Bays · sled {idx}",
            x=2, y=y, w=11, h=LANE_H, description=_DRIVES_DESC,
        ),
        ChassisRegion(
            id=f"cpu-s{idx}", kind="compute", label=f"Sled {idx} · CPU + DIMMs",
            x=43, y=y, w=24, h=LANE_H, description=_CPU_DESC,
        ),
        ChassisRegion(
            id=f"idrac-s{idx}", kind="management", label=f"iDRAC9 · {idx}",
            x=69, y=y, w=10, h=LANE_H, description=_IDRAC_DESC,
        ),
        ChassisRegion(
            id=f"nic-s{idx}", kind="network", label=f"Ports · sled {idx}",
            x=81, y=y, w=17, h=LANE_H, description=_NIC_DESC,
        ),
    ]


def _fan(idx: int) -> ChassisRegion:
    return ChassisRegion(
        id=f"fan-{idx}", kind="cooling", label=f"Fan {idx}",
        x=round(16 + 2.8 * (idx - 1), 2), y=PLANT_Y, w=2.2, h=PLANT_H,
        description=_FAN_DESC,
    )


ANATOMY = ChassisAnatomy(
    id="c6600",
    name="PowerEdge C6600 · four sleds in 2U",
    vendor="Dell Technologies",
    form_factor="2U enclosure, four half-width 1U sleds (C6615 or C6620, not mixed)",
    generation="PowerEdge 16th generation (C6615: AMD EPYC 8004; C6620: Intel Xeon Scalable)",
    year=2023,
    width=100,
    height=56,
    overview=L(
        novice=(
            "This is a Dell server box that holds four separate computers. "
            "The box is two rack units tall, about the height of two pizza "
            "boxes, and each computer is a tray, called a sled, that slides "
            "in from the back. The thing to understand is how little the "
            "four have in common. They share two power supplies and four "
            "fans, plus the circuit boards that carry the power around and "
            "run the fans. That is the whole list. Each sled has its own "
            "processor, its own memory, its own drives, its own network "
            "sockets, and its own small management computer that lets an "
            "administrator switch it on and watch it from far away. The four "
            "do not start together, do not see each other's drives, and do "
            "not know the others exist. If one breaks, or someone pulls it "
            "out, the other three keep working and never notice. People buy "
            "this box to fit four servers into the space of two, not to make "
            "the four work as one."
        ),
        plain=(
            "The PowerEdge C6600 is a 2U enclosure that holds four server "
            "sleds: either four single-processor AMD sleds (C6615) or four "
            "two-processor Intel sleds (C6620), never a mix. The enclosure "
            "provides two power supplies, four fans and the boards that "
            "distribute power and control the fans. Everything else is per "
            "sled: processor, memory, boot drives, the front drive bays "
            "wired to it, network ports, and its own iDRAC management "
            "controller. There is no chassis console to log into. The sleds "
            "boot whenever their owners ask, and a sled that fails or is "
            "removed takes nothing with it. The result is four servers in "
            "the rack space of two, each managed as if it stood alone."
        ),
        standard=(
            "The PowerEdge C6600 is a 2U enclosure for four independent "
            "server sleds, the layout Dell calls 2U4N (two rack units, four "
            "nodes). The sleds are either single-socket AMD C6615s or "
            "dual-socket Intel C6620s; Dell's guide restricts a chassis to "
            "one type. What the enclosure contributes is short: two "
            "hot-swap power supplies, four hot-swap fans, a power "
            "distribution board and midplanes to carry power to the sleds, "
            "and a chassis management board. Everything else belongs to one "
            "sled: its processor and DIMMs, its boot drives, the front drive "
            "bays cabled to it, its network ports, and its own iDRAC9, the "
            "BMC (baseboard management controller) an administrator uses to "
            "power it on and watch it. StorageReview's review states it in "
            "one line: other than cooling and power, the nodes do not share "
            "any other resources. That is this twin's one idea, and its "
            "consequences are the trace. The sleds do not boot in lockstep, "
            "because nothing sequences them. One can fault, be pulled and "
            "be replaced while the other three run without a change in "
            "state or draw. The one honest coupling is the fans, which run "
            "for the hottest sled. Compare the PhysicsMX7000 app, where "
            "nothing in the chassis belongs to a sled, and the VxRail twin, "
            "where four nodes boot together and pool their drives."
        ),
        technical=(
            "C6600: 2U4N enclosure, 4x half-width 1U sleds, homogeneous "
            "C6615 (1S EPYC 8004, 6 DDR5 DIMMs) or C6620 (2S Xeon Scalable "
            "4th/5th gen, 16 DDR5 DIMMs). Shared: 2x hot-swap PSUs "
            "(1,800 to 3,200 W), 4x hot-swap fans, PDB, left and right "
            "midplanes, chassis management board. Per sled: CPU, memory, "
            "BOSS-N1, direct-cabled front bays (16x 2.5-inch, or 8x E3.S, "
            "or none), LOM, OCP 3.0, 2x PCIe, iDRAC9 with its own port. No "
            "chassis-level management console. No shared storage, fabric "
            "or uplink. Sled boots are unsequenced; a sled fault or pull "
            "is isolated. Fans serve the hottest sled (the twin's reading "
            "of the arbitration)."
        ),
        expert=(
            "2U4N. Shared: 2 PSUs, 4 fans, PDB, midplanes, CM board. Per "
            "sled: CPU, DIMMs, boot, direct-cabled bays, NICs, iDRAC9. No "
            "chassis console, no shared storage or fabric. Boots "
            "unsequenced; faults isolated; fans track the hottest sled."
        ),
    ),
    photo=CHASSIS_ILLO,
    regions=[
        *[r for idx in SLEDS for r in _lane(idx)],
        *[_fan(i) for i in (1, 2, 3, 4)],
        ChassisRegion(
            id="psu-1", kind="power", label="PSU 1",
            x=28.5, y=PLANT_Y, w=3.5, h=PLANT_H, description=_PSU_DESC,
        ),
        ChassisRegion(
            id="psu-2", kind="power", label="PSU 2",
            x=32.8, y=PLANT_Y, w=3.5, h=PLANT_H, description=_PSU_DESC,
        ),
        ChassisRegion(
            id="power-dist", kind="distribution", label="Midplanes + PDB",
            x=37.5, y=PLANT_Y, w=3.0, h=PLANT_H,
            description=(
                "The power distribution board (PDB) and the left and right "
                "midplanes: the boards every sled plugs into when it slides "
                "home. They carry power from the two supplies to the "
                "four sleds, and the signals that let each sled report its "
                "cooling needs and reach its front drive bays. They carry "
                "no network and no storage traffic between sleds, because "
                "there is none to carry. The map draws them as one strip."
            ),
        ),
        ChassisRegion(
            id="cm-board", kind="chassis", label="CM board",
            x=16, y=2, w=12, h=6,
            description=(
                "The chassis management board (Dell's guide calls it the CM "
                "board). It is the enclosure's one piece of shared logic, "
                "and it is drawn small on purpose. Dell's guide lists the "
                "board without publishing what it does in detail; this "
                "twin's reading is that it runs the fans and watches the "
                "power supplies on behalf of the four sleds. It is not a "
                "management console: it has no login, and no sled is "
                "powered on, configured or monitored through it. Each sled's "
                "iDRAC does that for its own sled."
            ),
        ),
    ],
    stats=[
        Stat(label="Enclosure", value="2U, four sleds, about 30 inches deep"),
        Stat(label="Shared", value="2 power supplies, 4 fans, and the boards between"),
        Stat(label="Shared beyond that", value="Nothing"),
        Stat(label="AMD sled (C6615)", value="1 EPYC 8004, up to 64 cores, 6 DDR5 DIMMs"),
        Stat(label="Intel sled (C6620)", value="2 Xeon Scalable, 16 DDR5 DIMMs"),
        Stat(label="Sled types per chassis", value="One: AMD or Intel, not mixed"),
        Stat(label="Front bays", value="16x 2.5-inch, 8x E3.S, or none; wired per sled"),
        Stat(label="Power supplies", value="1,800 W to 3,200 W each, hot-swap, redundant"),
        Stat(label="Management", value="One iDRAC9 per sled; no chassis console"),
    ],
    sources=[
        SourceLink(
            label="Dell PowerEdge C6620 Technical Guide (C6600 enclosure boards, PSU table, fans, mixed-sled restriction, blank requirements)",
            url="https://www.delltechnologies.com/asset/en-au/products/servers/technical-support/poweredge-c6620-technical-guide.pdf",
        ),
        SourceLink(
            label="Dell PowerEdge C6615 Technical Guide (Dell-hosted copy)",
            url="https://www.delltechnologies.com/asset/ja-jp/products/servers/technical-support/poweredge-c6615-technical-guide.pdf",
        ),
        SourceLink(
            label="StorageReview: Dell PowerEdge C6615 Server Review, July 2024 (nodes share only cooling and power; no chassis management; drives cabled per node)",
            url="https://www.storagereview.com/review/dell-poweredge-c6615-server-review",
        ),
        SourceLink(
            label="Dell support: PowerEdge C6600 enclosure manuals",
            url="https://www.dell.com/support/product-details/en-us/product/poweredge-c6600-enclosure/resources/manuals",
        ),
        SourceLink(
            label="Dell PowerEdge C6615 product page",
            url="https://www.dell.com/en-ie/shop/povw/poweredge-c6615",
        ),
    ],
)


# The landing page's prose, leveled by the same mechanism as everything
# else; the frontend renders whatever it is sent.
POWERON_INTRO_TITLE = L(
    novice="Four computers in one box, and what happens when one of them breaks",
    plain="Four servers in one enclosure: starting, running, and losing one",
    standard="What four sleds share, shown by starting them and failing one",
    technical="C6600 trace: standby, unsequenced boots, a sled fault, a hot pull, a rejoin",
    expert="C6600 isolation trace",
)

POWERON_INTRO = L(
    novice=(
        "This box holds four separate computers that share two power "
        "supplies and four fans, and nothing else. Play the timeline to see "
        "what that means. Power arrives, and four small management "
        "computers wake, one per sled. Then the sleds start one at a time, "
        "whenever their owners ask, because nothing makes them start "
        "together. Once all four are busy, one of them breaks. Watch the "
        "other three: nothing about them changes. The broken sled is pulled "
        "out and a new one put in, and still the others carry on. Two "
        "counters at the side stay at zero the whole way through, and they "
        "are the reason for the simulation."
    ),
    plain=(
        "The C6600 holds four server sleds that share power supplies and "
        "fans and nothing else. The trace shows what follows from that. AC "
        "power wakes the two supplies and four management controllers, one "
        "per sled. The sleds then boot on their own schedules, not "
        "together. With all four running different workloads, sled 3 halts "
        "on a hardware fault, is pulled from the rear, and is replaced. "
        "The other three never change state or power draw. Two counters "
        "stay at zero throughout: things shared beyond power and cooling, "
        "and neighbours disturbed."
    ),
    standard=(
        "A C6600 is four servers that share two power supplies, four fans "
        "and the boards between them. The trace tests that sentence. AC "
        "wakes the supplies, the chassis board and four iDRACs, one per "
        "sled. The sleds then power on when their owners ask, each on its "
        "own clock: this is the long stage, and at no point are the four "
        "doing the same thing. With four different workloads running, sled "
        "3 halts on a hardware fault, is pulled hot from the rear, and a "
        "replacement boots alone. Watch sleds 1, 2 and 4: their state and "
        "their watts do not move. The fans are the one coupling, and the "
        "trace shows that too."
    ),
    technical=(
        "Trace of a 2U4N enclosure: AC and standby (2 PSUs, CM board, "
        "4 iDRAC9s), unsequenced sled power-on (max dwell), four distinct "
        "loads with fans tracking the hottest sled, a fatal fault on sled "
        "3, a hot pull with the slot blanked, and a replacement booting "
        "alone. sharedBeyondPlant and neighboursDisturbed are 0 on every "
        "step; wall watts equal the four sleds plus the plant exactly."
    ),
    expert=(
        "2U4N: standby, unsequenced boots, sled-3 fault, hot pull, rejoin. "
        "sharedBeyondPlant = neighboursDisturbed = 0 throughout."
    ),
)
