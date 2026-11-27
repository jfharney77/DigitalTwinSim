"""Three situations the ConnectX-8's data path is chosen for, or against, as data.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``).
All three are representative: they are built from how the documented
mechanisms behave, not from a named customer's published deployment, and
their figures are illustrative.
"""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="gradients-between-servers",
        title="Training across servers: gradients exchanged every step",
        summary=(
            "Representative. A training job spread over many GPU servers "
            "exchanges gradient tensors between GPUs thousands of times an "
            "hour, and the exchange must not pass through host memory."
        ),
        narrative=[
            "A model is being trained on sixteen GPU servers. After every "
            "step each GPU holds a tensor of gradients, and the job cannot "
            "continue until those have been combined across all the GPUs. "
            "Inside a server the GPUs have their own links. Between "
            "servers the tensors go through the network adapters, and "
            "they go on every step for the life of the job.",
            "This is the case the trace's reuse step describes. The "
            "collective library registers its GPU buffers once when the "
            "job starts and opens its queue pairs once. The setup, slow "
            "as it is, is paid in the first seconds of a job that runs "
            "for days. Every exchange after that is a set of work "
            "requests posted from user space and bytes moving from GPU "
            "memory to GPU memory.",
            "Over sockets the same exchange would copy each gradient "
            "tensor out of the GPU, through a socket buffer, and back in "
            "on the far side, and the copies, not the link, would set the "
            "step time. What the team gives up for this is flexibility: "
            "the registered memory stays pinned for the whole job, and "
            "the fabric has to be one that does not drop packets under "
            "load.",
        ],
        config=[
            UseCaseItem(category_id="card", option_id="embedded", qty=8,
                        rationale="One network path per GPU, on the GPU board, as in the DellPowerEdgeXE9780/ twin."),
            UseCaseItem(category_id="transport", option_id="rdma-verbs", qty=1,
                        rationale="The exchange repeats every step, so the kernel must not be in it."),
            UseCaseItem(category_id="registration", option_id="gpudirect-dmabuf", qty=1,
                        rationale="Gradients live in GPU memory; registering it directly removes both host copies."),
            UseCaseItem(category_id="libraries", option_id="nccl", qty=1,
                        rationale="Registers buffers once and reuses them, which amortizes the setup."),
            UseCaseItem(category_id="completion", option_id="polling", qty=1,
                        rationale="A busy core per connection is cheap next to a stalled GPU."),
            UseCaseItem(category_id="protocol", option_id="ethernet-roce", qty=1,
                        rationale="The cluster's fabric is Ethernet; RoCE carries the same verbs."),
            UseCaseItem(category_id="fabric", option_id="spectrum-x", qty=1,
                        rationale="RDMA assumes a fabric that avoids loss under congestion."),
        ],
        outcomes=[
            Stat(label="Kernel calls per exchange after job start", value="0 (the trace's reuse step)"),
            Stat(label="Writes into host RAM per byte", value="0, against 4 on the plain socket path (path model)"),
            Stat(label="What it costs", value="GPU memory pinned for the whole job; a lossless fabric"),
        ],
    ),
    UseCase(
        id="checkpoints-from-parallel-storage",
        title="Loading checkpoints from a parallel file system into GPU memory",
        summary=(
            "Representative. A cluster restarts a job by reading tens of "
            "gigabytes per GPU from remote storage, and wants the data to "
            "land in GPU memory without a stop in host RAM."
        ),
        narrative=[
            "A training run has been interrupted and has to resume from "
            "its last checkpoint. Each GPU needs its share of the model "
            "state back from a storage system on the far side of the "
            "network. The transfers are large, there are many at once, "
            "and every GPU in the job is idle until they finish.",
            "With GPUDirect Storage the storage client registers GPU "
            "memory as the destination, and the network leg is RDMA "
            "through the adapter: the storage server's bytes arrive in "
            "GPU memory the way the tensor does in this twin's trace. "
            "The DellExascale/ twin tells the storage side of the same "
            "story, where the metadata server answers once and leaves the "
            "data path. Here the kernel does the equivalent thing one "
            "layer down.",
            "The registration cost is real in this case, because a "
            "restart is exactly when nothing is registered yet. The "
            "transfers are tens of gigabytes each, large enough that the "
            "setup is the smaller part, as it is in the trace. A system "
            "that loaded many small files this way would pay the setup "
            "more often and gain less.",
        ],
        config=[
            UseCaseItem(category_id="card", option_id="c8180", qty=1,
                        rationale="One 800 Gb/s InfiniBand port per storage-facing adapter."),
            UseCaseItem(category_id="protocol", option_id="infiniband-xdr", qty=1,
                        rationale="The storage fabric is InfiniBand, where RDMA is native."),
            UseCaseItem(category_id="fabric", option_id="quantum-x800", qty=1,
                        rationale="Credit-based links cannot overrun a receiver during a mass restart."),
            UseCaseItem(category_id="libraries", option_id="gpudirect-storage", qty=1,
                        rationale="Makes GPU memory the destination of a storage read."),
            UseCaseItem(category_id="registration", option_id="gpudirect-dmabuf", qty=1,
                        rationale="The destination buffers are GPU memory."),
            UseCaseItem(category_id="host-interface", option_id="pcie-gen6-x16", qty=1,
                        rationale="The adapter's link to the host must not be narrower than its link to the network."),
        ],
        outcomes=[
            Stat(label="Stops in host RAM between storage network and GPU", value="0 (path model)"),
            Stat(label="64 GB at 800 Gb/s", value="640 ms on the wire (arithmetic; headers ignored)"),
            Stat(label="Where the time goes on a cold start", value="registration first, an illustrative 1.5 s"),
        ],
    ),
    UseCase(
        id="when-sockets-are-right",
        title="A control service that should stay on sockets",
        summary=(
            "Representative. The same servers run a job scheduler that "
            "exchanges small messages with thousands of peers, and for it "
            "the kernel's path is the better one."
        ),
        narrative=[
            "The cluster also runs a scheduler. It sends each server a "
            "few hundred bytes every few seconds: start this, report "
            "that. It talks to thousands of peers, most of them rarely, "
            "and some of them across routed networks where RDMA is not "
            "available.",
            "Nothing about this traffic benefits from the arrangement in "
            "the trace. Each peer would need a queue pair and registered "
            "memory, pinned whether or not a message is ever sent, and "
            "the setup, which costs more than a 64 GB transfer in the "
            "trace, would cost many thousands of times more than one of "
            "these messages. The copies the socket path makes are copies "
            "of a few hundred bytes.",
            "So the scheduler uses TCP sockets through the same "
            "ConnectX-8, and the kernel's network stack, dark for the "
            "whole of the twin's trace, does its ordinary job. The card "
            "carries both kinds of traffic at once. Taking the kernel "
            "out of the data path is a decision made per connection, for "
            "the connections that are large or repeated enough to repay "
            "the setup.",
        ],
        config=[
            UseCaseItem(category_id="card", option_id="c8240", qty=1,
                        rationale="Two Ethernet ports; the scheduler shares them with the training traffic."),
            UseCaseItem(category_id="transport", option_id="tcp-sockets", qty=1,
                        rationale="Small, occasional messages to many peers: no setup, no pinned memory."),
            UseCaseItem(category_id="completion", option_id="events", qty=1,
                        rationale="The service sleeps between messages; a busy-polling core per peer would be waste."),
            UseCaseItem(category_id="offloads", option_id="inline-crypto", qty=1,
                        rationale="Control traffic is encrypted on the wire without spending host processor time."),
        ],
        outcomes=[
            Stat(label="Setup per peer", value="none"),
            Stat(label="Memory pinned", value="0 GB"),
            Stat(label="Cost accepted", value="two system calls and the socket-buffer copies per message, on messages of a few hundred bytes"),
        ],
    ),
]
