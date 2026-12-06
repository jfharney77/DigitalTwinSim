"""Path-anatomy data: one buffer's route between two GPU servers through a
pair of NVIDIA ConnectX-8 SuperNICs.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. The drawing is a
logical map of where bytes can go, not a photograph of a card or a board.

Read it in three rows. Across the top, user space: the application on each
server. In the middle, the kernel: host RAM, the TCP/IP stack with its socket
buffers, and the RDMA control path. Across the bottom, the hardware row:
GPU memory, PCIe, the ConnectX-8, the 800 Gb/s link, and the mirror image on
the far server. Three geometry lessons, all pinned by tests:

- the RDMA path is the bottom row and nothing else, read left to right;
- every kernel region and host RAM sit strictly above that row, off the path;
- the socket path (the counterfactual) has to climb out of the row to reach
  them, twice.

The two paths are data too (``ANATOMY.paths``). The engine counts copies and
kernel crossings from them, and the frontend draws them.
"""

from __future__ import annotations

from .leveling import L
from .models import DataPath, PathAnatomy, PathRegion, Photo, SourceLink, Stat

# Photographs of real parts, attached to the regions they illustrate. Local
# files under frontend/public/photos, fetched and locked by
# scripts/fetch_images.py (images.json, photos.lock.json); url, caption and
# credit are literals copied from the lock.
PHOTO_CONNECTX3_CARD = Photo(
    url="/photos/connectx3-card-1600.webp",
    caption=(
        "Not a ConnectX-8: a Mellanox ConnectX-3 adapter (model CX311A, one "
        "10 Gb/s port), an ancestor five generations back in the same line, "
        "from before NVIDIA bought Mellanox. The shape of the job is "
        "unchanged: a PCIe edge connector on one side, a cage for the cable "
        "on the other, one chip under the heatsink between them."
    ),
    credit="Fastily · CC BY-SA 4.0 · Wikimedia Commons",
)
PHOTO_CONNECTX7_PORTS_DGX_SPARK = Photo(
    url="/photos/connectx7-ports-dgx-spark-1600.webp",
    caption=(
        "Not a ConnectX-8: the back of an NVIDIA DGX Spark desktop. The two "
        "wide cages on the right are the QSFP ports of its built-in "
        "ConnectX-7, the generation before. A cable between two cages like "
        "these is the link this twin's transfer crosses."
    ),
    credit="Daniel Lu (User:dllu) · CC BY-SA 4.0 · Wikimedia Commons",
)

# The only shipped visual is a self-contained schematic drawn for this
# project — not an NVIDIA product image — with an honest credit line.
PATH_ILLO = Photo(
    url="/connectx8-data-path.svg",
    caption=(
        "Two paths for the same bytes, schematically: RDMA stays in the "
        "hardware row from GPU memory to GPU memory; a socket climbs "
        "through host RAM and the kernel on both servers."
    ),
    credit="Schematic illustration by this project — not an NVIDIA product image",
)

# Published by NVIDIA (ConnectX-8 SuperNIC user manual and product page).
LINK_GBPS = 800

# Row geometry, shared with the tests through the regions themselves.
_USER_Y, _USER_H = 4.0, 10.0
_KERNEL_Y, _KERNEL_H = 19.0, 12.0
_DATA_Y, _DATA_H = 38.0, 14.0
_WIDTH, _HEIGHT = 100.0, 58.0


def _mirror(x: float, w: float) -> float:
    """Server B is server A reflected about the centre line."""
    return _WIDTH - x - w


def _side(side: str) -> tuple[str, str, str]:
    """(suffix, name, role) for a server."""
    return ("a", "A", "sending") if side == "a" else ("b", "B", "receiving")


