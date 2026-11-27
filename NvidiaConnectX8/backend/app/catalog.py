"""The ConnectX-8 SuperNIC as a menu: what is fixed, what you choose, and why.

A network adapter has few hardware options and many software ones. The card
model fixes the cage and the link speeds; almost everything that decides
whether the kernel is in the data path is chosen above the card, by the
transport, by how memory is registered and by the library the application
uses. Categories map to anatomy regions via ``region_ids``;
``tests/test_catalog.py`` checks every id resolves.
"""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="card",
        name="Adapter model",
        blurb=(
            "The same ConnectX-8 device is sold as plug-in cards with "
            "different cages and built into server boards. The model "
            "decides the connector and the top link speed, not the RDMA "
            "behaviour."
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
            "ConnectX-8 runs InfiniBand or Ethernet on the same hardware. "
            "RDMA works on both; what differs is how the fabric keeps from "
            "dropping packets."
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
            ),
        ],
    ),
    CatalogCategory(
        id="host-interface",
        name="Host interface",
        blurb=(
            "The adapter can only move data as fast as it can reach "
            "memory, and it reaches memory over PCIe."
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
                    "NVIDIA's. The twin draws one x16 link per server."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="transport",
        name="Transport",
        blurb=(
            "The decision this twin is about: who runs the transport, the "
            "adapter or the kernel. Both are available on the same card "
            "at the same time."
        ),
        limits="An application chooses per connection.",
        region_ids=["app-a", "app-b", "tcp-stack-a", "tcp-stack-b", "nic-a", "nic-b"],
        options=[
            CatalogOption(
                id="rdma-verbs",
                name="RDMA through the verbs interface",
                summary="Queue pairs, registered memory, and a data path with no system call.",
                details=(
                    "Verbs is the programming interface for RDMA. The "
                    "application creates a queue pair, registers memory, "
                    "and then posts work requests, such as an RDMA write "
                    "naming local registered memory and a remote address "
                    "and key. The adapter runs the reliable transport. "
                    "The Linux kernel's own documentation describes the "
                    "split: resource management goes through the kernel, "
                    "and fast-path operations are typically done by "
                    "writing to hardware from user space with no system "
                    "call. The trace takes this option."
                ),
            ),
            CatalogOption(
                id="tcp-sockets",
                name="TCP sockets",
                summary="The ordinary path: a system call per message and a copy through a socket buffer.",
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="registration",
        name="Memory registration",
        blurb=(
            "What memory the adapter is allowed to reach directly, and how "
            "it is pinned. This is where the setup cost is paid."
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
                    "GPUDirect RDMA is NVIDIA's name for letting a PCIe "
                    "device such as a network adapter reach GPU memory "
                    "directly. NVIDIA's developer page says it removes the "
                    "system processors and the buffer copies through "
                    "system memory from the path, and claims 10X better "
                    "performance; that figure is NVIDIA's and comes with "
                    "no stated baseline. NVIDIA's GPU Operator "
                    "documentation recommends registering through dma-buf, "
                    "the kernel's standard interface for sharing buffers "
                    "between drivers, where the kernel and drivers support "
                    "it. NVIDIA's GPUDirect RDMA guide says pinning GPU "
                    "memory is expensive, \"taking up to milliseconds\", "
                    "gives no region size, and recommends keeping regions "
                    "pinned between transfers; the trace's 1.5 seconds for "
                    "64 GB is this twin's illustration, not NVIDIA's "
                    "figure. The guide also says the amount that can be "
                    "pinned is limited by the size of the memory window "
                    "(the BAR) the GPU exposes over PCIe, which differs "
                    "from GPU to GPU; the twin assumes 64 GB fits. The "
                    "trace takes this option."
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
                    "RDMA without GPUDirect registers a buffer in host "
                    "RAM. The kernel is still out of the data path and the "
                    "socket buffer copy is still gone, but a tensor that "
                    "lives in GPU memory has to be copied to that host "
                    "buffer first and from it afterwards. On the map that "
                    "route would visit host RAM once on each server: two "
                    "writes into host memory, where the trace has none "
                    "and the socket path has four."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="completion",
        name="Completion handling",
        blurb=(
            "How the application finds out that work is done. The choice "
            "trades a processor core against a system call."
        ),
        limits="Chosen per completion queue.",
        region_ids=["app-a", "app-b"],
        options=[
            CatalogOption(
                id="polling",
                name="Polling the completion queue",
                summary="The application reads the queue in a loop; no kernel involvement, one busy core.",
                details=(
                    "The completion queue is memory shared with the "
                    "adapter, so checking it is a read. A polling "
                    "application learns of a completion as soon as it is "
                    "written, at the price of a processor core that never "
                    "sleeps. The trace models polling, which is what "
                    "keeps its per-message kernel count at zero."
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
            "Few applications call verbs themselves. A library does, and "
            "the library decides how well the setup cost is amortized."
        ),
        limits="The library must be built with RDMA and GPU-memory support.",
        region_ids=["app-a", "app-b"],
        options=[
            CatalogOption(
                id="nccl",
                name="NCCL",
                summary="NVIDIA's library for collective operations between GPUs, used by training frameworks.",
                details=(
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
            "The adapter is one end of a link. What is on the other end "
            "decides whether RDMA's assumption, that packets are not "
            "dropped under load, holds."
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
            "Work the adapter can do in hardware besides transport. None "
            "of it is on this twin's trace; it is listed so the picture "
            "of the card is complete."
        ),
        limits="Feature availability depends on firmware and driver versions.",
        region_ids=["nic-a", "nic-b"],
        options=[
            CatalogOption(
                id="inline-crypto",
                name="Inline encryption",
                summary="IPsec and PSP encryption performed in the adapter as packets pass.",
                details=(
                    "NVIDIA's manual lists acceleration for IPsec and PSP "
                    "(a data center encryption protocol) so that traffic "
                    "can be encrypted on the wire without the host "
                    "processor doing the cipher work. With the kernel out "
                    "of the data path, encryption has to happen in the "
                    "adapter or not at all, which is why it belongs on "
                    "the card."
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
            "Where ConnectX-8 sits in the family, since a twin written "
            "about one generation should say what replaced what."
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
