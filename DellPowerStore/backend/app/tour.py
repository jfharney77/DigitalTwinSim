"""The narrated tour of the PowerStore appliance — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats that
move a camera across the enclosure, peel it from the serviceable outside to
the link between the two controller nodes, pin the power-on trace at the
moments that carry the story, and narrate each one. The frontend player owns
the clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The storyboard is ACTIVE_TWIN_SPEC.md section 8's PowerStore row, and the
signature beat is ``mirrored-ack``: a write exists in two places before the
host is told it is safe — on a mirrored pair of NVRAM drives in the shared
bay, not node to node (white paper H18157, as in ``failover.py``). Every
claim the scripts make is one the engine and the anatomy already make — the trace indices named in each beat are the
steps whose descriptions say the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``ChassisAnatomy`` is unchanged:

    0  what you can see and touch: drive bay, NVRAM slots, PSUs, ports, modules
    1  inside each node canister: fans, battery, CPU, DRAM, system board
    2  the link between the two canisters
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourPhoto,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import ChassisAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "mirrored-ack"

_OUTSIDE = 0
_CANISTER = 1
_LINK = 2


#: What each tour photo shows, as region ids: a step may show a photo only
#: while it lights at least one of them. An empty tuple is a picture of the
#: machine as a whole, shown only on a step that lights nothing
#: (``twinkit.testing.assert_tour_invariants``).
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {
    "front": ("drive-bay", "nvram"),
    "io-module": ("embedded-a", "embedded-b", "iomod-a1", "iomod-a2", "iomod-b1", "iomod-b2"),
}


def layer_map(anatomy: ChassisAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    inside = {"cooling", "battery", "cpu", "memory"}
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.id == "interconnect":
            layers[region.id] = _LINK
        elif region.kind in inside or region.id.startswith("board-"):
            layers[region.id] = _CANISTER
        else:
            layers[region.id] = _OUTSIDE
    return layers


def _photos() -> list[TourPhoto]:
    credit = "Dell Technologies product image"
    return [
        TourPhoto(
            id="front",
            url="/powerstore2.webp",
            caption="The base enclosure from the front: 25 hot-swap NVMe slots.",
            credit=credit,
        ),
        TourPhoto(
            id="io-module",
            url="/powerstore3.webp",
            caption="A 100 GbE I/O module mid-service; orange marks what can be swapped live.",
            credit=credit,
        ),
    ]


def build_tour(anatomy: ChassisAnatomy) -> Tour:
    """The PowerStore tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 3.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="front-bezel",
            title="Twenty-five slots, all NVMe",
            script=L(
                novice=(
                    "This is a Dell PowerStore, a storage array: a box whose whole "
                    "job is to hold data for other computers. We are looking down "
                    "on it from above, with the front on the left. Those slots at "
                    "the front hold 25 flash drives, and every one of them speaks "
                    "NVMe, short for Non-Volatile Memory Express, the fast way for "
                    "flash to talk directly to a processor. Twenty-one of them hold "
                    "your data. The bottom four are something special, which we "
                    "will come back to. The cords are in, and the box is still dark."
                ),
                standard=(
                    "This is a Dell PowerStore, an all-NVMe midrange storage array, "
                    "seen from above with the front on the left. The front holds 25 "
                    "hot-swap slots, and every one speaks NVMe (Non-Volatile Memory "
                    "Express) straight to a processor over PCIe. Twenty-one hold "
                    "capacity SSDs; the bottom four hold NVRAM, the write cache this "
                    "tour comes back to. Both cords are in and the enclosure is dark."
                ),
                expert=(
                    "PowerStore base enclosure, top-down, front left. 25 NVMe slots: "
                    "21 capacity SSDs, 4 NVRAM. AC present, enclosure dark."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["drive-bay", "nvram"],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
            photo_id="front",
        ),
        TourStep(
            id="no-power-button",
            title="No power button, and a battery that is not a UPS",
            script=L(
                novice=(
                    "There is no power button. The moment electricity arrives, each "
                    "half of the box powers itself on, because an array is expected "
                    "to come back by itself after any outage with nobody there. We "
                    "have lifted the lid now, and the first thing each half checks "
                    "is its battery. That battery cannot keep the array running. "
                    "Its only job is to keep the write-cache drives powered for a "
                    "short while after a power cut, long enough for them to copy "
                    "what they are holding into their own flash. Until both halves know that works, the array will not "
                    "accept a single write."
                ),
                standard=(
                    "There is no power button: applying AC is the power-on, because "
                    "an array must return to service unattended after any outage. "
                    "With the lid peeled back, the first check each node makes is "
                    "its battery backup unit (BBU). The BBU is not a UPS and cannot "
                    "keep the array running; it exists for vaulting, holding up the "
                    "NVRAM drive slots and the node's management controller while "
                    "the NVRAM drives copy their volatile contents into their own "
                    "flash. Until both nodes pass, no write is accepted."
                ),
                expert=(
                    "AC is the power-on. First gate: BBU self-test on both nodes. "
                    "BBU holds up NVRAM slots and BMC for the vault only, not "
                    "ride-through. No writes "
                    "until both pass."
                ),
            ),
            # Close on node A's canister; node B, below, is its mirror image.
            # (The map is 100 x 46, so any frame that holds both halves is
            # nearly the whole map — a real zoom has to pick one half.)
            camera=CameraTarget(x=8, y=0, w=50, h=23),
            region_ids=["bbu-a", "bbu-b"],
            layer_reveal=_CANISTER,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id="two-computers",
            title="Two computers in one box",
            script=L(
                novice=(
                    "Look at the top half and the bottom half. They are mirror images, "
                    "because they are two separate computers, called nodes, sharing one "
                    "box. Each has its own processor, its own memory and its own power "
                    "supply, and each starts up on its own without waiting for the "
                    "other. They follow the same schedule, though, so the same part "
                    "lights on both halves at every step. They are loading the array's "
                    "operating system, PowerStoreOS, which runs every storage feature "
                    "as a separate container, a small packaged program. This is the "
                    "slowest part of the whole start-up, so the timeline lingers here."
                ),
                standard=(
                    "The top and bottom halves are mirror images because they are two "
                    "complete x86 computers: controller nodes A and B, each with its "
                    "own Xeons, DRAM, fans and power supply. They boot independently, "
                    "assuming the partner may not be there, but on the same schedule, "
                    "so the same region lights on both at each step. Here both load "
                    "PowerStoreOS, an embedded Linux that runs the storage stack as "
                    "containers. It is the longest stage in the trace, which is why "
                    "playback dwells on it."
                ),
                expert=(
                    "Nodes A and B: independent x86 controllers, independent boot. "
                    "PowerStoreOS container stack loading on both; longest stage, max "
                    "dwell."
                ),
            ),
            camera=frame("cpu-a", "cpu-b", "dimm-a", "dimm-b", pad=2.0),
            region_ids=["cpu-a", "cpu-b", "dimm-a", "dimm-b"],
            layer_reveal=_CANISTER,
            trace_cursor=5,
            duration_ms=28_000,
        ),
        TourStep(
            id="dual-ported-drives",
            title="Every drive has two doors",
            script=L(
                novice=(
                    "Now both computers look for the drives, and both find all of "
                    "them. That is because every drive has two separate "
                    "connections, one wired to each computer. There is no middleman "
                    "in between. This is why losing one computer is not a crisis: "
                    "the other one does not have to take the drives over, because "
                    "it was already connected to every one of them the whole time."
                ),
                standard=(
                    "Both nodes now enumerate the drive bay, and both see every "
                    "slot. Each drive is dual-ported: two independent PCIe "
                    "connections, one to each node, with no SAS expanders or "
                    "protocol bridges in between. That is the physical reason "
                    "failover is fast. The surviving node does not take the drives "
                    "over; it already owns a path to every one of them."
                ),
                expert=(
                    "Dual-ported NVMe: one PCIe path per node, no expanders. "
                    "Failover needs no drive takeover; both paths always exist."
                ),
            ),
            camera=frame("drive-bay", "nvram", "cpu-a", "cpu-b", pad=2.0),
            region_ids=["drive-bay", "board-a", "board-b"],
            layer_reveal=_CANISTER,
            trace_cursor=6,
            duration_ms=26_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer. The first wrong choice is the one students
            # actually predicted (a node-to-node mirror).
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Soon other computers will send this box data to keep. "
                        "Before the box answers that the data is safe, it makes "
                        "sure the data exists in two places. Where do you think "
                        "the second copy is kept?"
                    ),
                    standard=(
                        "A write has to survive the loss of either node. Before "
                        "the array acknowledges it to the host, where does the "
                        "second copy go?"
                    ),
                    expert="Second copy of a host write, before the ack: where?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="In the memory of the other half of the box, sent over the link between them",
                        standard="Into the partner node's memory, across the interconnect",
                        expert="Partner node DRAM, via interconnect",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="On a second drive at the front of the box, one that both halves are wired to",
                        standard="Onto the second drive of a mirrored NVRAM pair in the shared front bay",
                        expert="Second drive of a shared-bay NVRAM pair",
                    )),
                    TourChoice(text=L(
                        novice="Nowhere yet. The box answers first and makes the second copy afterwards",
                        standard="Nowhere yet: the write is acknowledged first and copied later",
                        expert="None; ack first, mirror async",
                    )),
                ],
                explanation=L(
                    novice=(
                        "The half that receives the data saves it onto two of the "
                        "special cache drives at the front, a matched pair that "
                        "always hold the same thing. Both halves of the box are "
                        "wired to those drives. Only after both drives have the "
                        "data does the box answer that it is safe. The two copies "
                        "are outside both halves, so losing a whole half, or "
                        "losing power, cannot lose them. The link between the "
                        "halves carries their I-am-alive signals, not the copy."
                    ),
                    standard=(
                        "The node commits the write to both drives of a mirrored "
                        "NVRAM pair in the shared front bay, which both nodes "
                        "reach directly, and only then acknowledges it. The "
                        "copies sit outside either node, so an acknowledged write "
                        "survives a node failure and a power loss. The "
                        "interconnect carries heartbeat and coordination; it is "
                        "not the mirror."
                    ),
                    expert=(
                        "Committed to both drives of a mirrored NVRAM pair in the "
                        "shared bay, then acked. Copies sit outside either node. "
                        "Interconnect is heartbeat, not the mirror."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Two copies before the answer",
            script=L(
                novice=(
                    "This is the most important moment in the tour. The four special "
                    "drives at the front wake up as the write cache, called NVRAM: fast "
                    "storage that keeps its contents without power. They work as "
                    "mirrored pairs, two drives that always hold the same thing, and "
                    "they sit in the shared front bay, wired to both halves of the box. "
                    "Here is what happens to every piece of data a computer sends once "
                    "the array is serving. It arrives at one half of the box, and that "
                    "half saves it onto both drives of a pair. Only then does the array "
                    "answer, yes, your data is safe. The two copies are on drives "
                    "outside both halves, so losing a whole half of the box, or losing "
                    "power, cannot lose anything the array has already promised to "
                    "keep. The link in the middle is not part of this: it carries the "
                    "two halves' I-am-alive signals, not the safe copy. Moving the data "
                    "onto the main drives happens later, while nobody is waiting."
                ),
                standard=(
                    "The four NVRAM drives come up as the write cache, and this is the "
                    "idea the whole appliance is built around. They are mirrored pairs "
                    "in the shared, dual-ported front bay, reached directly by both "
                    "nodes. Once the array is serving, a host write arrives at one node "
                    "and that node commits it to both drives of a pair. Only then is "
                    "the host acknowledged. Because the write exists twice, on drives "
                    "outside either node, an acknowledged write survives a node failure "
                    "and a power loss both. The node interconnect carries heartbeat and "
                    "coordination; it is not the mirror. Destaging to the capacity SSDs "
                    "happens later, off the path the host is waiting on."
                ),
                expert=(
                    "Signature: mirrored acknowledgement. Write committed to a mirrored "
                    "NVRAM drive pair in the shared bay, outside either node, then "
                    "acked. Interconnect is not the mirror. Survives node loss and "
                    "power loss. Destage async."
                ),
            ),
            # The mirror is the NVRAM drive pair in the shared bay, reached by
            # both nodes. The interconnect stays unlit: it is not the mirror.
            camera=frame("nvram", "board-a", "board-b", pad=2.0),
            region_ids=["nvram", "board-a", "board-b"],
            layer_reveal=_CANISTER,
            trace_cursor=7,
            duration_ms=40_000,
        ),
        TourStep(
            id="nodes-converge",
            title="The two boots converge",
            script=L(
                novice=(
                    "Until now the two halves have run the same steps side by side "
                    "without talking to each other. Here they finally meet over the "
                    "internal link. They start sending each other a regular I-am-alive "
                    "signal, called a heartbeat, and agree to work at the same time "
                    "rather than one waiting as a spare. From now on each one watches "
                    "the other, and if one stops answering, its partner takes over all "
                    "of its connections within seconds."
                ),
                standard=(
                    "The two independent boots converge over the internal interconnect. "
                    "The nodes exchange heartbeats and negotiate active/active "
                    "operation: both own volumes and serve I/O at once, rather than one "
                    "idling as a spare. Each now watches the other, and if a node stops "
                    "answering, its partner takes over every host path in seconds."
                ),
                expert=(
                    "Boots converge: heartbeat, active/active. Mutual watch; path "
                    "takeover in seconds."
                ),
            ),
            camera=frame("interconnect", pad=6.0),
            region_ids=["interconnect", "board-a", "board-b"],
            layer_reveal=_LINK,
            trace_cursor=8,
            duration_ms=24_000,
        ),
        TourStep(
            id="every-path-twice",
            title="Every host path exists twice",
            script=L(
                novice=(
                    "Meanwhile the storage pool has been built and the data "
                    "features have started, including shrinking every write as it "
                    "arrives. Now the ports at the back come alive, the sockets "
                    "other computers plug into. The swappable cards, called I/O "
                    "modules, decide what kinds of cable the array speaks, such as "
                    "Fibre Channel or Ethernet. Both halves carry matching cards, "
                    "so every connection a computer uses exists twice, once on each "
                    "half."
                ),
                standard=(
                    "By now the storage pool has assembled and inline deduplication "
                    "and compression are running. The front-end ports come online: "
                    "the embedded mezzanine ports and the hot-swap I/O modules "
                    "present Fibre Channel, iSCSI, NVMe-oF (NVMe over Fabrics) and "
                    "file shares to hosts. Both nodes carry matching modules, so "
                    "every host path exists twice, once per node."
                ),
                expert=(
                    "Pool assembled, inline reduction on. Front-end up: FC, iSCSI, "
                    "NVMe-oF, NFS/SMB, matched modules per node, every path doubled."
                ),
            ),
            # The rear of node A; node B carries the same modules below it.
            camera=CameraTarget(x=36, y=0, w=50, h=23),
            region_ids=[
                "embedded-a", "embedded-b",
                "iomod-a1", "iomod-a2", "iomod-b1", "iomod-b2",
            ],
            layer_reveal=_LINK,
            trace_cursor=11,
            duration_ms=26_000,
            photo_id="io-module",
        ),
        TourStep(
            id="reassemble",
            title="Serving, with nobody touching it",
            script=L(
                novice=(
                    "The lid goes back on. The array is now serving data, and both "
                    "halves share the work. New data is saved onto two cache drives in "
                    "the front bay before it is confirmed, and it reaches the main "
                    "drives later. From plugging in the cords to serving data took a "
                    "few minutes in this illustrative timeline, and at no point did "
                    "anyone need to touch the box. Press play on the power-on page to "
                    "walk the same sequence step by step."
                ),
                standard=(
                    "Reassembled and online. Both nodes serve host I/O and share the "
                    "load; writes commit to a mirrored NVRAM drive pair before the "
                    "acknowledgement, reads come off the NVMe pool, and data reduction "
                    "runs inline on every write. Cords-in to serving took minutes on "
                    "this illustrative timeline, with no one touching the box. The "
                    "power-on page walks the same trace one step at a time."
                ),
                expert=(
                    "Online, active/active. Writes to the shared mirrored NVRAM pair, "
                    "NVMe reads, inline reduction. Cords-in to serving in minutes, "
                    "unattended."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=13,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="powerstore-tour",
        title="Inside a PowerStore, as it wakes",
        intro=L(
            novice=(
                "A guided walk through the appliance as it starts up, narrated beat "
                "by beat. Sit back and watch, or pause and click anything to look "
                "closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through the appliance while it powers on. Watch it "
                "play, or pause and explore; Resume tour brings the camera back."
            ),
            expert="Narrated power-on walk-through. Pause to explore; resume restores framing.",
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
