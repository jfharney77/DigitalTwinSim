"""Failure scenario: the memory registration is refused.

A second pure trace over the same map as ``engine.simulate()``. The two
applications open the device as before, ask the kernel to pin and register
64 GB of GPU memory, and are told no. No queue pair is connected, no byte
moves, and nothing quietly takes the socket path instead: the application
gets an error and frees what it opened.

Same purity rule as the engine (AST-checked in ``tests/test_scenarios.py``):
no FastAPI, no IO, no timers, no randomness.

What is sourced and what is not. NVIDIA's GPUDirect RDMA guide says the
amount of GPU memory that can be pinned is limited by the GPU's BAR size,
and the libibverbs manual pages say a failed registration returns NULL
with ``errno`` set, so the caller learns of it at the call. Both are
already cited by this twin. The specification this scenario was first
written to (a refusal by the process's locked-memory limit) was changed:
this twin's own verification found that the kernel charges that limit for
host pages (``umem.c``) and not for dma-buf GPU memory (``umem_dmabuf.c``),
so the refusal here is the BAR limit instead. The 32 GB pinnable figure,
every millisecond, and what the application does next (it stops and
reports; it does not fall back) are illustrative. Middleware that chooses
another transport after a failed registration exists; that would be its
decision, made in the open, not something the verbs interface does.
"""

from __future__ import annotations

from .engine import (
    CONTROL_CALLS,
    MESSAGE_GB,
    OPEN_MS,
    RDMA_CROSSINGS,
    RDMA_HOST_WRITES,
    SERVERS,
    TENSOR_GB,
)
from .leveling import L
from .models import RefusedTransferState, ScenarioInfo, SourceLink

SCENARIO_ID = "registration-fails"
DEFAULT_ID = "transfer"

PHASE_ORDER = ["idle", "open", "register", "teardown"]

#: Illustrative: how much GPU memory this GPU exposes for pinning through
#: its PCIe BAR. NVIDIA documents the limit, not a figure for any GPU.
PINNABLE_GB = 32
REQUESTED_GB = TENSOR_GB

#: Illustrative milliseconds.
REFUSAL_MS = 5
REPORT_MS = 1
CLEANUP_MS = 100

#: The teardown calls that still apply: there is no memory region to
#: deregister, because none was ever registered.
TEARDOWN_CALLS = tuple(c for c in CONTROL_CALLS["teardown"] if "memory region" not in c)

CALLS_AFTER_OPEN = SERVERS * len(CONTROL_CALLS["open"])                       # 8
CALLS_AFTER_REGISTER = CALLS_AFTER_OPEN + SERVERS * len(CONTROL_CALLS["register"])  # 10
CALLS_AFTER_TEARDOWN = CALLS_AFTER_REGISTER + SERVERS * len(TEARDOWN_CALLS)   # 18

_GUIDE = SourceLink(
    label=(
        "NVIDIA — GPUDirect RDMA guide, CUDA documentation (pinnable GPU "
        "memory is limited by BAR size)"
    ),
    url="https://docs.nvidia.com/cuda/gpudirect-rdma/index.html",
)
_VERBS = SourceLink(
    label=(
        "rdma-core — libibverbs manual pages and source (a failed "
        "registration returns NULL and sets errno)"
    ),
    url="https://github.com/linux-rdma/rdma-core/tree/master/libibverbs/man",
)
_UMEM = SourceLink(
    label=(
        "Linux kernel source — drivers/infiniband/core/umem.c and "
        "umem_dmabuf.c (the locked-memory limit is charged for host pages, "
        "not for dma-buf GPU memory)"
    ),
    url="https://github.com/torvalds/linux/tree/master/drivers/infiniband/core",
)

TRANSFER_INFO = ScenarioInfo(
    id=DEFAULT_ID,
    name="One transfer",
    summary=(
        "The kernel pins the memory and builds the connection, then steps "
        "aside, and 64 GB goes from GPU memory to GPU memory."
    ),
    hero_metric="host-memory copies per byte",
    basis=(
        "The control and data path split follows the kernel's verbs "
        "documentation and NVIDIA's GPUDirect RDMA guide. NVIDIA bounds "
        "pinning at \"up to milliseconds\" and gives no figure; the 8 ms "
        "registration is this twin's choice inside that bound. Sizes and "
        "the other timings are illustrative."
    ),
    sources=[_GUIDE],
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="Registration is refused",
    summary=(
        "The applications ask to pin 64 GB of GPU memory and the request is "
        "refused. Zero bytes move, and nothing falls back to a copy path "
        "without saying so."
    ),
    hero_metric="payload delivered",
    basis=(
        "Documented: NVIDIA's GPUDirect RDMA guide says pinnable GPU memory "
        "is limited by the GPU's BAR size, and the verbs registration call "
        "reports failure to its caller. This twin's reading: the 32 GB "
        "limit, the timings, and an application that stops and reports "
        "instead of choosing another transport. The scenario was first "
        "specified as a locked-memory-limit refusal; the kernel source "
        "shows that limit is not charged for GPU memory, so the cause was "
        "changed."
    ),
    sources=[_GUIDE, _VERBS, _UMEM],
)