def _server_regions(side: str) -> list[PathRegion]:
    sfx, name, role = _side(side)

    def x(ax: float, w: float) -> float:
        return ax if side == "a" else _mirror(ax, w)

    far = "B" if side == "a" else "A"
    return [
        PathRegion(
            id=f"app-{sfx}",
            kind="application",
            label=f"Application {name} (user space)",
            x=x(4, 34), y=_USER_Y, w=34, h=_USER_H,
            description=(
                L(
                    standard=(
                        f"The {role} server's application: a training or inference "
                        f"process in user space, the unprivileged part of the "
                        f"machine where ordinary programs run. It asks the kernel to "
                        f"set the connection up, and after that it drives the "
                        f"adapter itself. To move data it writes a small work "
                        f"request into a queue the adapter reads, and it learns the "
                        f"result by reading a completion queue. Both queues are "
                        f"memory the kernel mapped into the process during setup, "
                        f"so neither action is a system call. The application "
                        f"handles descriptions of the data. The data never passes "
                        f"through it."
                    ),
                    novice=(
                        f"This is the program running on the {role} "
                        "server, a program that trains an AI model or "
                        "uses one to answer requests. It runs in user "
                        "space. That is the ordinary, unprivileged part "
                        "of a computer where normal programs live, as "
                        "opposed to the kernel, the protected core of the "
                        "operating system. The program asks the kernel to "
                        "set the connection up. After that it works the "
                        "network adapter by itself. To move data, it "
                        "writes a short note, called a work request, into "
                        "a queue that the adapter reads. To find out what "
                        "happened, it reads a second queue, the "
                        "completion queue. Both queues are pieces of "
                        "memory that the kernel made visible to the "
                        "program during setup. So neither writing the "
                        "note nor reading the result needs a system call, "
                        "which is the slow step of asking the kernel to "
                        "do something. The program only ever handles "
                        "descriptions of the data: where it is and how "
                        "big it is. The data itself never passes through "
                        "the program."
                    ),
                    expert=(
                        f"The {role} server's user-space application. The "
                        "kernel sets the connection up; after that the "
                        "application posts work requests to a queue the "
                        "adapter reads and polls a completion queue, both "
                        "mapped into the process, so neither is a system "
                        "call. It handles descriptors, never payload."
                    ),
                )
            ),
        ),
        PathRegion(
            id=f"host-ram-{sfx}",
            kind="hostmemory",
            label="Host RAM",
            x=x(4, 10), y=_KERNEL_Y, w=10, h=_KERNEL_H,
            description=(
                L(
                    standard=(
                        f"Server {name}'s system memory, the DDR beside the host "
                        f"processors. A socket transfer of a GPU buffer stages the "
                        f"bytes here: the GPU's contents are first copied into a "
                        f"buffer in host RAM, because the socket interface takes a "
                        f"pointer to host memory. With GPUDirect RDMA the adapter "
                        f"reads and writes GPU memory directly, so this block is "
                        f"never lit in the trace. It is drawn because the socket "
                        f"path on the same map has to pass through it."
                    ),
                    novice=(
                        f"This is server {name}'s main memory, the "
                        "ordinary DDR memory beside its processors. When "
                        "a block of data held on a GPU is sent the "
                        "ordinary way, through a socket, the data has to "
                        "stop here first. The socket interface, the usual "
                        "way programs send data over a network, only "
                        "accepts data that sits in main memory. So the "
                        "contents of the GPU are first copied into a "
                        "holding area here. With GPUDirect RDMA the "
                        "adapter reads and writes the GPU's memory "
                        "directly, and this block is never lit in the "
                        "trace. It is drawn on the map because the socket "
                        "route has to pass through it."
                    ),
                    expert=(
                        f"Server {name}'s DDR. A socket transfer of a GPU "
                        "buffer stages here, since sockets take a host "
                        "pointer. With GPUDirect RDMA the adapter "
                        "addresses GPU memory directly, so this is never "
                        "lit in the trace; it is drawn for the socket "
                        "path."
                    ),
                )
            ),
        ),
        PathRegion(
            id=f"tcp-stack-{sfx}",
            kind="kernelstack",
            label="TCP/IP stack",
            x=x(15, 11), y=_KERNEL_Y, w=11, h=_KERNEL_H,
            description=(
                L(
                    standard=(
                        f"Server {name}'s kernel network stack and its socket "
                        f"buffers. On a socket, every message enters the kernel "
                        f"through a system call (send on one server, recv on the "
                        f"other), and the kernel copies the payload between the "
                        f"application's buffer and its own socket buffer before the "
                        f"adapter sees it. RDMA does the transport's work, ordering, "
                        f"acknowledgement and retransmission, in the adapter "
                        f"instead, so this block is never lit in the trace either."
                    ),
                    novice=(
                        f"This is the part of server {name}'s kernel that "
                        "handles ordinary network traffic, along with the "
                        "holding areas it keeps for sockets. The kernel "
                        "is the protected core of the operating system. "
                        "On a socket, every message has to go into the "
                        "kernel through a system call, a request that is "
                        "slow compared with ordinary work. The sending "
                        "server calls send and the receiving server calls "
                        "recv. Each time, the kernel copies the data "
                        "between the program's own memory and the "
                        "kernel's holding area before the adapter ever "
                        "sees it. A network transport also has duties: "
                        "keeping data in order, confirming that it "
                        "arrived, and sending again whatever was lost. "
                        "With RDMA the adapter does all of that itself. "
                        "So this block is never lit in the trace either."
                    ),
                    expert=(
                        f"Server {name}'s kernel network stack and socket "
                        "buffers. Sockets cost a system call per message "
                        "(send, recv) and a copy between application and "
                        "socket buffer. RDMA moves ordering, "
                        "acknowledgement and retransmission into the "
                        "adapter, so this is never lit either."
                    ),
                )
            ),
        ),
        PathRegion(
            id=f"rdma-control-{sfx}",
            kind="control",
            label="RDMA control",
            x=x(27, 11), y=_KERNEL_Y, w=11, h=_KERNEL_H,
            description=(
                L(
                    standard=(
                        f"Server {name}'s kernel RDMA subsystem and the adapter's "
                        f"kernel driver: the control path. This is the kernel work "
                        f"RDMA does not remove. It opens the device, creates the "
                        f"protection domain, the completion queue and the queue "
                        f"pair, pins the memory to be transferred so its physical "
                        f"address cannot change, and gives the adapter a translation "
                        f"table for it. For GPU memory the pinning is done with the "
                        f"GPU driver (through the kernel's dma-buf sharing "
                        f"interface, or NVIDIA's older nvidia-peermem module). It "
                        f"is lit during setup and teardown and dark while data "
                        f"moves. Server {far} has the same block doing the same job."
                    ),
                    novice=(
                        f"This is the part of server {name}'s kernel that "
                        "sets RDMA up, together with the adapter's "
                        "driver, the kernel's own program for talking to "
                        "the adapter. It is called the control path, and "
                        "it is the kernel work that RDMA does not take "
                        "away. It opens the adapter. It creates the "
                        "objects the connection needs, named the "
                        "protection domain, the completion queue and the "
                        "queue pair. It pins the memory that is going to "
                        "be sent. Pinning means fixing the memory in "
                        "place so that its physical address cannot change "
                        "while the adapter is using it. Then it gives the "
                        "adapter a table for finding that memory. When "
                        "the memory belongs to a GPU, the pinning is done "
                        "together with the GPU's driver. That goes "
                        "through the kernel's standard way of sharing "
                        "memory between drivers, called dma-buf, or "
                        "through an older NVIDIA module called "
                        "nvidia-peermem. This block is lit while the "
                        "connection is being set up and while it is being "
                        "taken down. It is dark while data moves. Server "
                        f"{far} has the same block doing the same job."
                    ),
                    expert=(
                        f"Server {name}'s kernel RDMA subsystem and "
                        "adapter driver: the control path RDMA keeps. "
                        "Opens the device, creates the PD, CQ and QP, "
                        "pins the memory and hands the adapter its "
                        "translation table; for GPU memory via the GPU "
                        "driver (dma-buf, or legacy nvidia-peermem). Lit "
                        "in setup and teardown, dark in the data phase. "
                        f"Mirrored on server {far}."
                    ),
                )
            ),
        ),
        PathRegion(
            id=f"gpu-mem-{sfx}",
            kind="gpumemory",
            label="GPU memory",
            x=x(4, 13), y=_DATA_Y, w=13, h=_DATA_H,
            description=(
                L(
                    standard=(
                        f"The GPU's own memory on server {name}, "
                        + (
                            "holding the tensor to be sent. "
                            if side == "a"
                            else "where the tensor is to arrive. "
                        )
                        + "Before any byte moves, the region holding the tensor is "
                        "pinned and registered with the adapter, which then holds "
                        "the bus addresses it needs to reach those pages over PCIe "
                        "by direct memory access (DMA). NVIDIA calls this GPUDirect "
                        "RDMA. Pinned memory is the honest cost: it cannot be "
                        "paged, moved or handed to another job until it is "
                        "deregistered."
                    ),
                    novice=(
                        f"This is the GPU's own memory on server {name}, "
                        f"{'which holds the tensor that is going to be sent' if side == 'a' else 'where the tensor is going to arrive'}. "
                        "A tensor is a large block of numbers, the form "
                        "in which AI work keeps its data. Before a single "
                        "byte moves, the part of memory that holds the "
                        "tensor is pinned, which means fixed in place, "
                        "and registered with the network adapter. The "
                        "adapter then has the addresses it needs to reach "
                        "that memory directly across PCIe, the wiring "
                        "that connects the parts inside a server. "
                        "Reaching memory directly like this is called "
                        "direct memory access, or DMA, and NVIDIA's name "
                        "for doing it with GPU memory is GPUDirect RDMA. "
                        "Pinned memory is the honest cost of the method. "
                        "Until it is released again, the system cannot "
                        "move it, cannot swap it out, and cannot give it "
                        "to another job."
                    ),
                    expert=(
                        f"GPU memory on server {name}, "
                        f"{'the source of the tensor' if side == 'a' else 'the destination of the tensor'}. "
                        "The region is pinned and registered first, "
                        "giving the adapter bus addresses for DMA over "
                        "PCIe: GPUDirect RDMA. The cost is pinned memory, "
                        "which cannot be paged, moved or reassigned until "
                        "deregistered."
                    ),
                )
            ),
        ),
        PathRegion(
            id=f"pcie-{sfx}",
            kind="pcie",
            label="PCIe",
            x=x(18.5, 6), y=_DATA_Y, w=6, h=_DATA_H,
            description=(
                L(
                    standard=(
                        f"The PCI Express link between the GPU and the adapter on "
                        f"server {name}. The ConnectX-8 connects through a PCIe "
                        f"Gen6 x16 edge connector (64 GT/s per lane, per NVIDIA's "
                        f"user manual), and the adapter's DMA reads and writes of "
                        f"GPU memory travel here as peer-to-peer traffic between "
                        f"two PCIe devices, without the host processor handling the "
                        f"payload. NVIDIA's GPUDirect RDMA guide states the main "
                        f"limitation: the GPU and the adapter must share the same "
                        f"upstream PCIe root complex, and a path through PCIe "
                        f"switches only performs best. How that is arranged "
                        f"depends on the server."
                    ),
                    novice=(
                        "PCI Express, or PCIe, is the wiring that "
                        "connects the parts inside a server. This is the "
                        "PCIe link between the GPU and the network "
                        f"adapter on server {name}. The ConnectX-8 plugs "
                        "in through an edge connector with sixteen lanes "
                        "of the Gen6 version of PCIe, each lane running "
                        "at 64 GT/s according to NVIDIA's user manual. "
                        "When the adapter reads or writes the GPU's "
                        "memory, the data travels along here straight "
                        "from one device to the other. This is called "
                        "peer-to-peer traffic, and the server's main "
                        "processor does not handle the data at all. "
                        "NVIDIA's GPUDirect RDMA guide states the main "
                        "limit. The GPU and the adapter have to hang off "
                        "the same root complex, the point where PCIe "
                        "meets the processor. And the guide says the best "
                        "performance comes only when the route between "
                        "them runs purely through PCIe switches. How that "
                        "is arranged depends on the server."
                    ),
                    expert=(
                        "The PCIe link between GPU and adapter on server "
                        f"{name}: Gen6 x16, 64 GT/s per lane (NVIDIA's "
                        "user manual). The adapter's DMA to GPU memory "
                        "crosses as peer-to-peer traffic with no host "
                        "processor in the payload path. Per NVIDIA's "
                        "GPUDirect RDMA guide both devices must share an "
                        "upstream root complex, and only a switch-only "
                        "path performs best. Server-dependent."
                    ),
                )
            ),
        ),
        PathRegion(
            id=f"nic-{sfx}",
            kind="nic",
            label="ConnectX-8",
            x=x(26, 12), y=_DATA_Y, w=12, h=_DATA_H,
            description=(
                L(
                    standard=(
                        f"Server {name}'s ConnectX-8 SuperNIC. It carries up to "
                        f"800 Gb/s of InfiniBand or Ethernet, and it implements the "
                        f"RDMA transport in hardware: it reads work requests from "
                        f"the queue the application writes, fetches the payload "
                        f"from registered memory by DMA, packetizes it, and handles "
                        f"acknowledgement and retransmission itself. On the "
                        f"receiving side it checks each arriving packet against the "
                        f"registration (the key and the bounds) and writes the "
                        f"payload straight to its destination. It does the work "
                        f"the kernel's TCP stack does on a socket."
                    ),
                    novice=(
                        f"This is server {name}'s ConnectX-8, a network "
                        "adapter that NVIDIA calls a SuperNIC. It carries "
                        "up to 800 Gb/s over either of two kinds of "
                        "network, InfiniBand or Ethernet. What makes it "
                        "special is that the RDMA transport is built into "
                        "its hardware. It reads the work requests from "
                        "the queue the program writes to. It fetches the "
                        "data straight from the registered memory. It "
                        "cuts the data into packets, and it deals with "
                        "confirming arrival and sending lost packets "
                        "again, all without help. On the receiving side "
                        "it checks every packet that arrives against the "
                        "registration, making sure the key is right and "
                        "the address is inside the permitted range. Then "
                        "it writes the data straight to where it is meant "
                        "to go. In short, it does the work that the "
                        "kernel's TCP network stack does for a socket."
                    ),
                    expert=(
                        f"Server {name}'s ConnectX-8 SuperNIC: up to 800 "
                        "Gb/s InfiniBand or Ethernet, RDMA transport in "
                        "hardware. It consumes work requests, fetches "
                        "payload from registered memory by DMA, "
                        "packetizes, and handles ACKs and retransmission. "
                        "On receive it checks key and bounds and writes "
                        "straight to the destination. The kernel TCP "
                        "stack's job, done in the adapter."
                    ),
                )
            ),
        ),
    ]


