"""Configuration catalog for the BlueField-3 DPU twin — backend data, not
frontend code. Categories map onto the map via ``region_ids`` so the UI can
light up where an option lives. The first category is the operating mode,
because it decides whether the twin's claim holds at all. Copy is written for
a technically skilled reader new to the product; vocabulary (DPU, ECPF,
RShim, overlay, SNAP, Redfish, out-of-band) is spelled out on first use.
Figures and claims are labelled as NVIDIA's; core counts for tasks and packet
counts anywhere in this twin are illustrative."""

from __future__ import annotations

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
                    "NVIDIA describes Zero Trust mode, also called restricted "
                    "mode, as a specialized variation of DPU mode that keeps "
                    "the Arm cores active and isolates the external host. "
                    "The documentation lists what can be restricted, each "
                    "individually: the host assigning itself port owner, "
                    "access to hardware counters, the tracer, the RShim "
                    "interface, and firmware flashing. It is set with the mlxprivhost tool from the DPU's own "
                    "command line, and NVIDIA marks the change as always "
                    "blocked from the host. It is not live at once: NVIDIA says "
                    "the card must be reset for it to take effect and "
                    "recommends a power cycle, and the tool's manual says "
                    "disabling RShim needs a power cycle. The manual documents "
                    "flags for RShim, the tracer, counter reads and port "
                    "ownership, and none for firmware flashing. The DOCA "
                    "Platform Framework then manages the card "
                    "through its management controller. In this twin the "
                    "host's privilege set in this mode is empty, and all six "
                    "of the trace's attempts fail."
                ),
            ),
            CatalogOption(
                id="mode-dpu",
                name="DPU mode (embedded function owns the switch)",
                summary="The default on DPU models. The Arm side owns the switch; the host is not restricted.",
                details=(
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
            ),
            CatalogOption(
                id="mode-nic",
                name="NIC mode",
                summary="The card is an ordinary adapter and the Arm cores are inactive.",
                details=(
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
                    "NVIDIA's documentation says BlueField-3 SuperNIC models "
                    "ship in NIC mode by default. NVIDIA's user guide lists "
                    "them with 8 Arm cores and 16 GB of memory. They are the cards used "
                    "one per GPU in servers like the one in the "
                    "DellPowerEdgeXE9680 twin, where the job is fast "
                    "Ethernet between GPUs and the host and the card have "
                    "the same owner. The twin's claim about a hostile host "
                    "is not a claim about a card in that mode."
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
                    "The Arm cores are for control, not for every packet. "
                    "In the trace they decide the first packet of each new "
                    "flow and run the storage emulation service and the "
                    "operator's agents. NVIDIA's datasheet also lists a "
                    "separate programmable datapath accelerator with 16 "
                    "cores and 256 threads for heavily multi-threaded packet "
                    "work; the twin does not model it."
                ),
            ),
            CatalogOption(
                id="dpu-memory-32",
                name="32 GB of on-board DDR5",
                summary="Holds the policy and the switch state where the host cannot map it.",
                details=(
                    "NVIDIA's current datasheet lists 32 GB of on-board DDR5 "
                    "with error correction (the 2021 launch datasheet listed 16 "
                    "GB). The rule table and the virtual "
                    "switch's state live here. A host-side design keeps the "
                    "same data in host memory, which root can read and "
                    "write."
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
                    "NVIDIA's Accelerated Switch and Packet Processing "
                    "(ASAP2) moves a virtual switch's forwarding rules into "
                    "the card's embedded switch. A flow's first packet "
                    "misses in hardware and goes to the software switch, "
                    "which decides and installs a rule; later packets match "
                    "in hardware. The trace's packet ledger separates the "
                    "two paths and checks that they add up."
                ),
            ),
            CatalogOption(
                id="net-overlay",
                name="Overlay networks (VXLAN, GENEVE)",
                summary="Each tenant's traffic wrapped in its own virtual network before it reaches a switch.",
                details=(
                    "An overlay wraps a tenant's packets in an outer header "
                    "that names the tenant's virtual network. The datasheet "
                    "lists VXLAN, GENEVE and NVGRE encapsulation in "
                    "hardware. Because the DPU applies the header, the host "
                    "cannot choose which virtual network its packets join."
                ),
            ),
            CatalogOption(
                id="net-firewall",
                name="Stateful firewall (connection tracking)",
                summary="Per-flow allow and deny decisions, kept in the pipeline.",
                details=(
                    "The datasheet lists connection tracking for a stateful "
                    "Layer 4 firewall. In the trace this is what drops the "
                    "forbidden burst: 50 first packets denied in software "
                    "and 4,950 dropped in hardware (illustrative counts)."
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
                    "NVIDIA's datasheet lists BlueField SNAP as elastic "
                    "block storage with NVMe and virtio-blk emulation, and "
                    "NVMe over Fabrics and NVMe/TCP acceleration. The host "
                    "loads a standard NVMe driver and cannot tell the "
                    "difference. The operator can snapshot, move or detach "
                    "the volume without any software on the host, which is "
                    "how the host in the trace can be wiped from outside."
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
                    "The datasheet lists MACsec, IPsec and TLS encryption of "
                    "data in motion with AES-GCM 128 and 256-bit keys. When "
                    "the operator encrypts tenant traffic on the DPU, the "
                    "keys are in the card and not in host memory."
                ),
            ),
            CatalogOption(
                id="sec-secure-boot",
                name="Secure boot and root of trust",
                summary="The card verifies its own software before running it.",
                details=(
                    "The datasheet lists secure boot with a hardware root of "
                    "trust, secure firmware update, flash encryption and device "
                    "attestation. "
                    "This is what the DPU's first boot in the trace relies "
                    "on. It establishes that the software is the vendor's. "
                    "It does not establish that the software has no bugs."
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
                    "NVIDIA's DOCA Platform Framework documentation for Zero "
                    "Trust deployments says DPUs are managed through their "
                    "management controller using the Redfish protocol, with all management traffic on the DPU's out-of-band "
                    "network \"for secure isolation\" (NVIDIA's phrase). Redfish is the same management interface server "
                    "controllers such as Dell's iDRAC speak."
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
                    "RShim gives a host a console on the DPU and a way to "
                    "push it a new operating-system image. It is convenient "
                    "where host and card have one owner. It is the first "
                    "thing root tries in the trace, and one of the five "
                    "channels NVIDIA lists as restrictable in Zero Trust "
                    "mode."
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
                    "The DellIDRAC twin follows a server's management "
                    "controller coming up on standby power with the host "
                    "off. The DPU's controller does the same thing one slot "
                    "over. The operator uses the server's controller to "
                    "power the host on only after the DPU is ready."
                ),
            ),
        ],
    ),
]
