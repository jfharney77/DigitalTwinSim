"""The server and its NVIDIA BlueField-3 DPU, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 58 coordinate space that the frontend renders as SVG. It is a
functional block diagram, a mental model of who can reach what, not a board
layout (project scope guardrail).

The drawing makes the twin's argument in space, around one boundary. On the
left is the host: the tenant's software, the tenant's operating system, the
server's processors and memory. That is everything a tenant with root can
touch. On the right is the DPU, a second computer on a PCIe card: its own Arm
cores, its own memory, its own operating system, a hardware packet pipeline
and its own management controller. Between them is one thin strip, the PCIe
link.

Two things are pinned by ``tests/test_anatomy.py`` because they are the
lesson. The network ports are on the far side of the DPU's packet pipeline,
so the host has no path to the network that does not go through the pipeline.
And the management port, the operator and the data-centre network are all
drawn right of the DPU, so the operator's path to the policy never touches
the host's side of the map.

The server's own management controller (an iDRAC on a Dell PowerEdge) sits on
the host's board but outside the host outline: it is the operator's, not the
tenant's.
"""

from __future__ import annotations

from .leveling import L
from .models import DpuAnatomy, DpuRegion, SourceLink, Stat

ANATOMY = DpuAnatomy(
    id="bluefield-3-dpu",
    name="NVIDIA BlueField-3 DPU",
    vendor="NVIDIA",
    form_factor=(
        "A PCIe card (half-height half-length or full-height half-length) "
        "that takes the place of a server's network adapter"
    ),
    generation="BlueField-3 (third generation); BlueField-4 announced October 2025",
    year=2026,
    width=100,
    height=58,
    overview=L(
        novice=(
            "A cloud company rents out whole servers. The customer, called a "
            "tenant, gets complete control of the machine: they install "
            "their own operating system and hold the administrator account, "
            "known as root. That raises a problem. The rules that keep one "
            "customer's network traffic away from another's, and the "
            "software that supplies each server's disk, are the cloud "
            "company's. If they ran on the rented server, the customer's "
            "root account could switch them off. A DPU, short for data "
            "processing unit, is the answer this twin draws. It is a network "
            "card that is also a complete second computer, with its own "
            "processor cores, its own memory, its own operating system and "
            "its own management socket. The cloud company's rules run "
            "there. The NVIDIA BlueField-3 is such a card. The twin follows "
            "one rented server: the card starts up first while the server "
            "is still off, the server is handed to the customer, packets "
            "flow, and then the customer's root account turns hostile and "
            "tries every route it has into the card. Two counters are worth "
            "watching, and both stay at zero: server cores spent on the "
            "cloud company's work, and rule changes made from the server. "
            "The second one is only true when the card is switched into a "
            "setting NVIDIA calls Zero Trust mode. As delivered, the card "
            "trusts the server more than that, and the twin shows what the "
            "same attack does then. The card also runs software of its own, "
            "which has had security flaws and needs updates like any "
            "computer."
        ),
        plain=(
            "A DPU (data processing unit) is a network card with a second "
            "computer on it. The NVIDIA BlueField-3 has up to 16 Arm "
            "processor cores, 32 GB of memory, its own operating system, a "
            "hardware packet pipeline and a separate management port. A "
            "cloud operator runs its networking, storage virtualisation and "
            "security policy on the card, not on the server the card is "
            "plugged into. So a tenant can be given the whole server, with "
            "root, and still not be able to touch the operator's policy. "
            "The twin follows one bare-metal tenant: the DPU boots first "
            "and on its own, the host is handed over, packets are processed "
            "in the DPU's hardware, and then root on the host tries six "
            "ways to change or get round the policy. Two counters are "
            "computed at every step and stay at zero: host cores spent on "
            "infrastructure, and policy changes from the host. The second "
            "holds in Zero Trust mode, which the operator has to switch on. "
            "In the mode the card ships in, three of the same six attempts "
            "succeed, and the twin shows that count beside the zero. The "
            "DPU's own software has also had vulnerabilities, and the trace "
            "names one."
        ),
        standard=(
            "The NVIDIA BlueField-3 is a data processing unit (DPU): a PCIe "
            "card that looks to a server like a network adapter and is in "
            "fact a second computer. NVIDIA's current datasheet (July 2025) lists up to 16 Arm "
            "Cortex-A78 cores, 32 GB of on-board DDR5 memory, one or "
            "two network ports at up to 400 Gb/s, 32 lanes of PCIe Gen "
            "5, "
            "hardware engines for packet processing and encryption, and a "
            "1GbE out-of-band management port. The twin's one idea is that "
            "the infrastructure runs on its own computer. A cloud "
            "operator's virtual switch, storage virtualisation and security "
            "policy run on the card's Arm cores and in its hardware "
            "pipeline, so a bare-metal tenant can own the host outright and "
            "the policy is still not the tenant's to change. Two hero "
            "counters carry the idea and both are computed, not typed in. "
            "Host cores spent on infrastructure is the sum of the cores of "
            "every infrastructure task placed in a host-side region of this "
            "map, and it is 0. Policy changes from the host is the number "
            "of the host's attempts on the card that succeeded, and it is 0 "
            "after six attempts are made and counted. The second zero "
            "belongs to a mode. NVIDIA documents three: NIC mode, in which "
            "the Arm cores are inactive and the card is an ordinary "
            "adapter; DPU mode, the default on DPU models, in which the Arm "
            "side owns the embedded switch; and Zero Trust mode, also "
            "called restricted mode, a variant of DPU mode in which the "
            "host is blocked from owning the ports, reading hardware "
            "counters, using the tracer, using the RShim interface and "
            "flashing firmware. NVIDIA's table calls both NIC mode and "
            "DPU mode host-trusted, and says the restriction takes "
            "effect only after the card is reset, with a power cycle "
            "recommended. The trace draws that power cycle as a step of "
            "its own, and it is the longest one. From there the trace runs in Zero Trust mode and the "
            "page shows the same six attempts under the other two. The copy "
            "does not claim the card cannot be broken: NVIDIA's July 2026 "
            "security bulletin (CVE-2026-65094) is in the trace. BlueField-4 was announced in October 2025 and has had an "
            "NVIDIA datasheet since June 2026; NVIDIA said to expect "
            "early availability with its Vera Rubin platforms in 2026, "
            "and no notice of general availability as a card was found "
            "on 27 November 2026. Core "
            "counts for the tasks, packet counts and timings are "
            "illustrative."
        ),
        technical=(
            "BlueField-3 per NVIDIA's datasheet (July 2025 edition): up "
            "to 16 Armv8.2+ A78 cores, 32 GB DDR5, 1 or 2 ports to 400 "
            "Gb/s Ethernet or NDR InfiniBand, 32 lanes PCIe Gen 5, ASAP2 switch offload, "
            "connection tracking, IPsec/TLS/MACsec, SNAP NVMe and "
            "virtio-blk emulation, secure boot with a hardware root of "
            "trust, integrated BMC, 1GbE OOB port. Modes per NVIDIA's DOCA documentation: NIC (host-trusted; Arm inactive on BlueField-3; default on "
            "SuperNIC SKUs), DPU/ECPF (host-trusted; Arm owns the "
            "eswitch; default on DPU SKUs), Zero Trust/restricted (ECPF "
            "plus mlxprivhost restrictions set from the Arm side: port "
            "owner, counter read, tracer, RShim, firmware flash; "
            "applied after a reset, power cycle for RShim). Asserted: "
            "hostCoresSpentOnInfrastructure == 0, computed from task "
            "placement and zones; policyChangesFromHost == 0 with six "
            "attempts adjudicated in Zero Trust mode, where the host's "
            "privilege set is empty; the "
            "same attempts in DPU mode give 3 changes and 2 reads. Packet "
            "ledger: sent = forwarded + dropped = via Arm + in hardware. "
            "Limits: CVE-2026-65094 (Virtio-Net, CVSS 9.0, NVIDIA bulletin "
            "July 2026). BlueField-4: announced 28 October 2025, datasheet June "
            "2026 (64 Neoverse V2 cores, up to 128 GB, PCIe Gen 6, 800 "
            "Gb/s), early availability with Vera Rubin platforms in "
            "2026 per NVIDIA; no general-availability notice found."
        ),
        expert=(
            "16x A78, 32 GB DDR5, eswitch owned by ECPF, OOB + BMC. Infra "
            "on the card: host cores 0, computed. Host-side policy changes "
            "0 in Zero Trust mode (mlxprivhost), 3 of 6 in plain DPU mode. "
            "CVE-2026-65094 in the limits step. BlueField-4 announced, "
            "early availability 2026."
        ),
    ),
    regions=[
        DpuRegion(
            id="tenant-workload", kind="workload", label="Tenant's software (root)", zone="host",
            x=3, y=5, w=28, h=8,
            description=(
                L(
                    standard=(
                        "Whatever the tenant runs on the server it has rented, with "
                        "the administrator account, root. On a bare-metal rental "
                        "there is no hypervisor between the tenant and the machine: "
                        "the tenant chose the operating system below this block and "
                        "can load any driver into it. In the second half of the "
                        "trace this block turns hostile, either because the tenant "
                        "is or because someone has taken the tenant's server over. "
                        "The card cannot tell the difference and does not need to."
                    ),
                    novice=(
                        "Whatever the customer, called the tenant, runs on the "
                        "server it has rented. The tenant has the administrator "
                        "account, which on these systems is named root. When a "
                        "whole physical server is rented, there is no hypervisor, "
                        "the layer that would normally sit between a customer and "
                        "the machine. The tenant picked the operating system that "
                        "sits below this block and can add any low-level software "
                        "to it. In the second half of the sequence this block "
                        "turns hostile. Either the tenant means harm, or somebody "
                        "else has taken over the tenant's server. The card cannot "
                        "tell which, and it does not need to."
                    ),
                    expert=(
                        "The tenant's workload, with root. Bare metal has no "
                        "hypervisor: the tenant chose the OS below and can load "
                        "any driver. In the second half of the trace it turns "
                        "hostile, by intent or by compromise; the card cannot "
                        "tell and need not."
                    ),
                )
            ),
        ),
        DpuRegion(
            id="host-os", kind="hostos", label="Tenant's OS: network and NVMe drivers", zone="host",
            x=3, y=15, w=28, h=9,
            description=(
                L(
                    standard=(
                        "The tenant's operating system. It sees two PCIe devices "
                        "from the card and loads ordinary drivers for them: a "
                        "network driver and an NVMe disk driver. It can also "
                        "install NVIDIA's management tools (the mst and mlx "
                        "utilities), which is how a host normally administers a "
                        "network card, and how the attempts in the trace are made. "
                        "Root here controls every instruction the host processors "
                        "run. It does not control what the card does with a request."
                    ),
                    novice=(
                        "The tenant's operating system. It sees the card as two "
                        "devices on the server's internal connection (PCIe), and "
                        "loads ordinary driver software for each: one for a "
                        "network adapter, and one for a disk of the NVMe type. It "
                        "can also install NVIDIA's management tools, called the "
                        "mst and mlx utilities. Those tools are how a server "
                        "normally looks after a network card. They are also how "
                        "the attempts in this sequence are made. The "
                        "administrator account here controls every instruction "
                        "the server's processors carry out. It does not control "
                        "what the card decides to do when it is asked for "
                        "something."
                    ),
                    expert=(
                        "Sees two PCIe devices and loads ordinary network and "
                        "NVMe drivers. Can install the mst and mlx tools, the "
                        "normal way to administer a NIC and the vector for the "
                        "trace's attempts. Root controls every host instruction, "
                        "not what the card does with a request."
                    ),
                )
            ),
        ),
        DpuRegion(
            id="host-cpu", kind="hostcpu", label="Host processors", zone="host",
            x=3, y=26, w=13, h=14,
            description=(
                L(
                    standard=(
                        "The server's own processor cores, 64 of them in the trace "
                        "(an illustrative configuration). These are what the tenant "
                        "pays for. The first hero counter is about this block: it "
                        "sums the cores of every infrastructure task that runs "
                        "here. With the work on the DPU the sum is 0 and all 64 "
                        "cores are the tenant's. The comparison table on the trace "
                        "page places the same tasks here, as software, and counts "
                        "again."
                    ),
                    novice=(
                        "The server's own processor cores. There are 64 of them "
                        "in this sequence, which is an illustrative choice. These "
                        "cores are what the tenant is paying for. The first of "
                        "the large counters on the page is about this block. It "
                        "adds up the cores used by every piece of the operator's "
                        "own software that runs here. When that software runs on "
                        "the DPU, the total is 0 and all 64 cores are the "
                        "tenant's. The comparison table on the sequence page puts "
                        "the same pieces of software here, on the server, and "
                        "counts again."
                    ),
                    expert=(
                        "The host's cores, 64 in the trace (illustrative): what "
                        "the tenant pays for. The first hero counter sums "
                        "infrastructure cores here; with the work on the DPU it "
                        "is 0. The comparison table places the same tasks here "
                        "and recounts."
                    ),
                )
            ),
        ),
        DpuRegion(
            id="host-memory", kind="hostmemory", label="Host memory", zone="host",
            x=18, y=26, w=13, h=14,
            description=(
                L(
                    standard=(
                        "The server's main memory. Root on the host can read and "
                        "write all of it. No part of the operator's policy is kept "
                        "here: the rule table, the keys for encrypted traffic and "
                        "the virtual switch's state are in the DPU's memory, on "
                        "the other side of the link."
                    ),
                    novice=(
                        "The server's main memory. The administrator account on "
                        "the server can read and change every part of it. None of "
                        "the operator's rules are stored here. The table of "
                        "rules, the keys used to encrypt traffic, and the working "
                        "state of the virtual switch are all kept in the DPU's "
                        "own memory, on the far side of the connection between "
                        "the server and the card."
                    ),
                    expert=(
                        "Host RAM, fully readable and writable by root. No "
                        "operator policy lives here: rule table, traffic keys and "
                        "virtual-switch state are in DPU memory across the link."
                    ),
                )
            ),
        ),
        DpuRegion(
            id="platform-bmc", kind="platformbmc", label="Server's management controller", zone="platform",
            x=3, y=44, w=28, h=7,
            description=(
                L(
                    standard=(
                        "The server's baseboard management controller, an iDRAC on "
                        "a Dell PowerEdge (the DellIDRAC twin is about this part). "
                        "The operator uses it to switch the host on and off. It is "
                        "drawn on the host's board but outside the host outline, "
                        "because it is the operator's and not the tenant's. It is a "
                        "separate controller from the one on the DPU. How a given "
                        "cloud keeps tenants out of the server's own controller is "
                        "that cloud's design and is outside this twin."
                    ),
                    novice=(
                        "The server's own management controller. It is a small "
                        "separate computer on the server's main board, generally "
                        "called a baseboard management controller. On a Dell "
                        "PowerEdge server it is the iDRAC, which the DellIDRAC "
                        "twin is about. The operator uses it to switch the server "
                        "on and off. The drawing places it on the server's board "
                        "but outside the outline of the host, because it belongs "
                        "to the operator and not to the tenant. It is not the "
                        "same controller as the one on the DPU. Each cloud has "
                        "its own way of keeping tenants out of the server's "
                        "controller. That is part of the cloud's design and is "
                        "not covered by this twin."
                    ),
                    expert=(
                        "The server's BMC, an iDRAC on a PowerEdge (see the "
                        "DellIDRAC twin). The operator powers the host through "
                        "it. Drawn on the host board but outside the host "
                        "outline: it is the operator's. Separate from the DPU's "
                        "BMC. Keeping tenants out of it is the cloud's design, "
                        "outside this twin."
                    ),
                )
            ),
        ),
        DpuRegion(
            id="pcie-link", kind="link", label="PCIe link", zone="boundary",
            x=35, y=3, w=2.5, h=52,
            description=(
                L(
                    standard=(
                        "The card's edge connector: up to 32 lanes of PCIe Gen 5 "
                        "per NVIDIA's datasheet. It is the boundary of the twin and "
                        "the only connection between the host and the card. Packets "
                        "and disk blocks cross it as ordinary device traffic. "
                        "Management requests from the host's tools cross it too, "
                        "and what the card does with them depends on its operating "
                        "mode. It is drawn thin because it is a connection, not a "
                        "place where anything is kept."
                    ),
                    novice=(
                        "The row of contacts along the edge of the card, where it "
                        "plugs into the server. By NVIDIA's datasheet it carries "
                        "up to 32 lanes of the fast PCIe Gen 5 connection. This "
                        "is the boundary the twin is about, and it is the only "
                        "connection between the server and the card. Network data "
                        "and disk data cross it as the ordinary traffic of two "
                        "devices. Management requests from the tools on the "
                        "server cross it too. What the card does with those "
                        "requests depends on the mode the card is in. The drawing "
                        "makes this block thin because it is a connection. "
                        "Nothing is stored in it."
                    ),
                    expert=(
                        "The edge connector: up to 32 lanes of PCIe Gen 5 "
                        "(datasheet). The twin's boundary and the only host-card "
                        "connection. Packets and blocks cross as device traffic; "
                        "host management requests cross too, and their fate "
                        "depends on operating mode."
                    ),
                )
            ),
        ),
        DpuRegion(
            id="emulated-devices", kind="functions", label="Devices the host sees", zone="dpu",
            x=41, y=5, w=9, h=35,
            description=(
                L(
                    standard=(
                        "The PCIe functions the card presents to the host: a "
                        "network interface, and in this trace an NVMe disk. The "
                        "disk is not a drive in the server. NVIDIA's SNAP feature "
                        "emulates an NVMe (or virtio-blk) device in the card and "
                        "serves its blocks from storage on the network, so the "
                        "tenant's boot volume belongs to the operator's storage "
                        "system. The DOCA Platform Framework documentation puts "
                        "the host's view plainly: the host sees the DPU as a "
                        "standard network card, with no access to the DPU's "
                        "management plane. A tenant booting from a SNAP volume is "
                        "this twin's representative design."
                    ),
                    novice=(
                        "The devices the card shows to the server. One is a "
                        "network adapter. In this sequence there is also a disk "
                        "of the NVMe type. The disk is not a real drive inside "
                        "the server. A feature from NVIDIA called SNAP imitates "
                        "an NVMe disk (or one of a type called virtio-blk) inside "
                        "the card, and fetches its contents from storage "
                        "elsewhere on the network. So the disk the tenant starts "
                        "its server from belongs to the operator's storage "
                        "system. NVIDIA's DOCA Platform Framework documentation "
                        "states the server's view plainly. The server sees the "
                        "DPU as a standard network card and has no access to the "
                        "part of the DPU that manages it. A tenant that starts up "
                        "from a SNAP disk is the design this twin uses as its "
                        "representative example."
                    ),
                    expert=(
                        "The PCIe functions presented to the host: a network "
                        "interface and, here, an NVMe disk emulated by SNAP (NVMe "
                        "or virtio-blk) and served from network storage, so the "
                        "boot volume is the operator's. Per DPF, the host sees a "
                        "standard network card with no access to the management "
                        "plane. A SNAP-booted tenant is the twin's representative "
                        "design."
                    ),
                )
            ),
        ),
        DpuRegion(
            id="arm-cores", kind="armcores", label="Arm cores (16)", zone="dpu",
            x=52, y=5, w=12, h=9,
            description=(
                L(
                    standard=(
                        "The DPU's own processor: up to 16 Arm Cortex-A78 cores "
                        "(NVIDIA's datasheet). They run the card's operating "
                        "system and the operator's services. They are not on the "
                        "path of most packets. A new flow's first packet comes up "
                        "here to be decided, and the rest are handled in hardware "
                        "below. In NIC mode on BlueField-3 these cores are "
                        "inactive, per NVIDIA's documentation, and the card is an "
                        "ordinary adapter."
                    ),
                    novice=(
                        "The card's own processor. By NVIDIA's datasheet it has "
                        "up to 16 cores of a design called Arm Cortex-A78. These "
                        "cores run the card's operating system and the operator's "
                        "services. Most network data does not pass through them. "
                        "When a new conversation begins, its first piece of data "
                        "(packet) comes up here so that a decision can be made "
                        "about it. The rest of that conversation is handled by "
                        "the hardware below. NVIDIA's documentation says that "
                        "when a BlueField-3 is in NIC mode these cores are "
                        "switched off, and the card is an ordinary network "
                        "adapter."
                    ),
                    expert=(
                        "Up to 16 Arm Cortex-A78 cores (datasheet) running the "
                        "card's OS and operator services. Off the path of most "
                        "packets: a flow's first packet is decided here, the rest "
                        "in hardware. Inactive in NIC mode on BlueField-3."
                    ),
                )
            ),
        ),
        DpuRegion(
            id="dpu-memory", kind="dpumemory", label="DPU memory (32 GB)", zone="dpu",
            x=66, y=5, w=13, h=9,
            description=(
                L(
                    standard=(
                        "32 GB of on-board DDR5 with error correction (NVIDIA's "
                        "current datasheet; the 2021 launch datasheet listed 16 GB, "
                        "which is what SuperNIC models carry). It holds the card's operating system, the "
                        "virtual switch's tables and the operator's rule set. The "
                        "host cannot map it. This is the half of the claim that is "
                        "physical: the policy is in memory the host's processors "
                        "have no address for."
                    ),
                    novice=(
                        "The card's own memory: 32 GB of DDR5 with error "
                        "correction, built onto the card. That is the figure in "
                        "NVIDIA's current datasheet. The datasheet from the 2021 "
                        "launch listed 16 GB, which is what the SuperNIC models "
                        "have. This memory holds the card's operating system, the "
                        "tables of the virtual switch, and the operator's set of "
                        "rules. The server has no way to reach into it. This is "
                        "the physical half of the twin's claim. The rules are in "
                        "memory that the server's processors have no address for."
                    ),
                    expert=(
                        "32 GB on-board DDR5 with ECC (current datasheet; 16 GB "
                        "in the 2021 edition and on SuperNIC models). Holds the "
                        "card's OS, virtual-switch tables and operator rule set. "
                        "The host cannot map it: the policy is in memory the host "
                        "has no address for."
                    ),
                )
            ),
        ),
        DpuRegion(
            id="dpu-os", kind="dpuos", label="DPU OS: virtual switch, storage, policy", zone="dpu",
            x=52, y=16, w=27, h=8,
            description=(
                L(
                    standard=(
                        "The card's own Linux and the services the operator runs on "
                        "it through NVIDIA's DOCA software framework: the control "
                        "plane of a virtual switch, the storage emulation service, "
                        "and agents that receive policy from the operator. The card's privilege level is set from this side and never "
                        "from the host's. NVIDIA documents the command, "
                        "mlxprivhost, as one to run from the Arm side, shows a "
                        "Redfish request to the card's own controller that does the "
                        "same, and marks the change as always blocked from the "
                        "host. This is a computer with software "
                        "on it, so it has to be patched like one: NVIDIA's July "
                        "2026 bulletin fixed CVE-2026-65094 in the Virtio-Net "
                        "service for BlueField-3, in versions 25.10.6 and later of "
                        "the current line."
                    ),
                    novice=(
                        "The card runs its own copy of the Linux operating "
                        "system. On top of it run the operator's services, built "
                        "with NVIDIA's software toolkit called DOCA. They are the "
                        "decision-making part of a virtual switch, the service "
                        "that makes network storage look like a local disk, and "
                        "helper programs that receive rules from the operator. "
                        "How much the server is allowed to do to the card is set "
                        "from this side, and never from the server's side. NVIDIA "
                        "documents the command for it, mlxprivhost, as one to run "
                        "from the card's Arm side. It shows a request in the "
                        "Redfish management language, sent to the card's own "
                        "controller, that does the same thing. And it marks the "
                        "change as always blocked when tried from the server. "
                        "Remember that this is a computer with software on it, so "
                        "it needs security updates like any other. NVIDIA's "
                        "bulletin of July 2026 fixed a flaw numbered "
                        "CVE-2026-65094 in the Virtio-Net service for "
                        "BlueField-3, in versions 25.10.6 and later of the "
                        "current line."
                    ),
                    expert=(
                        "The card's Linux and the operator's DOCA services: "
                        "virtual-switch control plane, storage emulation, policy "
                        "agents. Privilege level is set from this side only: "
                        "mlxprivhost from the Arm side or Redfish to the card's "
                        "BMC, always blocked from the host. It must be patched: "
                        "the July 2026 bulletin fixed CVE-2026-65094 in "
                        "Virtio-Net, 25.10.6 and later on the current line."
                    ),
                )
            ),
        ),
        DpuRegion(
            id="hw-pipeline", kind="pipeline", label="Embedded switch and packet pipeline", zone="dpu",
            x=52, y=26, w=27, h=14,
            description=(
                L(
                    standard=(
                        "The hardware every packet goes through: an embedded "
                        "switch with a programmable match-and-action pipeline. "
                        "NVIDIA's name for moving a virtual switch's rules into it "
                        "is ASAP2 (Accelerated Switch and Packet Processing). The "
                        "datasheet also lists overlay encapsulation (VXLAN, "
                        "GENEVE), connection tracking for a stateful firewall, and "
                        "IPsec, TLS and MACsec encryption in hardware. In DPU mode "
                        "the Arm side owns this switch and the host's network "
                        "function is one of its ports. It is drawn between the "
                        "devices the host sees and the network ports, because that "
                        "is where it is."
                    ),
                    novice=(
                        "The hardware that every piece of network data (packet) "
                        "passes through. It is a switch built into the card. It "
                        "can be programmed with rules of the form \"if a packet "
                        "looks like this, do that\". NVIDIA calls the feature that "
                        "moves a virtual switch's rules into this hardware ASAP2, "
                        "short for Accelerated Switch and Packet Processing. The "
                        "datasheet also lists three other things done in hardware "
                        "here: wrapping packets in a label for the tenant's "
                        "private network (VXLAN, GENEVE), keeping track of "
                        "conversations for a firewall, and encrypting traffic "
                        "(IPsec, TLS and MACsec). In DPU mode the card's Arm side "
                        "owns this switch, and the server's network connection is "
                        "just one of its ports. The drawing puts it between the "
                        "devices the server sees and the network sockets, because "
                        "that is where it is."
                    ),
                    expert=(
                        "The embedded switch with a programmable match-action "
                        "pipeline; ASAP2 offloads virtual-switch rules into it. "
                        "Also in hardware per the datasheet: VXLAN/GENEVE "
                        "encapsulation, connection tracking, IPsec/TLS/MACsec. In "
                        "DPU mode the Arm side owns it and the host's network "
                        "function is one of its ports."
                    ),
                )
            ),
        ),
        DpuRegion(
            id="dpu-bmc", kind="dpubmc", label="DPU's own management controller", zone="dpu",
            x=52, y=44, w=27, h=7,
            description=(
                L(
                    standard=(
                        "A baseboard management controller on the card itself, "
                        "separate from the server's. NVIDIA's DOCA Platform "
                        "Framework manages DPUs in Zero Trust mode through this "
                        "controller, using the Redfish protocol over the "
                        "out-of-band network. It can install the card's operating "
                        "system and restart the Arm cores without any help from "
                        "the host. The datasheet lists secure boot anchored in a "
                        "hardware root of trust, so the card checks its own "
                        "software before running it."
                    ),
                    novice=(
                        "A small management controller on the card itself. It is "
                        "separate from the one that belongs to the server. "
                        "NVIDIA's DOCA Platform Framework looks after DPUs in "
                        "Zero Trust mode through this controller. It uses the "
                        "Redfish management language, over a management network "
                        "that is kept apart from the tenant's traffic. Through it "
                        "the operator can install the card's operating system and "
                        "restart the card's Arm processor, with no help from the "
                        "server. The datasheet also lists secure boot that starts "
                        "from a part of the hardware that cannot be altered. That "
                        "means the card checks that its own software is genuine "
                        "before running it."
                    ),
                    expert=(
                        "A BMC on the card, separate from the server's. DPF "
                        "manages Zero Trust DPUs through it via Redfish on the "
                        "out-of-band network; it can install the card's OS and "
                        "restart the Arm cores without the host. Secure boot is "
                        "anchored in a hardware root of trust."
                    ),
                )
            ),
        ),
        DpuRegion(
            id="network-ports", kind="ports", label="Network ports", zone="dpu",
            x=82, y=26, w=5, h=14,
            description=(
                L(
                    standard=(
                        "The ports on the card's bracket: one or two, at up to 400 "
                        "Gb/s Ethernet, or InfiniBand, per NVIDIA's current "
                        "datasheet (the 2021 launch datasheet also listed four). The trace's server has two. They are the "
                        "host's only way to the network, and they are behind the "
                        "packet pipeline."
                    ),
                    novice=(
                        "The network sockets on the card's metal bracket. By "
                        "NVIDIA's current datasheet there are one or two of them. "
                        "Each carries up to 400 gigabits per second of Ethernet, "
                        "or of the other kind of network, InfiniBand. The "
                        "datasheet from the 2021 launch also listed a version "
                        "with four. The server in this sequence has two. They are "
                        "the server's only route to the network. And they sit "
                        "behind the hardware that checks every packet."
                    ),
                    expert=(
                        "One or two bracket ports, up to 400 Gb/s Ethernet or "
                        "InfiniBand (current datasheet; the 2021 edition also "
                        "listed four). The trace's server has two. The host's "
                        "only way out, and behind the packet pipeline."
                    ),
                )
            ),
        ),
        DpuRegion(
            id="oob-port", kind="oobport", label="OOB port", zone="dpu",
            x=82, y=44, w=5, h=7,
            description=(
                L(
                    standard=(
                        "A 1GbE out-of-band management port (NVIDIA's datasheet). "
                        "Out-of-band means it is a separate network from the one "
                        "the tenant's traffic uses. The operator reaches the "
                        "card's management controller and its operating system "
                        "through this socket. Nothing on the host's side of the "
                        "map is on that path."
                    ),
                    novice=(
                        "A separate network socket used only for managing the "
                        "card. NVIDIA's datasheet lists it as a 1 gigabit "
                        "Ethernet out-of-band management port. Out-of-band means "
                        "it is on a different network from the one that carries "
                        "the tenant's data. The operator reaches the card's "
                        "management controller, and the card's operating system, "
                        "through this socket. Nothing on the server's side of the "
                        "drawing is on that route."
                    ),
                    expert=(
                        "1GbE out-of-band management port (datasheet), a network "
                        "separate from tenant traffic. The operator's path to the "
                        "card's BMC and OS; nothing host-side is on it."
                    ),
                )
            ),
        ),
        DpuRegion(
            id="datacenter-network", kind="network", label="Data-centre network", zone="outside",
            x=90, y=22, w=7, h=18,
            description=(
                L(
                    standard=(
                        "The fabric the ports plug into, for example leaf and "
                        "spine switches like the ones in the DellPowerSwitchSN6000 "
                        "twin. Other tenants and the operator's storage are out "
                        "here. The switches carry packets that the DPU has already "
                        "wrapped in the tenant's overlay, so tenant separation is "
                        "enforced before a packet reaches the first switch."
                    ),
                    novice=(
                        "The network that the card's sockets plug into. An "
                        "example is the two layers of switches, called leaf and "
                        "spine, in the DellPowerSwitchSN6000 twin. The other "
                        "tenants, and the operator's storage, are out here. By "
                        "the time a piece of data reaches these switches, the DPU "
                        "has already wrapped it in the label for the tenant's own "
                        "private network. So tenants are kept apart before their "
                        "data reaches even the first switch."
                    ),
                    expert=(
                        "The fabric, e.g. leaf and spine switches as in the "
                        "DellPowerSwitchSN6000 twin, with other tenants and "
                        "operator storage beyond. Packets arrive already wrapped "
                        "in the tenant's overlay, so separation is enforced "
                        "before the first switch."
                    ),
                )
            ),
        ),
        DpuRegion(
            id="operator-control", kind="operator", label="Operator", zone="outside",
            x=90, y=44, w=7, h=9,
            description=(
                L(
                    standard=(
                        "The cloud operator's control plane: the system that knows "
                        "which tenant has which server and what each may reach. It "
                        "talks to the DPU over the management network. In NVIDIA's "
                        "DOCA Platform Framework this is a Kubernetes cluster "
                        "running the framework's operator. The twin does not model "
                        "it further, and it trusts it completely: a DPU protects "
                        "the operator's policy from the tenant, not the tenant "
                        "from the operator."
                    ),
                    novice=(
                        "The cloud operator's central system. It knows which "
                        "tenant has which server and what each tenant is allowed "
                        "to reach. It talks to the DPU over the management "
                        "network. In NVIDIA's DOCA Platform Framework, this "
                        "system is a cluster running Kubernetes, a widely used "
                        "system for running software across many machines, "
                        "together with the framework's own controlling program. "
                        "The twin does not model it in any more detail. The twin "
                        "also trusts it completely. A DPU protects the operator's "
                        "rules from the tenant. It does not protect the tenant "
                        "from the operator."
                    ),
                    expert=(
                        "The operator's control plane: which tenant has which "
                        "server and what each may reach, over the management "
                        "network. In DPF, a Kubernetes cluster running the "
                        "framework's operator. Not modelled further, and fully "
                        "trusted: a DPU protects the operator's policy from the "
                        "tenant, not the reverse."
                    ),
                )
            ),
        ),
    ],
    stats=[
        Stat(label="Arm cores (NVIDIA)", value="Up to 16 Cortex-A78"),
        Stat(label="On-board memory (NVIDIA)", value="32 GB DDR5"),
        Stat(label="Network ports (NVIDIA)", value="1 or 2, up to 400 Gb/s"),
        Stat(label="Host interface (NVIDIA)", value="32 lanes of PCIe Gen 5"),
        Stat(label="Management (NVIDIA)", value="1GbE out-of-band port, on-card BMC"),
        Stat(label="Default mode, DPU models (NVIDIA)", value="DPU mode"),
        Stat(label="Default mode, SuperNIC models (NVIDIA)", value="NIC mode, Arm cores inactive"),
        Stat(label="Mode the zero belongs to", value="Zero Trust (restricted) mode"),
        Stat(label="Cores each task needs, packet counts", value="Not published; illustrative here"),
        Stat(label="BlueField-4 (NVIDIA)", value="Announced "
        "October 2025; datasheet June 2026; no general-availability "
        "notice found"),
    ],
    sources=[
        SourceLink(
            label="NVIDIA BlueField-3 Networking Platform datasheet, July 2025 edition (NVIDIA; the current one)",
            url="https://resources.nvidia.com/en-us-accelerated-networking-resource-library/datasheet-nvidia-bluefield",
        ),
        SourceLink(
            label="NVIDIA BlueField-3 DPU datasheet, April 2021 launch edition (NVIDIA; superseded: it lists 16 GB and 1, 2 or 4 ports)",
            url="https://www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/documents/datasheet-nvidia-bluefield-3-dpu.pdf",
        ),
        SourceLink(
            label="NVIDIA BlueField-3 Networking Platform User Guide, ordering part numbers (NVIDIA, page updated 24 November 2026)",
            url="https://networking-docs.nvidia.com/bf3dpu",
        ),
        SourceLink(
            label="BlueField Modes of Operation, DOCA documentation 3.6.0 (NVIDIA, page updated 16 November 2026)",
            url="https://networking-docs.nvidia.com/doca/sdk/bluefield+modes+of+operation",
        ),
        SourceLink(
            label="mlxprivhost, NIC Configuration by the Host Restriction Tool (Zero Trust Mode), NVIDIA Firmware Tools 4.38.0 (NVIDIA)",
            url="https://networking-docs.nvidia.com/mftswum/4.38.0/mlxprivhost-nic-configuration-by-the-host-restriction-tool-zero-trust-mode",
        ),
        SourceLink(
            label="Get Started with DPF Zero Trust, DOCA Platform Framework 26.8.0 (NVIDIA)",
            url="https://networking-docs.nvidia.com/dpf/26.8.0/dpf-zero-trust",
        ),
        SourceLink(
            label="Security Bulletin: NVIDIA Networking Bluefield, ConnectX - July 2026 (CVE-2026-65094), NVIDIA's support site",
            url="https://nvidia.custhelp.com/app/answers/detail/a_id/5815",
        ),
        SourceLink(
            label="The same bulletin as NVIDIA publishes it on GitHub (NVIDIA/product-security, 2026/5815)",
            url="https://github.com/NVIDIA/product-security/tree/main/2026/5815",
        ),
        SourceLink(
            label="NVIDIA Extends Data Center Infrastructure Processing Roadmap with BlueField-3 (NVIDIA, 12 April 2021)",
            url="https://nvidianews.nvidia.com/news/nvidia-extends-data-center-infrastructure-processing-roadmap-with-bluefield-3",
        ),
        SourceLink(
            label="NVIDIA Launches BlueField-4 (NVIDIA blog, 28 October 2025)",
            url="https://blogs.nvidia.com/blog/bluefield-4-ai-factory/",
        ),
        SourceLink(
            label="NVIDIA BlueField-4 DPU datasheet, June 2026 (NVIDIA)",
            url="https://resources.nvidia.com/en-us-accelerated-networking-resource-library/bluefield-4-dpu-datasheet",
        ),
        SourceLink(
            label="NVIDIA Vera Rubin Ramps Into Full Production (NVIDIA, 31 May 2026)",
            url="https://nvidianews.nvidia.com/news/vera-rubin-full-production-agentic-ai-factory",
        ),
        SourceLink(
            label="NVIDIA BlueField-4 with 64 Arm cores and 800G networking announced for 2026 (ServeTheHome, 28 October 2025)",
            url="https://www.servethehome.com/nvidia-bluefield-4-with-64-arm-cores-and-800g-networking-announced-for-2026/",
        ),
    ],
)