_REGIONS = (
    _server_regions("a")
    + [
        PathRegion(
            id="wire",
            photo=PHOTO_CONNECTX7_PORTS_DGX_SPARK,
            kind="link",
            label="800 Gb/s link",
            x=40, y=_DATA_Y, w=20, h=_DATA_H,
            description=(
                L(
                    standard=(
                        "The link between the two adapters: one 800 Gb/s InfiniBand "
                        "XDR connection in this twin, standing for the cables and "
                        "whatever switches sit between the servers (a Quantum-X800 "
                        "InfiniBand fabric, or Spectrum-X Ethernet at 2 × 400 Gb/s "
                        "with RoCE, which is RDMA carried over Ethernet). RDMA "
                        "needs the fabric not to drop packets under load; how each "
                        "fabric arranges that is the subject of the "
                        "DellQuantumX800/ and DellPowerSwitchSN6000/ twins. It is "
                        "the only block that belongs to neither server."
                    ),
                    novice=(
                        "This is the link between the two adapters. In "
                        "this twin it is a single InfiniBand connection "
                        "of the XDR generation, running at 800 Gb/s. It "
                        "stands for the cables and for whatever switches "
                        "sit between the two servers. Those might be a "
                        "Quantum-X800 InfiniBand network. Or they might "
                        "be a Spectrum-X Ethernet network running two "
                        "connections of 400 Gb/s with RoCE, which is RDMA "
                        "carried over Ethernet. RDMA depends on the "
                        "network not throwing packets away when it gets "
                        "busy. Each kind of network arranges that "
                        "differently, and that is the subject of the "
                        "DellQuantumX800/ and DellPowerSwitchSN6000/ "
                        "twins. This is the only block on the map that "
                        "belongs to neither server."
                    ),
                    expert=(
                        "The link: one 800 Gb/s InfiniBand XDR connection "
                        "here, standing for cables and switches "
                        "(Quantum-X800, or Spectrum-X Ethernet at 2 × 400 "
                        "Gb/s with RoCE). RDMA needs a fabric that does "
                        "not drop under load; see the DellQuantumX800/ "
                        "and DellPowerSwitchSN6000/ twins. The only block "
                        "belonging to neither server."
                    ),
                )
            ),
        )
    ]
    + _server_regions("b")
)

