"""Pure transfer engine for the NVIDIA ConnectX-8 SuperNIC twin.

``simulate()`` returns the deterministic trace of one large tensor moving
from the GPU memory of one server to the GPU memory of another through two
ConnectX-8 adapters. Same purity rule as every other twin in this repo: no
FastAPI, no IO, no timers, no randomness — the frontend owns the playback
clock, and each ``TransferState`` is plain data the renderer consumes.

The one idea is **the kernel leaves the data path**. The kernel sets the
connection up (device, protection domain, completion queue, queue pair,
memory registration, queue-pair state) and is then absent while data moves.
Nothing here asserts that in a vacuum:

- ``host_memory_writes(path)`` and ``kernel_crossings_per_message(path)``
  count from a path drawn on the anatomy and the kinds of the regions it
  visits. Run on the RDMA path they give 0 and 0; run on the socket path on
  the same map they give 4 and 2. The trace carries both.
- ``control_calls_through(phase)`` sums a ledger of named control calls, so
  the kernel's real work is counted, and the trace shows it flat from
  ``armed`` through ``reuse``.

The honest cost is setup, and it is a cost in kernel calls and pinned
memory, not in wall-clock time. Registration (pinning 64 GB of GPU memory on
each server and programming the adapter's translation table) is the
operation NVIDIA's GPUDirect RDMA guide calls expensive, "taking up to
milliseconds", and tells applications to do once and cache. The trace gives
it 8 ms: a figure inside that bound, chosen by this twin, not measured.
Setup as a whole is 108 ms against 640 ms on the wire, so it is not the
longest stage (the ``reuse`` step, one whole tensor in one step, is). The
``reuse`` step shows why caching matters all the same: a second tensor that
makes no kernel call.

The 800 Gb/s link rate is NVIDIA's published figure. The tensor size, the
message size, every millisecond and the host copy rate behind the socket
timing are illustrative, and the copy and system-call counts are this twin's
simple path model of plain ``send``/``recv``, not a measurement.
"""

from __future__ import annotations

from .anatomy import ANATOMY, LINK_GBPS, RDMA_PATH, SOCKET_PATH
from .leveling import L
from .models import DataPath, PathModel, TransferState

# --- the path model ----------------------------------------------------------

_KIND = {r.id: r.kind for r in ANATOMY.regions}

#: Region kinds that are host memory: system RAM, and the kernel network
#: stack, whose socket buffers live in system RAM.
HOST_MEMORY_KINDS = frozenset({"hostmemory", "kernelstack"})
#: Region kinds a payload can only pass through by way of a system call.
SYSCALL_KINDS = frozenset({"kernelstack"})


def host_memory_writes(path: DataPath) -> int:
    """Times each payload byte is written into host RAM along ``path``: one
    per visit to a host-memory region (a user buffer or a socket buffer)."""
    return sum(1 for rid in path.region_ids if _KIND[rid] in HOST_MEMORY_KINDS)


def kernel_crossings_per_message(path: DataPath) -> int:
    """System calls the applications make per message along ``path``: one
    per visit to a kernel network stack (send on one server, recv on the
    other). A floor: a real socket also takes interrupts and often several
    calls per message."""
    return sum(1 for rid in path.region_ids if _KIND[rid] in SYSCALL_KINDS)


RDMA_HOST_WRITES = host_memory_writes(RDMA_PATH)          # 0
RDMA_CROSSINGS = kernel_crossings_per_message(RDMA_PATH)  # 0
SOCKET_HOST_WRITES = host_memory_writes(SOCKET_PATH)          # 4
SOCKET_CROSSINGS = kernel_crossings_per_message(SOCKET_PATH)  # 2

# --- the control ledger ------------------------------------------------------

#: The verbs control calls each server makes, by phase. Each goes through
#: the kernel (resource management is the kernel's job; see the kernel's
#: user-verbs documentation, and rdma-core's libibverbs, where each of these
#: is one write() or ioctl() on the uverbs device). The names are the
#: standard verbs. The ledger counts these verbs calls and nothing else: the
#: exchange of queue pair numbers, addresses and keys between the servers
#: (the RDMA connection manager, or a small socket) makes kernel calls of its
#: own, which vary with the method and are not counted.
CONTROL_CALLS: dict[str, tuple[str, ...]] = {
    "open": (
        "open the RDMA device",
        "allocate a protection domain",
        "create a completion queue",
        "create a queue pair",
    ),
    "register": ("register the memory region",),
    "connect": (
        "modify queue pair to INIT",
        "modify queue pair to ready-to-receive",
        "modify queue pair to ready-to-send",
    ),
    "teardown": (
        "destroy the queue pair",
        "destroy the completion queue",
        "deregister the memory region",
        "deallocate the protection domain",
        "close the device",
    ),
}
CONTROL_PHASES = tuple(CONTROL_CALLS)
SERVERS = 2