SCENARIOS = [TRANSFER_INFO, SCENARIO]

_APPS = ["app-a", "app-b"]
_CONTROL = ["rdma-control-a", "rdma-control-b"]
_NICS = ["nic-a", "nic-b"]
_GPU_MEMS = ["gpu-mem-a", "gpu-mem-b"]


def _state(
    step: int,
    phase: str,
    *,
    label: str,
    description: str,
    active: list[str],
    failed: list[str],
    refused: bool,
    calls: int,
    qp: str,
    elapsed_ms: int,
    cycle_cost: int = 1,
) -> RefusedTransferState:
    """One state. Nothing is ever pinned, nothing is ever delivered, and the
    socket path's counters stay at zero because the socket path never runs."""
    messages = 0
    return RefusedTransferState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        host_memory_copies=RDMA_HOST_WRITES,
        kernel_crossings_per_message=RDMA_CROSSINGS,
        control_path_kernel_calls=calls,
        pinned_gb=0,
        queue_pair_state=qp,
        messages_completed=messages,
        payload_delivered_gb=messages * MESSAGE_GB,
        link_gbps=0,
        cf_host_memory_copies=0,
        cf_kernel_crossings_per_message=0,
        cf_host_bytes_written_gb=0,
        cf_kernel_crossings=0,
        elapsed_ms=elapsed_ms,
        cycle_cost=cycle_cost,
        failed_regions=failed,
        registration_refused=refused,
        requested_gb=REQUESTED_GB,
        pinnable_gb=PINNABLE_GB,
        silent_fallbacks=0,
    )


