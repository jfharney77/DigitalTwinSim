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
                details=(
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
            ),
            CatalogOption(
                id="xr8720t-indoor",
                name="PowerEdge XR8720t (the indoor sibling)",
                summary=(
                    "Dell's telecom server for sheltered sites, named by "
                    "Dell as running the same Cloud RAN software."
                ),
                details=(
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
                details=(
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
                details=(
                    "Dell describes the XR9700 as closed-loop "
                    "liquid-cooled. Closed-loop means the coolant never "
                    "leaves the product: unlike a liquid-cooled data centre "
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
                details=(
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
                details=(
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
            ),
            CatalogOption(
                id="amx-inference",
                name="Intel AMX for edge AI inference",
                summary=(
                    "Matrix instructions in the same Xeon, used to run AI "
                    "models without a GPU."
                ),
                details=(
                    "AMX (Advanced Matrix Extensions) adds instructions "
                    "for the matrix arithmetic neural networks are made "
                    "of. Dell names AMX on the XR9700's processor and "
                    "positions the box for edge AI such as real-time video "
                    "analytics. No GPU option is named in the sources this "
                    "twin opened, and a sealed 15-litre box has a fixed "
                    "heat budget, so the twin models inference on the CPU "
                    "sharing that budget with the radio workload."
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
                details=(
                    "A sector is one antenna panel's slice of coverage; a "
                    "common mast has three per frequency band. Fronthaul "
                    "is the timing-sensitive link between the server doing "
                    "the baseband processing and the radio units beside "
                    "the antennas. Dell says the XR9700 has the processing "
                    "and fronthaul connectivity for up to 15 sectors, "
                    "depending on configuration, so one box can serve a "
                    "multi-band site or several small ones. Port counts "
                    "and speeds are not in the sources this twin opened."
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
                details=(
                    "Cell sites commonly distribute -48 V DC from a "
                    "rectifier and battery plant, and some supply AC. "
                    "Which the XR9700 accepts is not stated in the sources "
                    "this twin opened; reports say only that the design "
                    "suits sites where power is limited. Conversion losses "
                    "are heat inside the sealed box, and the twin counts "
                    "them in the ledger with an illustrative figure."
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
                details=(
                    "iDRAC (integrated Dell Remote Access Controller) is "
                    "the small computer inside every PowerEdge that stays "
                    "on when the server is off and gives operators remote "
                    "control of it. Zero-touch provisioning (ZTP) means a "
                    "newly connected box fetches its configuration and "
                    "software without anyone logging in on site. Dell "
                    "names both for the XR9700. In this twin iDRAC also "
                    "watches the temperatures and decides when a cold box "
                    "may start; that role is the twin's reading. See the "
                    "DellIDRAC twin for the controller itself and "
                    "DellNativeEdge for zero-touch onboarding of a fleet."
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
                details=(
                    "RAN is the radio access network: the masts and the "
                    "equipment that serves them. Cloud RAN (or vRAN) runs "
                    "the baseband as software on standard servers, and "
                    "Open RAN adds standard interfaces so the server, the "
                    "software and the radios can come from different "
                    "vendors. Dell says the XR9700 runs the Cloud RAN "
                    "software already validated on the XR8720t. The "
                    "software vendors are not named in the sources this "
                    "twin opened. The DellTelecomBlocks spec in this repo "
                    "covers Dell's pre-integrated telecom stacks."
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
                details=(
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
            ),
        ],
    ),
]