PHASE_ORDER = (
    "idle", "open", "register", "connect", "armed", "transfer", "complete",
    "reuse", "teardown",
)
#: Phases in which payload moves or its completion is read.
DATA_PHASES = frozenset({"transfer", "complete", "reuse"})


def control_calls_through(phase: str) -> int:
    """Control-path kernel calls made, on both servers, by the end of ``phase``."""
    upto = PHASE_ORDER.index(phase)
    return SERVERS * sum(
        len(calls)
        for name, calls in CONTROL_CALLS.items()
        if PHASE_ORDER.index(name) <= upto
    )


# --- the payload -------------------------------------------------------------

TENSOR_GB = 64    # illustrative: one large tensor or checkpoint shard
MESSAGE_GB = 1    # illustrative: the application sends it as 1 GB RDMA writes
MESSAGES_PER_TENSOR = TENSOR_GB // MESSAGE_GB

# Illustrative durations, milliseconds.
OPEN_MS = 40
#: Pin the region on each server and program the translation tables. NVIDIA's
#: GPUDirect RDMA guide (section 3.1, read 2026-12-05) gives a bound and no
#: figure: "Pinning GPU device memory in BAR is an expensive operation, taking
#: up to milliseconds", with no region size. 8 is the twin's choice inside
#: that bound: the upper end of single-digit milliseconds, because the guide
#: says "milliseconds" and not "tens of milliseconds". It is not a
#: measurement. Until 2026-12-05 this was 1,500, three orders above the bound.
REGISTER_MS = 8
CONNECT_MS = 60
TEARDOWN_MS = 300
SETUP_MS = OPEN_MS + REGISTER_MS + CONNECT_MS  # 108

#: Illustrative: what one stream of host memory copies sustains, GB/s. It is
#: what bounds the socket path, far below the link.
HOST_COPY_GB_PER_S = 10


def transfer_ms(gigabytes: int) -> int:
    """Milliseconds to move ``gigabytes`` of payload at the link rate. Exact
    integer arithmetic; headers and acknowledgements are ignored."""
    return gigabytes * 8 * 1000 // LINK_GBPS


def socket_transfer_ms(gigabytes: int) -> int:
    """The same payload through the socket path: a pipeline of copies moves
    at its slowest stage, the host copy rate or the link."""
    rate_gb_per_s = min(HOST_COPY_GB_PER_S, LINK_GBPS // 8)
    return gigabytes * 1000 // rate_gb_per_s


ARITHMETIC = PathModel(
    tensor_gb=TENSOR_GB,
    message_gb=MESSAGE_GB,
    link_gbps=LINK_GBPS,
    rdma_host_memory_copies=RDMA_HOST_WRITES,
    rdma_kernel_crossings_per_message=RDMA_CROSSINGS,
    socket_host_memory_copies=SOCKET_HOST_WRITES,
    socket_kernel_crossings_per_message=SOCKET_CROSSINGS,
    setup_ms=SETUP_MS,
    transfer_ms=transfer_ms(TENSOR_GB),
    socket_transfer_ms=socket_transfer_ms(TENSOR_GB),
)

# --- regions lit -------------------------------------------------------------

_APPS = ["app-a", "app-b"]
_CONTROL = ["rdma-control-a", "rdma-control-b"]
_NICS = ["nic-a", "nic-b"]
_GPU_MEMS = ["gpu-mem-a", "gpu-mem-b"]
# Moving data lights the sending application (it posts the requests) and the
# whole RDMA path. With RDMA writes the receiving application does nothing.
_MOVING = ["app-a", *RDMA_PATH.region_ids]


def _state(
    step: int,
    phase: str,
    *,
    label: str,
    description: str,
    active: list[str],
    pinned_gb: int,
    qp: str,
    messages: int,
    link_gbps: int,
    elapsed_ms: int,
    cycle_cost: int = 1,
) -> TransferState:
    """Build one state. Every counter that can be derived is derived here,
    so a step cannot disagree with the path model or the ledgers."""
    moving = phase in DATA_PHASES
    return TransferState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        host_memory_copies=RDMA_HOST_WRITES,
        kernel_crossings_per_message=RDMA_CROSSINGS,
        control_path_kernel_calls=control_calls_through(phase),
        pinned_gb=pinned_gb,
        queue_pair_state=qp,
        messages_completed=messages,
        payload_delivered_gb=messages * MESSAGE_GB,
        link_gbps=link_gbps,
        cf_host_memory_copies=SOCKET_HOST_WRITES if moving else 0,
        cf_kernel_crossings_per_message=SOCKET_CROSSINGS if moving else 0,
        cf_host_bytes_written_gb=SOCKET_HOST_WRITES * messages * MESSAGE_GB,
        cf_kernel_crossings=SOCKET_CROSSINGS * messages,
        elapsed_ms=elapsed_ms,
        cycle_cost=cycle_cost,
    )