TENANT_INTRO_TITLE = "One rented server, and who can change its rules"

TENANT_INTRO = L(
    novice=(
        "Follow one rented server from the day it is plugged in. The left "
        "side of the map is the server the customer gets: their software, "
        "their operating system, the processors and the memory. The right "
        "side is the DPU, a network card that is a small computer in its "
        "own right, and beyond it the network and the cloud company. The "
        "thin strip between the two sides is the only connection. Watch the "
        "order things happen in. The card starts first, while the server is "
        "still off. The cloud company loads its rules into the card through "
        "the card's own management socket. Only then is the server switched "
        "on and handed over. Later the customer's administrator account "
        "tries six ways to change the rules or get round them. Two counters "
        "stay at zero: server cores spent on the cloud company's work, and "
        "rule changes made from the server. The table at the bottom shows "
        "the same six attempts against a card left in its delivered "
        "setting, where three of them work."
    ),
    plain=(
        "Follow one bare-metal tenant. The host is on the left, the DPU on "
        "the right, the PCIe link between them, and the network and the "
        "operator beyond the DPU. The DPU boots first, on standby power, "
        "with the host off. The operator puts it in Zero Trust mode and "
        "loads the tenant's policy over the out-of-band port. Then the host "
        "is powered on and handed over. Packets are processed in the DPU's "
        "hardware. Root on the host then makes six attempts on the card and "
        "all six fail. Host cores spent on infrastructure and policy "
        "changes from the host are both computed at every step and both "
        "stay at zero. Task core counts, packet counts and timings are "
        "illustrative."
    ),
    standard=(
        "Follow one bare-metal tenant across a drawn boundary. The DPU "
        "comes up first, on standby power, and the operator reaches it "
        "through its own management controller and out-of-band port while "
        "the host is still off. The operator restricts the host's "
        "privileges (Zero Trust mode), programs the tenant's policy, and "
        "only then powers the host on. The first packet of a flow is "
        "decided on the Arm cores and the rest stay in the hardware "
        "pipeline. Then root on the host turns on the card: five management "
        "channels and one burst of forbidden traffic. Three ledgers ride on "
        "every step and the counters are computed from them: where each "
        "infrastructure task runs, what each attempt from the host "
        "achieved, and where each packet went. Host cores spent on "
        "infrastructure is 0 and policy changes from the host is 0. The "
        "table below runs the same tasks and attempts under the card's "
        "other two modes, where the numbers are not zero. Core counts for "
        "tasks, packet counts and timings are illustrative; who says what "
        "is labelled."
    ),
    technical=(
        "Trace: standby, DPU BMC on OOB, Arm OS boot, "
        "mlxprivhost restriction from the Arm side, power cycle to apply "
        "it (longest stage), policy programmed over "
        "OOB, host power-on with SNAP boot volume, first-packet miss to the "
        "Arm vswitch, ASAP2 offload, six host attempts (RShim, firmware "
        "flash, port owner, counters, tracer, forbidden traffic), operator "
        "quarantine over OOB, limits. Computed per step: "
        "hostCoresSpentOnInfrastructure and policyChangesFromHost (both 0), "
        "packet identities. Mode table: zero-trust, dpu, nic."
    ),
    expert=(
        "DPU first, restricted, programmed over OOB, then host. Infra "
        "cores on host 0; host-side policy changes 0 of 6 attempts, "
        "computed. Mode table for ECPF-unrestricted and NIC."
    ),
)


