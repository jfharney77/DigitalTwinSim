"""Three situations the ConnectX-8's data path is chosen for, or against, as data.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``).
All three are representative: they are built from how the documented
mechanisms behave, not from a named customer's published deployment, and
their figures are illustrative.
"""

from __future__ import annotations

from .leveling import L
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
            L(
                standard=(
                    "A model is being trained on sixteen GPU servers. After every "
                    "step each GPU holds a tensor of gradients, and the job cannot "
                    "continue until those have been combined across all the GPUs. "
                    "Inside a server the GPUs have their own links. Between "
                    "servers the tensors go through the network adapters, and "
                    "they go on every step for the life of the job."
                ),
                novice=(
                    "An AI model is being trained on sixteen servers full "
                    "of GPUs. Training goes in steps. After each step, "
                    "every GPU holds a tensor of gradients: a large block "
                    "of numbers saying how the model should be corrected. "
                    "The job cannot move on to the next step until the "
                    "gradients from all the GPUs have been combined. GPUs "
                    "inside the same server have their own direct links "
                    "for this. Between servers, the tensors have to go "
                    "through the network adapters. And they go at every "
                    "step, for as long as the job runs."
                ),
                expert=(
                    "Training on sixteen GPU servers. After every step "
                    "each GPU holds a gradient tensor, and the job stalls "
                    "until all are combined. In-server the GPUs have "
                    "their own links; between servers the tensors cross "
                    "the adapters, every step, for the life of the job."
                ),
            ),
            L(
                standard=(
                    "This is the case the trace's reuse step describes. The "
                    "collective library registers its GPU buffers once when the "
                    "job starts and opens its queue pairs once. The setup, "
                    "kernel calls and all, is paid in the first moments of a job that runs "
                    "for days. Every exchange after that is a set of work "
                    "requests posted from user space and bytes moving from GPU "
                    "memory to GPU memory."
                ),
                novice=(
                    "This is the situation that the reuse step in the "
                    "trace describes. The library that handles the group "
                    "exchange registers its GPU memory with the adapters "
                    "once, when the job starts. It also opens its "
                    "connections, called queue pairs, once. That setup "
                    "goes through the operating system, request by "
                    "request. But it is paid for in the first moments of "
                    "a job that goes on for days. Every exchange after "
                    "that is very light. The program posts a few work "
                    "requests without going through the operating system, "
                    "and the bytes move from one GPU's memory to "
                    "another's."
                ),
                expert=(
                    "The trace's reuse step. The collective library "
                    "registers its GPU buffers and opens its queue pairs "
                    "once at job start; the kernel-side setup is paid in the "
                    "first moments of a multi-day job. Every later "
                    "exchange is work requests posted from user space and "
                    "bytes moving GPU memory to GPU memory."
                ),
            ),
            L(
                standard=(
                    "Over sockets the same exchange would copy each gradient "
                    "tensor out of the GPU, through a socket buffer, and back in "
                    "on the far side, and the copies, not the link, would set the "
                    "step time. What the team gives up for this is flexibility: "
                    "the registered memory stays pinned for the whole job, and "
                    "the fabric has to be one that does not drop packets under "
                    "load."
                ),
                novice=(
                    "Done with ordinary sockets, the same exchange would "
                    "copy every tensor of gradients out of the GPU, "
                    "through the operating system's holding area, and "
                    "back into a GPU on the far side. The copying, and "
                    "not the speed of the cable, would then decide how "
                    "long each training step takes. The team does give "
                    "something up in return, and that is flexibility. The "
                    "registered memory stays fixed in place for the whole "
                    "job and cannot be used for anything else. And the "
                    "network has to be the kind that does not throw "
                    "packets away when it gets busy."
                ),
                expert=(
                    "Over sockets each tensor would be copied out of the "
                    "GPU, through a socket buffer and back in, and the "
                    "copies, not the link, would set step time. The price "
                    "is flexibility: memory pinned for the whole job, and "
                    "a fabric that must not drop under load."
                ),
            ),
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
            L(
                standard=(
                    "A training run has been interrupted and has to resume from "
                    "its last checkpoint. Each GPU needs its share of the model "
                    "state back from a storage system on the far side of the "
                    "network. The transfers are large, there are many at once, "
                    "and every GPU in the job is idle until they finish."
                ),
                novice=(
                    "A training run has been interrupted. It has to pick "
                    "up again from its last checkpoint, the saved copy of "
                    "where it had got to. Every GPU needs its share of "
                    "the model back, and that data sits on a storage "
                    "system on the other side of the network. The "
                    "transfers are large and many of them run at once. "
                    "Until they finish, every GPU in the job sits idle."
                ),
                expert=(
                    "An interrupted run resumes from its last checkpoint. "
                    "Each GPU needs its share of state back from remote "
                    "storage: large, concurrent transfers, with every GPU "
                    "idle until they finish."
                ),
            ),
            L(
                standard=(
                    "With GPUDirect Storage the storage client registers GPU "
                    "memory as the destination, and the network leg is RDMA "
                    "through the adapter: the storage server's bytes arrive in "
                    "GPU memory the way the tensor does in this twin's trace. "
                    "The DellExascale/ twin tells the storage side of the same "
                    "story, where the metadata server answers once and leaves the "
                    "data path. Here the kernel does the equivalent thing one "
                    "layer down."
                ),
                novice=(
                    "NVIDIA has a feature for this called GPUDirect "
                    "Storage. The storage software on the server "
                    "registers the GPU's memory as the place the data "
                    "should land. The stretch across the network is RDMA "
                    "through the adapter. So the bytes from the storage "
                    "system arrive in GPU memory in the same way the "
                    "tensor does in this twin's trace. The DellExascale/ "
                    "twin tells the same story from the storage side. In "
                    "that twin a server that knows where every file is "
                    "kept answers once and then gets out of the way of "
                    "the data. Here the kernel, the core of the operating "
                    "system, does the same kind of thing one layer "
                    "further down."
                ),
                expert=(
                    "With GPUDirect Storage the storage client registers "
                    "GPU memory as the destination and the network leg is "
                    "RDMA through the adapter, landing bytes as the "
                    "trace's tensor does. The DellExascale/ twin tells "
                    "the storage side, where the metadata server answers "
                    "once and leaves the data path; here the kernel does "
                    "the equivalent one layer down."
                ),
            ),
            L(
                standard=(
                    "The registration cost is real in this case, because a "
                    "restart is exactly when nothing is registered yet. The "
                    "transfers are tens of gigabytes each, large enough that the "
                    "setup is the smaller part, as it is in the trace. A system "
                    "that loaded many small files this way would pay the setup "
                    "more often and gain less."
                ),
                novice=(
                    "The cost of registering memory really counts in this "
                    "case. A restart is exactly the moment when nothing "
                    "has been registered yet. What saves it is the size "
                    "of the transfers. Each is tens of gigabytes, so the "
                    "setup is the smaller part of the total time, just as "
                    "it is in the trace. A system that loaded lots of "
                    "small files in this way would be worse off. It would "
                    "pay for the setup more often and gain less each "
                    "time."
                ),
                expert=(
                    "Registration cost is real here: at restart nothing "
                    "is registered. Transfers of tens of gigabytes make "
                    "setup the smaller part, as in the trace. Many small "
                    "files would pay setup more often for less gain."
                ),
            ),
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
            Stat(label="Where the time goes on a cold start", value="the wire: 108 ms of setup (8 ms of it registration, the twin's choice inside NVIDIA's bound) before 640 ms of transfer"),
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
            L(
                standard=(
                    "The cluster also runs a scheduler. It sends each server a "
                    "few hundred bytes every few seconds: start this, report "
                    "that. It talks to thousands of peers, most of them rarely, "
                    "and some of them across routed networks where RDMA is not "
                    "available."
                ),
                novice=(
                    "The same cluster also runs a scheduler, the program "
                    "that tells each server which job to run. Every few "
                    "seconds it sends each server a few hundred bytes: "
                    "start this, report that. It talks to thousands of "
                    "other machines, and to most of them only rarely. "
                    "Some of them are on the far side of routed networks, "
                    "the ordinary kind that link separate networks "
                    "together, where RDMA is not available."
                ),
                expert=(
                    "The cluster's scheduler sends each server a few "
                    "hundred bytes every few seconds, to thousands of "
                    "peers, most of them rarely, some across routed "
                    "networks with no RDMA."
                ),
            ),
            L(
                standard=(
                    "Nothing about this traffic benefits from the arrangement in "
                    "the trace. Each peer would need a queue pair and registered "
                    "memory, pinned whether or not a message is ever sent, and "
                    "the setup, 108 ms and 16 kernel calls in the "
                    "trace, would cost many thousands of times more than one of "
                    "these messages. The copies the socket path makes are copies "
                    "of a few hundred bytes."
                ),
                novice=(
                    "Nothing about this traffic would gain from the "
                    "arrangement in the trace. Every one of those "
                    "machines would need its own connection and its own "
                    "registered memory. That memory would be fixed in "
                    "place whether or not a message was ever sent. And "
                    "think about the setup. In the trace it takes about "
                    "a tenth of a second and sixteen requests to the "
                    "kernel. That is many "
                    "thousands of times longer than sending one of these "
                    "small messages. As for the copies the socket route "
                    "makes, they are copies of a few hundred bytes, which "
                    "is nothing."
                ),
                expert=(
                    "None of this benefits from the trace's arrangement. "
                    "Each peer would need a queue pair and pinned "
                    "registered memory whether or not it is used, and "
                    "setup, 108 ms and 16 kernel calls in the trace, "
                    "would cost many thousands of times one such message. "
                    "The socket path's copies are of a few hundred bytes."
                ),
            ),
            L(
                standard=(
                    "So the scheduler uses TCP sockets through the same "
                    "ConnectX-8, and the kernel's network stack, dark for the "
                    "whole of the twin's trace, does its ordinary job. The card "
                    "carries both kinds of traffic at once. Taking the kernel "
                    "out of the data path is a decision made per connection, for "
                    "the connections that are large or repeated enough to repay "
                    "the setup."
                ),
                novice=(
                    "So the scheduler uses ordinary TCP sockets, through "
                    "the very same ConnectX-8 card. The network part of "
                    "the kernel stays dark all through this twin's trace. "
                    "For the scheduler it does its normal job. The card "
                    "carries both kinds of traffic at the same moment. "
                    "Taking the kernel out of the route the data takes is "
                    "not a setting for the whole server. It is decided "
                    "one connection at a time, for the connections that "
                    "are big enough, or used often enough, to earn back "
                    "the cost of setting up."
                ),
                expert=(
                    "The scheduler uses TCP sockets through the same "
                    "ConnectX-8, and the kernel stack, dark throughout "
                    "the trace, does its ordinary job. Both traffic types "
                    "share the card. Kernel bypass is a per-connection "
                    "decision, for connections large or repeated enough "
                    "to repay setup."
                ),
            ),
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