def simulate() -> list[TransferState]:
    """Idle to torn down, one tensor and then a second, as pure data."""
    half = MESSAGES_PER_TENSOR // 2
    t_open = OPEN_MS
    t_register = t_open + REGISTER_MS
    t_connect = t_register + CONNECT_MS
    t_armed = t_connect + 1
    t_half = t_armed + transfer_ms(half * MESSAGE_GB)
    t_done = t_armed + transfer_ms(TENSOR_GB)
    t_complete = t_done + 1
    t_reuse = t_complete + transfer_ms(TENSOR_GB)
    t_teardown = t_reuse + TEARDOWN_MS

    return [
        _state(
            0,
            "idle",
            label="Two servers, one tensor, nothing set up",
            description=L(
                novice=(
                    "Two AI servers sit some distance apart in a data "
                    "center, joined by a very fast network link. In the "
                    "memory of the graphics chip (GPU) on the left server "
                    "is a 64 gigabyte block of numbers, a tensor, that the "
                    "right server needs. Each server has a ConnectX-8 "
                    "network card. Nothing has been arranged yet. Every "
                    "counter reads zero, and two of them are going to stay "
                    "at zero for the whole story: how many times the data "
                    "gets copied through ordinary memory, and how many "
                    "times per message the program has to call on the "
                    "operating system."
                ),
                plain=(
                    "Two GPU servers, each with a ConnectX-8, joined by an "
                    "800 Gb/s link. Server A holds a 64 GB tensor "
                    "(illustrative) in GPU memory, and server B needs it in "
                    "its own GPU memory. Nothing is set up: no memory is "
                    "registered and there is no connection. All counters "
                    "read zero. Host-memory copies and system calls per "
                    "message will still read zero when the data has moved."
                ),
                standard=(
                    "Two GPU servers, each with a ConnectX-8 SuperNIC, "
                    "joined by one 800 Gb/s link. A 64 GB tensor "
                    "(illustrative: a checkpoint shard, a block of "
                    "activations) sits in GPU memory on server A and is "
                    "wanted in GPU memory on server B. Nothing is "
                    "registered and no queue pair exists. Every counter "
                    "reads zero. Two of them, hostMemoryCopies and "
                    "kernelCrossingsPerMessage, are computed from the route "
                    "drawn along the bottom row of the map, and that route "
                    "never visits host RAM or the kernel, so they will "
                    "read zero on every step."
                ),
                technical=(
                    "Two hosts, ConnectX-8 each, one 800 Gb/s link. 64 GB "
                    "tensor in GPU memory on A, destined for GPU memory on "
                    "B. No PD, CQ, QP or MR. Counters zero; "
                    "hostMemoryCopies and kernelCrossingsPerMessage are "
                    "functions of the RDMA path on the map and are 0 by "
                    "construction."
                ),
                expert="Idle. 64 GB in GPU A, wanted in GPU B. No verbs objects.",
            ),
            active=[],
            pinned_gb=0,
            qp="none",
            messages=0,
            link_gbps=0,
            elapsed_ms=0,
        ),
        _state(
            1,
            "open",
            label=L(
                standard="Open — the kernel creates the queue pair and its completion queue",
                novice="Opening — the operating system creates the mailboxes",
            ),
            description=L(
                novice=(
                    "The program on each server asks the operating system's "
                    "core, the kernel, for permission to use the network "
                    "card directly. The kernel creates a few things for it. "
                    "The most important are a pair of queues, like an "
                    "outbox and an inbox, that the program and the card "
                    "will share, and a third queue where the card will "
                    "leave notes saying which jobs are finished. This is "
                    "the kernel doing real work, and the counter for kernel "
                    "calls goes up: four on each server, eight in all. No "
                    "data has moved."
                ),
                plain=(
                    "Each application opens the RDMA device and asks the "
                    "kernel for four objects: a protection domain (a "
                    "container that says which memory and which connections "
                    "belong together), a completion queue (where the "
                    "adapter reports finished work), and a queue pair (a "
                    "send queue and a receive queue, the connection "
                    "itself). Each request is a kernel call. The control "
                    "counter reads 8: four per server. The queue pair "
                    "exists but is in its reset state and cannot carry "
                    "anything."
                ),
                standard=(
                    "Each application opens the RDMA device and creates its "
                    "verbs objects, and every one of these calls goes "
                    "through the kernel, because creating resources on a "
                    "shared device is exactly what a kernel is for. A "
                    "protection domain groups the memory and connections "
                    "that may be used together. A completion queue is "
                    "where the adapter will report finished work. A queue "
                    "pair, a send queue and a receive queue, is the "
                    "connection. controlPathKernelCalls reads 8: four on "
                    "each server. The queue pair is in RESET. The RDMA "
                    "control blocks are lit and the adapters with them; the "
                    "TCP/IP stack and host RAM are not, and will not be."
                ),
                technical=(
                    "Per host: open device, alloc PD, create CQ, create QP "
                    "(reliable connected). Four uverbs calls each, "
                    "controlPathKernelCalls = 8. QP state RESET. Queue "
                    "memory and the doorbell page will be mapped into the "
                    "process; nothing is registered yet."
                ),
                expert="Open device, PD, CQ, RC QP per host. 8 kernel calls. QP RESET.",
            ),
            active=[*_APPS, *_CONTROL, *_NICS],
            pinned_gb=0,
            qp="reset",
            messages=0,
            link_gbps=0,
            elapsed_ms=t_open,
        ),
        _state(
            2,
            "register",
            label=L(
                standard="Register — 64 GB of GPU memory pinned on each server",
                novice="Registering — the memory is locked in place on both servers",
            ),
            description=L(
                novice=(
                    "This is the price of everything that follows. A "
                    "network card can only reach memory "
                    "directly if that memory stays exactly where it is. So "
                    "on each server the kernel, working with the GPU's "
                    "driver, locks 64 gigabytes of the GPU's memory in "
                    "place (this is called pinning), then gives the card a "
                    "table saying where every piece of it lives. It also "
                    "issues keys: numbers that prove a request is allowed "
                    "to touch this memory. NVIDIA calls this locking "
                    "expensive and says it can take milliseconds. That is "
                    "a long time for a single request, though short beside "
                    "the 0.64 seconds the data will need. The 8 "
                    "milliseconds shown here is this twin's own choice "
                    "inside NVIDIA's limit, not a measurement. The real "
                    "price is different: a request to the kernel each "
                    "time, and while the memory is locked nothing else "
                    "can use it. So programs lock memory once and keep it."
                ),
                plain=(
                    "Each server registers the 64 GB region of GPU memory "
                    "with its adapter. The kernel and the GPU driver pin "
                    "the pages so their addresses cannot change, the "
                    "adapter is given a translation table for them, and the "
                    "application gets back two keys, a local one and a "
                    "remote one that the other side must present. NVIDIA "
                    "calls pinning GPU memory expensive, \"taking up to "
                    "milliseconds\", and says to do it once and keep it. "
                    "That is a bound, not a figure, and NVIDIA gives no "
                    "region size. The 8 ms here is the twin's choice "
                    "inside the bound, far shorter than the transfer. "
                    "Pinned memory is also reserved memory: it cannot be "
                    "paged or reused until it is deregistered."
                ),
                standard=(
                    "Each server registers a 64 GB region of GPU memory. "
                    "The kernel's RDMA subsystem, with the GPU driver "
                    "(through the kernel's dma-buf interface, which NVIDIA "
                    "recommends, or the older nvidia-peermem module), pins "
                    "the pages and hands the adapter their bus addresses; "
                    "the adapter builds a translation table; the "
                    "application receives a local key and a remote key "
                    "(lkey and rkey). This is the honest cost of the whole "
                    "arrangement, and it is a cost per call, not per byte. "
                    "NVIDIA's GPUDirect RDMA guide says pinning GPU memory "
                    "is expensive, \"taking up to milliseconds\", and for "
                    "that reason recommends keeping memory pinned between "
                    "transfers. That is a bound, not a figure, and it "
                    "comes with no region size. The trace uses 8 ms, the "
                    "twin's own choice inside the bound and not a "
                    "measurement, against 640 ms for the transfer it "
                    "enables. An application that pinned and unpinned "
                    "around every message would pay it every time, in the "
                    "kernel; one that pins once pays it once. Pinned "
                    "memory is unavailable to anything else until "
                    "released. For host memory the kernel counts pinned "
                    "pages against the process's locked-memory limit; GPU "
                    "memory is limited instead by how much of it the GPU "
                    "can expose over PCIe (its BAR size, which NVIDIA says "
                    "differs from GPU to GPU), and the twin assumes 64 GB "
                    "fits. pinnedGb goes from 0 to 64 on each server. Two "
                    "more kernel calls: 10."
                ),
                technical=(
                    "Register MR over GPU memory on both hosts (GPUDirect "
                    "RDMA; dma-buf or nvidia-peermem): pin, map for DMA, "
                    "program the adapter's translation table, return "
                    "lkey/rkey. pinnedGb 0 to 64 per host; "
                    "controlPathKernelCalls = 10. 8 ms, the twin's value "
                    "inside NVIDIA's bound (\"up to milliseconds\" per "
                    "pin, no size given), against the 640 ms transfer. "
                    "Pinning is bounded by the GPU's "
                    "BAR size (64 GB assumed to fit). RLIMIT_MEMLOCK "
                    "accounting applies to host pages pinned with "
                    "get_user_pages, not to the dma-buf path. Pinned "
                    "memory stays unavailable until deregistration."
                ),
                expert=(
                    "Reg MR on GPU memory both sides: pin, DMA map, "
                    "lkey/rkey. 64 GB pinned each. 8 ms, inside NVIDIA's "
                    "\"up to milliseconds\"."
                ),
            ),
            active=[*_APPS, *_CONTROL, *_NICS, *_GPU_MEMS],
            pinned_gb=TENSOR_GB,
            qp="reset",
            messages=0,
            link_gbps=0,
            elapsed_ms=t_register,
        ),
        _state(
            3,
            "connect",
            label=L(
                standard="Connect — the queue pair is walked to ready-to-send",
                novice="Connecting — the two servers exchange addresses and keys",
            ),
            description=L(
                novice=(
                    "Now the two servers introduce themselves. They swap a "
                    "few small facts across the link: which queue to send "
                    "to, and the key for the locked memory on the receiving "
                    "side. Then each kernel moves its queue pair through "
                    "three stages, from just created, to able to receive, "
                    "to able to send. These are the last things the kernel "
                    "is asked to do before the data moves. The link lights "
                    "up for the first time, but only for these few small "
                    "messages."
                ),
                plain=(
                    "The two ends exchange what they need to address each "
                    "other: queue pair numbers and, for the receiving "
                    "side's memory, its address and remote key. Each kernel "
                    "then moves its queue pair through three states: INIT, "
                    "ready-to-receive, ready-to-send. That is three more "
                    "kernel calls per server, bringing the control counter "
                    "to 16. The link carries a handful of small setup "
                    "packets. The connection is now usable."
                ),
                standard=(
                    "The ends exchange queue pair numbers, and server B "
                    "tells server A the address and rkey of its registered "
                    "region, through the RDMA connection manager or a "
                    "small socket. Each kernel then walks its queue pair "
                    "through the three transitions the specification "
                    "requires, RESET to INIT to ready-to-receive (RTR) to "
                    "ready-to-send (RTS). Three calls per server: "
                    "controlPathKernelCalls reads 16, and it will read 16 "
                    "until teardown. The counter counts the verbs calls "
                    "only. The exchange itself also enters the kernel, a "
                    "handful of times that depends on how it is done, and "
                    "those calls are not in the count. The link is lit for the first time, "
                    "carrying only the handshake. Note what the rkey is: "
                    "permission for the far adapter to write this memory "
                    "without asking the receiving host's software again."
                ),
                technical=(
                    "Exchange QPN, remote address and rkey out of band "
                    "(rdma_cm or a socket; its own kernel calls are not "
                    "in the ledger); modify QP INIT, RTR, RTS on each "
                    "host. controlPathKernelCalls = 16 verbs calls, final "
                    "until teardown. "
                    "Link carries CM traffic only. The rkey delegates "
                    "remote write access to the MR, enforced by the "
                    "receiving adapter."
                ),
                expert="CM exchange (QPN, addr, rkey); QP INIT/RTR/RTS. 16 kernel calls, last before teardown.",
            ),
            active=[*_APPS, *_CONTROL, *_NICS, "wire"],
            pinned_gb=TENSOR_GB,
            qp="rts",
            messages=0,
            link_gbps=0,
            elapsed_ms=t_connect,
            cycle_cost=2,
        ),
        _state(
            4,
            "armed",
            label="Armed — the kernel has made its last call",
            description=L(
                novice=(
                    "Everything is ready and nothing has been sent. Look at "
                    "what is lit: the two programs and the two network "
                    "cards. The kernel's blocks in the middle row have gone "
                    "dark. During the setup the kernel gave each program a "
                    "direct window onto its card: the outbox, the inbox "
                    "and the finished-jobs queue are all memory the program "
                    "can read and write by itself. From here on the program "
                    "does not need to ask the kernel for anything, and the "
                    "kernel-calls counter stops at 16."
                ),
                plain=(
                    "Setup is finished. The send queue, the receive queue, "
                    "the completion queue and a small doorbell register on "
                    "the adapter are all mapped into each application's "
                    "own address space, so the application can post work "
                    "and read results without a system call. The kernel's "
                    "blocks are dark. The control counter is 16 and will "
                    "not change while data moves."
                ),
                standard=(
                    "Setup is done and the kernel's blocks go dark. What "
                    "it leaves behind is a set of mappings: the queue "
                    "pair's send and receive queues, the completion queue, "
                    "and the adapter's doorbell register are all mapped "
                    "into the application's address space. Posting a work "
                    "request is now a write to memory followed by a write "
                    "to the doorbell; reading a completion is a read from "
                    "memory. The kernel's documentation puts it plainly: "
                    "fast-path operations are typically performed with no "
                    "system call or context switch into the kernel. "
                    "controlPathKernelCalls is 16 and stays 16 through the "
                    "next four steps."
                ),
                technical=(
                    "QP RTS. SQ, RQ, CQ buffers and the doorbell page are "
                    "mmapped into the process. Post = queue write + "
                    "doorbell write; poll = CQ read. No uverbs call on the "
                    "fast path. controlPathKernelCalls frozen at 16."
                ),
                expert="RTS. Queues and doorbell user-mapped. Kernel calls frozen at 16.",
            ),
            active=[*_APPS, *_NICS],
            pinned_gb=TENSOR_GB,
            qp="rts",
            messages=0,
            link_gbps=0,
            elapsed_ms=t_armed,
        ),
        _state(
            5,
            "transfer",
            label="Transfer — GPU memory to GPU memory, the kernel dark",
            description=L(
                novice=(
                    "The data moves. The program on the left writes a short "
                    "note into its outbox: send this piece of locked memory "
                    "to that address on the other side. The network card "
                    "picks up the note, reads the data straight out of the "
                    "GPU's memory, and sends it down the link. The card on "
                    "the right checks the key and writes the data straight "
                    "into the other GPU's memory. Look at the map: the "
                    "whole bottom row is lit, from one GPU's memory to the "
                    "other's, and the middle row, the kernel and ordinary "
                    "memory, is dark on both servers. Half the tensor has "
                    "arrived. The two zero counters are still zero. The "
                    "program on the right is doing nothing at all, and its "
                    "memory is filling anyway."
                ),
                plain=(
                    "Application A posts RDMA write requests, each naming "
                    "1 GB of its registered GPU memory and the remote "
                    "address and key on server B. Adapter A reads that "
                    "memory over PCIe, sends it at 800 Gb/s, and adapter B "
                    "writes it into server B's GPU memory after checking "
                    "the key. 32 of 64 GB have arrived after 320 ms. No "
                    "byte was written into host RAM and no system call was "
                    "made: both hero counters read zero. The socket "
                    "counters show what the plain path would have cost so "
                    "far: 128 GB written into host memory and 64 system "
                    "calls."
                ),
                standard=(
                    "Application A posts RDMA writes: each work request "
                    "names 1 GB of its registered GPU memory, and server "
                    "B's address and rkey. Adapter A fetches the payload "
                    "from GPU memory by DMA over PCIe (GPUDirect RDMA), "
                    "runs the reliable transport in hardware, and sends at "
                    "800 Gb/s; adapter B validates the rkey and bounds and "
                    "writes the payload into server B's GPU memory. The "
                    "bottom row of the map is lit end to end and every "
                    "kernel block is dark. 32 of 64 GB have arrived in "
                    "320 ms, which is the arithmetic of 800 Gb/s. "
                    "hostMemoryCopies and kernelCrossingsPerMessage read "
                    "zero because the route never leaves that row. The "
                    "socket route on the same map visits host RAM or a "
                    "socket buffer four times and a kernel stack twice, so "
                    "its counters read 4 and 2 per message, 128 GB written "
                    "into host memory and 64 system calls so far. "
                    "Application B is idle: an RDMA write does not involve "
                    "the receiving host's software."
                ),
                technical=(
                    "32 × 1 GB RDMA WRITE posted from user space; adapter A "
                    "DMA-reads GPU memory, RC transport in hardware, "
                    "adapter B checks rkey and bounds and DMA-writes GPU "
                    "memory. 32/64 GB in 320 ms at 800 Gb/s (headers "
                    "ignored). hostMemoryCopies = 0, "
                    "kernelCrossingsPerMessage = 0, controlPathKernelCalls "
                    "still 16. Socket path so far: 4 × 32 = 128 GB of "
                    "host-memory writes, 2 × 32 = 64 syscalls. Receiver "
                    "CPU uninvolved."
                ),
                expert=(
                    "32/64 GB by RDMA WRITE + GPUDirect at 800 Gb/s, "
                    "320 ms. 0 host writes, 0 syscalls; socket path 128 GB "
                    "and 64."
                ),
            ),
            active=list(_MOVING),
            pinned_gb=TENSOR_GB,
            qp="rts",
            messages=half,
            link_gbps=LINK_GBPS,
            elapsed_ms=t_half,
            cycle_cost=2,
        ),
        _state(
            6,
            "transfer",
            label="All 64 GB delivered — the socket path would have copied 256",
            description=L(
                novice=(
                    "The whole tensor has arrived: 64 gigabytes in 0.64 "
                    "seconds, which is simply how fast an 800 gigabit link "
                    "is. Now compare. Had the program used the ordinary "
                    "way of sending, each gigabyte would have been copied "
                    "out of the GPU into ordinary memory, copied again by "
                    "the kernel, sent, and then copied twice more on the "
                    "other side. That is four trips through ordinary "
                    "memory for every byte, 256 gigabytes of copying to "
                    "deliver 64, and the copying would have set the pace: "
                    "about 6.4 seconds in this example and not 0.64. Be "
                    "fair to the ordinary way, though. It would not have "
                    "needed the tenth of a second of setup. For one "
                    "small message it would have won."
                ),
                plain=(
                    "All 64 messages are complete and 64 GB sits in server "
                    "B's GPU memory, 640 ms after the first byte. The "
                    "socket counterfactual for the same payload: 4 writes "
                    "into host memory per byte, so 256 GB of copying, and "
                    "128 system calls. A copy pipeline runs at its slowest "
                    "copy, an illustrative 10 GB/s, so the socket path "
                    "would have taken about 6.4 seconds. RDMA's own bill "
                    "is the 108 ms of setup before the first byte. "
                    "For this tensor that is a good trade, and for a single "
                    "small message it would not be."
                ),
                standard=(
                    "64 of 64 messages complete: 64 GB delivered in 640 ms "
                    "of transfer. The counterfactual ledgers have run "
                    "beside it. Over a plain socket each byte is written "
                    "into host memory four times (GPU to a host buffer, "
                    "host buffer to a socket buffer, the far adapter into "
                    "a kernel buffer, kernel buffer to a host buffer) "
                    "before the final copy into the far GPU: 256 GB of "
                    "writes to deliver 64, and 128 system calls. A chain "
                    "of copies runs at its slowest link, an illustrative "
                    "10 GB/s for one stream of host copies, so about "
                    "6.4 seconds, with the 800 Gb/s link mostly idle. The "
                    "comparison has an honest other side: RDMA spent "
                    "108 ms on setup first, so for this single tensor "
                    "the total is 0.75 seconds against 6.4, and for a "
                    "payload of about a gigabyte or less the socket would "
                    "have finished first."
                ),
                technical=(
                    "64/64 messages, 64 GB, 640 ms on the wire. Socket "
                    "path model: 4 host-memory writes/byte = 256 GB, "
                    "2 syscalls/message = 128, bounded by "
                    "min(host copy rate, link) = 10 GB/s illustrative, "
                    "6,400 ms. RDMA total including 108 ms setup: "
                    "749 ms. Setup dominates below about 1.2 GB; the "
                    "path model ignores MSG_ZEROCOPY-style options."
                ),
                expert=(
                    "64 GB in 640 ms. Socket model: 256 GB host writes, "
                    "128 syscalls, 6.4 s. RDMA incl. setup 0.75 s."
                ),
            ),
            active=list(_MOVING),
            pinned_gb=TENSOR_GB,
            qp="rts",
            messages=MESSAGES_PER_TENSOR,
            link_gbps=LINK_GBPS,
            elapsed_ms=t_done,
            cycle_cost=2,
        ),
        _state(
            7,
            "complete",
            label="Complete — the completion queue is read from user space",
            description=L(
                novice=(
                    "How does the program know the job is done? The "
                    "network card has been leaving a note in the "
                    "finished-jobs queue for every message. The program "
                    "reads those notes itself, straight from memory it "
                    "shares with the card, again without asking the "
                    "kernel. It then sends one tiny message to tell the "
                    "program on the right that its data is there. The "
                    "tensor is in the right-hand GPU's memory, ready to "
                    "use, and it got there without touching ordinary "
                    "memory on either machine."
                ),
                plain=(
                    "Adapter A has placed one completion entry per message "
                    "in the completion queue. Application A polls that "
                    "queue, which is a read of mapped memory with no "
                    "system call, and sees 64 successes. It sends one "
                    "small message so application B knows the tensor has "
                    "landed; that goes over the same queue pair. The "
                    "kernel has still not been called since the "
                    "connection was made."
                ),
                standard=(
                    "Each completed write left an entry in adapter A's "
                    "completion queue. Application A polls the queue from "
                    "user space, a read of mapped memory, and finds 64 "
                    "successful completions. It then sends one small "
                    "message over the same queue pair to tell application "
                    "B that the tensor is in place, since an RDMA write "
                    "alone does not notify the receiver. Nothing here "
                    "entered the kernel. The honest footnote is that "
                    "polling keeps a processor core busy; an application "
                    "that would sooner sleep can ask for a completion "
                    "event, and that wait is a system call. The twin "
                    "models polling."
                ),
                technical=(
                    "64 CQEs polled in user space, all success. One small "
                    "SEND notifies B (RDMA WRITE generates no receive "
                    "completion). No uverbs call. Busy polling costs a "
                    "core; event-driven completion (a blocking wait on "
                    "the completion channel) would add a syscall and is "
                    "not modelled."
                ),
                expert="64 CQEs polled user-side; one SEND to notify B. No kernel entry.",
            ),
            active=[*_APPS, *_NICS, "wire", "gpu-mem-b"],
            pinned_gb=TENSOR_GB,
            qp="rts",
            messages=MESSAGES_PER_TENSOR,
            link_gbps=0,
            elapsed_ms=t_complete,
        ),
        _state(
            8,
            "reuse",
            label="A second tensor — same registration, no setup at all",
            description=L(
                novice=(
                    "A second 64 gigabyte tensor is ready in the same "
                    "locked memory, and this is why programs keep memory "
                    "locked. Nothing needs to be locked, listed or "
                    "introduced again. The program writes its notes, the "
                    "cards move the data, and 0.64 seconds later it has "
                    "arrived. The kernel-calls counter has not moved from "
                    "16. Real AI jobs send data like this over and over "
                    "for hours, so the setup is paid once and used "
                    "thousands of times."
                ),
                plain=(
                    "A second tensor has been written into the same "
                    "registered region on server A. Sending it needs no "
                    "new registration and no new connection: 64 more "
                    "writes, 640 ms, 128 GB delivered in total. The "
                    "control counter is still 16. This is how RDMA is "
                    "used in practice: communication libraries register "
                    "buffers once, keep the connections open, and reuse "
                    "both for the life of the job."
                ),
                standard=(
                    "A second 64 GB tensor occupies the same registered "
                    "region and goes over the same queue pair. It costs "
                    "640 ms and nothing else: controlPathKernelCalls is "
                    "still 16, and the time added by this step is exactly "
                    "the transfer time. NVIDIA's guide calls this lazy "
                    "unpinning, keeping memory pinned after a transfer "
                    "because the same region is likely to be used again, "
                    "and it is how the "
                    "libraries above the adapter behave. MPI and NCCL (the "
                    "message-passing and GPU collective libraries) "
                    "register buffers once, cache the registrations and "
                    "keep connections open for the life of a job. The "
                    "socket ledgers keep running for comparison: 512 GB "
                    "written into host memory and 256 system calls for "
                    "the same 128 GB."
                ),
                technical=(
                    "Second 64 GB over the same MR and QP: 64 more "
                    "writes, +640 ms exactly, 128 messages and 128 GB "
                    "total. controlPathKernelCalls unchanged at 16. "
                    "Registration caching in MPI/NCCL is this step. Socket "
                    "model to date: 512 GB of host-memory writes, 256 "
                    "syscalls."
                ),
                expert="Second tensor on the same MR/QP: +640 ms, 0 new kernel calls. 128 GB total.",
            ),
            active=list(_MOVING),
            pinned_gb=TENSOR_GB,
            qp="rts",
            messages=2 * MESSAGES_PER_TENSOR,
            link_gbps=LINK_GBPS,
            elapsed_ms=t_reuse,
            cycle_cost=3,
        ),
        _state(
            9,
            "teardown",
            label="Teardown — the kernel returns to unpin and free",
            description=L(
                novice=(
                    "The job is over, and the kernel comes back to tidy "
                    "up. On each server it closes the queues, unlocks the "
                    "GPU memory so other work can use it again, and takes "
                    "back the keys. The kernel's blocks light up again and "
                    "its counter climbs to 26. That is the whole shape of "
                    "the story: the kernel at the beginning and at the "
                    "end, and not in the middle. 128 gigabytes crossed "
                    "between two GPUs while it was away, with no copies "
                    "through ordinary memory."
                ),
                plain=(
                    "Each application destroys its queue pair and "
                    "completion queue, deregisters the memory region, "
                    "which unpins the 64 GB so it can be used for other "
                    "things, and releases the protection domain and the "
                    "device. Five kernel calls per server bring the "
                    "control counter to 26. The kernel worked at both ends "
                    "of the trace and not while data moved; 128 GB crossed "
                    "in between with zero host-memory copies."
                ),
                standard=(
                    "The kernel returns. Each application destroys the "
                    "queue pair and the completion queue, deregisters the "
                    "memory region (the adapter's translation table is "
                    "dropped and the GPU pages are unpinned, so pinnedGb "
                    "returns to 0), deallocates the protection domain and "
                    "closes the device. Five calls per server: "
                    "controlPathKernelCalls ends at 26, and every one of "
                    "the 26 was made in setup or teardown. Between them "
                    "128 GB moved from GPU memory to GPU memory with "
                    "hostMemoryCopies and kernelCrossingsPerMessage at "
                    "zero on every step. The kernel did not disappear. It "
                    "moved to the edges of the transfer, where its cost "
                    "is paid once."
                ),
                technical=(
                    "Destroy QP and CQ, deregister MR (unpin, drop "
                    "translation entries), dealloc PD, close device: 5 "
                    "calls per host, controlPathKernelCalls = 26, all in "
                    "open/register/connect/teardown. pinnedGb back to 0, "
                    "QP gone. 128 GB delivered with 0 host-memory writes "
                    "and 0 per-message syscalls."
                ),
                expert="Destroy QP/CQ, dereg MR, dealloc PD, close. 26 kernel calls total, none in the data path.",
            ),
            active=[*_APPS, *_CONTROL, *_NICS, *_GPU_MEMS],
            pinned_gb=0,
            qp="none",
            messages=2 * MESSAGES_PER_TENSOR,
            link_gbps=0,
            elapsed_ms=t_teardown,
            cycle_cost=2,
        ),
    ]
