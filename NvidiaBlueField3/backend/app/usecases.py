"""Use-case build sheets for the BlueField-3 DPU twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). All three organizations are representative, not
reported deployments, and each summary says so. Counts in the outcomes are
the twin's illustrative ledger; vendor statements are labelled NVIDIA's."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem
from .slowpath import DEFAULT_FRAME, FRAMES, break_even_packets

#: The planner's break-even at the default frame, so the sheet cannot drift.
_EDGE = round(break_even_packets({f[0]: f[2] for f in FRAMES}[DEFAULT_FRAME]))

USE_CASES: list[UseCase] = [
    UseCase(
        id="bare-metal-cloud",
        title="A cloud that rents whole servers to strangers",
        summary=(
            "Representative. A provider hands each tenant a physical server "
            "with root and still has to keep tenants apart. The trace this "
            "twin plays."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A provider that rents virtual machines keeps its "
                        "networking and storage software in the hypervisor, "
                        "underneath the tenant. A provider that rents bare metal "
                        "has no underneath: the tenant's operating system is the "
                        "bottom layer of the host. Anything the provider runs on "
                        "that host is the tenant's to remove. So the provider puts "
                        "its software on a second computer the tenant cannot log "
                        "in to, and that computer is the network card."
                    ),
                    novice=(
                        "Many cloud providers rent out virtual machines, which "
                        "are pretend computers that run inside a real one. Such a "
                        "provider keeps its own networking and storage software "
                        "in the hypervisor, the layer that runs the virtual "
                        "machines. That layer sits underneath the customer (the "
                        "tenant), out of reach. A provider that rents out a whole "
                        "physical server, known as bare metal, has no such layer. "
                        "The tenant's operating system is the lowest thing on the "
                        "server. Anything the provider installs on that server, "
                        "the tenant can remove. So the provider puts its software "
                        "on a second computer that the tenant cannot log in to. "
                        "That second computer is the network card."
                    ),
                    expert=(
                        "A VM provider keeps its networking and storage software "
                        "in the hypervisor, beneath the tenant. Bare metal has no "
                        "beneath: the tenant's OS is the bottom layer and "
                        "anything on the host is the tenant's to remove. So the "
                        "provider's software goes on a second computer the tenant "
                        "cannot log in to: the network card."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The order of operations is the design. The DPU boots on "
                        "standby power and is reached over its own management "
                        "port. It is put in Zero Trust mode from its own side, "
                        "because the mode it ships in is one NVIDIA lists as "
                        "host-trusted, and the restriction is applied with a reset "
                        "of the card before the host is ever powered. The tenant's policy is installed. Only then "
                        "does the host get power. The provider also treats the "
                        "DPU as a computer to be patched, since a flaw in its "
                        "software is a flaw in the wall."
                    ),
                    novice=(
                        "The design lies in the order in which things are done. "
                        "The DPU starts first, on the small amount of standby "
                        "power a server supplies before it is switched on. The "
                        "operator reaches it through the card's own management "
                        "socket. The card is then put into Zero Trust mode from "
                        "the card's own side. That step is needed because the "
                        "mode the card is delivered in is one NVIDIA lists as "
                        "trusting the server. The restriction is made effective "
                        "by resetting the card, before the server has ever been "
                        "powered on. Next the rules for this tenant are loaded. "
                        "Only after all that is the server given power. The "
                        "provider also treats the DPU as a computer that needs "
                        "security updates. A flaw in its software is a flaw in "
                        "the wall between tenants."
                    ),
                    expert=(
                        "The order is the design: the DPU boots on standby power "
                        "and is reached over its own management port; it is put "
                        "in Zero Trust mode from its own side, since the shipped "
                        "mode is host-trusted, and reset before the host is ever "
                        "powered; policy is installed; then the host gets power. "
                        "The DPU is also patched as a computer, since its flaws "
                        "are the wall's."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "How much of the work the hardware carries depends on "
                        "the tenant's traffic. Bulk storage moves long "
                        "connections and barely touches the Arm cores. A "
                        "service that opens a connection for every short "
                        "request sends each one's first packet to them, and in "
                        "this twin's estimate flows under about "
                        f"{_EDGE} packets of 1,538 bytes cannot fill a 400 "
                        "Gb/s link."
                    ),
                    novice=(
                        "How much work the fast hardware takes on depends on "
                        "what the tenant runs. Copying large amounts of stored "
                        "data uses long connections, so the card's processor "
                        "cores are hardly involved. A service that opens a new "
                        "connection for every small request sends the first "
                        "packet of each one to those cores. In this twin's "
                        "estimate, if connections carry fewer than about "
                        f"{_EDGE} full-sized packets, the cores become the "
                        "limit and a 400 gigabit link cannot be filled."
                    ),
                    expert=(
                        "Traffic shape decides: bulk storage barely touches "
                        "the Arm cores; short-request services hit them per "
                        f"connection, limiting below about {_EDGE} packets per "
                        "flow (estimate)."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(category_id="operating-mode", option_id="mode-zero-trust", qty=1,
                        rationale="The host is a stranger's; its management privileges over the card have to go."),
            UseCaseItem(category_id="card-model", option_id="bf3-dpu", qty=1,
                        rationale="The Arm cores have to be active, so a DPU model, not a card left in NIC mode."),
            UseCaseItem(category_id="networking", option_id="net-overlay", qty=1,
                        rationale="The DPU applies the tenant's overlay header, so the host cannot pick its virtual network."),
            UseCaseItem(category_id="networking", option_id="net-firewall", qty=1,
                        rationale="Forbidden flows are dropped before the first switch."),
            UseCaseItem(category_id="storage", option_id="storage-snap-nvme", qty=1,
                        rationale="The boot volume stays the provider's, so a compromised host can be wiped from outside."),
            UseCaseItem(category_id="management", option_id="mgmt-bmc-oob", qty=1,
                        rationale="Provisioning and policy changes arrive on a path the host is not on."),
            UseCaseItem(category_id="security", option_id="sec-patching", qty=1,
                        rationale="The DPU's software is part of the isolation and has had critical fixes."),
        ],
        outcomes=[
            Stat(label="Host cores spent on infrastructure", value="0 of 64 (illustrative host)"),
            Stat(label="Attempts from the host", value="6 made"),
            Stat(label="Policy changes from the host", value="0"),
            Stat(label="Policy changes from the operator", value="2, both over the out-of-band port"),
        ],
    ),
    UseCase(
        id="shared-gpu-cluster",
        title="A GPU cluster shared between teams that do not trust each other",
        summary=(
            "Representative. An AI cluster gives each team its own servers "
            "for a while, and the platform group keeps tenancy on the DPU."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "GPU servers are too expensive to sit behind a hypervisor "
                        "that taxes them, so shared clusters often hand out bare "
                        "metal. A server like the one in the DellPowerEdgeXE9680 "
                        "twin carries two kinds of BlueField-3: SuperNICs in NIC "
                        "mode, one per GPU, for traffic between GPUs, and a DPU "
                        "for the host's own network and storage. The tenancy "
                        "boundary is on the DPU. The GPU network is isolated by "
                        "the fabric, which is the DellPowerSwitchSN6000 twin's "
                        "territory."
                    ),
                    novice=(
                        "Servers full of graphics processors (GPUs) cost a great "
                        "deal. Running them under a hypervisor, the software "
                        "layer that makes virtual machines, would take away some "
                        "of their performance. So shared clusters often hand each "
                        "team whole physical servers. A server like the one in "
                        "the DellPowerEdgeXE9680 twin carries two kinds of "
                        "BlueField-3 card. There are SuperNICs, one for each GPU, "
                        "set to act as plain network adapters (NIC mode), for the "
                        "traffic between GPUs. And there is a DPU for the "
                        "server's own network and storage. The line that keeps "
                        "one team's work apart from another's is on the DPU. The "
                        "network between GPUs is kept separate by the switches, "
                        "which is the subject of the DellPowerSwitchSN6000 twin."
                    ),
                    expert=(
                        "GPU servers are too expensive to tax with a hypervisor, "
                        "so shared clusters hand out bare metal. An XE9680-class "
                        "server carries SuperNICs in NIC mode, one per GPU, and a "
                        "DPU for the host's network and storage. Tenancy is on "
                        "the DPU; the GPU network is isolated by the fabric (the "
                        "DellPowerSwitchSN6000 twin)."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The part of the twin that matters most here is the first "
                        "counter. Every host core that runs a virtual switch or a "
                        "storage client is a core not feeding the GPUs. With the "
                        "control software on the DPU, the host's cores are the "
                        "tenant's. NVIDIA's own figure, from its 2021 announcement, is that "
                        "one BlueField-3 delivers the equivalent data-centre "
                        "services of up to 300 CPU cores; "
                        "the twin's ledger is far more modest and counts only "
                        "what it places."
                    ),
                    novice=(
                        "For this use, the most important part of the twin is its "
                        "first counter. Every processor core in the server that "
                        "is busy running a virtual switch or a storage program is "
                        "a core that is not preparing work for the GPUs. When "
                        "that control software runs on the DPU, all of the "
                        "server's cores belong to the tenant. NVIDIA has a figure "
                        "of its own, from its 2021 announcement: one BlueField-3 "
                        "delivers data-centre services equal to as many as 300 "
                        "processor cores. This twin's count is far more modest. "
                        "It counts only the tasks that it actually places."
                    ),
                    expert=(
                        "The first counter matters most here: every host core "
                        "running a virtual switch or storage client is one not "
                        "feeding GPUs. With control software on the DPU the "
                        "host's cores are the tenant's. NVIDIA's 2021 figure is "
                        "up to 300 CPU cores' worth of services per card; the "
                        "twin's ledger counts only what it places."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(category_id="operating-mode", option_id="mode-zero-trust", qty=1,
                        rationale="For the DPU on the host network: the teams hold root."),
            UseCaseItem(category_id="operating-mode", option_id="mode-nic", qty=8,
                        rationale="For the per-GPU cards: plain fast adapters, no second computer needed."),
            UseCaseItem(category_id="card-model", option_id="bf3-dpu", qty=1,
                        rationale="One per server, for host networking and storage."),
            UseCaseItem(category_id="card-model", option_id="bf3-supernic", qty=8,
                        rationale="One per GPU, as in the XE9680 twin."),
            UseCaseItem(category_id="networking", option_id="net-switch-offload", qty=1,
                        rationale="The first packet goes to the Arm cores and the rest stay in hardware."),
            UseCaseItem(category_id="management", option_id="mgmt-dpf", qty=1,
                        rationale="A fleet of DPUs is provisioned as a fleet."),
            UseCaseItem(category_id="host-platform", option_id="host-server", qty=1,
                        rationale="The GPU server the DPU sits in."),
        ],
        outcomes=[
            Stat(label="Host cores spent on infrastructure", value="0 (computed from task placement)"),
            Stat(label="DPU Arm cores busy", value="5 of 16 (illustrative)"),
            Stat(label="Cards in NIC mode", value="Outside the twin's claim, by design"),
        ],
    ),
    UseCase(
        id="one-owner-nic-mode",
        title="An enterprise that owns the host and the card, and chooses NIC mode",
        summary=(
            "Representative. The honest fork: where the host is not a "
            "stranger's, the second computer may not be worth running."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A company running its own database servers has no hostile "
                        "tenant. The administrator of the host and the administrator "
                        "of the network card are colleagues. Running the card in "
                        "NIC mode gives them the hardware offloads with nothing "
                        "extra to boot or patch, and NVIDIA notes that NIC mode on "
                        "BlueField-3 reduces power consumption because the Arm "
                        "cores are inactive."
                    ),
                    novice=(
                        "A company that runs its own database servers has no "
                        "tenant to fear. The person who manages the server and "
                        "the person who manages the network card work for the "
                        "same employer. Setting the card to NIC mode, where it "
                        "acts as a plain network adapter, gives them the hardware "
                        "features that speed up networking. There is no second "
                        "computer to start up or to keep updated. NVIDIA also "
                        "notes that NIC mode on BlueField-3 uses less power, "
                        "because the card's Arm processor is switched off."
                    ),
                    expert=(
                        "A company's own database servers have no hostile tenant. "
                        "NIC mode gives the hardware offloads with nothing extra "
                        "to boot or patch, and NVIDIA notes lower power on "
                        "BlueField-3 because the Arm cores are inactive."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The twin's table shows what that choice gives up, in the "
                        "twin's own terms: the control software lands on host "
                        "cores, and a policy kept in host software is only as "
                        "strong as the host. If the company later wants the "
                        "network team's policy to survive a compromised server, "
                        "the same card can be switched to DPU mode and then "
                        "restricted. The reverse path has a rule: NVIDIA says a "
                        "card must leave Zero Trust mode before it can be put in "
                        "NIC mode."
                    ),
                    novice=(
                        "The twin's table shows what that choice gives up, "
                        "measured the way the twin measures things. The control "
                        "software now runs on the server's own processor cores. "
                        "And a set of rules kept in software on the server is "
                        "only as safe as the server is. Suppose the company later "
                        "wants the network team's rules to hold even when a "
                        "server has been broken into. The same card can be "
                        "changed to DPU mode and then restricted. Going back the "
                        "other way has a rule attached. NVIDIA says a card has to "
                        "leave Zero Trust mode before it can be put into NIC "
                        "mode."
                    ),
                    expert=(
                        "What it gives up: control software lands on host cores, "
                        "and host-kept policy is only as strong as the host. The "
                        "same card can later go to DPU mode and be restricted. "
                        "The reverse has a rule: a card must leave Zero Trust "
                        "mode before NIC mode."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(category_id="operating-mode", option_id="mode-nic", qty=1,
                        rationale="One owner for host and card; no boundary to defend."),
            UseCaseItem(category_id="card-model", option_id="bf3-supernic", qty=1,
                        rationale="Ships in NIC mode already."),
            UseCaseItem(category_id="security", option_id="sec-inline-crypto", qty=1,
                        rationale="Encryption offload works in any mode."),
            UseCaseItem(category_id="ports", option_id="ports-ethernet", qty=1,
                        rationale="Ordinary Ethernet to the company's own fabric."),
        ],
        outcomes=[
            Stat(label="Host cores spent on infrastructure", value="5 of 64 (illustrative)"),
            Stat(label="Policy changes from the host, same six attempts", value="4"),
            Stat(label="Second computer to boot and patch", value="None"),
        ],
    ),
]