RDMA_PATH = DataPath(
    id="rdma",
    kind="rdma",
    label="RDMA with GPUDirect",
    region_ids=[
        "gpu-mem-a", "pcie-a", "nic-a", "wire", "nic-b", "pcie-b", "gpu-mem-b",
    ],
    description=(
        L(
            standard=(
                "GPU memory, PCIe, adapter, link, adapter, PCIe, GPU memory. The "
                "bytes stay in the hardware row. They are never written into host "
                "RAM and no system call is made per message."
            ),
            novice=(
                "The route the data takes with RDMA: out of the GPU's "
                "memory, across PCIe to the adapter, over the link to the "
                "other adapter, across PCIe again, and into the other "
                "GPU's memory. On the map the bytes never leave the "
                "bottom row, the hardware. They are never written into "
                "the server's main memory. And the program never has to "
                "make a system call, a request to the operating system's "
                "kernel, for a message."
            ),
            expert=(
                "GPU memory, PCIe, adapter, link, adapter, PCIe, GPU "
                "memory. Hardware row only: no host RAM, no per-message "
                "system call."
            ),
        )
    ),
)

SOCKET_PATH = DataPath(
    id="socket",
    kind="socket",
    label="TCP socket (counterfactual)",
    region_ids=[
        "gpu-mem-a", "pcie-a", "host-ram-a", "tcp-stack-a", "nic-a", "wire",
        "nic-b", "tcp-stack-b", "host-ram-b", "pcie-b", "gpu-mem-b",
    ],
    description=(
        L(
            standard=(
                "The same transfer through send and recv. The GPU buffer is copied "
                "into host RAM, the kernel copies it into a socket buffer, and the "
                "adapter sends it. On the far server the adapter writes it into a "
                "kernel buffer, the kernel copies it into the application's buffer "
                "in host RAM, and that is copied into the GPU. Each byte is written "
                "into host memory four times and each message costs two system "
                "calls. This is the plain socket path; zero-copy socket options "
                "exist and shorten it, and the twin does not model them."
            ),
            novice=(
                "The same transfer done the ordinary way, with the socket "
                "calls send and recv. First the data in the GPU is copied "
                "into the server's main memory. Then the kernel, the core "
                "of the operating system, copies it into its own holding "
                "area for the socket, and the adapter sends it. On the "
                "far server the adapter writes it into a holding area in "
                "the kernel. The kernel copies it into the program's "
                "memory, and from there it is copied into the GPU. Count "
                "it up: every byte is written into main memory four "
                "times, and every message costs two system calls, one on "
                "each server. This is the plain socket route. There are "
                "socket options that avoid some of the copying and make "
                "the route shorter. The twin does not model them."
            ),
            expert=(
                "The same transfer via send and recv: GPU to host RAM, to "
                "socket buffer, to adapter; then kernel buffer, "
                "application buffer in host RAM, GPU. Four host-memory "
                "writes per byte and two system calls per message. Plain "
                "sockets only; zero-copy options exist and are not "
                "modelled."
            ),
        )
    ),
)