def simulate_registration_fails() -> list[RefusedTransferState]:
    """Idle, open, refused, reported, freed: as pure data."""
    t_open = OPEN_MS
    t_refused = t_open + REFUSAL_MS
    t_reported = t_refused + REPORT_MS
    t_freed = t_reported + CLEANUP_MS
    return [
        _state(
            0,
            "idle",
            label="Two servers, one tensor, a limit nobody has met yet",
            description=L(
                novice=(
                    "Two servers sit side by side, each with a graphics "
                    "processor and a ConnectX-8 network card. One holds a "
                    "64 gigabyte block of numbers in its graphics memory "
                    "and wants to send it to the other. The plan is the "
                    "fast one: the network card reads the graphics memory "
                    "directly, with no copies through the server's "
                    "ordinary memory. For that the memory has to be locked "
                    "in place first. On these two servers the graphics "
                    "processor only lets 32 gigabytes be locked that way. "
                    "Nobody has asked yet, so nobody knows. Every counter "
                    "reads zero."
                ),
                standard=(
                    "Two servers, a 64 GB tensor in one GPU's memory, and "
                    "nothing set up. The intended path is GPUDirect RDMA: "
                    "the adapter reads GPU memory directly once that memory "
                    "is pinned and registered. NVIDIA's guide says the "
                    "amount that can be pinned is limited by the GPU's BAR "
                    "size. In this scenario that limit is an illustrative "
                    "32 GB, half of what the application is about to ask "
                    "for. All counters read zero."
                ),
                expert="Idle. 64 GB to send; pinnable 32 GB (illustrative BAR limit).",
            ),
            active=[],
            failed=[],
            refused=False,
            calls=0,
            qp="none",
            elapsed_ms=0,
        ),
        _state(
            1,
            "open",
            label="Open, exactly as before",
            description=L(
                novice=(
                    "The program on each server asks the operating "
                    "system's core, the kernel, to let it use the network "
                    "card directly. The kernel creates the queues the "
                    "program and the card will share. That takes four "
                    "requests on each server, eight in all, and every one "
                    "succeeds. So far this is the same story as the "
                    "transfer that works. No data has moved."
                ),
                standard=(
                    "Each application opens the RDMA device and creates a "
                    "protection domain, a completion queue and a queue "
                    "pair: four kernel calls per server, 8 in all, the same "
                    "as the happy path. The queue pair is in RESET. Nothing "
                    "has been asked of the GPU memory yet."
                ),
                expert="Open: device, PD, CQ, QP per host. 8 calls. QP RESET.",
            ),
            active=[*_APPS, *_CONTROL, *_NICS],
            failed=[],
            refused=False,
            calls=CALLS_AFTER_OPEN,
            qp="reset",
            elapsed_ms=t_open,
        ),
        _state(
            2,
            "register",
            label="Register: 64 GB asked for, 32 GB pinnable, refused",
            description=L(
                novice=(
                    "Now each program asks the kernel to lock 64 gigabytes "
                    "of graphics memory in place and tell the network card "
                    "where it is. The kernel passes the request to the "
                    "graphics processor's own software, which checks how "
                    "much memory it can offer this way. The answer is 32 "
                    "gigabytes. The request is for twice that, so it is "
                    "refused, on both servers. The two requests still "
                    "count as kernel calls: ten so far. Nothing is locked. "
                    "The graphics memory is drawn in red because the card "
                    "has no permission to touch it. No data has moved."
                ),
                standard=(
                    "Each application calls the registration verb for a "
                    "64 GB region of GPU memory. The call goes through the "
                    "kernel to the GPU driver, which can pin only what the "
                    "GPU exposes through its PCIe BAR: 32 GB here. The "
                    "registration fails on both servers and returns no "
                    "memory region and no keys. controlPathKernelCalls "
                    "reads 10, because a refused call is still a call. "
                    "pinnedGb stays 0. Documented: the BAR limit and that "
                    "the verb reports failure. The 32 GB figure and the "
                    "5 ms are this twin's. The process's locked-memory "
                    "limit is not the cause: the kernel does not charge it "
                    "for dma-buf GPU memory."
                ),
                expert=(
                    "Reg MR 64 GB vs 32 GB pinnable: fails both hosts. 10 "
                    "calls, 0 GB pinned, no lkey/rkey."
                ),
            ),
            active=[*_APPS, *_CONTROL],
            failed=list(_GPU_MEMS),
            refused=True,
            calls=CALLS_AFTER_REGISTER,
            qp="reset",
            elapsed_ms=t_refused,
            cycle_cost=3,
        ),
        _state(
            3,
            "register",
            label="The application is told, and no copy path takes over",
            description=L(
                novice=(
                    "The refusal comes straight back to the program that "
                    "asked. This matters. There is a slower way to send "
                    "the same data, through the server's ordinary memory "
                    "with four copies of every byte. The network card and "
                    "the kernel do not switch to it by themselves. If they "
                    "did, the job would run many times slower and nobody "
                    "would know why. Here the program has an error in its "
                    "hands, the connection was never made, and the count "
                    "of bytes delivered is zero. The slow path's blocks on "
                    "the map stay dark. Whether to retry in smaller "
                    "pieces is now a decision for a person or for the "
                    "program, made in the open."
                ),
                standard=(
                    "The failed call returns to the application with an "
                    "error. Without a registered region there is no remote "
                    "key to exchange, so the queue pair is never walked to "
                    "ready-to-send: it stays in RESET, and the connect, "
                    "armed and transfer phases do not happen. "
                    "payloadDeliveredGb is 0. The socket path's counters "
                    "are 0 as well, and the TCP/IP stack and host RAM stay "
                    "dark: the verbs interface has no copy path of its own "
                    "to fall back to, so silentFallbacks is 0. That this "
                    "application stops and reports is the twin's reading. "
                    "Middleware can choose another transport after a "
                    "failure like this, and when it does that is its own "
                    "visible decision."
                ),
                expert=(
                    "Error to caller. QP stays RESET. 0 GB delivered, "
                    "socket counters 0, silentFallbacks 0."
                ),
            ),
            active=list(_APPS),
            failed=list(_GPU_MEMS),
            refused=True,
            calls=CALLS_AFTER_REGISTER,
            qp="reset",
            elapsed_ms=t_reported,
        ),
        _state(
            4,
            "teardown",
            label="Teardown: free what was opened, with nothing to unpin",
            description=L(
                novice=(
                    "The program gives back what it was given. The kernel "
                    "removes the queues and closes the card for this "
                    "program, four requests on each server. In the story "
                    "that works there is a fifth, to unlock the memory. "
                    "Here nothing was ever locked, so there is nothing to "
                    "unlock. The kernel made 18 calls in all, the tensor is "
                    "still where it started, and not one byte crossed the "
                    "cable. A smaller request, or a graphics processor set "
                    "up to offer more memory, would be the way forward."
                ),
                standard=(
                    "The application destroys its queue pair and completion "
                    "queue, deallocates the protection domain and closes "
                    "the device: four kernel calls per server, one fewer "
                    "than the happy path's five, because there is no "
                    "memory region to deregister. controlPathKernelCalls "
                    "ends at 18. Nothing was pinned, nothing was delivered, "
                    "and no host memory copy was made on any path. The "
                    "remedies are outside this trace: register in regions "
                    "that fit, or use a GPU whose BAR exposes enough "
                    "memory."
                ),
                expert="Destroy QP, CQ, PD, close: 8 calls, 18 total. 0 pinned, 0 delivered.",
            ),
            active=[*_APPS, *_CONTROL, *_NICS],
            failed=[],
            refused=True,
            calls=CALLS_AFTER_TEARDOWN,
            qp="none",
            elapsed_ms=t_freed,
            cycle_cost=2,
        ),
    ]
