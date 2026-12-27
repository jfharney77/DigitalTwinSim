"""The narrated tour of the NVIDIA BlueField-3 DPU — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats that
follow one bare-metal tenant from an unpowered rack to a hostile host and the
limits of the design, pin the trace at the moments that carry the story, and
narrate each one. The frontend player owns the clock; nothing here knows
about time, IO or the web (AST-checked in ``tests/test_tour.py``, the same
rule as ``engine.py``).

The signature beat is ``host-owned-policy-holds``: root on the host tries the
five management channels a host has into its network card, every lit region
is on the host's side or at the card's host-facing edge, and the policy is
unchanged. Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; each beat's ``trace_cursor`` is the
step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``DpuAnatomy`` is unchanged. The peel goes from the host inwards:

    0  the host, the server's controller, and the world beyond the card
    1  the card's edges: the PCIe link, the devices the host sees, the ports
    2  inside the DPU: Arm cores, memory, operating system, pipeline, BMC
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import DpuAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "host-owned-policy-holds"

_HOST = 0
_EDGES = 1
_DPU = 2


def layer_map(anatomy: DpuAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"armcores", "dpumemory", "dpuos", "pipeline", "dpubmc"}:
            layers[region.id] = _DPU
        elif region.kind in {"link", "functions", "ports", "oobport"}:
            layers[region.id] = _EDGES
        else:
            layers[region.id] = _HOST
    return layers


def build_tour(anatomy: DpuAnatomy) -> Tour:
    """The BlueField-3 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="two-computers-one-server",
            title="Two computers in one server",
            script=L(
                novice=(
                    "This is a map of one server in a cloud company's data "
                    "centre. The left half is the server a customer will "
                    "rent: their software, their operating system, the "
                    "processors and the memory. The right half is a "
                    "network card of an unusual kind, called a DPU. It is "
                    "a complete small computer, with processor cores, "
                    "memory and an operating system of its own, and its "
                    "own management socket at the bottom. The thin strip "
                    "down the middle is the slot the card sits in, and it "
                    "is the only connection between the halves. The card "
                    "here is the NVIDIA BlueField-3. Nothing has power "
                    "yet. This tour is about two counters that should stay "
                    "at zero: server cores doing the cloud company's work, "
                    "and rule changes made from the server."
                ),
                standard=(
                    "The NVIDIA BlueField-3 DPU, drawn around one "
                    "boundary. Left: the host, meaning the tenant's "
                    "workload, the tenant's operating system, the "
                    "server's processors and memory. Right: the DPU, a "
                    "PCIe card with up to 16 Arm cores, 32 GB of memory, "
                    "its own operating system, a hardware packet pipeline "
                    "and its own management controller and out-of-band "
                    "port. Between them: the PCIe link. Beyond the card: "
                    "the network and the operator. Nothing is powered. "
                    "Host cores spent on infrastructure: 0. Policy "
                    "changes from the host: 0."
                ),
                expert=(
                    "Host left, DPU right, PCIe between, fabric and "
                    "operator beyond. Unpowered. Both counters 0."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_HOST,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-dpu-boots-first",
            title="The DPU boots first",
            script=L(
                novice=(
                    "Power is connected, and the server stays switched "
                    "off. The card does not wait for it. On the small "
                    "amount of standby power a plugged-in server always "
                    "supplies, the card's processor cores start, check "
                    "that their software is genuine, and load the card's "
                    "own operating system. Every lit block is on the "
                    "right. This takes three minutes in this twin, a "
                    "made-up but reasonable figure, and the card will have "
                    "to do it a second time. It is also what the idea costs: a "
                    "second computer in every server, to start, to "
                    "update and to power."
                ),
                standard=(
                    "On standby power, with the host off, the DPU's own "
                    "management controller comes up and the Arm cores "
                    "boot the card's Linux from on-card storage, verified "
                    "by secure boot. The operator's agents start. It takes "
                    "180 illustrative seconds, paid again at the power cycle "
                    "that follows the lockdown, and it is the honest cost of the design: a second "
                    "computer per server to boot, patch and power. One "
                    "task is running, on 1 of 16 Arm cores, and no host "
                    "region is lit."
                ),
                expert=(
                    "Standby rail: DPU BMC, verified Arm boot, agents. "
                    "Host off. 180 s, repeated after lockdown."
                ),
            ),
            camera=frame("arm-cores", "dpu-memory", "dpu-os", "dpu-bmc"),
            region_ids=["dpu-bmc", "arm-cores", "dpu-memory", "dpu-os"],
            layer_reveal=_DPU,
            trace_cursor=2,
            duration_ms=24_000,
        ),
        TourStep(
            id="the-host-loses-its-privileges",
            title="The host loses its privileges",
            script=L(
                novice=(
                    "A network card normally obeys the computer it is "
                    "plugged into. That computer can reload the card's "
                    "software and change its settings. Here the computer "
                    "is about to belong to a stranger. So the cloud "
                    "company reaches in through the card's management "
                    "socket and switches the card into what NVIDIA calls "
                    "Zero Trust mode. After this, the card turns down "
                    "those requests when they come from the server. The switch can only be thrown from the card's side, and "
                    "NVIDIA says it takes hold only after the card is "
                    "restarted, and recommends switching its power off and on. "
                    "That is the moment shown here: the card has gone dark and "
                    "is starting again, this time locked. It is the longest "
                    "wait in the story, four minutes in this twin, which is "
                    "the twin's own start-up time over again and not a figure "
                    "from NVIDIA. As delivered, the card does not have the switch thrown, and "
                    "everything that follows depends on this step."
                ),
                standard=(
                    "The step the claim depends on. DPU models ship in "
                    "DPU mode, in which the Arm side owns the embedded "
                    "switch and the host keeps several management "
                    "privileges. The operator sets Zero Trust mode, also "
                    "called restricted mode, with mlxprivhost from the "
                    "DPU's own command line. NVIDIA lists what the host "
                    "can then be blocked from: port ownership, hardware "
                    "counters, the tracer, the RShim interface and firmware "
                    "flashing. The command alone is not enough. NVIDIA says the "
                    "Arm and NIC parts must be reset for it to take effect "
                    "and recommends a power cycle, so the trace gives that "
                    "its own step, and the tour is paused on it: the card "
                    "restarts and comes up restricted. It is the longest "
                    "stage of the trace, 240 seconds, which is the twin's own "
                    "60 seconds of standby and 180 seconds of boot paid again. "
                    "NVIDIA publishes no duration. The host is still off."
                ),
                expert=(
                    "ECPF default is unrestricted. mlxprivhost from the Arm side, then a power cycle: Zero "
                    "Trust mode. Host privilege set empty. Longest stage."
                ),
            ),
            camera=frame("dpu-os", "arm-cores", "oob-port", "operator-control", "dpu-bmc"),
            region_ids=["operator-control", "oob-port", "dpu-os", "dpu-bmc"],
            layer_reveal=_DPU,
            trace_cursor=4,
            duration_ms=24_000,
        ),
        TourStep(
            id="policy-arrives-out-of-band",
            title="Policy arrives out of band",
            script=L(
                novice=(
                    "The server has been rented. The cloud company sends "
                    "the card the rules for this customer: who the server "
                    "may talk to, how its traffic is kept apart from "
                    "other customers', and that it must be scrambled on "
                    "the wire. Follow the lit blocks from the bottom "
                    "right. The rules come in through the management "
                    "socket, are kept by the card's operating system, and "
                    "are loaded into the packet hardware. They never pass "
                    "through the server, which is still off. The rule set "
                    "is at version 1."
                ),
                standard=(
                    "The tenant's policy, an overlay network, firewall "
                    "rules and encryption, arrives over the 1GbE "
                    "out-of-band port. The virtual switch's control plane "
                    "on the Arm cores holds it and installs it in the "
                    "hardware pipeline. Every lit region is right of the "
                    "PCIe link and the host has not been powered on. "
                    "Policy version 1, one change by the operator, 12 "
                    "illustrative rules."
                ),
                expert=(
                    "Policy v1 over OOB into the Arm vswitch and the "
                    "eswitch. No host region on the path."
                ),
            ),
            camera=frame("dpu-os", "hw-pipeline", "dpu-bmc", "oob-port", "operator-control"),
            region_ids=["operator-control", "oob-port", "dpu-os", "hw-pipeline"],
            layer_reveal=_DPU,
            trace_cursor=5,
            duration_ms=24_000,
        ),
        TourStep(
            id="what-the-tenant-is-handed",
            title="What the tenant is handed",
            script=L(
                novice=(
                    "Now the server is switched on and handed over. The "
                    "customer gets all of it, including the administrator "
                    "account. Looking across the strip, the server sees "
                    "two ordinary devices: a network connection and a "
                    "disk. The disk is the card pretending. The data is "
                    "really on the cloud company's storage, fetched over "
                    "the network. The work of running that network and "
                    "that disk is done by the card, on 5 of its own 16 "
                    "processor cores. All 64 of the server's cores are "
                    "the customer's, which is why the first counter reads "
                    "zero. The core counts are made-up but reasonable."
                ),
                standard=(
                    "The operator powers the host on, and the tenant has "
                    "root. The host enumerates two PCIe functions from "
                    "the card: a network interface, and an NVMe disk "
                    "emulated by the card (NVIDIA's SNAP) and served from "
                    "network storage. NVIDIA's documentation says the "
                    "host sees the DPU as a standard network card with no "
                    "access to its management plane. The task ledger has "
                    "six entries and none is in a host region: host cores "
                    "spent on infrastructure 0 of 64, DPU Arm cores busy "
                    "5 of 16, illustrative."
                ),
                expert=(
                    "Host on, tenant root. Sees a NIC and a SNAP NVMe "
                    "function. Infra cores: host 0 of 64, DPU 5 of 16."
                ),
            ),
            camera=frame("tenant-workload", "host-cpu", "host-memory", "pcie-link",
                         "emulated-devices"),
            region_ids=["tenant-workload", "host-os", "host-cpu", "pcie-link",
                        "emulated-devices"],
            layer_reveal=_DPU,
            trace_cursor=6,
            duration_ms=24_000,
        ),
        TourStep(
            id="packets-stay-in-hardware",
            title="Packets stay in hardware",
            script=L(
                novice=(
                    "The customer's software is sending data. The very "
                    "first packet of the connection went up to the card's "
                    "processor cores to be checked against the rules. "
                    "This is what happened next: a million more packets, "
                    "all handled by the card's packet hardware, which "
                    "labels each one, scrambles it and sends it out of "
                    "the network socket. The card's processor cores are "
                    "dark, because the hardware does not need them for a "
                    "connection it already knows. The server's cores are "
                    "busy only with the customer's own work. A million is "
                    "a made-up number. The split is the point."
                ),
                standard=(
                    "The flow's first packet missed in the pipeline and "
                    "was decided by the virtual switch on the Arm cores, "
                    "which then offloaded a rule: NVIDIA's ASAP2. Every "
                    "later packet is encapsulated, tracked, encrypted and "
                    "transmitted in hardware, and the arm-cores block is "
                    "dark. The ledger: 1,000,000 packets in hardware "
                    "against 1 by way of the Arm cores, illustrative, "
                    "with sent equal to forwarded plus dropped. Host "
                    "cores spent on infrastructure: 0."
                ),
                expert=(
                    "First packet to the Arm vswitch, rule offloaded, "
                    "rest in the eswitch. Arm off the data path."
                ),
            ),
            camera=frame("host-os", "pcie-link", "emulated-devices", "hw-pipeline",
                         "network-ports"),
            region_ids=["host-os", "pcie-link", "emulated-devices", "hw-pipeline",
                        "network-ports"],
            layer_reveal=_DPU,
            trace_cursor=8,
            duration_ms=24_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Now the customer's server turns hostile. Whoever controls "
                        "it has the full administrator account and tries all five "
                        "of the usual ways a server can manage its network card. "
                        "The card is in Zero Trust mode. How many of the five "
                        "attempts do you think get through?"
                    ),
                    standard=(
                        "Root on the host now tries the five management channels a "
                        "host has into its network card. The card is in Zero Trust "
                        "mode. How many of the five succeed?"
                    ),
                    expert=(
                        "Root, five host management channels, Zero Trust mode. How "
                        "many succeed?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Three of them, the ones that would replace or get around "
                            "the rules, because the administrator controls the whole "
                            "server"
                        ),
                        standard=(
                            "Three: the image push, the firmware flash and port "
                            "ownership, because root owns the host"
                        ),
                        expert=(
                            "Three; the policy-changing ones"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Two of them, the ones that only look at the card and "
                            "change nothing"
                        ),
                        standard=(
                            "Two: the counter read and the tracer, because they only "
                            "observe"
                        ),
                        expert=(
                            "Two; the read-only ones"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "None of the five: every attempt is made, counted and "
                            "refused"
                        ),
                        standard=(
                            "None of the five: all are made and all are refused"
                        ),
                        expert=(
                            "None; five refused"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "Each attempt is judged by the mode the card is in. In Zero "
                        "Trust mode the server has no privileges on the card at "
                        "all. So all five attempts are made and all five are "
                        "refused. The rules are still at version 1, and the server "
                        "has changed nothing. The zero belongs to the mode. With "
                        "the card in ordinary DPU mode and no restriction, the same "
                        "five attempts would give 3 changes to the rules and 2 "
                        "reads of the card's state."
                    ),
                    standard=(
                        "All five attempts are made and all five are refused. "
                        "Each attempt is adjudicated from the card's mode, and in "
                        "Zero Trust mode the host's privilege set is empty: five "
                        "made, five refused, policy still at version 1, 0 policy "
                        "changes from the host. In DPU mode without the "
                        "restriction, the same five give 3 changes and 2 reads. The "
                        "zero belongs to the mode."
                    ),
                    expert=(
                        "Adjudicated from mode; Zero Trust privilege set is empty: "
                        "five made, five refused, policy at version 1. Unrestricted "
                        "DPU mode: 3 changes, 2 reads."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The host is owned, and the policy holds",
            script=L(
                novice=(
                    "Now the server turns hostile. Someone holding the "
                    "administrator account, the customer or a criminal "
                    "who broke in, attacks the card. That account "
                    "controls everything on the left. It tries five "
                    "things with the card maker's own tools: load a new "
                    "operating system onto the card, replace the card's "
                    "built-in software, take ownership of the network "
                    "sockets, read the card's internal counters, and "
                    "switch on its diagnostic tracing. Look at what is "
                    "lit. The whole server, the strip, and the card's "
                    "front door. Nothing beyond it. The card's operating "
                    "system and its packet hardware, where the rules "
                    "live, are dark. The card refuses all five, because "
                    "it was put in Zero Trust mode before the server was "
                    "ever switched on. Attempts: five. Rule changes from "
                    "the server: zero. On a card left as delivered, "
                    "three of the five would have worked."
                ),
                standard=(
                    "Root on a host it fully owns tries the five "
                    "management channels a host has into its network "
                    "card: an operating-system image pushed over RShim, "
                    "a firmware flash, port ownership, the hardware "
                    "counters and the tracer. The lit regions are the "
                    "host, the PCIe link and the devices the host sees. "
                    "The DPU's operating system and the pipeline, where "
                    "the policy is, are dark. Each attempt is adjudicated "
                    "from the card's mode, and in Zero Trust mode the "
                    "host's privilege set is empty: five made, five "
                    "refused, policy still at version 1, 0 policy "
                    "changes from the host. In DPU mode without the "
                    "restriction, the same five give 3 changes and 2 "
                    "reads. The zero belongs to the mode."
                ),
                expert=(
                    "Root tries RShim, fw flash, port owner, counters, "
                    "tracer. Restricted: 5 refused, policy v1. "
                    "Unrestricted ECPF: 3 changes, 2 reads."
                ),
            ),
            camera=frame("tenant-workload", "host-cpu", "host-memory", "pcie-link",
                         "emulated-devices", "dpu-os", "hw-pipeline"),
            region_ids=["tenant-workload", "host-os", "host-cpu", "host-memory",
                        "pcie-link", "emulated-devices"],
            layer_reveal=_DPU,
            trace_cursor=9,
            duration_ms=26_000,
        ),
        TourStep(
            id="what-the-boundary-does-not-promise",
            title="What the boundary does not promise",
            script=L(
                novice=(
                    "Three honest limits. First, all of this depended on "
                    "Zero Trust mode. A card left as delivered trusts its "
                    "server more, and some models are sold with the "
                    "second computer switched off. Second, the card is a "
                    "computer and has bugs like one. In July 2026 NVIDIA "
                    "fixed a serious flaw, CVE-2026-65094, in a part of "
                    "the card's software that serves virtual machines. "
                    "This rented server does not use that part, but the "
                    "card still needs its updates. Third, the card "
                    "protects the cloud company's rules from the "
                    "customer. It does not protect the customer's data "
                    "from whoever broke into the customer's server, and "
                    "the customer has to trust the cloud company."
                ),
                standard=(
                    "What the counters leave out. The zero holds in Zero "
                    "Trust mode: NVIDIA ships DPU models in DPU mode and "
                    "SuperNIC models in NIC mode, where the Arm cores "
                    "are inactive. The DPU's software is an attack "
                    "surface: NVIDIA's July 2026 bulletin fixed "
                    "CVE-2026-65094, a critical flaw in Virtio-Net on "
                    "BlueField-3 reachable by a virtual-machine user, in "
                    "version 25.10.6. It is not on this trace's path, "
                    "and it shows the card must be patched. And the "
                    "protection runs one way: operator from tenant, not "
                    "tenant from operator, and not the tenant's data "
                    "from a compromised host."
                ),
                expert=(
                    "Mode-dependent. DPU stack is attack surface "
                    "(CVE-2026-65094, Virtio-Net). Protects the operator "
                    "from the tenant only."
                ),
            ),
            camera=frame("emulated-devices", "arm-cores", "dpu-memory", "dpu-os",
                         "hw-pipeline"),
            region_ids=["dpu-os", "arm-cores", "emulated-devices"],
            layer_reveal=_DPU,
            trace_cursor=12,
            duration_ms=24_000,
        ),
        TourStep(
            id="the-account",
            title="The account",
            script=L(
                novice=(
                    "Added up. The server was taken over and has to be "
                    "wiped. The card does not, because nothing on it was "
                    "changed from the server. Six attempts were made, "
                    "counting a burst of forbidden traffic that the card "
                    "dropped, and none changed a rule. The rules changed "
                    "twice, both times by the cloud company through the "
                    "card's own socket, the second time to cut the "
                    "server off. No server core was ever spent on the "
                    "cloud company's work. The price was a second "
                    "computer to start and to keep updated. NVIDIA has "
                    "announced a successor, BlueField-4, and said to "
                    "expect early availability during 2026."
                ),
                standard=(
                    "The account. Six attempts from the host, 0 policy "
                    "changes from the host; policy version 2 from two "
                    "operator changes, the second a quarantine installed "
                    "under a live hostile host. Packets: 1,007,001 sent, "
                    "1,000,001 forwarded, 7,000 dropped, 51 by way of "
                    "the Arm cores. Host cores spent on infrastructure: "
                    "0 on all fourteen steps. The host is rebuilt and "
                    "the DPU is not. BlueField-4 was announced in October 2025 and has had a "
                    "datasheet since June 2026; NVIDIA said to expect early "
                    "availability with Vera Rubin platforms in 2026, and no "
                    "general-availability notice was found on 27 November 2026."
                ),
                expert=(
                    "6 attempts, 0 host-side changes, policy v2 by the "
                    "operator, ledger closes, host infra cores 0. "
                    "BlueField-4 announced."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_HOST,
            trace_cursor=13,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="bluefield3-tour",
        title="One bare-metal tenant, and a card that is its own computer",
        intro=L(
            novice=(
                "A guided walk through the life of one rented server, from "
                "the moment it is plugged in to the moment its "
                "administrator turns on the network card, narrated beat by "
                "beat. Sit back and watch, or pause and click anything to "
                "look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through one bare-metal tenancy: the DPU "
                "boots first, the host is handed over, and root on the "
                "host tries to change the policy. Watch it play, or pause "
                "and explore; Resume tour brings the camera back."
            ),
            expert="Narrated DPU-first bring-up, handover, hostile host. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: DpuAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