ANATOMY = PathAnatomy(
    id="connectx-8",
    name="NVIDIA ConnectX-8 SuperNIC · one transfer between two GPU servers",
    vendor="NVIDIA",
    form_factor="PCIe half-height half-length card (C8180: one OSFP cage; C8240: two QSFP112); OCP 3.0 and embedded variants",
    generation="ConnectX-8 SuperNIC, 800 Gb/s InfiniBand and Ethernet, PCIe Gen6",
    year=2024,
    width=_WIDTH,
    height=_HEIGHT,
    overview=L(
        novice=(
            "A network card is the part of a computer that sends data to "
            "other computers. The ConnectX-8 is a very fast one, built for "
            "the machines that train and run AI models, and it can move 800 "
            "billion bits every second. This page is about how it moves "
            "them. Normally, when a program sends data, it hands the data "
            "to the operating system's core, the kernel, which copies it, "
            "wraps it up and passes it to the network card. That is safe "
            "and general, and every handover and copy takes time. AI "
            "servers keep their data in the memory of their graphics chips "
            "(GPUs), which adds two more copies: out of the GPU into "
            "ordinary memory before sending, and back in after receiving. "
            "This card supports a different arrangement, called RDMA. The "
            "kernel does the paperwork once: it locks the memory in place "
            "and tells the card where it is. Then it steps aside, and the "
            "card on one server reads the GPU's memory directly and the "
            "card on the other writes directly into the other GPU's memory. "
            "The map shows both servers. The bottom row is the route the "
            "data takes. The kernel sits in the row above, off that route. "
            "The honest cost is the paperwork: locking memory needs the "
            "kernel every time it is done, so programs do it once, and "
            "locked memory cannot be used for anything else."
        ),
        plain=(
            "The ConnectX-8 SuperNIC is NVIDIA's 800 Gb/s network adapter "
            "for AI servers, for InfiniBand or Ethernet. This twin follows "
            "one large tensor from the GPU memory of one server to the GPU "
            "memory of another. With an ordinary TCP socket, each message "
            "enters the kernel through a system call and is copied between "
            "buffers, and a GPU buffer must first be copied into host RAM. "
            "With RDMA (remote direct memory access) the kernel is used "
            "only to set up: it pins the memory so it cannot move, "
            "registers it with the adapter, and builds a connection object "
            "called a queue pair. After that the application talks to the "
            "adapter directly and the adapter reads and writes GPU memory "
            "over PCIe, which NVIDIA calls GPUDirect RDMA. The map draws "
            "the RDMA route as the bottom row and puts the kernel and host "
            "RAM above it. The cost is the setup, 26 kernel calls that "
            "are worth making once and not per message, and pinned memory "
            "that stays reserved."
        ),
        standard=(
            "The ConnectX-8 SuperNIC is NVIDIA's 800 Gb/s adapter for AI "
            "servers, InfiniBand or Ethernet, on PCIe Gen6. The twin's "
            "subject is one idea it serves: the kernel leaves the data "
            "path. A TCP socket takes a system call per message and copies "
            "the payload between an application buffer and a kernel socket "
            "buffer on each server, and a tensor in GPU memory has to be "
            "copied into host RAM before it can be sent at all. RDMA "
            "(remote direct memory access) moves the transport into the "
            "adapter. The kernel is used for setup only: it pins the "
            "memory, registers it with the adapter (producing the keys the "
            "two ends will use), and builds the queue pair, the connection "
            "object. From then on the application posts work requests to a "
            "queue mapped into its own address space and the adapter reads "
            "and writes registered memory by DMA. With GPUDirect RDMA that "
            "memory is the GPU's, so the bytes go GPU memory, PCIe, "
            "adapter, link, adapter, PCIe, GPU memory. That is the bottom "
            "row of the map. The kernel's blocks and host RAM sit in the "
            "row above and are dark while data moves. The same map carries "
            "the socket route as a counterfactual, and the trace counts "
            "both: zero writes into host memory and zero system calls per "
            "message, against four and two. The honest cost is setup. "
            "Registration is the operation NVIDIA calls expensive, "
            "\"taking up to milliseconds\" per pin, and tells applications "
            "to cache; the trace gives it 8 ms, the twin's choice inside "
            "that bound, against 640 ms for the transfer. It is paid per "
            "call and not per byte, and pinned memory is "
            "unavailable to anything else until it is released."
        ),
        technical=(
            "ConnectX-8 SuperNIC: up to 800 Gb/s (1 × 800 or 2 × 400), "
            "InfiniBand XDR and Ethernet, PCIe Gen6 x16, IBTA 1.7. The "
            "twin traces one 64 GB tensor (illustrative) between two GPU "
            "servers as RDMA writes over a reliable-connected queue pair "
            "with GPUDirect RDMA. Control path through the kernel: open "
            "device, allocate PD, create CQ and QP, register the GPU "
            "memory region (pin, program the adapter's translation table, "
            "return lkey/rkey), walk the QP RESET to INIT to RTR to RTS. "
            "Data path without it: user-space post to a mapped send queue "
            "and doorbell, adapter DMA against GPU memory over PCIe, "
            "hardware transport, user-space CQ poll. Path model on the "
            "map: RDMA path = the hardware row, 0 host-memory writes and 0 "
            "syscalls per message; plain socket path = 4 host-memory "
            "writes (D2H copy, user-to-skb copy, NIC DMA into skb, "
            "skb-to-user copy) and 2 syscalls. Registration is 8 ms "
            "(the twin's value inside NVIDIA's \"up to milliseconds\" per "
            "pin), below the 640 ms transfer; reuse of the "
            "registration costs no further kernel call. Timings, tensor "
            "size and message size are illustrative."
        ),
        expert=(
            "ConnectX-8, 800 Gb/s IB XDR / Ethernet, PCIe Gen6. One 64 GB "
            "tensor GPU-to-GPU via RC RDMA write + GPUDirect: kernel for "
            "PD/CQ/QP/MR and QP state only; data path is hardware row, 0 "
            "host-memory writes, 0 syscalls/message vs socket 4 and 2. "
            "Registration 8 ms, inside NVIDIA's bound. Timings illustrative."
        ),
    ),
    photo=PATH_ILLO,
    regions=_REGIONS,
    paths=[RDMA_PATH, SOCKET_PATH],
    stats=[
        Stat(label="Maximum speed", value="800 Gb/s, InfiniBand or Ethernet (NVIDIA)"),
        Stat(label="Port options", value="1 × 800 Gb/s InfiniBand XDR, or 2 × 400 Gb/s (C8180); 2 × QSFP112 at 400 GbE (C8240)"),
        Stat(label="Host interface", value="PCIe Gen6 x16 edge connector, 64 GT/s; the device has up to 48 lanes and an integrated PCIe switch (NVIDIA)"),
        Stat(label="NVIDIA's published pinning cost", value="\"up to milliseconds\" per pin: a bound, not a figure, and no region size given. The trace's 8 ms is the twin's choice inside it"),
        Stat(label="RDMA path in this twin", value="0 writes into host RAM, 0 system calls per message (computed from the map)"),
        Stat(label="Socket path on the same map", value="4 writes into host RAM, 2 system calls per message (plain send and recv)"),
        Stat(label="Tensor, message size, timings", value="64 GB, 1 GB, milliseconds: illustrative"),
        Stat(label="Card power draw", value="not in the public user manual; not quoted here"),
    ],
    sources=[
        SourceLink(
            label="NVIDIA — ConnectX-8 SuperNIC user manual, Introduction (800 Gb/s InfiniBand and Ethernet, RDMA and RoCE, PCIe Gen6)",
            url="https://networking-docs.nvidia.com/connectx8hw/introduction",
        ),
        SourceLink(
            label="NVIDIA — ConnectX-8 SuperNIC user manual, Specifications (C8180, C8180L, C8240; OSFP and QSFP112; PCIe Gen6 x16)",
            url="https://networking-docs.nvidia.com/connectx8hw/specifications",
        ),
        SourceLink(
            label="NVIDIA — Ethernet SuperNICs product page (up to 800 Gb/s total bandwidth; ConnectX-9 at up to 1.6 Tb/s per GPU)",
            url="https://www.nvidia.com/en-us/networking/products/ethernet/supernic",
        ),
        SourceLink(
            label="NVIDIA — ConnectX-8 SuperNIC user manual, PCIe Auxiliary Card Kit (Socket Direct: the card's 32-lane PCIe bus split into two 16-lane buses)",
            url="https://networking-docs.nvidia.com/connectx8hw/pcie-auxiliary-card-kit",
        ),
        SourceLink(
            label="NVIDIA — ConnectX-8 SuperNIC datasheet, September 2025 revision (PCIe Gen6 up to 48 lanes; InfiniBand 1 port x 800 Gb/s, Ethernet 400 Gb/s per port; 16 million I/O channels; MPI accelerations; OCP 3.0 and mezzanine forms)",
            url="https://resources.nvidia.com/en-us-accelerated-networking-resource-library/connectx-datasheet-c",
        ),
        SourceLink(
            label="NVIDIA Developer blog, May 18, 2025 — ConnectX-8 SuperNICs and PCIe Gen6 (48 lanes with an integrated PCIe Gen6 switch; in full production)",
            url="https://developer.nvidia.com/blog/nvidia-connectx-8-supernics-advance-ai-platform-architecture-with-pcie-gen6-connectivity/",
        ),
        SourceLink(
            label="NVIDIA — GPUDirect RDMA guide, CUDA documentation (same upstream PCIe root complex; pinning GPU memory takes up to milliseconds; lazy unpinning and registration caches; BAR size limits)",
            url="https://docs.nvidia.com/cuda/gpudirect-rdma/index.html",
        ),
        SourceLink(
            label="NVIDIA Developer — GPUDirect (RDMA gives PCIe devices direct access to GPU memory; the 10X figure is NVIDIA's)",
            url="https://developer.nvidia.com/gpudirect",
        ),
        SourceLink(
            label="Linux kernel documentation — Userspace verbs access (control through the kernel, fast path with no system call; pinned-memory accounting)",
            url="https://docs.kernel.org/infiniband/user_verbs.html",
        ),
        SourceLink(
            label="NVIDIA — GPU Operator: GPUDirect RDMA and GPUDirect Storage (dma-buf recommended over the legacy nvidia-peermem module)",
            url="https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-rdma.html",
        ),
        SourceLink(
            label="rdma-core — libibverbs manual pages and source (each control verb is a command to the kernel; ibv_reg_dmabuf_mr; the queue-pair state table)",
            url="https://github.com/linux-rdma/rdma-core/tree/master/libibverbs/man",
        ),
        SourceLink(
            label="Linux kernel source — drivers/infiniband/core/umem.c and umem_dmabuf.c (host pages are charged to RLIMIT_MEMLOCK; the dma-buf path makes no such charge)",
            url="https://github.com/torvalds/linux/tree/master/drivers/infiniband/core",
        ),
        SourceLink(
            label="NVIDIA — ConnectX-8 firmware release notes (general-availability releases; 40.51.1002 current in November 2026)",
            url="https://networking-docs.nvidia.com/connectx8fwrn",
        ),
        SourceLink(
            label="NVIDIA — ConnectX-9 firmware release notes (first release February 2026: the same feature set as ConnectX-8; 82.50.1300 current in November 2026)",
            url="https://networking-docs.nvidia.com/connectx9fwrn",
        ),
        SourceLink(
            label="NVIDIA — ConnectX-9 SuperNIC datasheet (800 Gb/s per port on InfiniBand and Ethernet; up to 1.6 Tb/s to Rubin GPUs)",
            url="https://resources.nvidia.com/en-us-accelerated-networking-resource-library/connectx-9-supernic-datasheet",
        ),
        SourceLink(
            label="NVIDIA newsroom — Quantum-X800 and Spectrum-X800 announcement, March 18, 2024 (ConnectX-8 named as the Quantum-X800 adapter; availability stated for the following year)",
            url="https://nvidianews.nvidia.com/news/networking-switches-gpu-computing-ai",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
TRANSFER_INTRO_TITLE = L(
    novice="What happens when one AI server sends a large block of data to another",
    plain="One tensor between two GPU servers, with the kernel out of the way",
    standard="The kernel leaves the data path: one tensor, GPU memory to GPU memory",
    technical="ConnectX-8: register, connect, RDMA write with GPUDirect, complete",
    expert="ConnectX-8 RDMA transfer trace",
)

TRANSFER_INTRO = L(
    novice=(
        "Two AI servers, and a 64 gigabyte block of numbers that has to get "
        "from the graphics chip in one to the graphics chip in the other. "
        "First the operating system does its paperwork on both machines: it "
        "locks the memory in place and tells each network card where to "
        "find it. That part needs the operating system. Then the operating system steps "
        "aside and the two cards move the data between themselves, straight "
        "from one chip's memory to the other's. Watch two counters stay at "
        "zero: how many times the data is copied through ordinary memory, "
        "and how many times the program has to ask the operating system for "
        "help per message. Beside them is the count for the ordinary way of "
        "sending data, worked out from the same map."
    ),
    plain=(
        "A 64 GB tensor (illustrative) moves from GPU memory on server A to "
        "GPU memory on server B. The kernel opens the device, pins and "
        "registers the memory, and connects a queue pair. Then it is out of "
        "the picture: the application posts requests straight to the "
        "adapter and the adapters move the bytes over an 800 Gb/s link. "
        "Host-memory copies and system calls per message both read zero "
        "while data moves. The counters beside them show what a plain TCP "
        "socket would have done, counted from the same map. Setup is 26 "
        "requests to the kernel, and a second tensor shows why they are "
        "made once."
    ),
    standard=(
        "One 64 GB tensor (illustrative) goes from GPU memory on server A "
        "to GPU memory on server B through two ConnectX-8 adapters and an "
        "800 Gb/s link. The kernel does the control path: device, "
        "protection domain, completion queue, queue pair, memory "
        "registration, and the queue pair's walk to ready-to-send. Then the "
        "kernel's blocks go dark and stay dark: hostMemoryCopies and "
        "kernelCrossingsPerMessage are zero on every step, computed from "
        "the path drawn on the map, while the socket counterfactual, "
        "computed from the other path on the same map, reads four and two. "
        "The honest cost is registration, which NVIDIA calls expensive "
        "(\"up to milliseconds\" per pin; 8 ms here, the twin's choice "
        "inside that bound) and says to cache. The second tensor reuses "
        "it and costs no kernel call at all."
    ),
    technical=(
        "Open (PD, CQ, QP), register 64 GB of GPU memory per side, connect "
        "(INIT, RTR, RTS), then 64 RDMA writes of 1 GB at 800 Gb/s with "
        "GPUDirect, CQ polled in user space, a second tensor over the same "
        "registration, teardown. controlPathKernelCalls is flat from armed "
        "through reuse; hostMemoryCopies and kernelCrossingsPerMessage are "
        "0 against a computed socket path of 4 and 2."
    ),
    expert=(
        "PD/CQ/QP, reg MR, RTS, 64 × 1 GB RDMA write, poll CQ, reuse, "
        "teardown. 0 host writes, 0 syscalls/message; socket path 4 and 2."
    ),
)

# Regions built by helpers take their photographs here.
_REGION_PHOTOS = {"nic-a": PHOTO_CONNECTX3_CARD}
for _region in ANATOMY.regions:
    if _region.id in _REGION_PHOTOS:
        _region.photo = _REGION_PHOTOS[_region.id]


# --- the moving payload (future_enhancements/11) -----------------------------
# One flow path, along the RDMA route the map already draws: through the
# hardware row, GPU memory to GPU memory. Its rate is the trace's own
# ``link_gbps``, so nothing moves until the transfer phase and nothing moves
# in a trace where no byte is delivered. The route runs in the lower part of
# each block (the same offset the frontend's drawn RDMA line uses), below
# the labels, which sit at the top of these tall blocks.
from twinkit.flow import FlowPath  # noqa: E402

#: Fraction of a block's height the RDMA route sits below its centre line.
RDMA_ROUTE_DROP = 0.28

_BY_ID = {r.id: r for r in ANATOMY.regions}

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(
        id="rdma-payload",
        kind="data",
        label="Payload, GPU memory to GPU memory",
        rate_field="link_gbps",
        unit="Gb/s",
        points=[
            (r.x + r.w / 2, r.y + r.h / 2 + r.h * RDMA_ROUTE_DROP)
            for r in (_BY_ID[i] for i in RDMA_PATH.region_ids)
        ],
    ),
]})
