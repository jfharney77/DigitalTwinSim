"""The ConnectX-8 SuperNIC as a menu: what is fixed, what you choose, and why.

A network adapter has few hardware options and many software ones. The card
model fixes the cage and the link speeds; almost everything that decides
whether the kernel is in the data path is chosen above the card, by the
transport, by how memory is registered and by the library the application
uses. Categories map to anatomy regions via ``region_ids``;
``tests/test_catalog.py`` checks every id resolves.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption
from .pcie import pcie_gbps

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="card",
        name="Adapter model",
        blurb=(
            L(
                standard=(
                    "The same ConnectX-8 device is sold as plug-in cards with "
                    "different cages and built into server boards. The model "
                    "decides the connector and the top link speed, not the RDMA "
                    "behaviour."
                ),
                novice=(
                    "ConnectX-8 is one design that is sold in several "
                    "shapes. Some are cards that plug into a server, with "
                    "different kinds of socket for the network cable. "
                    "Others are built straight onto a server's board. The "
                    "model you choose decides which cable socket you get "
                    "and the fastest link speed. It does not change how "
                    "RDMA, the method this twin is about, behaves."
                ),
                expert=(
                    "One device, several cards and embedded forms. The "
                    "model sets connector and top link speed, not RDMA "
                    "behaviour."
                ),
            )
        ),
        limits="800 Gb/s total per device (NVIDIA). One or two network ports.",
        region_ids=["nic-a", "nic-b"],
        options=[
            CatalogOption(
                id="c8180",
                name="ConnectX-8 C8180 (single OSFP cage)",
                summary="Half-height half-length PCIe card with one OSFP cage: 800 Gb/s InfiniBand XDR, or 2 × 400 Gb/s.",
                details=(
                    "The card this twin draws. NVIDIA's user manual lists "
                    "it as a half-height, half-length PCIe card with a "
                    "single OSFP cage. As InfiniBand it runs XDR, the "
                    "800 Gb/s generation, and negotiates down through NDR "
                    "and HDR. As Ethernet the manual lists 400, 200 and "
                    "100 GbE, and the one cage can be split into two "
                    "400 Gb/s ports. A C8180L variant is the same card "
                    "arranged for a server maker's own cooling."
                ),
            ),
            CatalogOption(
                id="c8240",
                name="ConnectX-8 C8240 (dual QSFP112)",
                summary="Half-height half-length PCIe card with two QSFP112 ports: 400 GbE by default, InfiniBand NDR.",
                details=(
                    "Two QSFP112 ports, Ethernet by default at 400, 200 or "
                    "100 GbE, or InfiniBand up to NDR (400 Gb/s). NVIDIA's "
                    "specifications page does not list XDR for this card. "
                    "The device total is the same 800 Gb/s, reached as "
                    "2 × 400. This is the shape most Ethernet (Spectrum-X) "
                    "deployments use."
                ),
            ),
            CatalogOption(
                id="embedded",
                name="OCP 3.0 and on-board ConnectX-8",
                summary="The same device as an OCP 3.0 card or soldered onto a GPU baseboard.",
                details=(
                    "NVIDIA's datasheet also lists an OCP 3.0 card with "
                    "one OSFP cage, a standard small form factor that "
                    "slots into the rear of a server, and a dual "
                    "ConnectX-8 mezzanine. The user manual covers only "
                    "the plug-in PCIe cards. The device also appears "
                    "built in. The "
                    "DellPowerEdgeXE9780/ twin is about a server whose HGX "
                    "B300 GPU board carries ConnectX-8 devices on the board "
                    "itself, one network path per GPU, and the "
                    "DellProMaxGB300/ workstation has one beside its "
                    "superchip. Where the device sits changes the PCIe "
                    "wiring. It does not change the path this twin traces."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="protocol",
        name="Link protocol",
        blurb=(
            L(
                standard=(
                    "ConnectX-8 runs InfiniBand or Ethernet on the same hardware. "
                    "RDMA works on both; what differs is how the fabric keeps from "
                    "dropping packets."
                ),
                novice=(
                    "The same ConnectX-8 hardware can run either of two "
                    "kinds of network, InfiniBand or Ethernet. RDMA works "
                    "on both. The difference between them is how the "
                    "network avoids throwing packets away when it gets "
                    "busy."
                ),
                expert=(
                    "InfiniBand or Ethernet on the same hardware; RDMA on "
                    "both. They differ in how loss is avoided."
                ),
            )
        ),
        limits="One protocol per port at a time.",
        region_ids=["wire"],
        options=[
            CatalogOption(
                id="infiniband-xdr",
                name="InfiniBand XDR, 800 Gb/s",
                summary="One 800 Gb/s InfiniBand link; RDMA is the native transport.",
                details=(
                    "InfiniBand was designed around RDMA: there is no "
                    "other transport underneath. A sender may transmit "
                    "only when the receiver has granted buffer credits, so "
                    "the link layer cannot overrun a receiver. The "
                    "DellQuantumX800/ twin is about exactly that. This "
                    "twin's 800 Gb/s link is an XDR link; NVIDIA's manual "
                    "states compliance with InfiniBand Architecture "
                    "Specification 1.7."
                ),
            ),
            CatalogOption(
                id="ethernet-roce",
                name="Ethernet with RoCE, 2 × 400 Gb/s",
                summary="RDMA over Converged Ethernet: the same verbs, carried in UDP over an Ethernet fabric.",
                details=(
                    L(
                        standard=(
                            "RoCE (RDMA over Converged Ethernet, here version 2) "
                            "wraps the InfiniBand transport in UDP so it crosses "
                            "ordinary Ethernet switches. The application sees the "
                            "same queue pairs and the same registration. Ethernet "
                            "does not grant credits, so the fabric has to keep "
                            "loss away by other means, congestion marking and "
                            "adaptive routing, which is the subject of the "
                            "DellPowerSwitchSN6000/ twin. On this card Ethernet "
                            "tops out at 400 GbE per port (NVIDIA's datasheet "
                            "lists one port at 800 Gb/s for InfiniBand only), so "
                            "800 Gb/s is two ports."
                        ),
                        novice=(
                            "RoCE stands for RDMA over Converged "
                            "Ethernet, and the version here is version 2. "
                            "It takes the transport designed for "
                            "InfiniBand and wraps it in UDP, a simple "
                            "kind of internet packet, so that it can "
                            "cross ordinary Ethernet switches. To the "
                            "program nothing changes. It sees the same "
                            "queue pairs and registers memory in the same "
                            "way. The difference lies in the network. "
                            "InfiniBand makes a sender wait for "
                            "permission, called credits, before it sends. "
                            "Ethernet has no credits. So an Ethernet "
                            "network has to keep packets from being lost "
                            "in other ways: by marking packets when a "
                            "route is getting crowded, and by steering "
                            "traffic onto quieter routes. Those are the "
                            "subject of the DellPowerSwitchSN6000/ twin. "
                            "On this card, Ethernet goes no faster than "
                            "400 GbE on one port. NVIDIA's datasheet "
                            "lists 800 Gb/s on a single port for "
                            "InfiniBand only. So 800 Gb/s of Ethernet "
                            "means two ports."
                        ),
                        expert=(
                            "RoCE v2: the InfiniBand transport in UDP "
                            "over Ethernet switches. Same queue pairs, "
                            "same registration. No credits, so loss is "
                            "kept away by congestion marking and adaptive "
                            "routing (see DellPowerSwitchSN6000/). "
                            "Ethernet tops out at 400 GbE per port on "
                            "this card; single-port 800 Gb/s is "
                            "InfiniBand only, so 800 Gb/s is two ports."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="host-interface",
        name="Host interface",
        blurb=(
            L(
                standard=(
                    "The adapter can only move data as fast as it can reach "
                    "memory, and it reaches memory over PCIe."
                ),
                novice=(
                    "A network adapter has to fetch data from memory "
                    "before it can send it. It reaches memory over PCIe, "
                    "the wiring that connects the parts inside a server. "
                    "So it can never move data faster than PCIe lets it "
                    "reach that data."
                ),
                expert=(
                    "The adapter is bounded by its PCIe path to memory."
                ),
            )
        ),
        limits="PCIe Gen6 x16 on the edge connector (64 GT/s per lane).",
        region_ids=["pcie-a", "pcie-b"],
        options=[
            CatalogOption(
                id="pcie-gen6-x16",
                name="PCIe Gen6 x16",
                summary="The card's edge connector: sixteen lanes at 64 GT/s, Gen5 compatible.",
                details=(
                    "NVIDIA's user manual gives the host interface as PCIe "
                    "Gen6 at 64 GT/s on an x16 edge connector, and "
                    "compatible with Gen5. Sixteen Gen6 lanes carry more "
                    "than the 800 Gb/s the network side does, so the link "
                    "to the host is not the narrow point at full speed in "
                    "a Gen6 server. In a Gen5 server the same slot runs at "
                    "half the rate. With GPUDirect RDMA the payload "
                    "crosses PCIe between the GPU and the adapter as "
                    "peer-to-peer traffic."
                ),
            ),
            CatalogOption(
                id="pcie-extra-lanes",
                name="Additional lanes through an auxiliary card",
                summary="A second x16 link through an auxiliary card; the device itself has up to 48 lanes and an integrated PCIe switch.",
                details=(
                    "The manual describes an optional additional PCIe x16 "
                    "link, Gen5, through an auxiliary card and cable "
                    "harness. On the C8180 it gives a second processor "
                    "socket its own path to the adapter (the manual calls "
                    "this Socket Direct and describes the card's 32-lane "
                    "PCIe bus split into two 16-lane buses). A "
                    "downstream-port option instead lets the adapter "
                    "act as the root for devices such as drives. "
                    "NVIDIA's datasheet gives the device's host interface "
                    "as PCIe Gen6 with up to 48 lanes, and an NVIDIA "
                    "developer article of May 2025 describes the device "
                    "as integrating 48 lanes of PCIe Gen6 with an "
                    "integrated PCIe Gen6 switch, so that GPUs can hang "
                    "off the adapter with no separate switch chip. An "
                    "earlier version of this twin attributed the "
                    "integrated-switch wording to resellers; it is "
                    "NVIDIA's. The twin draws one x16 link per server. What "
                    "it does for speed, as ceilings before packet headers: "
                    f"one Gen5 x16 link carries about {pcie_gbps(5):,.0f} Gb/s "
                    f"and two about {2 * pcie_gbps(5):,.0f}, so in a Gen5 server "
                    "only traffic that uses both links can fill the 800 Gb/s "
                    "port. A single GPU on one Gen5 x16 link stays at about "
                    f"{pcie_gbps(5):,.0f} Gb/s, however many links the adapter has."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="transport",
        name="Transport",
        blurb=(
            L(
                standard=(
                    "The decision this twin is about: who runs the transport, the "
                    "adapter or the kernel. Both are available on the same card "
                    "at the same time."
                ),
                novice=(
                    "This is the choice the whole twin is about. A "
                    "transport is the part of networking that keeps data "
                    "in order and makes sure it arrives. Who runs it? It "
                    "can be the adapter, or it can be the kernel, the "
                    "core of the operating system. One card offers both, "
                    "and both can be in use at the same time."
                ),
                expert=(
                    "The twin's subject: adapter-run or kernel-run "
                    "transport. Both coexist on one card."
                ),
            )
        ),
        limits="An application chooses per connection.",
        region_ids=["app-a", "app-b", "tcp-stack-a", "tcp-stack-b", "nic-a", "nic-b"],
        options=[
            CatalogOption(
                id="rdma-verbs",
                name="RDMA through the verbs interface",
                summary="Queue pairs, registered memory, and a data path with no system call.",
                details=(
                    L(
                        standard=(
                            (
                                "Verbs is "
                                + term(
                                    "verbs",
                                    "the programming interface for RDMA",
                                )
                                + ". The application creates a queue pair, "
                                "registers memory, and then posts work "
                                "requests, such as an RDMA write naming "
                                "local registered memory and a remote "
                                "address and key. The adapter runs the "
                                "reliable transport. The Linux kernel's "
                                "own documentation describes the split: "
                                "resource management goes through the "
                                "kernel, and fast-path operations are "
                                "typically done by writing to hardware "
                                "from user space with no system call. "
                                "The trace takes this option."
                            )
                        ),
                        novice=(
                            "Verbs is the programming interface for RDMA, "
                            "the set of calls a program uses. The program "
                            "first creates a queue pair, which is one end "
                            "of a connection. It registers the memory it "
                            "wants to use. From then on it posts work "
                            "requests. One example is an RDMA write. It "
                            "names a piece of registered memory on this "
                            "server, and an address on the far server "
                            "together with a key that proves permission "
                            "to write there. The adapter then runs the "
                            "whole reliable transfer by itself. The Linux "
                            "kernel's own documentation describes how the "
                            "work is divided. Creating and managing these "
                            "objects goes through the kernel. The fast, "
                            "repeated operations are usually done by the "
                            "program writing straight to the hardware "
                            "from user space, with no system call. This "
                            "is the choice the trace takes."
                        ),
                        expert=(
                            "The RDMA programming interface: create a "
                            "queue pair, register memory, post work "
                            "requests such as an RDMA write naming local "
                            "registered memory and a remote address and "
                            "key. The adapter runs the reliable "
                            "transport. Per the Linux kernel "
                            "documentation, resource management goes "
                            "through the kernel and the fast path writes "
                            "to hardware from user space with no system "
                            "call. The trace takes this option."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="tcp-sockets",
                name="TCP sockets",
                summary="The ordinary path: a system call per message and a copy through a socket buffer.",
                details=(
                    L(
                        standard=(
                            "The same card is also an ordinary Ethernet adapter, "
                            "and most traffic in a data center uses it that way. "
                            "Sockets need no registration and no pinned memory, "
                            "work with every program ever written, and cross any "
                            "network. For small or occasional messages they are "
                            "the right tool. The cost is the one the twin counts "
                            "as its counterfactual: by its path model, four writes "
                            "into host memory per byte for a GPU buffer, and two "
                            "system calls per message."
                        ),
                        novice=(
                            "The same card is also a perfectly ordinary "
                            "Ethernet adapter, and most of the traffic in "
                            "a data center uses it that way, through "
                            "sockets. Sockets have real strengths. They "
                            "need no registered memory and no pinned "
                            "memory. They work with every program ever "
                            "written. They can cross any network. For "
                            "messages that are small, or only sent now "
                            "and then, they are the right tool. Their "
                            "cost is the one this twin counts for "
                            "comparison. By the twin's model of the "
                            "route, sending data that sits on a GPU means "
                            "writing each byte into the server's main "
                            "memory four times, and making two system "
                            "calls for each message."
                        ),
                        expert=(
                            "The card is also an ordinary Ethernet NIC, "
                            "and most data-center traffic uses it so. No "
                            "registration, no pinning, universal, "
                            "routable; right for small or occasional "
                            "messages. The counterfactual cost, by the "
                            "twin's path model: four host-memory writes "
                            "per byte for a GPU buffer and two system "
                            "calls per message."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="registration",
        name="Memory registration",
        blurb=(
            L(
                standard=(
                    "What memory the adapter is allowed to reach directly, and how "
                    "it is pinned. This is where the kernel is asked, "
                    "once, so that it need not be asked again."
                ),
                novice=(
                    "Before the adapter may reach into memory directly, "
                    "that memory has to be registered with it and pinned, "
                    "which means fixed in place. This section is about "
                    "which memory can be registered and how the pinning "
                    "is done. It is also the step where the kernel "
                    "is asked for permission, once, so that it does "
                    "not have to be asked again for every message."
                ),
                expert=(
                    "Which memory the adapter may reach directly and how "
                    "it is pinned. One kernel call, cached."
                ),
            )
        ),
        limits="Registered memory is pinned. Host pages count against the process's locked-memory limit; GPU memory is bounded by how much the GPU can expose over PCIe.",
        region_ids=[
            "gpu-mem-a", "gpu-mem-b", "rdma-control-a", "rdma-control-b",
            "host-ram-a", "host-ram-b",
        ],
        options=[
            CatalogOption(
                id="gpudirect-dmabuf",
                name="GPU memory through dma-buf (GPUDirect RDMA)",
                summary="The adapter is given GPU memory through the Linux kernel's buffer-sharing interface.",
                details=(
                    L(
                        standard=(
                            (
                                "GPUDirect RDMA is "
                                + term(
                                    "GPUDirect RDMA",
                                    "NVIDIA's name for letting a PCIe device "
                                    "such as a network adapter reach GPU "
                                    "memory directly",
                                )
                                + (
                                    ". NVIDIA's developer page says it "
                                    "removes the system processors and the "
                                    "buffer copies through system memory "
                                    "from the path, and claims 10X better "
                                    "performance; that figure is NVIDIA's "
                                    "and comes with no stated baseline. "
                                    "NVIDIA's GPU Operator documentation "
                                    "recommends registering through dma-buf, "
                                    + term(
                                        "dma-buf",
                                        "the kernel's standard interface for "
                                        "sharing buffers between drivers",
                                    )
                                    + ", where the kernel and drivers support "
                                    "it. NVIDIA's GPUDirect RDMA guide says "
                                    "pinning GPU memory is expensive, "
                                    "\"taking up to milliseconds\", gives no "
                                    "region size, and recommends keeping "
                                    "regions pinned between transfers; the "
                                    "trace's 8 ms is this twin's choice "
                                    "inside that bound, not NVIDIA's "
                                    "figure. The guide also says the amount "
                                    "that can be pinned is limited by the "
                                    "size of the memory window (the BAR) the "
                                    "GPU exposes over PCIe, which differs "
                                    "from GPU to GPU; the twin assumes 64 GB "
                                    "fits. The trace takes this option."
                                )
                            )
                        ),
                        novice=(
                            "GPUDirect RDMA is NVIDIA's name for letting "
                            "a PCIe device, such as a network adapter, "
                            "reach a GPU's memory directly. NVIDIA's "
                            "developer page says this takes the server's "
                            "processors, and the copies through main "
                            "memory, out of the route. It also claims "
                            "performance 10 times better. That figure is "
                            "NVIDIA's, and NVIDIA does not say what it is "
                            "being compared with. To be allowed in, the "
                            "adapter has to be given the GPU's memory by "
                            "the kernel. NVIDIA's GPU Operator "
                            "documentation recommends doing that through "
                            "dma-buf, the kernel's standard way of "
                            "sharing memory between drivers, wherever the "
                            "kernel and the drivers support it. There is "
                            "a cost. NVIDIA's GPUDirect RDMA guide says "
                            "pinning GPU memory is expensive, \"taking up "
                            "to milliseconds\". It does not say for how "
                            "much memory, and it recommends keeping "
                            "memory pinned from one transfer to the next. "
                            "The trace shows 8 milliseconds to pin 64 GB. "
                            "That is this twin's own choice inside "
                            "NVIDIA's limit and not a figure NVIDIA "
                            "gives. The guide also says there "
                            "is a ceiling on how much can be pinned. It "
                            "is set by the size of the window the GPU "
                            "opens onto its memory over PCIe, called the "
                            "BAR, and that differs from GPU to GPU. The "
                            "twin assumes 64 GB fits. This is the choice "
                            "the trace takes."
                        ),
                        expert=(
                            "GPUDirect RDMA: a PCIe device reaches GPU "
                            "memory directly, removing host processors "
                            "and system-memory copies (NVIDIA; its 10X "
                            "claim has no stated baseline). Registration "
                            "through dma-buf is recommended where "
                            "supported (GPU Operator documentation). "
                            "Pinning is expensive, \"taking up to "
                            "milliseconds\" with no region size given, so "
                            "keep regions pinned (GPUDirect RDMA guide); "
                            "the trace's 8 ms is the twin's choice "
                            "inside that bound. Pinnable size is "
                            "bounded by the GPU's BAR; the twin assumes "
                            "64 GB fits. The trace takes this option."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="gpudirect-peermem",
                name="GPU memory through nvidia-peermem (legacy)",
                summary="The older kernel module that does the same job on systems without dma-buf support.",
                details=(
                    "Before dma-buf support, GPU memory was registered "
                    "through nvidia-peermem, a kernel module that lets the "
                    "RDMA subsystem ask the GPU driver to pin GPU pages. "
                    "NVIDIA's documentation calls it the legacy path. The "
                    "result for the data path is the same."
                ),
            ),
            CatalogOption(
                id="host-memory",
                name="Host memory registration",
                summary="Classic RDMA: the registered buffer is in host RAM.",
                details=(
                    L(
                        standard=(
                            "RDMA without GPUDirect registers a buffer in host "
                            "RAM. The kernel is still out of the data path and the "
                            "socket buffer copy is still gone, but a tensor that "
                            "lives in GPU memory has to be copied to that host "
                            "buffer first and from it afterwards. On the map that "
                            "route would visit host RAM once on each server: two "
                            "writes into host memory, where the trace has none "
                            "and the socket path has four."
                        ),
                        novice=(
                            "This is RDMA without GPUDirect. The memory "
                            "that gets registered is in the server's main "
                            "memory, not on the GPU. Two of the gains are "
                            "kept: the kernel is still out of the route "
                            "the data takes, and the copy through the "
                            "socket's holding area is still gone. But a "
                            "tensor, a block of AI data that lives on a "
                            "GPU, has to be copied into that main memory "
                            "before it is sent, and copied out of it "
                            "after it arrives. On the map, this route "
                            "would pass through main memory once on each "
                            "server. That makes two writes into main "
                            "memory. The trace has none, and the socket "
                            "route has four."
                        ),
                        expert=(
                            "Classic RDMA to a host-RAM buffer. Kernel "
                            "still out of the data path, socket-buffer "
                            "copy still gone, but a GPU tensor is staged "
                            "through host RAM on each side: two "
                            "host-memory writes, against zero in the "
                            "trace and four on sockets."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="completion",
        name="Completion handling",
        blurb=(
            L(
                standard=(
                    "How the application finds out that work is done. The choice "
                    "trades a processor core against a system call."
                ),
                novice=(
                    "When the adapter finishes a piece of work, the "
                    "program has to find out. It can keep checking over "
                    "and over, which keeps one processor core busy the "
                    "whole time. Or it can go to sleep and be woken up, "
                    "which costs a system call, a request to the "
                    "operating system. The choice is between those two "
                    "costs."
                ),
                expert=(
                    "How completions are learned: polling burns a core, "
                    "events cost a system call."
                ),
            )
        ),
        limits="Chosen per completion queue.",
        region_ids=["app-a", "app-b"],
        options=[
            CatalogOption(
                id="polling",
                name="Polling the completion queue",
                summary="The application reads the queue in a loop; no kernel involvement, one busy core.",
                details=(
                    L(
                        standard=(
                            "The completion queue is memory shared with the "
                            "adapter, so checking it is a read. A polling "
                            "application learns of a completion as soon as it is "
                            "written, at the price of a processor core that never "
                            "sleeps. The trace models polling, which is what "
                            "keeps its per-message kernel count at zero."
                        ),
                        novice=(
                            "The completion queue is a piece of memory "
                            "that the program and the adapter share. So "
                            "checking it is nothing more than reading "
                            "memory. A program that polls keeps reading "
                            "it in a loop. It learns that a job is "
                            "finished the instant the adapter writes the "
                            "result. The price is one processor core that "
                            "never rests. The trace models polling. That "
                            "is why its count of trips into the kernel "
                            "for each message stays at zero."
                        ),
                        expert=(
                            "The completion queue is shared memory, so a "
                            "check is a read. Polling sees a completion "
                            "as it is written, at the price of a core "
                            "that never sleeps. The trace models polling, "
                            "which keeps its per-message kernel count at "
                            "zero."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="events",
                name="Completion events",
                summary="The application sleeps until the adapter raises an interrupt; one system call per wake-up.",
                details=(
                    "An application can ask to be woken when a completion "
                    "arrives. It then blocks in the kernel and an "
                    "interrupt wakes it. That frees the core and puts a "
                    "kernel entry back on the completion side of the "
                    "path. The twin does not model it; it is listed "
                    "because a real deployment often uses it for idle "
                    "connections."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="libraries",
        name="Software above the adapter",
        blurb=(
            L(
                standard=(
                    "Few applications call verbs themselves. A library does, and "
                    "the library decides how well the setup cost is amortized."
                ),
                novice=(
                    "Verbs is the name of the programming interface for "
                    "RDMA. Hardly any program uses it directly. A library "
                    "does that on the program's behalf. The setup "
                    "goes through the kernel, so it matters how many transfers share one "
                    "setup, and it is the library that decides that."
                ),
                expert=(
                    "Applications rarely call verbs; a library does, and "
                    "it decides how well setup is amortized."
                ),
            )
        ),
        limits="The library must be built with RDMA and GPU-memory support.",
        region_ids=["app-a", "app-b"],
        options=[
            CatalogOption(
                id="nccl",
                name="NCCL",
                summary="NVIDIA's library for collective operations between GPUs, used by training frameworks.",
                details=(
                    L(
                        standard=(
                            "NCCL (NVIDIA Collective Communications Library) "
                            "implements the operations distributed training "
                            "needs, such as all-reduce, the summing of gradients "
                            "across every GPU. Between servers it uses RDMA with "
                            "GPU memory where available; NVIDIA's documentation "
                            "says it uses dma-buf by default when the kernel and "
                            "drivers support it. It registers its buffers once "
                            "and reuses them, which is the reuse step of the "
                            "trace."
                        ),
                        novice=(
                            "NCCL, the NVIDIA Collective Communications "
                            "Library, is software that training programs "
                            "use when many GPUs have to work as a group. "
                            "It carries out the group operations that "
                            "training needs. The best known is "
                            "all-reduce, which adds up the gradients, the "
                            "corrections each GPU has worked out, across "
                            "every GPU. Between servers it uses RDMA "
                            "directly on GPU memory where that is "
                            "available. NVIDIA's documentation says it "
                            "uses dma-buf by default when the kernel and "
                            "the drivers support it. It registers its "
                            "memory once and then uses it again and "
                            "again. That is the reuse step in the trace."
                        ),
                        expert=(
                            "NCCL implements the collectives of "
                            "distributed training, such as all-reduce "
                            "over gradients. Between servers it uses RDMA "
                            "with GPU memory where available, dma-buf by "
                            "default when supported (NVIDIA). It "
                            "registers once and reuses: the trace's reuse "
                            "step."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mpi-ucx",
                name="MPI over UCX",
                summary="The message-passing interface of scientific computing, with RDMA underneath.",
                details=(
                    "MPI (Message Passing Interface) is the standard way "
                    "scientific codes communicate, and UCX is a "
                    "communication framework commonly underneath it that "
                    "selects RDMA transports and caches memory "
                    "registrations. NVIDIA's datasheet also lists adapter "
                    "features aimed at MPI: burst-buffer offloads, "
                    "collective operations, enhanced atomic operations, "
                    "and offloads for the rendezvous protocol used for "
                    "large messages."
                ),
            ),
            CatalogOption(
                id="gpudirect-storage",
                name="GPUDirect Storage",
                summary="The same idea pointed at storage: data from a drive or a storage server lands in GPU memory.",
                details=(
                    "NVIDIA describes GPUDirect Storage as a direct data "
                    "path between local or remote storage and GPU memory "
                    "that avoids extra copies through a bounce buffer in "
                    "the processor's memory. For remote storage the "
                    "network leg is RDMA through an adapter like this "
                    "one. The DellExascale/ twin describes the storage "
                    "system at the other end of that path."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="fabric",
        name="Fabric",
        blurb=(
            L(
                standard=(
                    "The adapter is one end of a link. What is on the other end "
                    "decides whether RDMA's assumption, that packets are not "
                    "dropped under load, holds."
                ),
                novice=(
                    "The adapter is only one end of a connection. RDMA "
                    "counts on the network not throwing packets away when "
                    "it is busy. Whether that holds depends on what is at "
                    "the other end: the switches and the kind of network "
                    "they make."
                ),
                expert=(
                    "RDMA assumes no drops under load; the fabric at the "
                    "other end decides whether that holds."
                ),
            )
        ),
        limits="Switches and cables are separate products.",
        region_ids=["wire"],
        options=[
            CatalogOption(
                id="quantum-x800",
                name="Quantum-X800 InfiniBand",
                summary="NVIDIA's 800 Gb/s InfiniBand switches; ConnectX-8 is the adapter NVIDIA named for the platform.",
                details=(
                    "NVIDIA announced the Quantum-X800 platform on March 18, "
                    "2024, with ConnectX-8 as its adapter. Lossless delivery is "
                    "built into the link layer through credits. See the "
                    "DellQuantumX800/ twin, which traces the fabric side: "
                    "the subnet manager that programs routes and then "
                    "leaves the data path, the same move this twin makes "
                    "one layer down."
                ),
            ),
            CatalogOption(
                id="spectrum-x",
                name="Spectrum-X Ethernet",
                summary="NVIDIA's Ethernet platform for AI: Spectrum switches with SuperNICs doing congestion control at the ends.",
                details=(
                    "On Ethernet the adapter does more of the fabric's "
                    "work: it takes part in congestion control and in "
                    "reordering packets that adaptive routing has sent "
                    "over different paths. NVIDIA claims Spectrum-X "
                    "accelerates generative AI network performance by "
                    "1.6x over off-the-shelf Ethernet; the figure is "
                    "NVIDIA's. See the DellPowerSwitchSN6000/ twin for "
                    "the fabric."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="offloads",
        name="Security and timing",
        blurb=(
            L(
                standard=(
                    "Work the adapter can do in hardware besides transport. None "
                    "of it is on this twin's trace; it is listed so the picture "
                    "of the card is complete."
                ),
                novice=(
                    "Besides running the transport, the adapter can do "
                    "several other jobs in its own hardware, taking them "
                    "off the server's processor. None of them appears in "
                    "this twin's trace. They are listed so that the "
                    "description of the card is complete."
                ),
                expert=(
                    "Other hardware offloads. None are in the trace; "
                    "listed for completeness."
                ),
            )
        ),
        limits="Feature availability depends on firmware and driver versions.",
        region_ids=["nic-a", "nic-b"],
        options=[
            CatalogOption(
                id="inline-crypto",
                name="Inline encryption",
                summary="IPsec and PSP encryption performed in the adapter as packets pass.",
                details=(
                    L(
                        standard=(
                            "NVIDIA's manual lists acceleration for IPsec and PSP "
                            "(a data center encryption protocol) so that traffic "
                            "can be encrypted on the wire without the host "
                            "processor doing the cipher work. With the kernel out "
                            "of the data path, encryption has to happen in the "
                            "adapter or not at all, which is why it belongs on "
                            "the card."
                        ),
                        novice=(
                            "NVIDIA's manual lists hardware help for two "
                            "kinds of encryption, IPsec and PSP. PSP is "
                            "an encryption method made for data centers. "
                            "With this, traffic can be scrambled as it "
                            "goes onto the cable without the server's "
                            "processor doing the arithmetic. There is a "
                            "reason this job sits on the card. With RDMA "
                            "the kernel is no longer on the route the "
                            "data takes. So if the data is to be "
                            "encrypted at all, the adapter is the only "
                            "place left to do it."
                        ),
                        expert=(
                            "IPsec and PSP acceleration in the adapter "
                            "(NVIDIA's manual), so the host does no "
                            "cipher work. With the kernel out of the data "
                            "path, encryption happens in the adapter or "
                            "not at all."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="timing",
                name="Precision timing",
                summary="A hardware clock for the Precision Time Protocol, and Synchronous Ethernet.",
                details=(
                    "The manual lists a hardware PTP clock, "
                    "pulse-per-second input and output, and SyncE. These "
                    "serve telecom and measurement uses more than AI "
                    "training. The DellPowerEdgeXR8720t/ twin shows a "
                    "workload where clock lock comes before anything "
                    "else."
                ),
            ),
            CatalogOption(
                id="secure-boot",
                name="Secure boot and firmware update",
                summary="The adapter verifies its own firmware before running it.",
                details=(
                    "The manual lists secure boot and secure firmware "
                    "update, and management by the server's baseboard "
                    "management controller over the usual sideband "
                    "protocols. A device that can write to memory by key "
                    "has to be trusted, and this is part of how that "
                    "trust is established."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="generation",
        name="Generation",
        blurb=(
            L(
                standard=(
                    "Where ConnectX-8 sits in the family, since a twin written "
                    "about one generation should say what replaced what."
                ),
                novice=(
                    "ConnectX-8 is one generation in a family of "
                    "adapters. A twin written about one generation ought "
                    "to say which generation came before it and which "
                    "comes after."
                ),
                expert=(
                    "ConnectX-8's place in the family: what replaced "
                    "what."
                ),
            )
        ),
        limits="Each generation pairs with a switch generation.",
        region_ids=["nic-a", "nic-b", "wire"],
        options=[
            CatalogOption(
                id="connectx-8",
                name="ConnectX-8 SuperNIC",
                summary="Up to 800 Gb/s, PCIe Gen6; announced in 2024 and shipping.",
                details=(
                    "The subject of this twin. NVIDIA named it as the "
                    "adapter of the Quantum-X800 platform in March 2024 "
                    "and said the platform would be available the "
                    "following year. In May 2025 NVIDIA described it as "
                    "in full production and integrated with its HGX B300 "
                    "and GB300 NVL72 systems. It is sold as cards, and "
                    "NVIDIA has published firmware releases for it "
                    "through 2025 and 2026 (40.51.1002 was current in "
                    "November 2026). It is the adapter of the Blackwell "
                    "generation of GPU systems."
                ),
            ),
            CatalogOption(
                id="connectx-9",
                name="ConnectX-9 SuperNIC",
                summary="The successor: up to 1.6 Tb/s per GPU (NVIDIA), for the Vera Rubin generation.",
                details=(
                    "NVIDIA's product page says ConnectX-9 delivers up to "
                    "1.6 Tb/s of throughput per GPU. Its datasheet gives "
                    "one device the same 800 Gb/s total as ConnectX-8, "
                    "and unlike ConnectX-8 lists 800 Gb/s on a single "
                    "port for Ethernet as well as InfiniBand; the "
                    "1.6 Tb/s is what reaches one Rubin GPU. NVIDIA's "
                    "first firmware release notes for it, a "
                    "general-availability release of February 2026, say "
                    "it provides the same feature set as the ConnectX-8, "
                    "and releases have followed through November 2026 "
                    "(82.50.1300). It belongs to the Vera Rubin platform, "
                    "which NVIDIA said in May 2026 was ramping into full "
                    "production. The idea this twin traces is unchanged "
                    "by the speed."
                ),
            ),
        ],
    ),
]
