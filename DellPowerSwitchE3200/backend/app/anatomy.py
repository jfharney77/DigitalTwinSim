"""Chassis-anatomy data: an annotated top-down floorplan of the E3200-ON.

Like the R760 app's anatomy.py, the chassis is data, not code. ``ANATOMY``
describes a top-down view of the 1RU switch as blocks in a normalized
coordinate space the frontend renders as SVG. Front of the switch — the
access ports, console and management — is at x=0 (left); the rear, with the
power supplies, fans and the 100GbE uplinks, is at x=100. Air flows the same
way the data does not: intake at the port (I/O) side, exhaust at the PSU
side ("I/O to PSU" airflow).

Geometry is stylized and representative of the series (the PoE-heavy 48-port
layout); the three models differ mainly in the front-panel port bank and the
PSU wattage, both called out in the catalog. Per the project's scope
guardrails: favor a correct mental model over exact mm placement. Figures are
from the Dell PowerSwitch E3200-ON spec sheet (August 2024, v1.9); the fan
count (three pluggable modules) and the PoE budget ceilings are from the
N3200-ON/E3200-ON Installation Guide; the series dates from 2022 (ESG First
Look, December 2022).
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import ChassisAnatomy, ChassisRegion, Photo, SourceLink, Stat

P_E3200_FRONT = Photo(
    url="/e3200-front.svg",
    caption=(
        "Front panel of an E3200-ON 48-port model: a bank of RJ45 access "
        "ports with PoE, four SFP+/SFP28 uplinks, and the console, USB and "
        "out-of-band management cluster. The two 100GbE QSFP28 uplinks and "
        "the power supplies sit on the rear."
    ),
    credit="Illustration for this teaching tool; not a Dell product image.",
)

ANATOMY = ChassisAnatomy(
    id="e3200",
    name="PowerSwitch E3200-ON",
    vendor="Dell Technologies",
    form_factor="1RU open-networking edge switch",
    generation="E3200-ON Series (introduced 2022)",
    year=2022,
    width=100,
    height=48,
    overview=L(
        novice=(
            "A network switch is the box that lets all the computers in a "
            "building talk to each other. Historically you bought the switch "
            "and its software as one inseparable product from one company. This "
            "one is different: the hardware and the operating system are "
            "separate purchases, and the switch ships with a small standard "
            "program whose only job is to go and fetch whichever network "
            "operating system you chose. (Once that system is installed, later "
            "start-ups go straight to it.) Watch where the power actually goes, "
            "too. Most of the electricity this switch draws is not consumed by "
            "the switch at all — it is sent back out of the front ports to "
            "power the telephones, cameras, and wireless access points plugged "
            "into it. That is why the power peak happens when those ports come "
            "up, not when the switch is working hardest."
        ),
        plain=(
            "A 1RU open-networking campus switch booting from mains power to "
            "line-rate forwarding. The distinctive path is the '-ON' part: "
            "hardware initialisation, then ONIE — a standard install environment "
            "whose job is to fetch and install a network operating system "
            "chosen independently of the switch vendor, and which later boots "
            "bypass once that OS is in flash — then the switching silicon is "
            "programmed and the ports come up. The network OS boot is the "
            "longest stage. Note where the wattage goes: most of it leaves "
            "through the front ports as Power over Ethernet for phones, "
            "cameras, and access points, so the power peak is the PoE step "
            "rather than peak forwarding."
        ),
        standard=(
            "The Dell PowerSwitch E3200-ON is a 1RU, high-performance open-"
            "networking switch built for Layer 3 distribution at the network edge "
            "— large enterprise offices, branches and campuses. A non-blocking, "
            "store-and-forward architecture gives every port line-rate L2 "
            "switching and L3 routing, up to 1560 Gbps of switching capacity and "
            "2167 Mpps of forwarding on the top model. The series spans three "
            "variants: the E3224F-ON (24× 1GbE SFP fiber, runs SmartFabric OS10), "
            "the E3248P-ON (48× 1GbE copper with 30W PoE, runs Enterprise SONiC), "
            "and the E3248PXE-ON (48× 1/2.5/5/10GbE Multigigabit copper with 90W "
            "PoE, runs Enterprise SONiC). All three add four SFP+/SFP28 uplinks up "
            "front and two 100GbE QSFP28 uplinks at the rear, dual hot-swap 80 "
            "PLUS Platinum power supplies, and three variable-speed fan modules. "
            "'ON' means Open Networking: the hardware ships with ONIE, the "
            "open installer that loads a disaggregated network OS, so the "
            "switch silicon and the software are chosen separately. This floorplan is the PoE-heavy 48-port layout, top-down "
            "with the lid off: ports on the left, power and uplinks on the right."
        ),
        technical=(
            "1RU open-networking L3 campus switch: power-on → boot loader/ONIE "
            "(ONIE runs only when no NOS is installed) → disaggregated NOS (SmartFabric OS10 or Enterprise SONiC) → ASIC "
            "programming → ports and PoE → line rate. NOS boot holds the max "
            "dwell. Data rate is zero through every boot phase and ramps only "
            "at forwarding. PoE delivery is the power peak and the engine "
            "asserts it — most of the draw is budget leaving the front panel, "
            "not switch consumption. Airflow is I/O-to-PSU; the floorplan is "
            "the 48-port PoE layout."
        ),
        expert=(
            "1RU open-networking L3 switch: GRUB/ONIE (install only) → "
            "disaggregated NOS → ASIC → "
            "ports/PoE → line rate. NOS boot holds max dwell; data rate zero "
            "until forwarding. PoE step is the asserted power peak — the budget "
            "leaves the front panel rather than being consumed."
        ),
    ),
    regions=[
        ChassisRegion(
            id="access-ports",
            kind="ports",
            label="Access ports · front panel",
            x=1, y=1, w=7, h=32,
            description=L(
                standard=(
                    "The front-panel access ports — the edge-facing side of "
                    "the switch. Depending on model this is 24 fiber SFP ports "
                    "(E3224F), 48 RJ45 copper GbE ports (E3248P), or 48 RJ45 "
                    "Multigigabit ports that auto-sense 1/2.5/5/10GbE "
                    "(E3248PXE). Each copper port pairs a PHY ("
                    + term("PHY", "the analog transceiver that puts bits on the wire")
                    + ") with the switching ASIC. Auto-negotiation and "
                      "auto-MDI/MDIX live here. Per-port Energy-Efficient "
                      "Ethernet is on the spec sheet too, but Dell notes "
                      "Enterprise SONiC does not support it, so on the 48-port "
                      "models it is hardware waiting for software."
                ),
                novice=(
                    "The sockets on the front that devices plug into. Which "
                    "sockets they are depends on the model: 24 for fibre-optic "
                    "cable, 48 for ordinary copper network cable at one "
                    "gigabit a second, or 48 copper sockets that set their own "
                    "speed from 1 up to 10 gigabits a second. Behind each "
                    "copper socket is a small chip that turns the bits into "
                    "electrical signals on the wire and back. The sockets also "
                    "agree a speed with the device at the other end by "
                    "themselves. The specification sheet lists a power-saving "
                    "feature for each socket as well. Dell notes that the "
                    "SONiC operating system does not support it, so on the "
                    "48-socket models it is hardware waiting for software."
                ),
                expert=(
                    "Front access ports: 24 SFP (E3224F), 48 RJ45 GbE (E3248P) "
                    "or 48 Multigig 1/2.5/5/10GbE (E3248PXE). A PHY per copper "
                    "port in front of the ASIC; auto-negotiation and "
                    "auto-MDI/MDIX. EEE is on the spec sheet but unsupported "
                    "by Enterprise SONiC."
                ),
            ),
        ),
        ChassisRegion(
            id="sfp-uplinks",
            kind="uplink",
            label="4× SFP+ / SFP28",
            x=1, y=34, w=7, h=6,
            description=L(
                standard=(
                    "Four integrated front uplink cages: 10GbE SFP+ on the "
                    "E3224F/E3248P, or 25GbE SFP28 on the E3248PXE. These take "
                    "pluggable optics or direct-attach copper and are the usual "
                    "path to an aggregation or distribution layer when the rear "
                    "100GbE ports are more than the site needs."
                ),
                novice=(
                    "Four faster sockets on the front for links to the rest of "
                    "the network. Each takes a small plug-in module for fibre "
                    "cable, or a short ready-made copper cable. They are the "
                    "usual way to reach the next layer of switches when the "
                    "two very fast sockets on the back are more than the site "
                    "needs."
                ),
                expert=(
                    "Four front uplink cages: 10GbE SFP+ (E3224F, E3248P) or "
                    "25GbE SFP28 (E3248PXE), for optics or DAC."
                ),
            ),
        ),
        ChassisRegion(
            id="mgmt-panel",
            kind="mgmt",
            label="Console · USB · OOB mgmt",
            x=1, y=41, w=7, h=6,
            description=L(
                standard=(
                    "The management cluster on the front panel: a 10/100/1000BASE-T "
                    "out-of-band (OOB) management port on a network isolated from "
                    "the data ports, a USB Type-A port for USB auto-configuration "
                    "(drop a config file on a flash drive and the switch deploys "
                    "itself), and two console ports — a MicroUSB Type-B and an RJ45 "
                    "RS-232 — for direct serial access when there is no network at "
                    "all."
                ),
                novice=(
                    "The sockets used to manage the switch, grouped together "
                    "on the front. One is a network socket on a separate "
                    "network from the one that carries users' traffic. One is "
                    "a USB socket: put a memory stick with a settings file in "
                    "it and the switch sets itself up. Two more connect a "
                    "laptop straight to the switch by cable, for when there is "
                    "no network at all."
                ),
                expert=(
                    "Front management cluster: 10/100/1000BASE-T OOB port on "
                    "an isolated network, USB Type-A for auto-configuration, "
                    "MicroUSB Type-B and RJ45 RS-232 consoles."
                ),
            ),
        ),
        ChassisRegion(
            id="poe-system",
            kind="poe",
            label="PoE power subsystem (PSE)",
            x=10, y=1, w=14, h=46,
            description=L(
                standard=(
                    "The Power-over-Ethernet subsystem: the Power Sourcing "
                    "Equipment (PSE) "
                    + term("PSE", "controllers that inject DC power onto the same twisted pairs that carry data")
                    + ", so an access point, IP phone or camera needs only one "
                      "cable. The E3248P delivers 802.3at (Type 2, up to 30W "
                      "per port); the E3248PXE delivers 802.3bt (Type 4, up to "
                      "90W per port). The total PoE budget is set by the "
                      "installed power supplies, which is why these models "
                      "take the biggest PSUs and optional external power "
                      "shelves. The fiber E3224F has no PoE."
                ),
                novice=(
                    "The part that sends electrical power out along the "
                    "network cables. Power travels on the same wires as the "
                    "data, so an access point, a phone or a camera needs only "
                    "one cable. The 30 watt model can supply up to 30 watts "
                    "from each socket and the top model up to 90. The total "
                    "that all the sockets can supply together depends on the "
                    "power supplies fitted. That is why these two models have "
                    "the biggest power supplies and can take extra ones in a "
                    "separate box. The fibre model sends out no power."
                ),
                expert=(
                    "PSE controllers injecting DC on the data pairs. E3248P: "
                    "802.3at Type 2, 30W per port. E3248PXE: 802.3bt Type 4, "
                    "90W per port. Budget set by installed PSUs, hence the "
                    "largest supplies and optional external shelves. None on "
                    "the E3224F."
                ),
            ),
        ),
        ChassisRegion(
            id="cpu",
            kind="cpu",
            label="Control plane · 4-core CPU",
            x=27, y=1, w=28, h=6,
            description=L(
                standard=(
                    "The control-plane computer: a 4-core CPU with 8GB (E3224F) or "
                    "16GB (E3248) of memory and a 32GB SSD. It runs the network "
                    "operating system — the Linux-based SmartFabric OS10 or "
                    "Enterprise SONiC — which owns the CLI, SNMP and APIs, speaks "
                    "the routing protocols (BGP, OSPF, PIM, BFD), and programs the "
                    "ASIC. It does not touch packets in the fast path; it decides "
                    "the rules the ASIC then enforces at line rate. Dual firmware "
                    "images on-board allow a safe upgrade or rollback."
                ),
                novice=(
                    "The switch's own small computer: a processor with memory "
                    "and a small solid-state drive. It runs the switch's "
                    "operating system. That system provides the commands an "
                    "administrator types, exchanges information with other "
                    "switches about where traffic should go, and loads the "
                    "resulting rules into the switching chip. It does not "
                    "handle the traffic itself. It decides the rules, and the "
                    "switching chip applies them at full speed. The switch "
                    "keeps two copies of its software, so an upgrade that goes "
                    "wrong can be undone."
                ),
                expert=(
                    "Control plane: 4-core CPU, 8GB (E3224F) or 16GB (E3248) "
                    "RAM, 32GB SSD. Runs OS10 or Enterprise SONiC: CLI, SNMP, "
                    "APIs, BGP, OSPF, PIM, BFD, and ASIC programming. Not in "
                    "the fast path. Dual firmware images for upgrade and "
                    "rollback."
                ),
            ),
        ),
        ChassisRegion(
            id="asic",
            kind="asic",
            label="Switching ASIC · data plane",
            x=27, y=8, w=28, h=32,
            description=L(
                standard=(
                    "The switching ASIC — the packet processor at the heart of "
                    "the switch, and where 'non-blocking, line-rate' is actually "
                    "delivered. Every frame is switched or routed in hardware here "
                    "in a store-and-forward pipeline: it looks up the destination "
                    "in on-chip tables (MAC address table, IP routes, VLANs, "
                    "ACLs held in TCAM), buffers it (8MB, or 32MB on the "
                    "E3248PXE), and forwards it — up to 2167 Mpps with no CPU in "
                    "the loop. VXLAN encapsulation and MLAG hashing run in this "
                    "silicon too."
                ),
                novice=(
                    "The switching chip, which does the switch's real work. "
                    "Every piece of traffic passes through it. The chip takes "
                    "in each piece whole, looks up where it should go in "
                    "tables kept on the chip, holds it briefly in memory if "
                    "the way out is busy, and sends it on. All of this happens "
                    "in hardware, with the switch's small computer playing no "
                    "part, and that is how every socket can run at full speed "
                    "at once. Some more advanced network features run in this "
                    "chip too."
                ),
                expert=(
                    "The data plane: store-and-forward switching and routing "
                    "in hardware against on-chip tables (MAC, routes, VLANs, "
                    "ACLs in TCAM), 8MB buffer or 32MB on the E3248PXE, up to "
                    "2167 Mpps with no CPU in the loop. VXLAN encapsulation "
                    "and MLAG hashing included."
                ),
            ),
        ),
        *[
            ChassisRegion(
                id=f"fan-{i}",
                kind="cooling",
                label=f"Fan {i + 1}",
                x=58, y=1 + i * 15, w=14, h=14,
                description=(
                    "One of three pluggable, variable-speed fan modules (the "
                    "count is from Dell's installation guide). They "
                    "pull air front-to-rear — intake at the port (I/O) side, "
                    "exhaust past the power supplies ('I/O to PSU' airflow) — "
                    "and spin only as fast as the sensed temperature and port "
                    "load require, which (with Dell Fresh Air support up to "
                    "45°C / 113°F) keeps cooling power and noise down. A failed "
                    "fan is a field-replaceable module."
                ),
            )
            for i in range(3)
        ],
        ChassisRegion(
            id="psu-1",
            kind="power",
            label="PSU 1 · 80+ Platinum",
            x=76, y=1, w=23, h=16,
            description=L(
                standard=(
                    "One of two internal, hot-swappable 80 PLUS Platinum power "
                    "supplies (87%+ efficient in all modes). Rated per model — "
                    "550W on the E3224F, 1050W on the E3248P, 1600W on the "
                    "E3248PXE — because most of that wattage is the PoE budget "
                    "handed to the front ports, not the switch's own draw. Running "
                    "two gives 1+1 redundancy; either can carry the system, and "
                    "each is fed from a separate cord."
                ),
                novice=(
                    "One of two power supplies inside the switch. Either can "
                    "be pulled out and replaced while the switch runs. They "
                    "waste little electricity as heat. Their size depends on "
                    "the model, because most of the power is not for the "
                    "switch itself. It is passed on through the front sockets "
                    "to the devices plugged into them. With two fitted, either "
                    "one can run the switch alone, and each has its own power "
                    "cord."
                ),
                expert=(
                    "One of two internal hot-swap 80 PLUS Platinum supplies "
                    "(87%+): 550W (E3224F), 1050W (E3248P), 1600W (E3248PXE), "
                    "sized mostly by the PoE budget. 1+1 with separate cords."
                ),
            ),
        ),
        ChassisRegion(
            id="psu-2",
            kind="power",
            label="PSU 2 · 80+ Platinum",
            x=76, y=18, w=23, h=16,
            description=L(
                standard=(
                    "The second hot-swap power supply. On the E3224F it can be AC "
                    "or DC (add two 550W DC supplies for DC redundancy). Optional "
                    "external MPS-1S / MPS-3S power shelves add still more supplies "
                    "to extend the PoE budget on the E3248P and E3248PXE beyond "
                    "what fits internally. Dell's Warnings and Specifications "
                    "document gives total PoE budgets of 1440W on the E3248P "
                    "and 4320W on the E3248PXE, and the second is more than "
                    "two internal 1600W supplies give — the shelf is how you "
                    "power a full row of 90W Wi-Fi access points."
                ),
                novice=(
                    "The second power supply. On the fibre model it can be a "
                    "kind that runs from the DC power found in telephone "
                    "company buildings. The two models that power devices can "
                    "also take a separate box of extra power supplies, to send "
                    "out more power than the two inside can provide. Dell's "
                    "specification document puts the limit at 1,440 watts for "
                    "the 30 watt model and 4,320 watts for the top model. The "
                    "second figure is more than the two inside supplies give. "
                    "The extra box is how a whole row of 90 watt Wi-Fi access "
                    "points gets its power."
                ),
                expert=(
                    "Second hot-swap PSU; AC or DC on the E3224F. External "
                    "MPS-1S / MPS-3S shelves extend the PoE budget on the "
                    "E3248P and E3248PXE. PoE budgets per Dell's Warnings and "
                    "Specifications: 1440W and 4320W."
                ),
            ),
        ),
        ChassisRegion(
            id="qsfp-uplinks",
            kind="uplink",
            label="2× 100GbE QSFP28 (rear)",
            x=76, y=35, w=23, h=12,
            description=L(
                standard=(
                    "Two high-capacity 100GbE QSFP28 uplink ports on the rear of "
                    "the chassis — the 'built-in rear high capacity ports' that let "
                    "an edge switch hand off to the core or spine without "
                    "consuming the front cages. Under both OS10 and Enterprise "
                    "SONiC, Dell documents them as Ethernet ports running at 100GbE "
                    "or 40GbE (stacking over them is an OS6 feature of the sibling "
                    "N3200 line, not available here). These are the fat pipes out "
                    "of the closet."
                ),
                novice=(
                    "Two very fast sockets on the back, each able to carry 100 "
                    "gigabits a second. They connect the switch to the centre "
                    "of the network and leave the front sockets free for other "
                    "things. Dell's documents say they work as ordinary "
                    "network sockets at 100 or 40 gigabits a second under "
                    "either operating system. A related family of Dell "
                    "switches can use sockets like these to join several "
                    "switches into one, and that feature is not available "
                    "here. These are the big pipes out of the wiring closet."
                ),
                expert=(
                    "2 x 100GbE QSFP28 on the rear, documented as Ethernet at "
                    "100GbE or 40GbE under OS10 and Enterprise SONiC. No "
                    "stacking (an OS6 feature of the N3200 line)."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="Form factor", value="1RU · non-blocking store-and-forward"),
        Stat(label="Access ports", value="24× 1G SFP or 48× 1–10G copper (PoE)"),
        Stat(label="Uplinks", value="4× SFP+/SFP28 front + 2× 100G QSFP28 rear"),
        Stat(label="Switching capacity", value="528 / 576 / 1560 Gbps (by model)"),
        Stat(label="Forwarding rate", value="733 / 800 / 2167 Mpps (by model)"),
        Stat(label="PoE", value="802.3at 30W or 802.3bt 90W (48-port models)"),
        Stat(label="Power", value="Dual hot-swap 80 PLUS Platinum PSU"),
        Stat(label="Cooling", value="3 pluggable fan modules · I/O-to-PSU airflow"),
        Stat(label="Max PoE budget", value="1440 W (E3248P) / 4320 W (E3248PXE, with external supplies)"),
        Stat(label="Network OS", value="SmartFabric OS10 or Enterprise SONiC (ONIE)"),
    ],
    sources=[
        SourceLink(
            label="Dell PowerSwitch E3200-ON spec sheet (PDF, Aug 2024)",
            url="https://www.delltechnologies.com/asset/en-us/products/networking/technical-support/dell-powerswitch-e3200-specsheet.pdf",
        ),
        SourceLink(
            label="Dell PowerSwitch E3200 Series product page",
            url="https://www.dell.com/en-us/shop/ipovw/networking-e3200-series",
        ),
        SourceLink(
            label="N3200-ON/E3200-ON Installation Guide: fans (three pluggable modules)",
            url="https://www.dell.com/support/manuals/en-us/networking-n3200-series/n3200-on_e3200-on_install_pub/fans?guid=guid-ecdc9695-c620-401a-9c6b-42bf3aa83bda&lang=en-us",
        ),
        SourceLink(
            label="N3200-ON/E3200-ON Installation Guide: PoE budget specifications",
            url="https://www.dell.com/support/manuals/en-us/networking-n3200-series/n3200-on_e3200-on_install_pub/poe-budget-specifications?guid=guid-20cfc11e-210e-4984-85ad-82e8110525d1&lang=en-us",
        ),
        SourceLink(
            label="N3200-ON/E3200-ON Series Warnings and Specifications: total PoE budget (reseller copy of Dell's PDF)",
            url="https://www.sklep-dell.pl/media/products/4ba7a49348b56bc1d1f5c95d2c96c2fc/attachments/pl_PL/n3200-e3200-specyfikajca-eng.pdf",
        ),
        SourceLink(
            label="IEEE P802.3bt draft Annex 145C (Nov 2017): where the 12.5 ohm loop figure comes from",
            url="https://grouper.ieee.org/groups/802/3/bt/public/nov17/Annex_145C_markup.docx",
        ),
        SourceLink(
            label="N3248/E3248 2x100G port support in OS6, OS10 and Enterprise SONiC (Dell KB)",
            url="https://www.dell.com/support/kbdoc/en-us/000207542/dell-networking-n3248-2x100g-port-in-dell-sonic",
        ),
        SourceLink(
            label="ESG First Look: Dell PowerSwitch E3200-ON Series (PDF, Dec 2022)",
            url="https://www.delltechnologies.com/asset/en-us/products/networking/industry-market/dell-powerswitch-e3200-on-series-esg-first-look.pdf",
        ),
        SourceLink(
            label="ONIE overview: first boot vs subsequent boots (Open Compute Project)",
            url="https://opencomputeproject.github.io/onie/overview/index.html",
        ),
        SourceLink(
            label="OS10: installing a new image with ONIE (Dell KB)",
            url="https://www.dell.com/support/kbdoc/en-us/000199005/dell-emc-networking-os10-install-via-onie-install-fresh-install",
        ),
        SourceLink(
            label="Enterprise SONiC: Getting Started and Basics (Dell KB)",
            url="https://www.dell.com/support/kbdoc/en-us/000263481/dell-networking-enterprise-sonic-getting-started-and-basics-guide",
        ),
        SourceLink(
            label="Dell EMC Networking ONIE Technology Guide (PDF, Sept 2019)",
            url="https://infohub.delltechnologies.com/static/media/client/7phukh/57ae5efd-8700-40e4-a268-37a88b6763fc.pdf",
        ),
    ],
    photo=P_E3200_FRONT,
)
