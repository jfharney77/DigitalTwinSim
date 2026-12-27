"""Configuration catalog for the BlueField-3 DPU twin — backend data, not
frontend code. Categories map onto the map via ``region_ids`` so the UI can
light up where an option lives. The first category is the operating mode,
because it decides whether the twin's claim holds at all. Copy is written for
a technically skilled reader new to the product; vocabulary (DPU, ECPF,
RShim, overlay, SNAP, Redfish, out-of-band) is spelled out on first use.
Figures and claims are labelled as NVIDIA's; core counts for tasks and packet
counts anywhere in this twin are illustrative."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="operating-mode",
        name="Operating mode",
        blurb=(
            "NVIDIA documents three modes for the card. The mode decides who "
            "owns the card's embedded switch and what the host may do to the "
            "card, so it decides whether a tenant with root can touch the "
            "operator's policy."
        ),
        limits="DPU models ship in DPU mode and SuperNIC models in NIC mode (NVIDIA); Zero Trust mode has to be set",
        region_ids=["dpu-os", "emulated-devices", "pcie-link"],
        options=[
            CatalogOption(
                id="mode-zero-trust",
                name="Zero Trust (restricted) mode",
                summary="DPU mode with the host's management privileges taken away. The mode the trace runs in.",
                details=(
                    L(
                        standard=(
                            "NVIDIA describes Zero Trust mode, also called restricted "
                            "mode, as "
                            + term("Zero Trust mode", "a specialized variation of DPU mode that keeps the Arm cores active and isolates the external host")
                            + ". The documentation lists what can be restricted, each "
                            "individually: the host assigning itself port owner, "
                            "access to hardware counters, the tracer, the RShim "
                            "interface, and firmware flashing. It is set with the "
                            "mlxprivhost tool from the DPU's own command line, and "
                            "NVIDIA marks the change as always blocked from the host. "
                            "It is not live at once: NVIDIA says the card must be "
                            "reset for it to take effect and recommends a power cycle, "
                            "and the tool's manual says disabling RShim needs a power "
                            "cycle. The manual documents flags for RShim, the tracer, "
                            "counter reads and port ownership, and none for firmware "
                            "flashing. The DOCA Platform Framework then manages the "
                            "card through its management controller. In this twin the "
                            "host's privilege set in this mode is empty, and all six "
                            "of the trace's attempts fail."
                        ),
                        novice=(
                            "This is the mode in which the server the card sits in, "
                            "called the host, is treated as a stranger. NVIDIA also "
                            "calls it restricted mode. NVIDIA describes it as a "
                            "special form of DPU mode in which the card's own Arm "
                            "processor stays active and the host is shut out. The "
                            "documentation lists the things that can be taken away "
                            "from the host, each one separately: naming itself the "
                            "owner of a network port, reading the hardware's "
                            "counters, using a diagnostic tool called the tracer, "
                            "using a channel called RShim that gives a console on the "
                            "card, and loading new firmware (the card's built-in "
                            "software). The mode is set with a tool called "
                            "mlxprivhost, run from the card's own command line. "
                            "NVIDIA marks the change as always blocked when it is "
                            "tried from the host. It does not take effect straight "
                            "away. NVIDIA says the card has to be reset first and "
                            "recommends switching the power off and on, and the "
                            "tool's manual says that turning off RShim needs the "
                            "power switched off and on. The manual documents settings "
                            "for RShim, the tracer, reading counters and port "
                            "ownership. It documents none for loading firmware. After "
                            "that, NVIDIA's DOCA Platform Framework manages the card "
                            "through the card's own management controller. In this "
                            "twin the host has no privileges at all in this mode, and "
                            "all six attempts in the sequence fail."
                        ),
                        expert=(
                            "Restricted mode: a variation of DPU mode with the Arm "
                            "cores active and the host isolated. Individually "
                            "restrictable: port ownership, hardware counters, tracer, "
                            "RShim, firmware flashing. Set with mlxprivhost from the "
                            "DPU side, always blocked from the host, effective only "
                            "after a reset (power cycle recommended; required to "
                            "disable RShim). The manual has flags for RShim, tracer, "
                            "counters and port ownership, none for flashing. DPF then "
                            "manages via the BMC. Host privilege set here is empty; "
                            "all six attempts fail."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mode-dpu",
                name="DPU mode (embedded function owns the switch)",
                summary="The default on DPU models. The Arm side owns the switch; the host is not restricted.",
                details=(
                    L(
                        standard=(
                            "NVIDIA's name for the arrangement is ECPF ownership: the "
                            "embedded CPU's function owns the card's resources and "
                            "the embedded switch, and all traffic to and from the "
                            "host goes through a virtual switch whose control plane "
                            "is on the Arm cores. That is enough to run the "
                            "infrastructure on the card. It is not enough to keep a hostile host out. NVIDIA's "
                            "table lists DPU mode as host-trusted, says the host "
                            "administrator can update the firmware and change the "
                            "card's mode, and shows the switch to NIC mode as available "
                            "from the host's command line by default. So the five "
                            "management channels are still the host's (NVIDIA gives no "
                            "per-channel list for this mode; the twin reads it from "
                            "those statements). Counted the same way as the "
                            "trace, the same six attempts give 3 policy changes and "
                            "2 reads of the card's state."
                        ),
                        novice=(
                            "This is the ordinary mode in which the card works as a "
                            "second computer. NVIDIA's name for the arrangement is "
                            "ECPF ownership. It means the card's own processor owns "
                            "the card's resources and the switch built into it. All "
                            "traffic to and from the server (the host) passes through "
                            "a virtual switch, and the part of that switch that makes "
                            "the decisions runs on the card's Arm processor. That is "
                            "enough to run the operator's software on the card. It is "
                            "not enough to keep out a host that means harm. NVIDIA's "
                            "table lists DPU mode as \"host-trusted\". It says the "
                            "administrator of the host can update the card's firmware "
                            "and change the card's mode, and it shows the switch to "
                            "NIC mode as available from the host's command line by "
                            "default. So the five management channels still belong to "
                            "the host. NVIDIA gives no channel-by-channel list for "
                            "this mode, and the twin works it out from those "
                            "statements. Counted the same way as in the sequence, the "
                            "same six attempts produce 3 changes to the policy and 2 "
                            "reads of the card's state."
                        ),
                        expert=(
                            "ECPF ownership: the embedded CPU function owns the "
                            "card's resources and embedded switch, and host traffic "
                            "passes a virtual switch whose control plane is on the "
                            "Arm cores. Enough to run infrastructure, not to exclude "
                            "a hostile host: NVIDIA lists it as host-trusted, with "
                            "firmware update, mode change and the switch to NIC mode "
                            "available to the host. The per-channel reading is the "
                            "twin's. Same six attempts: 3 policy changes, 2 state "
                            "reads."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mode-nic",
                name="NIC mode",
                summary="The card is an ordinary adapter and the Arm cores are inactive.",
                details=(
                    L(
                        standard=(
                            "In NVIDIA's words the card \"operates as a ConnectX network "
                            "adapter for the external host\". On BlueField-3 the Arm cores are inactive "
                            "in this mode, which NVIDIA says reduces power consumption "
                            "on BlueField-3. The hardware offloads still work, driven "
                            "from the host. The control software has to run on the "
                            "host's processors, which is why this twin's count of "
                            "host cores spent on infrastructure is 5 for this mode "
                            "and 0 for the other two (task core counts are "
                            "illustrative). NVIDIA notes that moving directly from Zero Trust mode to "
                            "NIC mode is not supported, and that NIC mode with the "
                            "restriction left on may lead to undefined behaviour. NIC mode "
                            "is a reasonable choice where the host and the card have "
                            "the same owner."
                        ),
                        novice=(
                            "In this mode the card behaves like a plain network "
                            "adapter. In NVIDIA's words the card \"operates as a "
                            "ConnectX network adapter for the external host\". On "
                            "BlueField-3 the card's Arm processor is switched off in "
                            "this mode, and NVIDIA says that reduces power use. The "
                            "hardware features that speed up networking still work, "
                            "but the server (the host) drives them. The software that "
                            "controls the network has to run on the host's own "
                            "processors. That is why this twin counts 5 host "
                            "processor cores spent on infrastructure in this mode and "
                            "0 in the other two. The core counts for the tasks are "
                            "illustrative. NVIDIA notes two cautions. Going straight "
                            "from Zero Trust mode to NIC mode is not supported. And "
                            "NIC mode with the restriction left on may lead to "
                            "undefined behaviour. NIC mode is a reasonable choice "
                            "when the host and the card belong to the same owner."
                        ),
                        expert=(
                            "The card \"operates as a ConnectX network adapter for the "
                            "external host\". Arm cores inactive on BlueField-3, "
                            "reducing power; offloads driven from the host. Control "
                            "software runs on host cores: 5 here versus 0 in the "
                            "other modes (illustrative). Zero Trust to NIC directly "
                            "is unsupported, and NIC mode with the restriction on may "
                            "be undefined. Reasonable where host and card share an "
                            "owner."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="card-model",
        name="Card model and generation",
        blurb=(
            "BlueField-3 is sold as DPU models and as SuperNIC models, which "
            "differ in what they ship configured to do. BlueField-4 is the "
            "announced successor."
        ),
        limits="1 or 2 ports; half-height or full-height half-length cards (NVIDIA's datasheet, July 2025)",
        region_ids=["arm-cores", "dpu-memory", "network-ports"],
        options=[
            CatalogOption(
                id="bf3-dpu",
                name="BlueField-3 DPU",
                summary="The card in the trace: 16 Arm cores, 32 GB of memory, ships in DPU mode.",
                details=(
                    "NVIDIA's current datasheet (July 2025): up to 16 Arm "
                    "Cortex-A78 cores, 32 GB of on-board DDR5, 128 GB of "
                    "on-board SSD, one or two ports with up to 400 Gb/s "
                    "connectivity, 32 lanes of PCIe Gen 5, an integrated "
                    "management controller and a 1GbE out-of-band management "
                    "port. Every DPU model in NVIDIA's user guide has 16 Arm "
                    "cores, 32 GB and two ports. The April 2021 launch "
                    "datasheet listed 16 GB and one, two or four ports; this "
                    "twin was first written from that edition and has been "
                    "corrected. NVIDIA announced it in "
                    "April 2021 with the claim that one BlueField-3 delivers "
                    "the equivalent data-centre services of up to 300 CPU "
                    "cores. That figure is NVIDIA's and this twin does not "
                    "use it."
                ),
            ),
            CatalogOption(
                id="bf3-supernic",
                name="BlueField-3 SuperNIC",
                summary="The same family, shipped in NIC mode for GPU-to-GPU networking.",
                details=(
                    L(
                        standard=(
                            "NVIDIA's documentation says BlueField-3 SuperNIC models "
                            "ship in NIC mode by default. NVIDIA's user guide lists "
                            "them with 8 Arm cores and 16 GB of memory. They are the cards used "
                            "one per GPU in servers like the one in the "
                            "DellPowerEdgeXE9680 twin, where the job is fast "
                            "Ethernet between GPUs and the host and the card have "
                            "the same owner. The twin's claim about a hostile host "
                            "is not a claim about a card in that mode."
                        ),
                        novice=(
                            "NVIDIA sells BlueField-3 in two families. Its "
                            "documentation says the SuperNIC models are delivered set "
                            "to NIC mode, where the card acts as a plain network "
                            "adapter. NVIDIA's user guide lists them with 8 Arm "
                            "processor cores and 16 GB of memory. These are the cards "
                            "fitted one for each graphics processor (GPU) in servers "
                            "like the one in the DellPowerEdgeXE9680 twin. Their job "
                            "there is fast Ethernet between GPUs, and the server and "
                            "the card have the same owner. What this twin says about "
                            "a hostile server does not apply to a card in that mode."
                        ),
                        expert=(
                            "SuperNIC models ship in NIC mode by default, with 8 Arm "
                            "cores and 16 GB (NVIDIA's user guide). Used one per GPU "
                            "in servers like the DellPowerEdgeXE9680 twin's, same "
                            "owner on both sides. The hostile-host claim is not about "
                            "a card in that mode."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="bf4",
                name="BlueField-4 (announced)",
                summary="Announced October 2025, datasheet June 2026: a 64-core "
                "Grace processor with ConnectX-9 networking at 800 Gb/s.",
                details=(
                    "NVIDIA announced BlueField-4 on 28 October 2025, "
                    "describing it as combining an NVIDIA Grace CPU with "
                    "ConnectX-9 networking, supporting 800 Gb/s, with six "
                    "times the compute power of BlueField-3 (NVIDIA's "
                    "comparison). NVIDIA said it is expected to launch in "
                    "early availability as part of Vera Rubin platforms in "
                    "2026. NVIDIA's BlueField-4 datasheet, dated June 2026, "
                    "lists a Grace CPU with 64 Arm Neoverse V2 cores, up to 128 "
                    "GB of LPDDR5x memory, a PCIe Gen 6 x16 host interface, an "
                    "integrated management controller and a 1GbE out-of-band "
                    "port. It also names a feature called ASTRA for bare-metal "
                    "instances with zero-trust tenant isolation. NVIDIA's "
                    "release of 31 May 2026 said Vera Rubin production "
                    "shipments were set to begin in the autumn. No notice of "
                    "general availability as a card was found on 27 November "
                    "2026, so the trace does not model it. Whether its "
                    "operating modes match BlueField-3's was not checked."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="arm-compute",
        name="The card's own computer",
        blurb=(
            "What makes the card a DPU and not an adapter: a processor, "
            "memory and an operating system that are not the host's."
        ),
        limits="Up to 16 cores and 32 GB on board (NVIDIA's datasheet, July 2025); 5 cores busy in the trace (illustrative)",
        region_ids=["arm-cores", "dpu-memory", "dpu-os"],
        options=[
            CatalogOption(
                id="arm-cores-16",
                name="16 Arm Cortex-A78 cores",
                summary="Run the card's operating system and the operator's control software.",
                details=(
                    L(
                        standard=(
                            "The Arm cores are for control, not for every packet. "
                            "In the trace they decide the first packet of each new "
                            "flow and run the storage emulation service and the "
                            "operator's agents. NVIDIA's datasheet also lists a "
                            "separate programmable datapath accelerator with 16 "
                            "cores and 256 threads for heavily multi-threaded packet "
                            "work; the twin does not model it."
                        ),
                        novice=(
                            "The card has its own processor, made of Arm cores. They "
                            "are there to make decisions, and not to handle every "
                            "piece of data (packet) that goes by. In this twin's "
                            "sequence they decide what to do with the first packet of "
                            "each new conversation, which is called a flow. They also "
                            "run the service that makes network storage look like a "
                            "local disk, and the operator's helper programs. NVIDIA's "
                            "datasheet lists another part too, a programmable "
                            "datapath accelerator with 16 cores and 256 threads, for "
                            "packet work that is split across very many threads. The "
                            "twin does not model that part."
                        ),
                        expert=(
                            "For control, not every packet: they decide each flow's "
                            "first packet and run storage emulation and operator "
                            "agents. The datasheet's separate 16-core, 256-thread "
                            "programmable datapath accelerator is not modelled."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="dpu-memory-32",
                name="32 GB of on-board DDR5",
                summary="Holds the policy and the switch state where the host cannot map it.",
                details=(
                    L(
                        standard=(
                            "NVIDIA's current datasheet lists 32 GB of on-board DDR5 "
                            "with error correction (the 2021 launch datasheet listed 16 "
                            "GB). The rule table and the virtual "
                            "switch's state live here. A host-side design keeps the "
                            "same data in host memory, which root can read and "
                            "write."
                        ),
                        novice=(
                            "The card has memory of its own. NVIDIA's current "
                            "datasheet lists 32 GB of DDR5 memory with error "
                            "correction built onto the card. The datasheet from the "
                            "2021 launch listed 16 GB. The table of rules and the "
                            "working state of the virtual switch are kept here. In a "
                            "design without a DPU, the same information sits in the "
                            "memory of the server itself. The administrator account "
                            "on the server, called root, can read and change anything "
                            "there."
                        ),
                        expert=(
                            "32 GB on-board DDR5 with ECC per the current datasheet "
                            "(16 GB in the 2021 launch edition). Holds the rule table "
                            "and virtual-switch state; a host-side design keeps them "
                            "in host memory, readable and writable by root."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="networking",
        name="Networking on the card",
        blurb=(
            "The operator's virtual network for the tenant: decided in "
            "software on the Arm cores, carried out in the hardware pipeline."
        ),
        limits="First packet of a flow to software, the rest in hardware; packet counts in the trace are illustrative",
        region_ids=["hw-pipeline", "dpu-os", "network-ports"],
        options=[
            CatalogOption(
                id="net-switch-offload",
                name="Virtual switch with hardware offload (ASAP2)",
                summary="A software switch's rules, installed in the embedded switch.",
                details=(
                    L(
                        standard=(
                            "NVIDIA's Accelerated Switch and Packet Processing (ASAP2) "
                            + term("ASAP2", "moves a virtual switch's forwarding rules into the card's embedded switch")
                            + ". A flow's first packet misses in hardware and goes to "
                            "the software switch, which decides and installs a rule; "
                            "later packets match in hardware. The trace's packet "
                            "ledger separates the two paths and checks that they add "
                            "up."
                        ),
                        novice=(
                            "A virtual switch is software that directs network "
                            "traffic for the machines on a server. NVIDIA has a "
                            "feature called ASAP2, short for Accelerated Switch and "
                            "Packet Processing, that moves the virtual switch's rules "
                            "into the hardware switch built into the card. It works "
                            "like this. The first piece of data (packet) in a new "
                            "conversation finds no matching rule in the hardware. It "
                            "is passed up to the software switch, which decides what "
                            "to do and puts a rule into the hardware. Every later "
                            "packet of that conversation matches the rule and is "
                            "handled in hardware, which is much faster. The packet "
                            "count in this twin's sequence keeps the two routes apart "
                            "and checks that they add up to the total."
                        ),
                        expert=(
                            "ASAP2 moves virtual-switch forwarding rules into the "
                            "embedded switch. A flow's first packet misses in "
                            "hardware, goes to the software switch, which decides and "
                            "installs a rule; later packets match in hardware. The "
                            "packet ledger separates the two paths and checks the "
                            "sum."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="net-overlay",
                name="Overlay networks (VXLAN, GENEVE)",
                summary="Each tenant's traffic wrapped in its own virtual network before it reaches a switch.",
                details=(
                    L(
                        standard=(
                            "An overlay "
                            + term("overlay", "wraps a tenant's packets in an outer header that names the tenant's virtual network")
                            + ". The datasheet lists VXLAN, GENEVE and NVGRE "
                            "encapsulation in hardware. Because the DPU applies the "
                            "header, the host cannot choose which virtual network its "
                            "packets join."
                        ),
                        novice=(
                            "An overlay is a way of giving each customer (tenant) a "
                            "private network on shared equipment. Each piece of the "
                            "tenant's data is wrapped in an extra outer label that "
                            "says which virtual network it belongs to. The datasheet "
                            "lists three standard ways of doing the wrapping, called "
                            "VXLAN, GENEVE and NVGRE, all done in hardware. The "
                            "important point is who puts the label on. The DPU does "
                            "it. So the server cannot choose which virtual network "
                            "its data joins."
                        ),
                        expert=(
                            "Tenant packets get an outer header naming their virtual "
                            "network: VXLAN, GENEVE and NVGRE encapsulation in "
                            "hardware per the datasheet. The DPU applies it, so the "
                            "host cannot choose its virtual network."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="net-firewall",
                name="Stateful firewall (connection tracking)",
                summary="Per-flow allow and deny decisions, kept in the pipeline.",
                details=(
                    L(
                        standard=(
                            "The datasheet lists connection tracking for a stateful "
                            "Layer 4 firewall. In the trace this is what drops the "
                            "forbidden burst: 50 first packets denied in software "
                            "and 4,950 dropped in hardware (illustrative counts)."
                        ),
                        novice=(
                            "A firewall decides which network traffic is allowed. A "
                            "stateful one keeps track of each conversation, so it can "
                            "tell a reply from an uninvited approach. The datasheet "
                            "lists that tracking, called connection tracking, for a "
                            "firewall that works at the level of connections (Layer "
                            "4). In this twin's sequence, this is the part that "
                            "throws away the burst of traffic the tenant is not "
                            "allowed to send. 50 packets, each the first of a new "
                            "conversation, are refused by the software, and 4,950 "
                            "more are dropped by the hardware. Those counts are "
                            "illustrative."
                        ),
                        expert=(
                            "Connection tracking for a stateful Layer 4 firewall, per "
                            "the datasheet. In the trace it drops the forbidden "
                            "burst: 50 first packets denied in software, 4,950 "
                            "dropped in hardware (illustrative)."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Storage the host sees",
        blurb=(
            "The card can present disks that are not in the server, so the "
            "tenant's volumes belong to the operator's storage system."
        ),
        limits="The trace's tenant boots from one emulated NVMe volume; that design is the twin's representative choice",
        region_ids=["emulated-devices", "dpu-os"],
        options=[
            CatalogOption(
                id="storage-snap-nvme",
                name="SNAP: emulated NVMe device",
                summary="An NVMe disk that is really network storage, presented by the card.",
                details=(
                    L(
                        standard=(
                            "NVIDIA's datasheet lists BlueField SNAP as elastic "
                            "block storage with NVMe and virtio-blk emulation, and "
                            "NVMe over Fabrics and NVMe/TCP acceleration. The host "
                            "loads a standard NVMe driver and cannot tell the "
                            "difference. The operator can snapshot, move or detach "
                            "the volume without any software on the host, which is "
                            "how the host in the trace can be wiped from outside."
                        ),
                        novice=(
                            "The card can pretend to be a disk. NVIDIA's datasheet "
                            "lists a feature called BlueField SNAP. It imitates a "
                            "storage device of the NVMe type, or of a type called "
                            "virtio-blk, and it speeds up two ways of reaching NVMe "
                            "storage over a network (NVMe over Fabrics and NVMe/TCP). "
                            "The server loads its ordinary NVMe disk driver and "
                            "cannot tell that the disk is not real. The data is "
                            "really held on the operator's storage system, somewhere "
                            "else on the network. So the operator can take a "
                            "point-in-time copy of the disk (a snapshot), move it, or "
                            "disconnect it, without running any software on the "
                            "server. That is how the server in this twin's sequence "
                            "can be wiped clean from the outside."
                        ),
                        expert=(
                            "BlueField SNAP: elastic block storage with NVMe and "
                            "virtio-blk emulation, plus NVMe-oF and NVMe/TCP "
                            "acceleration. The host loads a standard NVMe driver and "
                            "cannot tell. The operator snapshots, moves or detaches "
                            "the volume with no host software, which is how the host "
                            "is wiped from outside."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="storage-virtio-blk",
                name="SNAP: emulated virtio-blk device",
                summary="The same idea with the virtio block interface.",
                details=(
                    "The virtio family of emulated devices is aimed at "
                    "virtual machines. It is also where NVIDIA's July 2026 "
                    "bulletin applies on the network side: CVE-2026-65094 is "
                    "in the Virtio-Net service. Emulating a device means "
                    "parsing whatever the guest sends, and that parser is "
                    "part of the card's attack surface."
                ),
            ),
            CatalogOption(
                id="storage-direct",
                name="Direct-attached drive on the card",
                summary="An M.2 or U.2 drive connected to the card itself (2021 "
                "datasheet only).",
                details=(
                    "NVIDIA's April 2021 launch datasheet listed M.2 and U.2 "
                    "connector options for direct-attached storage on the card. "
                    "The current datasheet (July 2025) does not list them; it "
                    "lists 128 GB of on-board SSD. The twin uses neither."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="security",
        name="Security functions and upkeep",
        blurb=(
            "What the card does for the operator's security, and what the "
            "operator has to do for the card's."
        ),
        limits="The counters measure where the policy is and who changed it, not whether the card's own software is sound",
        region_ids=["hw-pipeline", "dpu-bmc", "dpu-os"],
        options=[
            CatalogOption(
                id="sec-inline-crypto",
                name="Encryption in the pipeline (IPsec, TLS, MACsec)",
                summary="Traffic encrypted on the card, with keys the host never holds.",
                details=(
                    L(
                        standard=(
                            "The datasheet lists MACsec, IPsec and TLS encryption of "
                            "data in motion with AES-GCM 128 and 256-bit keys. When "
                            "the operator encrypts tenant traffic on the DPU, the "
                            "keys are in the card and not in host memory."
                        ),
                        novice=(
                            "The card can scramble data as it passes through, so that "
                            "anyone who intercepts it on the network cannot read it. "
                            "The datasheet lists three standard methods, called "
                            "MACsec, IPsec and TLS, using a cipher named AES-GCM with "
                            "keys of 128 or 256 bits. The detail that matters for "
                            "this twin is where the keys are kept. When the operator "
                            "encrypts a tenant's traffic on the DPU, the keys are "
                            "inside the card. They are not in the server's memory, "
                            "where the tenant could look for them."
                        ),
                        expert=(
                            "MACsec, IPsec and TLS for data in motion with AES-GCM "
                            "128/256, per the datasheet. Encrypting tenant traffic on "
                            "the DPU keeps the keys in the card, not in host memory."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="sec-secure-boot",
                name="Secure boot and root of trust",
                summary="The card verifies its own software before running it.",
                details=(
                    L(
                        standard=(
                            "The datasheet lists secure boot with a hardware root of "
                            "trust, secure firmware update, flash encryption and device "
                            "attestation. "
                            "This is what the DPU's first boot in the trace relies "
                            "on. It establishes that the software is the vendor's. "
                            "It does not establish that the software has no bugs."
                        ),
                        novice=(
                            "Before the card runs its software, it checks that the "
                            "software is genuine. The datasheet lists secure boot, "
                            "which makes that check starting from a part of the "
                            "hardware that cannot be altered (a hardware root of "
                            "trust). It also lists secure updating of the card's "
                            "built-in software, encryption of the card's stored "
                            "software, and a way for the card to prove what it is "
                            "running (device attestation). The first start-up of the "
                            "DPU in this twin's sequence depends on this. Be clear "
                            "about what it proves. It proves the software came from "
                            "the maker. It does not prove the software is free of "
                            "mistakes."
                        ),
                        expert=(
                            "Secure boot with a hardware root of trust, secure "
                            "firmware update, flash encryption and device "
                            "attestation, per the datasheet. The DPU's first boot "
                            "relies on it. It establishes provenance, not the absence "
                            "of bugs."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="sec-patching",
                name="Patching the card's software",
                summary="A second computer per server is a second thing to keep current.",
                details=(
                    "NVIDIA's security bulletin of July 2026 covers "
                    "CVE-2026-65094: a vulnerability in Virtio-Net on BlueField-3 \"where a VM "
                    "user may cause a Write-What-Where condition by crafted "
                    "message\", and a successful exploit \"may lead to Code "
                    "Execution in Virtio-Net scope\" (NVIDIA's wording). NVIDIA "
                    "scores it 9.0, critical. The bulletin's revision history "
                    "says this identifier replaced a withdrawn one, "
                    "CVE-2025-33209. Fixed versions "
                    "are Virtio-Net 25.10.6 and, on the long-term-support "
                    "lines, 25.10.2, 24.10.50 and 23.10.23. Earlier "
                    "bulletins exist; this twin read only this one."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="How the operator reaches the card",
        blurb=(
            "The operator's path to the DPU does not go through the host. "
            "That path is why the card can be set up before the host has "
            "power and changed while a hostile host is running."
        ),
        limits="One 1GbE out-of-band port (NVIDIA's datasheet); RShim from the host is one of the channels restricted mode removes",
        region_ids=["dpu-bmc", "oob-port", "operator-control"],
        options=[
            CatalogOption(
                id="mgmt-bmc-oob",
                name="DPU management controller over the out-of-band port",
                summary="Redfish to a controller on the card, on its own network.",
                details=(
                    L(
                        standard=(
                            "NVIDIA's DOCA Platform Framework documentation for Zero "
                            "Trust deployments says DPUs are managed through their "
                            "management controller using the Redfish protocol, with all management traffic on the DPU's out-of-band "
                            "network \"for secure isolation\" (NVIDIA's phrase). Redfish is the same management interface server "
                            "controllers such as Dell's iDRAC speak."
                        ),
                        novice=(
                            "The operator needs a way to reach the card that does not "
                            "pass through the tenant's server. NVIDIA's DOCA Platform "
                            "Framework documentation, in its section on Zero Trust "
                            "setups, says DPUs are managed through their own small "
                            "management controller, using a standard management "
                            "language called Redfish. It says all management traffic "
                            "travels on the DPU's out-of-band network, meaning a "
                            "network kept apart from the one carrying the tenant's "
                            "data, \"for secure isolation\" (NVIDIA's phrase). Redfish "
                            "is the same management language spoken by the "
                            "controllers built into servers, such as Dell's iDRAC."
                        ),
                        expert=(
                            "DPF's Zero Trust documentation: DPUs are managed through "
                            "their BMC over Redfish, with all management traffic on "
                            "the DPU's out-of-band network \"for secure isolation\". "
                            "The same Redfish that server controllers such as iDRAC "
                            "speak."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mgmt-dpf",
                name="DOCA Platform Framework",
                summary="NVIDIA's Kubernetes-based system for provisioning fleets of DPUs.",
                details=(
                    "The framework's Zero Trust guide treats the host as "
                    "untrusted towards the data-centre network and states "
                    "that the host sees the DPU as a standard network card "
                    "with no access to its management plane. It requires "
                    "bare-metal servers with BlueField-3 DPUs and access to "
                    "their management controllers. The twin was written against version 26.4.1; version "
                    "26.8.0, current on 27 November 2026, says the same."
                ),
            ),
            CatalogOption(
                id="mgmt-rshim",
                name="RShim from the host",
                summary="A console and image-loading channel from the host into the card.",
                details=(
                    L(
                        standard=(
                            "RShim "
                            + term("RShim", "gives a host a console on the DPU and a way to push it a new operating-system image")
                            + ". It is convenient where host and card have one owner. It "
                            "is the first thing root tries in the trace, and one of "
                            "the five channels NVIDIA lists as restrictable in Zero "
                            "Trust mode."
                        ),
                        novice=(
                            "RShim is a channel from the server into the card. "
                            "Through it, someone on the server gets a console on the "
                            "DPU, which is a way to type commands to it, and a way to "
                            "load a whole new operating system onto it. That is handy "
                            "when the server and the card have the same owner. For a "
                            "tenant who means harm it is an obvious way in. It is the "
                            "first thing the administrator account (root) tries in "
                            "this twin's sequence. It is also one of the five "
                            "channels that NVIDIA lists as ones that can be closed in "
                            "Zero Trust mode."
                        ),
                        expert=(
                            "A host-side console on the DPU and a path to push it a "
                            "new OS image. Convenient under one owner. The first "
                            "thing root tries in the trace, and one of the five "
                            "channels restrictable in Zero Trust mode."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="software",
        name="Software on the card",
        blurb=(
            "The card runs Linux and NVIDIA's DOCA framework; what the "
            "operator runs on top is the operator's."
        ),
        limits="The trace's three software tasks and their 5 cores are illustrative, not a published sizing",
        region_ids=["dpu-os", "arm-cores"],
        options=[
            CatalogOption(
                id="sw-doca",
                name="NVIDIA DOCA",
                summary="The software framework for programming the card's engines.",
                details=(
                    "NVIDIA's datasheet presents DOCA as the framework "
                    "through which the card's acceleration engines are "
                    "programmed, with backward compatibility across "
                    "BlueField generations. The operating-mode documentation "
                    "this twin relies on is part of the DOCA documentation."
                ),
            ),
            CatalogOption(
                id="sw-operator-services",
                name="The operator's services",
                summary="Virtual switch control, storage emulation, policy and telemetry agents.",
                details=(
                    "The three software tasks in the trace's ledger. Their "
                    "core counts (2, 2 and 1) are the twin's stand-ins. The "
                    "same three, with the same counts, are what the "
                    "comparison table places on the host's processors for "
                    "NIC mode."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="ports",
        name="Network ports",
        blurb=(
            "The only way from the host to the network, and it is on the far "
            "side of the pipeline."
        ),
        limits="Up to 400 Gb/s Ethernet, or InfiniBand NDR (NVIDIA's datasheet)",
        region_ids=["network-ports", "datacenter-network"],
        options=[
            CatalogOption(
                id="ports-ethernet",
                name="Ethernet, up to 400 Gb/s",
                summary="One or two ports. The trace's server has two.",
                details=(
                    "The current datasheet lists one or two ports with up to "
                    "400 Gb/s Ethernet connectivity. They plug into a "
                    "fabric such as the one in the DellPowerSwitchSN6000 "
                    "twin."
                ),
            ),
            CatalogOption(
                id="ports-infiniband",
                name="InfiniBand",
                summary="NDR at up to 400 Gb/s per port, or NDR200 at 200 Gb/s.",
                details=(
                    "The current datasheet lists NDR InfiniBand at up to 400 "
                    "Gb/s, and NVIDIA's user guide lists two-port DPU models at "
                    "NDR (400 Gb/s) and at NDR200 (200 Gb/s). The trace is an Ethernet "
                    "story; the operating modes are the same."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="host-platform",
        name="The server around it",
        blurb=(
            "A DPU is a card in someone's server. The server brings its own "
            "management controller, which is the operator's second way in."
        ),
        limits="The host's 64 cores are illustrative; how a cloud protects the server's own controller is outside this twin",
        region_ids=["host-cpu", "host-memory", "platform-bmc"],
        options=[
            CatalogOption(
                id="host-server",
                name="A rack server with a DPU slot",
                summary="For example a Dell PowerEdge with a BlueField-3 DPU option.",
                details=(
                    "The DellPowerEdgeXE9680 twin's catalog lists "
                    "BlueField-3 DPUs for the host and services network of "
                    "that 8-GPU server, beside SuperNICs for the GPUs. Any "
                    "server with a suitable PCIe slot, standby power to it "
                    "and room to cool the card can host one."
                ),
            ),
            CatalogOption(
                id="host-platform-bmc",
                name="The server's management controller",
                summary="Powers the host on and off for the operator.",
                details=(
                    L(
                        standard=(
                            "The DellIDRAC twin follows a server's management "
                            "controller coming up on standby power with the host "
                            "off. The DPU's controller does the same thing one slot "
                            "over. The operator uses the server's controller to "
                            "power the host on only after the DPU is ready."
                        ),
                        novice=(
                            "Every server has a small management controller of its "
                            "own, separate from the one on the DPU. The DellIDRAC "
                            "twin follows Dell's version of it starting up on standby "
                            "power while the server itself is still switched off. The "
                            "controller on the DPU does the same thing, in the card "
                            "slot next to it. The operator uses the server's "
                            "controller for one step that matters a great deal here. "
                            "It switches the server on only after the DPU is ready."
                        ),
                        expert=(
                            "The DellIDRAC twin follows a server BMC coming up on "
                            "standby power with the host off; the DPU's controller "
                            "does the same one slot over. The operator powers the "
                            "host on through the server's BMC only once the DPU is "
                            "ready."
                        ),
                    )
                ),
            ),
        ],
    ),
]
