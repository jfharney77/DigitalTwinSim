"""Component catalog for the PowerEdge XR9700 twin: backend data, not
frontend code, like the other twins. Categories map onto the anatomy's
regions via ``region_ids`` so the UI can light up where an option lives.
Copy is written for a technically skilled reader new to outdoor telecom
hardware: vocabulary (RAN, fronthaul, IP66, GR-3108, vRAN Boost, ZTP) is
spelled out on first use.

The XR9700 was announced on February 25, 2026; Dell said it would be
globally available in the second half of 2026, and this twin could not
confirm shipment. Dell's own figures are labeled as Dell's. Dell has not
published a spec sheet this twin could open, so where a configuration
detail is unpublished (memory, drives, ports, power input, the exchanger's
design) the option says so and does not invent it.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_LOOP = ["coldplate", "pump", "exchanger"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Platform",
        blurb=(
            "One sealed box that hangs at the cell site and does the work a "
            "cabinet of equipment used to do."
        ),
        limits="15 litres, about 18 kg; one server per enclosure",
        region_ids=["enclosure", "pole-mount"],
        options=[
            CatalogOption(
                id="xr9700",
                name="PowerEdge XR9700",
                summary=(
                    "The announced outdoor server: fully enclosed, IP66, "
                    "closed-loop liquid-cooled, 15 litres (Dell's figures)."
                ),
                details=L(
                    standard=(
                        "Dell announced the XR9700 on February 25, 2026, ahead "
                        "of Mobile World Congress, as a server for Cloud RAN, "
                        "Open RAN and edge AI that mounts outdoors with no "
                        "cabinet or shelter. Dell said it would be globally "
                        "available in the second half of 2026; this twin could "
                        "not confirm that it has shipped. Dell quotes the "
                        "volume as 15 litres, and The Mobile Network reports a "
                        "weight of about 18 kg. Dell has not published an "
                        "internal layout; the cross-section in this twin is a "
                        "logical drawing."
                    ),
                    novice=(
                        "Dell announced the XR9700 on February 25, 2026, just before "
                        "the Mobile World Congress trade show. It is a server that is "
                        "mounted outdoors with no cabinet or shelter around it. Dell "
                        "describes it as built for three jobs. Cloud RAN and Open RAN "
                        "are two ways of running a mobile phone mast's signal "
                        "processing as software on an ordinary server. Edge AI means "
                        "running AI models close to where the data is produced. Dell "
                        "said the server would be on sale worldwide in the second half "
                        "of 2026, and this twin could not confirm that it has shipped. "
                        "Dell gives its size as 15 litres, and the trade publication "
                        "The Mobile Network reports that it weighs about 18 kg. Dell "
                        "has not published a drawing of what is inside. The "
                        "cross-section in this twin shows how the parts relate to each "
                        "other, not where they really sit."
                    ),
                    expert=(
                        "Announced February 25, 2026, ahead of MWC: an outdoor server "
                        "for Cloud RAN, Open RAN and edge AI with no cabinet or "
                        "shelter. Global availability stated for 2H 2026; shipment "
                        "unconfirmed. 15 litres (Dell), about 18 kg (The Mobile "
                        "Network). No internal layout published; the cross-section is "
                        "logical."
                    ),
                ),
            ),
            CatalogOption(
                id="xr8720t-indoor",
                name="PowerEdge XR8720t (the indoor sibling)",
                summary=(
                    "Dell's telecom server for sheltered sites, named by "
                    "Dell as running the same Cloud RAN software."
                ),
                details=L(
                    standard=(
                        "Not a configuration of the XR9700, but the comparison "
                        "that explains it. Dell says the XR9700 is compatible "
                        "with the Cloud RAN software validated on the XR8720t, "
                        "its telecom server for cabinets and shelters. An "
                        "operator can therefore run one software stack and "
                        "choose the hardware by site: the indoor server where "
                        "there is a shelter with cooling, the sealed box where "
                        "there is only a pole. This repo's PhysicsXR app models "
                        "the air-cooled XR8000 and XR4000, which need a dust "
                        "filter for the same reason this box has no vents."
                    ),
                    novice=(
                        "This is not a version of the XR9700. It is a different server, "
                        "and comparing the two explains what the XR9700 is for. The "
                        "XR8720t is Dell's telecom server for cabinets and shelters. "
                        "Dell says the XR9700 works with the same Cloud RAN software, "
                        "the software that does a phone mast's signal processing, that "
                        "has already been tested on the XR8720t. So a phone company can "
                        "run one set of software everywhere and pick the hardware to "
                        "suit each site. Where there is a shelter with cooling, it uses "
                        "the indoor server. Where there is only a pole, it uses the "
                        "sealed box. The PhysicsXR app in this collection models two "
                        "air-cooled servers, the XR8000 and XR4000. They need a dust "
                        "filter, for the same reason this box has no vents at all."
                    ),
                    expert=(
                        "The comparison, not a configuration. Dell says the XR9700 is "
                        "compatible with the Cloud RAN software validated on the "
                        "XR8720t, so one stack runs on both and the site picks the "
                        "hardware. PhysicsXR models the air-cooled XR8000 and XR4000, "
                        "which need the dust filter this box does without."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="enclosure",
        name="Enclosure and ratings",
        blurb=(
            "What sealed means, in the two standards the industry uses to "
            "say it."
        ),
        limits="IP66; GR-3108 Class 4; -40 to 46 °C (Dell)",
        region_ids=["enclosure", "cable-seals"],
        options=[
            CatalogOption(
                id="ip66-gr3108-class4",
                name="IP66, GR-3108 Class 4",
                summary=(
                    "Dust-tight, proof against powerful water jets, and "
                    "certified for unprotected outdoor mounting."
                ),
                details=L(
                    standard=(
                        "IP (ingress protection) ratings have two digits. The "
                        "first 6 is the highest dust rating: no dust gets in. "
                        "The second 6 means the enclosure withstands powerful "
                        "jets of water from any direction. GR-3108 is the "
                        "Telcordia requirements document for network equipment "
                        "outside a central office; its Class 4 covers products "
                        "exposed directly to the weather, with nothing around "
                        "them, and it includes temperature extremes, solar "
                        "load, rain and salt fog. Dell rates the XR9700 from "
                        "-40 to 46 °C, and reports describe that as including "
                        "direct sun. The ratings are Dell's; this twin has not "
                        "seen the certificates."
                    ),
                    novice=(
                        "An IP rating says how well a case keeps things out. IP stands "
                        "for ingress protection, and the rating has two digits. The "
                        "first digit is about dust, and 6 is the highest: no dust gets "
                        "in at all. The second digit is about water, and 6 means the "
                        "case stands up to powerful jets of water from any direction. "
                        "GR-3108 is a document from the standards company Telcordia "
                        "that sets requirements for network equipment used outside a "
                        "telephone exchange. Its Class 4 is for products that sit "
                        "directly in the weather with nothing around them. It covers "
                        "extreme heat and cold, the heat of the sun, rain and salty "
                        "fog. Dell rates the XR9700 to work from -40 to 46 °C, and "
                        "reports say that includes standing in direct sunlight. These "
                        "ratings are what Dell states. This twin has not seen the "
                        "certificates."
                    ),
                    expert=(
                        "IP66: dust-tight, proof against powerful water jets from any "
                        "direction. GR-3108 Class 4: Telcordia's class for directly "
                        "weather-exposed equipment, covering temperature extremes, "
                        "solar load, rain and salt fog. Rated -40 to 46 °C, reportedly "
                        "with direct sun. Dell's ratings; certificates not seen."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb=(
            "Heat crosses the wall as warm liquid in a pipe. Air does not "
            "cross it at all."
        ),
        limits="Ambient air is the only heat sink; rated to 46 °C (Dell)",
        region_ids=_LOOP + ["outside-air"],
        options=[
            CatalogOption(
                id="closed-loop-liquid",
                name="Closed-loop liquid cooling",
                summary=(
                    "A sealed coolant circuit from a cold plate inside the "
                    "box to a heat exchanger outside it."
                ),
                details=L(
                    standard=(
                        "Dell describes the XR9700 as closed-loop "
                        "liquid-cooled. Closed-loop means "
                        + term("closed-loop (cooling)", "the coolant never leaves the product")
                        + ": unlike a liquid-cooled data centre "
                        "rack, nothing is plumbed to a building's water. A "
                        "pump circulates coolant from a cold plate on the hot "
                        "parts to an exchanger on the outside of the "
                        "enclosure, where outside air takes the heat. The "
                        "consequence this twin is built around is that no "
                        "outside air has to pass over the electronics, so the "
                        "box can be sealed. The cost is that the weather is "
                        "the only heat sink. Dell has not published the pump, "
                        "the coolant, or the exchanger's design (including "
                        "whether the exchanger's outer side has its own air "
                        "movers); the thermal resistances and pump behaviour "
                        "in the trace are illustrative."
                    ),
                    novice=(
                        "Dell describes the XR9700 as cooled by a closed loop of "
                        "liquid. Closed means the cooling liquid never leaves the "
                        "product. A liquid-cooled rack in a data centre is connected to "
                        "the building's water pipes. This box is connected to nothing. "
                        "A pump pushes the liquid through a cold plate, a metal plate "
                        "pressed against the hot parts, and on to a heat exchanger on "
                        "the outside of the case, where the outside air takes the heat "
                        "away. The result this twin is built around is that no outside "
                        "air ever has to blow over the electronics, so the box can be "
                        "sealed shut. The price is that the weather is the only place "
                        "the heat can go. Dell has not published details of the pump, "
                        "the liquid or the exchanger, including whether the outer side "
                        "of the exchanger has fans of its own. The figures in the trace "
                        "for how easily heat flows and how the pump behaves are "
                        "examples."
                    ),
                    expert=(
                        "Closed loop: the coolant never leaves the product. Pump, cold "
                        "plate, external exchanger, ambient air. No outside air crosses "
                        "the electronics, so the box seals; the weather is the only "
                        "heat sink. Pump, coolant and exchanger design (including any "
                        "outer air movers) unpublished; thermal resistances and pump "
                        "behaviour are illustrative."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cold-start",
        name="Cold start",
        blurb=(
            "The other end of the range: at -40 °C the problem is too "
            "little heat."
        ),
        limits="Rated to -40 °C (Dell); heater power and sequence unpublished",
        region_ids=["heater", "idrac"],
        options=[
            CatalogOption(
                id="heater-module",
                name="Heater module",
                summary=(
                    "Warms the electronics before they start on a very "
                    "cold morning (reported; details unpublished)."
                ),
                details=L(
                    standard=(
                        "The Mobile Network reports that the XR9700 combines "
                        "its liquid loop with an intelligent heater module to "
                        "handle both thermal extremes. Nothing further is "
                        "published in the sources this twin opened. The trace "
                        "models the obvious use: the management controller "
                        "holds the processor off, the heater warms the board "
                        "to a start threshold with the pump stopped, then the "
                        "host boots and makes its own heat. The 120 W heater, "
                        "the 0 °C threshold and the roughly 18 minutes are the "
                        "twin's illustration, not Dell figures."
                    ),
                    novice=(
                        "The trade publication The Mobile Network reports that the "
                        "XR9700 has a smart heater as well as its liquid cooling, so "
                        "that it can cope with both extreme heat and extreme cold. The "
                        "sources this twin opened say nothing more than that. The trace "
                        "shows the most likely use. The management controller, a small "
                        "computer that is always on, keeps the main processor switched "
                        "off. The heater warms the circuit board, with the pump "
                        "stopped, until it reaches a set temperature. Then the server "
                        "starts, and from then on it makes its own heat. The 120 W "
                        "heater, the 0 °C starting temperature and the time of about 18 "
                        "minutes are this twin's example. They are not figures from "
                        "Dell."
                    ),
                    expert=(
                        "The Mobile Network reports an intelligent heater module "
                        "alongside the liquid loop; nothing further is published. The "
                        "trace models BMC-held preheat to a start threshold with the "
                        "pump stopped, then host boot. 120 W, 0 °C and about 18 minutes "
                        "are the twin's illustration."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor and acceleration",
        blurb=(
            "One chip does the radio math and the AI inference; there is "
            "no accelerator card to cool."
        ),
        limits="Intel Xeon 6 SoC; core counts and power for this server unpublished",
        region_ids=["soc"],
        options=[
            CatalogOption(
                id="xeon6-soc-vran-boost",
                name="Intel Xeon 6 SoC with vRAN Boost",
                summary=(
                    "A system-on-chip Xeon with the radio's error-correction "
                    "accelerator built in."
                ),
                details=L(
                    standard=(
                        "A 5G base station's baseband spends much of its effort "
                        "on forward error correction: adding redundancy to "
                        "transmitted data and using it to repair received "
                        "data. vRAN Boost is Intel's name for an accelerator "
                        "inside the processor package that does this, which "
                        "removes a separate card and its heat from the box. "
                        "Dell names the Xeon 6 SoC with integrated vRAN Boost "
                        "for the XR9700. Which SKUs, how many cores and how "
                        "many watts are not published in the sources this twin "
                        "opened; the trace's 240 W at full load is illustrative."
                    ),
                    novice=(
                        "The baseband is the part of a 5G base station that turns data "
                        "into the signal a radio sends, and back again. Much of its "
                        "effort goes on forward error correction. That means adding "
                        "extra information to the data being sent, and using that extra "
                        "information to repair data that arrives damaged. vRAN Boost is "
                        "Intel's name for a special circuit inside the processor that "
                        "does this job. Because it is built into the processor, the box "
                        "does not need a separate card for it, and has less heat to get "
                        "rid of. Dell says the XR9700 uses the Xeon 6 SoC (system on "
                        "chip, a processor with other functions built into the same "
                        "part) with vRAN Boost. The sources this twin opened do not say "
                        "which models of the chip, how many cores or how many watts. "
                        "The 240 W at full load in the trace is an example."
                    ),
                    expert=(
                        "vRAN Boost puts the baseband's forward-error-correction "
                        "accelerator in the processor package, removing a card and its "
                        "heat. Dell names the Xeon 6 SoC with integrated vRAN Boost. "
                        "SKUs, core counts and watts unpublished; the trace's 240 W at "
                        "full load is illustrative."
                    ),
                ),
            ),
            CatalogOption(
                id="amx-inference",
                name="Intel AMX for edge AI inference",
                summary=(
                    "Matrix instructions in the same Xeon, used to run AI "
                    "models without a GPU."
                ),
                details=L(
                    standard=(
                        "AMX (Advanced Matrix Extensions) adds instructions "
                        "for the matrix arithmetic neural networks are made "
                        "of. Dell names AMX on the XR9700's processor and "
                        "positions the box for edge AI such as real-time video "
                        "analytics. No GPU option is named in the sources this "
                        "twin opened, and a sealed 15-litre box has a fixed "
                        "heat budget, so the twin models inference on the CPU "
                        "sharing that budget with the radio workload."
                    ),
                    novice=(
                        "AMX stands for Advanced Matrix Extensions. It is a set of "
                        "extra instructions in the processor for multiplying grids of "
                        "numbers, which is the arithmetic that AI models are built "
                        "from. Dell says the XR9700's processor has AMX, and it "
                        "presents the box as suitable for AI work at the edge of the "
                        "network, such as analysing video as it is filmed. The sources "
                        "this twin opened do not mention any option to add a GPU, the "
                        "kind of chip usually used for AI. A sealed box of 15 litres "
                        "can only get rid of a fixed amount of heat. So the twin models "
                        "the AI work running on the main processor and sharing that "
                        "heat allowance with the radio work."
                    ),
                    expert=(
                        "AMX adds matrix instructions for neural-network arithmetic. "
                        "Dell names it and positions the box for edge AI such as "
                        "real-time video analytics. No GPU option is named and the heat "
                        "budget is fixed, so the twin models CPU inference sharing the "
                        "budget with the RAN workload."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory-storage",
        name="Memory and storage",
        blurb="Sealed in with everything else, and cooled the same way.",
        limits="Configuration not published in the sources this twin opened",
        region_ids=["memory", "storage"],
        options=[
            CatalogOption(
                id="memory-storage-unpublished",
                name="DDR5 memory and flash storage",
                summary=(
                    "Present in the drawing; capacities and slot counts are "
                    "not published."
                ),
                details=(
                    "The twin draws DDR5 memory and NVMe flash because a "
                    "Xeon 6 server needs both, and draws them against the "
                    "cold plate because a sealed box has no air stream to "
                    "cool them. Slot counts, capacities and drive form "
                    "factors for the XR9700 are not in the sources this "
                    "twin opened. One secondary report gives figures said "
                    "to match the XR8720t; it was not opened or verified, "
                    "and it is listed as an unverified lead in the README."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="connectivity",
        name="Fronthaul and backhaul",
        blurb=(
            "Fibre to the radios on the mast and back toward the "
            "operator's core, through sealed entries."
        ),
        limits="Up to 15 5G sectors per server, depending on configuration (Dell)",
        region_ids=["fronthaul", "cable-seals"],
        options=[
            CatalogOption(
                id="fronthaul-15-sectors",
                name="Fronthaul for up to 15 sectors",
                summary=(
                    "Enough processing and radio-facing ports for 15 5G "
                    "sectors on one server (Dell's figure)."
                ),
                details=L(
                    standard=(
                        "A sector is "
                        + term("sector", "one antenna panel's slice of coverage")
                        + "; a "
                        "common mast has three per frequency band. Fronthaul "
                        "is "
                        + term(
                            "fronthaul",
                            "the timing-sensitive link between the server doing the "
                            "baseband processing and the radio units beside the "
                            "antennas",
                        )
                        + ". Dell says the XR9700 has the processing "
                        "and fronthaul connectivity for up to 15 sectors, "
                        "depending on configuration, so one box can serve a "
                        "multi-band site or several small ones. Port counts "
                        "and speeds are not in the sources this twin opened."
                    ),
                    novice=(
                        "A sector is the slice of ground covered by one antenna panel. "
                        "A typical mast has three panels, and so three sectors, for "
                        "each band of radio frequencies it uses. Fronthaul is the link "
                        "between the server, which does the signal processing, and the "
                        "radio units mounted beside the antennas. The timing on that "
                        "link has to be very precise. Dell says the XR9700 has enough "
                        "processing power and enough fronthaul connections for up to 15 "
                        "sectors, depending on how it is set up. That means one box can "
                        "serve a mast that uses several frequency bands, or several "
                        "small sites. The sources this twin opened do not give the "
                        "number of ports or their speeds."
                    ),
                    expert=(
                        "Fronthaul: the timing-sensitive link from baseband to the "
                        "radio units. Dell states processing and fronthaul connectivity "
                        "for up to 15 sectors, configuration-dependent, so one box "
                        "serves a multi-band site or several small ones. Port counts "
                        "and speeds unpublished."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Site power",
        blurb=(
            "Every watt that goes in comes out as heat through one "
            "surface, so the power budget is the thermal budget."
        ),
        limits="Input options and draw not published; the trace peaks near 390 W (illustrative)",
        region_ids=["power-conv", "cable-seals"],
        options=[
            CatalogOption(
                id="site-feed",
                name="Site power feed",
                summary=(
                    "Power from the site's supply through a sealed entry; "
                    "voltage options are not published."
                ),
                details=L(
                    standard=(
                        "Cell sites commonly distribute -48 V DC from a "
                        "rectifier and battery plant, and some supply AC. "
                        "Which the XR9700 accepts is not stated in the sources "
                        "this twin opened; reports say only that the design "
                        "suits sites where power is limited. Conversion losses "
                        "are heat inside the sealed box, and the twin counts "
                        "them in the ledger with an illustrative figure."
                    ),
                    novice=(
                        "Many mobile phone sites supply their equipment with direct "
                        "current at -48 volts. It comes from a rectifier, which "
                        "converts mains electricity, and from a bank of batteries that "
                        "takes over in a power cut. Some sites supply ordinary mains AC "
                        "instead. The sources this twin opened do not say which of "
                        "these the XR9700 accepts. Reports say only that the design "
                        "suits sites where power is limited. Converting the incoming "
                        "power to what the electronics need always wastes a little, and "
                        "that waste is heat inside the sealed box. The twin counts it "
                        "in its heat totals, using an example figure."
                    ),
                    expert=(
                        "Sites distribute -48 V DC from a rectifier and battery plant, "
                        "or AC. Which the XR9700 accepts is unstated; reports say only "
                        "that it suits power-limited sites. Conversion losses are heat "
                        "inside the seal, counted in the ledger with an illustrative "
                        "figure."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb=(
            "On a pole, every visit is a truck and a climb, so the box "
            "has to look after itself."
        ),
        limits="iDRAC with zero-touch provisioning (Dell)",
        region_ids=["idrac"],
        options=[
            CatalogOption(
                id="idrac-ztp",
                name="iDRAC with zero-touch provisioning",
                summary=(
                    "The always-on management controller, able to "
                    "configure the server from the network."
                ),
                details=L(
                    standard=(
                        "iDRAC (integrated Dell Remote Access Controller) is "
                        "the small computer inside every PowerEdge that stays "
                        "on when the server is off and gives operators remote "
                        "control of it. Zero-touch provisioning (ZTP) means "
                        + term(
                            "zero-touch provisioning",
                            "a newly connected box fetches its configuration and "
                            "software without anyone logging in on site",
                        )
                        + ". Dell "
                        "names both for the XR9700. In this twin iDRAC also "
                        "watches the temperatures and decides when a cold box "
                        "may start; that role is the twin's reading. See the "
                        "DellIDRAC twin for the controller itself and "
                        "DellNativeEdge for zero-touch onboarding of a fleet."
                    ),
                    novice=(
                        "iDRAC stands for integrated Dell Remote Access Controller. It "
                        "is a small computer inside every PowerEdge server. It stays on "
                        "when the server itself is off, and it lets the people who run "
                        "the server control it from far away. Zero-touch provisioning, "
                        "or ZTP, means that a box that has just been connected "
                        "downloads its own settings and software, and nobody has to log "
                        "in at the site. Dell says the XR9700 has both. In this twin, "
                        "iDRAC also watches the temperatures and decides when a cold "
                        "box is warm enough to start. That part is this twin's own "
                        "interpretation. The DellIDRAC twin shows the controller "
                        "itself, and the DellNativeEdge twin shows many devices being "
                        "set up with no one on site."
                    ),
                    expert=(
                        "iDRAC is the always-on BMC; ZTP lets a newly connected box "
                        "fetch configuration and software with no on-site login. Dell "
                        "names both. iDRAC's role as cold-start gate is the twin's "
                        "reading. See the DellIDRAC and DellNativeEdge twins."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="software",
        name="Radio software",
        blurb=(
            "The base station as software, the same stack indoors and out."
        ),
        limits="Cloud RAN software validated on the XR8720t (Dell)",
        region_ids=["soc", "fronthaul"],
        options=[
            CatalogOption(
                id="cloud-ran-stack",
                name="Cloud RAN / Open RAN software",
                summary=(
                    "Baseband processing as software on a general-purpose "
                    "server, from the operator's chosen vendor."
                ),
                details=L(
                    standard=(
                        "RAN is the radio access network: "
                        + term("radio access network", "the masts and the equipment that serves them")
                        + ". Cloud RAN (or vRAN) runs "
                        "the baseband as software on standard servers, and "
                        "Open RAN adds standard interfaces so the server, the "
                        "software and the radios can come from different "
                        "vendors. Dell says the XR9700 runs the Cloud RAN "
                        "software already validated on the XR8720t. The "
                        "software vendors are not named in the sources this "
                        "twin opened. The DellTelecomBlocks spec in this repo "
                        "covers Dell's pre-integrated telecom stacks."
                    ),
                    novice=(
                        "RAN stands for radio access network. It is the masts of a "
                        "mobile phone network together with the equipment that serves "
                        "them. In the past the signal processing for a mast, called the "
                        "baseband, was done by purpose-built hardware. Cloud RAN, also "
                        "called vRAN, runs the baseband as software on ordinary "
                        "servers. Open RAN goes a step further and sets standard "
                        "connections between the parts, so the server, the software and "
                        "the radios can each be bought from a different company. Dell "
                        "says the XR9700 runs the Cloud RAN software that has already "
                        "been tested on the XR8720t. The sources this twin opened do "
                        "not name the companies that make that software. The "
                        "DellTelecomBlocks spec in this collection covers the telecom "
                        "systems Dell sells ready-assembled."
                    ),
                    expert=(
                        "Cloud RAN (vRAN) runs the baseband as software on standard "
                        "servers; Open RAN adds standard interfaces for multi-vendor "
                        "server, software and radios. Dell says the XR9700 runs the "
                        "stack validated on the XR8720t; vendors are not named. See the "
                        "DellTelecomBlocks spec."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="deployment",
        name="Mounting and service life",
        blurb=(
            "Where it goes, who puts it there, and how long it stays."
        ),
        limits="Pole, rooftop or building wall; 10-year support window (reported)",
        region_ids=["pole-mount", "enclosure"],
        options=[
            CatalogOption(
                id="zero-footprint-mount",
                name="Zero-footprint mounting",
                summary=(
                    "Hangs on a utility pole, a rooftop frame or a wall; "
                    "no cabinet, shelter or air conditioner."
                ),
                details=L(
                    standard=(
                        "Dell calls the XR9700 zero-footprint because it "
                        "takes no ground space: the usual alternative is an "
                        "equipment cabinet with its own cooling at the foot of "
                        "the mast, which needs a plot, a permit and power for "
                        "the air conditioner. The Mobile Network reports that "
                        "at about 18 kg Dell considers it a one-engineer "
                        "installation, and that Dell offers a 10-year support "
                        "window. Mounting hardware is not described in the "
                        "sources this twin opened."
                    ),
                    novice=(
                        "Dell calls the XR9700 zero-footprint because it takes up no "
                        "space on the ground. The usual alternative is an equipment "
                        "cabinet at the foot of the mast, with its own cooling. A "
                        "cabinet needs a piece of land, a permit and electricity for "
                        "its air conditioner. The trade publication The Mobile Network "
                        "reports that, at about 18 kg, Dell considers the box light "
                        "enough for one engineer to install. It also reports that Dell "
                        "offers support for the product for 10 years. The sources this "
                        "twin opened do not describe the brackets or fixings."
                    ),
                    expert=(
                        "Zero-footprint: no ground space, against a cooled cabinet "
                        "needing a plot, a permit and power for its air conditioner. "
                        "The Mobile Network reports a one-engineer install at about 18 "
                        "kg and a 10-year support window. Mounting hardware "
                        "undescribed."
                    ),
                ),
            ),
        ],
    ),
]
