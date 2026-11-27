"""Use-case build sheets for the BlueField-3 DPU twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). All three organizations are representative, not
reported deployments, and each summary says so. Counts in the outcomes are
the twin's illustrative ledger; vendor statements are labelled NVIDIA's."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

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
                "A provider that rents virtual machines keeps its "
                "networking and storage software in the hypervisor, "
                "underneath the tenant. A provider that rents bare metal "
                "has no underneath: the tenant's operating system is the "
                "bottom layer of the host. Anything the provider runs on "
                "that host is the tenant's to remove. So the provider puts "
                "its software on a second computer the tenant cannot log "
                "in to, and that computer is the network card."
            ),
            (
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
            (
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
                "A company running its own database servers has no hostile "
                "tenant. The administrator of the host and the administrator "
                "of the network card are colleagues. Running the card in "
                "NIC mode gives them the hardware offloads with nothing "
                "extra to boot or patch, and NVIDIA notes that NIC mode on "
                "BlueField-3 reduces power consumption because the Arm "
                "cores are inactive."
            ),
            (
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