# --- Flow paths (future_enhancements/11) -----------------------------------
# Where the host's packets travel, for the moving markers on the trace page.
# Both paths leave the tenant's operating system, cross the PCIe link and
# pass under the devices the host sees into the hardware pipeline. Forwarded
# packets go on to the network ports. Dropped packets stop in the pipeline,
# which is the claim: nothing the policy forbids reaches a port. The rates
# are never stated here: they are the trace's ``packets_forwarded_at_step``
# and ``packets_dropped_at_step``, summed from that step's packet batches.
#
# The route is laid out by hand so that no marker crosses a label: block
# titles sit along the top of a block, task pills along the bottom, and the
# two tall blocks print their labels sideways down the middle.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}
_OS, _LINK, _SEEN = _R["host-os"], _R["pcie-link"], _R["emulated-devices"]
_PIPE, _PORTS = _R["hw-pipeline"], _R["network-ports"]

#: Mid-height of the tenant's operating system, under its title.
_Y_HOST = _OS.y + _OS.h * 0.7
#: Under the sideways label of "Devices the host sees", above its lower edge.
_Y_UNDER = _SEEN.y + _SEEN.h - 2.5
#: Between the pipeline's title and its row of task pills.
_Y_PIPE = _PIPE.y + _PIPE.h / 2
_X_LINK = _LINK.x + _LINK.w / 2
_X_GAP = (_SEEN.x + _SEEN.w + _PIPE.x) / 2

_INTO_THE_PIPELINE: list[tuple[float, float]] = [
    (_OS.x + _OS.w / 2, _Y_HOST),
    (_X_LINK, _Y_HOST),
    (_X_LINK, _Y_UNDER),
    (_X_GAP, _Y_UNDER),
    (_X_GAP, _Y_PIPE),
]

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(
        id="forwarded", kind="data", label="Packets forwarded to the network",
        rate_field="packets_forwarded_at_step", unit="packets at this step",
        points=[*_INTO_THE_PIPELINE, (_PORTS.x, _Y_PIPE)],
    ),
    FlowPath(
        id="dropped", kind="data", label="Packets dropped in the card",
        rate_field="packets_dropped_at_step", unit="packets at this step",
        points=[*_INTO_THE_PIPELINE, (_PIPE.x + _PIPE.w / 2, _Y_PIPE)],
    ),
]})
