"""The narrated tour of the NVIDIA ConnectX-8 SuperNIC twin — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera over the two-server map, peel it from user space down
through the kernel to the hardware row, pin the trace at the moments that
carry the story, and narrate each one. The frontend player owns the clock;
nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``kernel-leaves-the-data-path``: the tensor moves from
GPU memory to GPU memory along the bottom row while every kernel block is
dark. Every claim the scripts make is one the engine, the anatomy or the
tests already make; each beat's ``trace_cursor`` is the step whose
description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy:

    0  user space: the two applications
    1  the kernel row: host RAM, the TCP/IP stack, the RDMA control path
    2  the hardware row: GPU memory, PCIe, the adapters, the link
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

from twinkit.glossary import term

from .leveling import L
from .models import PathAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "kernel-leaves-the-data-path"

#: Photographs of real parts the tour may show. Each is a local file under
#: ``frontend/public/photos``, fetched and locked by ``scripts/fetch_images.py``
#: (``images.json``, ``photos.lock.json``). ``url``, ``caption`` and ``credit``
#: are literals copied from the lock; ``twinkit/tests/test_images.py`` fails if
#: they drift.
PHOTOS = [
    TourPhoto(
        id="connectx3-card",
        url="/photos/connectx3-card-1600.webp",
        caption=(
            "Not a ConnectX-8: a Mellanox ConnectX-3 adapter (model CX311A, one "
            "10 Gb/s port), an ancestor five generations back in the same line, "
            "from before NVIDIA bought Mellanox. The shape of the job is "
            "unchanged: a PCIe edge connector on one side, a cage for the cable "
            "on the other, one chip under the heatsink between them."
        ),
        credit="Fastily · CC BY-SA 4.0 · Wikimedia Commons",
    ),
    TourPhoto(
        id="connectx7-ports-dgx-spark",
        url="/photos/connectx7-ports-dgx-spark-1600.webp",
        caption=(
            "Not a ConnectX-8: the back of an NVIDIA DGX Spark desktop. The two "
            "wide cages on the right are the QSFP ports of its built-in "
            "ConnectX-7, the generation before. A cable between two cages like "
            "these is the link this twin's transfer crosses."
        ),
        credit="Daniel Lu (User:dllu) · CC BY-SA 4.0 · Wikimedia Commons",
    ),
]

#: The regions each photograph illustrates. A step may show a photo only
#: while it lights at least one of them (``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, list[str]] = {
    "connectx3-card": ["nic-a", "nic-b"],
    "connectx7-ports-dgx-spark": ["nic-a", "nic-b", "wire"],
}

_USER = 0
_KERNEL = 1
_HARDWARE = 2

_KERNEL_KINDS = {"hostmemory", "kernelstack", "control"}


def layer_map(anatomy: PathAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind == "application":
            layers[region.id] = _USER
        elif region.kind in _KERNEL_KINDS:
            layers[region.id] = _KERNEL
        else:
            layers[region.id] = _HARDWARE
    return layers


def build_tour(anatomy: PathAnatomy) -> Tour:
    """The ConnectX-8 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    paths = {p.id: p for p in anatomy.paths}
    rdma = list(paths["rdma"].region_ids)
    socket_a = [r for r in paths["socket"].region_ids if r.endswith("-a")]

    steps = [
        TourStep(
            id="two-servers-one-tensor",
            title="Two servers and one tensor",
            script=L(
                novice=(
                    "This is a map of two AI servers and the network link "
                    "between them. It is drawn in three rows. The top row is "
                    "the program running on each server. The middle row is "
                    "the operating system's core, called the kernel, along "
                    "with the server's ordinary memory. The bottom row is "
                    "hardware: each server's graphics chip memory, its "
                    "ConnectX-8 network card, and the link joining the two "
                    "cards. A large block of numbers, a tensor, sits in the "
                    "graphics memory on the left and has to reach the "
                    "graphics memory on the right. The question is which "
                    "rows it passes through on the way."
                ),
                standard=(
                    "Two GPU servers and the link between them, drawn in "
                    "three rows: the applications in user space on top, the "
                    "kernel and host RAM in the middle, and the hardware "
                    "along the bottom, with GPU memory, PCIe and a ConnectX-8 "
                    "SuperNIC on each side of an 800 Gb/s link. A 64 GB "
                    "tensor in GPU memory on the left is wanted in GPU "
                    "memory on the right. The tour is about which rows the "
                    "bytes pass through."
                ),
                expert=(
                    "Two hosts, three rows: user space, kernel + host RAM, "
                    "hardware (GPU memory, PCIe, ConnectX-8, 800 Gb/s link). "
                    "64 GB, GPU A to GPU B."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_USER,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-ordinary-route",
            title="The ordinary route climbs through the kernel",
            script=L(
                novice=(
                    "First, the ordinary way a program sends data, shown on "
                    "the left server. The network interface every program "
                    "knows, the socket, only accepts data from ordinary "
                    "memory. So the tensor is first copied out of the "
                    "graphics memory into ordinary memory. Then the program "
                    "asks the kernel to send it, and the kernel makes its "
                    "own copy before handing it to the network card. The "
                    "other server does the same in reverse. Count along the "
                    "route and every byte is written into ordinary memory "
                    "four times, and every message needs two requests to a "
                    "kernel. The trace you are about to watch never takes "
                    "this route. The map keeps it so the two can be counted "
                    "side by side."
                ),
                standard=(
                    "The counterfactual first. A socket takes a pointer to "
                    "host memory, so a GPU buffer is copied into host RAM, "
                    "then a send call enters the kernel, which copies the "
                    "payload into a socket buffer before the adapter "
                    "transmits it. The far server mirrors this. The map "
                    "carries that route as data, and the engine counts along "
                    "it: four writes into host memory per byte and two "
                    "system calls per message. That is the plain socket "
                    "path; zero-copy socket options exist and are not "
                    "modelled. None of the lit blocks in the middle row will "
                    "be lit again."
                ),
                expert=(
                    "Socket path on the map: D2H copy, user-to-skb copy, "
                    "mirrored on receive. 4 host-memory writes/byte, "
                    "2 syscalls/message. Plain send/recv only."
                ),
            ),
            camera=frame("app-a", "gpu-mem-a", "nic-a"),
            region_ids=socket_a,
            layer_reveal=_USER,
            trace_cursor=0,
            duration_ms=30_000,
            photo_id="connectx3-card",
        ),
        TourStep(
            id="the-kernel-builds-the-connection",
            title="The kernel builds the connection",
            script=L(
                novice=(
                    "Now the route this network card is built for. It "
                    "starts with the kernel, and that is worth noticing: "
                    "the kernel is not removed, it is used differently. "
                    "Each program asks its kernel for a pair of queues it "
                    "will share with the network card, an outbox and an "
                    "inbox, and a third queue where the card will report "
                    "finished work. The kernel creates them. That takes "
                    "four requests on each server, and the counter for "
                    "kernel calls reads eight. No data has moved."
                ),
                standard=(
                    (
                        "RDMA, remote direct memory access, begins in "
                        "the kernel. Each application opens the device "
                        "and asks for a protection domain, a "
                        "completion queue and a queue pair, "
                        + term(
                            "queue pair",
                            "the send and receive queues that are the "
                            "connection",
                        )
                        + ". Every one of those is a kernel call, four "
                        "per server, so the control counter reads 8. "
                        "The RDMA control blocks are lit. The TCP/IP "
                        "stack and host RAM beside them are not."
                    )
                ),
                expert="Open device, PD, CQ, RC QP per host: 8 kernel calls. QP in RESET.",
            ),
            camera=frame("app-a", "rdma-control-a", "nic-a", "app-b", "rdma-control-b", "nic-b"),
            region_ids=[
                "app-a", "app-b", "rdma-control-a", "rdma-control-b",
                "nic-a", "nic-b",
            ],
            layer_reveal=_USER,
            trace_cursor=1,
            duration_ms=28_000,
        ),
        TourStep(
            id="pinning-is-the-price",
            title="Pinning is the price",
            script=L(
                novice=(
                    "This is the honest cost of the whole idea. A "
                    "network card can only reach memory "
                    "directly if that memory is guaranteed to stay where it "
                    "is. So the kernel, working with the graphics chip's "
                    "driver, locks 64 gigabytes of graphics memory in "
                    "place on each server, which is called pinning, and "
                    "gives the card a table of where every piece is. It "
                    "also issues keys that requests must carry. NVIDIA "
                    "calls this locking expensive and says it can take "
                    "milliseconds. The example shows 8 milliseconds, a "
                    "number this twin chose inside that limit, not one "
                    "anybody measured. That is much less than the transfer "
                    "will take. The price is paid another way. Each "
                    "locking is a request to the kernel, so a program "
                    "that locked memory again for every message would put "
                    "the kernel back in the way. And locked memory is "
                    "spoken for: nothing else can use it until it is "
                    "released."
                ),
                standard=(
                    "Registration. On each server the kernel and the GPU "
                    "driver pin a 64 GB region of GPU memory so its pages "
                    "cannot move, the adapter is given a translation table "
                    "for it, and the application gets back a local key and "
                    "a remote key. NVIDIA's name for registering GPU memory "
                    "this way is GPUDirect RDMA. NVIDIA's guide says "
                    "pinning GPU memory is expensive, taking up to "
                    "milliseconds, and tells applications to do it once "
                    "and keep it. That is a bound and not a figure, and "
                    "it comes with no region size. The trace shows 8 "
                    "milliseconds, this twin's choice inside the bound, "
                    "against 640 for the transfer. So the price is not "
                    "time on this trace. It is a kernel call for every "
                    "pin, which would put the kernel back on the path if "
                    "it were paid per message. Pinned memory stays "
                    "unavailable to anything else until it is "
                    "deregistered."
                ),
                expert=(
                    "Reg MR on GPU memory, both hosts: pin, DMA map, "
                    "lkey/rkey. 64 GB pinned each. 8 ms, inside NVIDIA's "
                    "\"up to milliseconds\"; a kernel call per pin."
                ),
            ),
            camera=frame("rdma-control-a", "gpu-mem-a", "nic-a"),
            region_ids=["rdma-control-a", "gpu-mem-a", "nic-a"],
            layer_reveal=_KERNEL,
            trace_cursor=2,
            duration_ms=34_000,
        ),
        TourStep(
            id="ready-to-send",
            title="The last kernel calls",
            script=L(
                novice=(
                    "The two servers now swap a few small facts across the "
                    "link: which queue to send to, and the key for the "
                    "locked memory on the right. Each kernel then moves its "
                    "queue pair through three stages until it is ready to "
                    "send. The kernel-calls counter reaches 16. Remember "
                    "that number. These are the last requests the kernel "
                    "will get until the work is finished."
                ),
                standard=(
                    "The ends exchange queue pair numbers and the receiving "
                    "region's address and remote key, and each kernel walks "
                    "its queue pair from reset through INIT and "
                    "ready-to-receive to ready-to-send. Three calls per "
                    "server bring the control counter to 16, where it stays "
                    "until teardown. The link is lit for the first time, "
                    "carrying only the handshake."
                ),
                expert="CM exchange, QP INIT/RTR/RTS. 16 kernel calls, the last before teardown.",
            ),
            camera=frame("rdma-control-a", "nic-a", "wire", "nic-b", "rdma-control-b"),
            region_ids=[
                "rdma-control-a", "rdma-control-b", "nic-a", "nic-b", "wire",
            ],
            layer_reveal=_KERNEL,
            trace_cursor=3,
            duration_ms=26_000,
            photo_id="connectx7-ports-dgx-spark",
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer (spec 29).
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Setting up took sixteen requests to the kernel, "
                        "the core of the operating system. Now 64 GB is "
                        "about to be sent as a string of messages. With "
                        "ordinary sockets each message needs two trips "
                        "into the kernel. How many do you think each "
                        "message needs here?"
                    ),
                    standard=(
                        "Setup cost sixteen kernel calls. The 64 GB is "
                        "about to move as a series of messages. A socket "
                        "costs two kernel crossings per message. How many "
                        "does each message cost on this route?"
                    ),
                    expert=(
                        "Data phase: kernel crossings per message, "
                        "against two for sockets?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Two, the same as with sockets. What this "
                            "method saves is copying, not trips into the "
                            "kernel"
                        ),
                        standard=(
                            "Two, as with sockets: this route saves "
                            "copies, not kernel crossings"
                        ),
                        expert=(
                            "Two; only the copies go"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "One. The sending program still has to ask "
                            "the kernel to send each message, but the "
                            "receiving side needs nothing"
                        ),
                        standard=(
                            "One: the sender still makes a system call to "
                            "post each message, and the receiver makes "
                            "none"
                        ),
                        expert=(
                            "One, on the send side"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "None. The sending program writes its request "
                            "into a queue in its own memory, and the "
                            "adapter reads it from there and does "
                            "everything else"
                        ),
                        standard=(
                            "Zero: the application posts to a queue "
                            "mapped into its own address space, and the "
                            "adapter does the rest"
                        ),
                        expert=(
                            "Zero; user-space post, adapter transport"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "Program A writes its requests into a queue that "
                        "sits in its own memory, so no trip into the "
                        "kernel is needed. Adapter A reads the data out "
                        "of the GPU's memory over PCIe and sends it, and "
                        "adapter B checks the key and writes the data "
                        "into the GPU's memory on the far side. No kernel "
                        "block and no main memory is on this route. The "
                        "counters for copies into main memory and for "
                        "kernel trips per message both read zero. For the "
                        "socket route on the same map they read four and "
                        "two."
                    ),
                    standard=(
                        "Application A posts RDMA writes to a queue "
                        "mapped into its own address space. Adapter A "
                        "reads the payload from GPU memory over PCIe and "
                        "sends it, and adapter B checks the key and "
                        "writes into GPU memory on the far side. No "
                        "kernel block and no host RAM is on this route. "
                        "hostMemoryCopies and kernelCrossingsPerMessage "
                        "read zero, against four and two for the socket "
                        "path on the same map."
                    ),
                    expert=(
                        "RDMA writes posted to a mapped queue; adapters "
                        "move GPU memory to GPU memory. hostMemoryCopies "
                        "and kernelCrossingsPerMessage zero, against four "
                        "and two for sockets."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The kernel leaves the data path",
            script=L(
                novice=(
                    "Now the data moves, and this is the picture the whole "
                    "tour is for. The program on the left writes a short "
                    "note straight to its network card, with no request to "
                    "the kernel. The card reads the tensor directly out of "
                    "the graphics memory, sends it down the link, and the "
                    "card on the right writes it directly into the other "
                    "graphics memory. The bottom row is lit from end to "
                    "end. The middle row, the kernel and ordinary memory "
                    "on both servers, has faded away, because nothing "
                    "there is being used. Two counters read zero: copies "
                    "through ordinary memory, and kernel requests per "
                    "message. The ordinary route would be reading four and "
                    "two."
                ),
                standard=(
                    "The transfer. Application A posts RDMA writes to a "
                    "queue mapped into its own address space. Adapter A "
                    "reads the payload from GPU memory over PCIe, sends at "
                    "800 Gb/s, and adapter B checks the key and writes into "
                    "GPU memory on the far side. The hardware row is lit "
                    "end to end and the kernel row has peeled away: no "
                    "kernel block and no host RAM is on this route. "
                    "hostMemoryCopies and kernelCrossingsPerMessage read "
                    "zero, computed from the path drawn here, against four "
                    "and two for the socket path on the same map. Half the "
                    "tensor has arrived in 320 milliseconds."
                ),
                expert=(
                    "RDMA WRITE + GPUDirect: GPU memory, PCIe, NIC, link, "
                    "NIC, PCIe, GPU memory. 0 host-memory writes, "
                    "0 syscalls/message; socket path 4 and 2. Kernel dark."
                ),
            ),
            camera=frame("host-ram-a", "gpu-mem-a", "host-ram-b", "gpu-mem-b"),
            region_ids=rdma,
            layer_reveal=_HARDWARE,
            trace_cursor=5,
            duration_ms=40_000,
        ),
        TourStep(
            id="paid-once-used-again",
            title="Paid once, used again",
            script=L(
                novice=(
                    "A second tensor, the same size, in the same locked "
                    "memory. Nothing has to be locked or introduced again. "
                    "The program writes its notes, the cards move the "
                    "data, and it arrives in the same 0.64 seconds. The "
                    "kernel-calls counter has not moved from 16. This is "
                    "why programs lock memory once and keep it: an AI job "
                    "sends data like this again and again for hours, and "
                    "it asks the kernel once."
                ),
                standard=(
                    "A second 64 GB tensor goes over the same registration "
                    "and the same queue pair. It adds exactly its transfer "
                    "time, 640 milliseconds, and no kernel call: the "
                    "control counter is still 16. Communication libraries "
                    "such as MPI and NCCL work this way, registering "
                    "buffers once and keeping connections open for the life "
                    "of a job, which is what turns the setup from a cost "
                    "per transfer into a cost per job. NVIDIA's GPUDirect "
                    "RDMA guide recommends the same thing for GPU memory "
                    "and calls it lazy unpinning."
                ),
                expert="Second tensor on the same MR and QP: +640 ms, 0 new kernel calls.",
            ),
            camera=frame(*rdma),
            region_ids=["app-a", *rdma],
            layer_reveal=_HARDWARE,
            trace_cursor=8,
            duration_ms=28_000,
        ),
        TourStep(
            id="kernel-at-the-edges",
            title="The kernel at the edges",
            script=L(
                novice=(
                    "The work is finished and the kernel comes back to "
                    "tidy up: it closes the queues and unlocks the "
                    "graphics memory so other jobs can use it. Its counter "
                    "ends at 26. That is the shape of the whole story. The "
                    "kernel worked at the start and at the end, and in "
                    "between 128 gigabytes crossed from one graphics chip "
                    "to another without it and without a copy through "
                    "ordinary memory. The price was 26 requests to the "
                    "kernel and memory held in reserve."
                ),
                standard=(
                    "Teardown. The kernel returns to destroy the queue "
                    "pair, deregister and unpin the memory, and close the "
                    "device: 26 kernel calls in all, every one in setup or "
                    "teardown. Between them 128 GB moved from GPU memory "
                    "to GPU memory with no write into host RAM and no "
                    "system call per message. The kernel was moved to the "
                    "edges of the transfer, and the cost was those calls "
                    "before the first byte and memory held pinned."
                ),
                expert="Teardown: 26 kernel calls total, none in the data path. 128 GB, 0 host writes.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_USER,
            trace_cursor=9,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="connectx-8-tour",
        title="One transfer through a ConnectX-8, GPU memory to GPU memory",
        intro=L(
            novice=(
                "A guided walk through one large transfer between two AI "
                "servers, narrated beat by beat: first the ordinary route, "
                "then the route this network card is built for. Sit back "
                "and watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through one RDMA transfer between two GPU "
                "servers, from setup to teardown. Watch it play, or pause "
                "and explore; Resume tour brings the camera back."
            ),
            expert="Narrated RDMA transfer walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=PHOTOS,
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: PathAnatomy) -> TourResponse:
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
