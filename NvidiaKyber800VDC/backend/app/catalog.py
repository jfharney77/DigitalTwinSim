"""Component catalog for the NVIDIA 800 VDC / Kyber twin: backend data, not
frontend code, exactly like the other twins. Categories map onto the
anatomy's regions via ``region_ids`` so the UI can light up where an option
sits on the power path. Copy is written for a technically skilled reader
new to data-centre power: the vocabulary (SST, busway, LLC, VRM, precharge,
supercapacitor) is spelled out on first use.

The architecture is announced, not in volume service. NVIDIA's figures are
labelled as NVIDIA's claims, and figures from its two white papers and
from the Open Compute Project's documents name the document (all were read
directly in the November 2026 verification pass, see VERIFICATION.md);
press reports are labelled as reported; this twin's own arithmetic and
stage efficiencies are labelled illustrative. Where a detail is not published
(Kyber's power-shelf and converter part numbers, the protection sequence,
measured efficiencies) the option says so.
"""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="deployment-stage",
        name="Deployment stage",
        blurb=(
            "NVIDIA describes three ways to deploy 800 V DC, and they "
            "differ in where the one AC-to-DC conversion sits. Its 2026 "
            "white paper calls them options A, B and C and says they "
            "are choices, not a required sequence. In all three the "
            "compute rack receives DC."
        ),
        limits="Power rack: production Q3 2026; row power center: as soon as Q3 2027; DC power block undated, its direct medium-voltage form toward 2029 (NVIDIA)",
        region_ids=["rectifier", "busway"],
        options=[
            CatalogOption(
                id="power-rack-hybrid",
                name="800 VDC power rack in an AC building",
                summary=(
                    "A rack of rectifiers stands in the row and feeds 800 V "
                    "DC to the compute racks beside it; the building stays AC."
                ),
                details=(
                    "NVIDIA's August 2026 post describes an MGX-compatible "
                    "800 VDC power rack (MGX is NVIDIA's modular rack "
                    "reference design), arriving in the second half of "
                    "2026, built to fit existing AC facilities without "
                    "changes to the building's electrical system. "
                    "TrendForce reported in June 2026 that it would be an "
                    "optional configuration for Vera Rubin, with customer "
                    "shipments expected in the third quarter, and that one "
                    "power rack could support one or two Rubin Ultra racks "
                    "depending on redundancy. NVIDIA's 2026 white paper adds the detail: about 660 kW "
                    "per power rack, production starting in the third quarter "
                    "of 2026, AC arriving on twelve 100 A whips, 800 V leaving "
                    "on 125 A cables with interlocked connectors, and one power "
                    "rack able to feed one or two compute racks. NVIDIA's first "
                    "white paper called this arrangement a side power rack. On "
                    "this twin's map it moves the rectifier block from the "
                    "perimeter into the row. The building's transformer and UPS "
                    "are still upstream, and the compute rack at this step "
                    "still has a DC/DC shelf making 54 V, so the full "
                    "conversion savings do not arrive here."
                ),
            ),
            CatalogOption(
                id="row-power-center",
                name="Row power center with overhead busway",
                summary=(
                    "Conversion consolidated per row, with an overhead 800 "
                    "V DC busway for up to 2 MW per row."
                ),
                details=(
                    "NVIDIA's August 2026 post dates this step to 2027 and "
                    "gives the 2 MW per row figure. A busway is an "
                    "enclosed conductor bar that racks tap along its "
                    "length. One conversion unit serves the whole row, so the "
                    "rectifiers no longer take a rack position beside every "
                    "compute rack. NVIDIA's white paper says deployment could "
                    "start as soon as the third quarter of 2027, with a 125 A "
                    "tap for each rack and the building's AC electrical rooms "
                    "left as they are."
                ),
            ),
            CatalogOption(
                id="dc-power-block",
                name="Native DC power block",
                summary=(
                    "Grid power converted directly to 800 V DC in one step "
                    "at the facility edge. This is what the map draws."
                ),
                details=(
                    "The end state for new buildings: medium-voltage AC "
                    "(13.8 kV in NVIDIA's example) is converted to 800 V DC "
                    "at the perimeter and distributed as DC from there. "
                    "NVIDIA's post gives it no date and describes it as the "
                    "architecture for the decade ahead. Its white paper sizes "
                    "the blocks at about 4.8 MW, builds them first from a "
                    "transformer and rectifier unit or a solid-state "
                    "transformer, and expects the version that converts medium "
                    "voltage directly, with a next-generation solid-state "
                    "transformer, toward 2029. The transformer, "
                    "the double-conversion UPS and the in-rack power "
                    "shelves of the conventional path all disappear, which "
                    "is the five-conversions-to-three comparison in this "
                    "twin's ledger."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="grid-conversion",
        name="Grid to 800 V DC",
        blurb=(
            "The single AC-to-DC conversion. NVIDIA says it is studying "
            "both approaches below for cost and safety."
        ),
        limits="13.8 kV AC in NVIDIA's 2025 example, 34.5 or 35 kV in its white papers; 800 V DC out; efficiencies here illustrative",
        region_ids=["grid", "rectifier"],
        options=[
            CatalogOption(
                id="transformer-rectifier",
                name="Transformer plus industrial rectifier",
                summary=(
                    "A conventional step-down transformer followed by a "
                    "large rectifier."
                ),
                details=(
                    "The established way to make DC at scale, used for "
                    "decades in electrochemical plants and rail supply. "
                    "NVIDIA's May 2025 post speaks of industrial-grade "
                    "rectifiers at the perimeter. NVIDIA's white paper describes facility rectifier strings "
                    "of about 1.5 MVA at about 99% efficiency, fed from "
                    "low-voltage AC behind a step-down transformer, and "
                    "medium-voltage rectifiers of up to 7.5 MVA at 98.5% or "
                    "better."
                ),
            ),
            CatalogOption(
                id="solid-state-transformer",
                name="Solid-state transformer (SST)",
                summary=(
                    "Power electronics that go from medium-voltage AC to "
                    "800 V DC directly, switching at high frequency."
                ),
                details=(
                    "An SST replaces the heavy 50/60 Hz transformer with "
                    "semiconductor switches and a small high-frequency "
                    "transformer. NVIDIA's white paper gives up to 7.5 MVA per unit at 98.5% "
                    "efficiency or better; this twin's ledger uses 98.5% for "
                    "the rectifier stage as an illustrative value at that "
                    "figure. The Open Compute Project's solid-state transformer "
                    "specification, revision 0.3 (effective June 22, 2026, "
                    "written by Google, Microsoft and NVIDIA), defines a 13.8 "
                    "kV unit of 5 MW and a 34.5 kV unit of 5 or 10 MW, each "
                    "with an 800 V unipolar output and at least 98% efficiency "
                    "from half load to full load. NVIDIA's 2026 white paper "
                    "notes that most SSTs on sale today are 15 kV class. Conventional "
                    "large transformers had lead times of about two and a "
                    "half years in mid-2025 according to TrendForce, which "
                    "is part of the interest."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="dc-protection",
        name="DC protection",
        blurb=(
            "Direct current has no zero crossing, so interrupting a fault "
            "at 800 V needs devices made for it. This is the open problem "
            "of the architecture, and the trace's longest stage."
        ),
        limits="No NVIDIA-published bring-up sequence; the trace follows the outline in OCP's LVDC white paper v1.1.0, with this twin's timings",
        region_ids=["protection"],
        options=[
            CatalogOption(
                id="mccb",
                name="Moulded-case circuit breaker (MCCB)",
                summary="A mechanical DC-rated breaker at each rack tap: the first systems' choice.",
                details=(
                    "NVIDIA's 2026 white paper expects moulded-case circuit "
                    "breakers (MCCBs) to be the main branch protection in the "
                    "first production systems, because they are available and "
                    "familiar. At a 125 A rack tap one can take up to about 20 "
                    "ms to clear a fault, which a second feed or stored energy "
                    "in the rack has to cover."
                ),
            ),
            CatalogOption(
                id="solid-state-breaker",
                name="Solid-state or hybrid DC breaker",
                summary=(
                    "A semiconductor switch that opens in microseconds, "
                    "before an arc can form."
                ),
                details=(
                    "NVIDIA's 2026 white paper calls solid-state circuit "
                    "breakers (SSCBs) the preferred long-term protection, "
                    "because they interrupt before the fault current reaches "
                    "its peak. It names 125 A air-cooled units for today's "
                    "racks and 1,250 A units, probably liquid-cooled, for "
                    "future native 800 V racks; 1,250 A is this twin's megawatt "
                    "at 800 V. Supply, certification and cost are what hold "
                    "them back. NVIDIA's May 2025 post says innovation is still "
                    "required for overcurrent protection and names fault "
                    "detection and serviceability in DC systems as a key "
                    "area for innovation."
                ),
            ),
            CatalogOption(
                id="insulation-monitoring",
                name="Insulation monitoring",
                summary=(
                    "Continuous measurement of resistance between each "
                    "conductor and earth."
                ),
                details=(
                    "On a DC bus a single insulation fault may carry no "
                    "current a breaker would notice, so the insulation is "
                    "measured directly, before energising and while "
                    "running. NVIDIA's 2026 white paper recommends insulation monitoring "
                    "devices on the facility bus and residual current "
                    "monitoring at each rack tap, and has not yet chosen an "
                    "earthing scheme: it lists high-resistance midpoint, "
                    "high-resistance return, floating and solid earthing. Its "
                    "place before precharge in the trace follows the Open "
                    "Compute Project's LVDC white paper v1.1.0, which wants "
                    "insulation monitoring healthy before a bus is precharged."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="row-distribution",
        name="Row distribution",
        blurb="How 800 V DC gets from the conversion to each rack.",
        limits="Up to 2 MW per row on the 2027 row power center (NVIDIA)",
        region_ids=["busway", "rack-feed"],
        options=[
            CatalogOption(
                id="busway-800",
                name="800 V DC busway",
                summary=(
                    "An overhead conductor bar with a tap for each rack's "
                    "two-conductor feed."
                ),
                details=(
                    "NVIDIA's claims for this stretch compare it with a "
                    "415 V AC busway: 85% more power through the same "
                    "conductor size, and 45% less copper. NVIDIA's white paper tabulates the change differently: 1.7 "
                    "kW against 0.6 kW per square millimetre for a fixed wire "
                    "gauge, which it gives as 157% more power, with three wires "
                    "(positive, return and earth) where three-phase AC uses "
                    "four. These are NVIDIA's "
                    "figures. This twin recomputes only the in-rack "
                    "busbar, against 54 V."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="energy-storage",
        name="Energy storage on the DC bus",
        blurb=(
            "AI load swings fast. Storage on the bus keeps those swings "
            "off the grid, and on a DC bus it needs no inverter."
        ),
        limits="Load swing about 30% to 100% (NVIDIA's white paper); sizes of the row and facility layers unpublished",
        region_ids=["storage"],
        options=[
            CatalogOption(
                id="rack-capacitors",
                name="Capacitors near the rack",
                summary="Electrolytic capacitors for swings shorter than about 100 ms.",
                details=(
                    "The fastest layer in NVIDIA's white paper, which finds "
                    "electrolytic capacitors the most compact answer below 100 "
                    "ms. Each power supply in NVIDIA's first 800 V power rack "
                    "carries 1,200 J of storage for this. It handles the sub-second edges of a "
                    "training step starting and stopping."
                ),
            ),
            CatalogOption(
                id="supercapacitors",
                name="Supercapacitors",
                summary="For swings of about 100 ms to 10 s.",
                details=(
                    "Supercapacitors store far more than ordinary "
                    "capacitors and tolerate far more cycles than "
                    "batteries, which suits a load that swings every few seconds all day. "
                    "NVIDIA's white paper says only that a mix of technologies "
                    "suits this band; its October 2025 post names "
                    "supercapacitors beside capacitors near the racks."
                ),
            ),
            CatalogOption(
                id="batteries",
                name="Batteries",
                summary=(
                    "For anything longer than about 10 s, including a job "
                    "starting or stopping across a facility."
                ),
                details=(
                    "The slow layer. NVIDIA's white paper puts the large "
                    "battery systems at the utility connection, and its first "
                    "power rack has optional battery backup units good for 80 "
                    "kW for 60 seconds. In the "
                    "conventional path this is the UPS battery, behind a "
                    "rectifier and an inverter that every watt passes "
                    "through. On an 800 V DC bus the battery attaches "
                    "through a DC/DC stage or directly, and the "
                    "double conversion is gone."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="compute-rack",
        name="Compute rack",
        blurb="The racks NVIDIA has named for 800 V DC input.",
        limits="Kyber: 2027 per NVIDIA, 2028 per July 2026 reports; rack power figures vary by source",
        region_ids=["rack-feed", "rack-busbar", "gpu"],
        options=[
            CatalogOption(
                id="kyber",
                name="NVIDIA Kyber rack",
                summary=(
                    "The rack NVIDIA announced the architecture for, built "
                    "for Rubin Ultra GPUs."
                ),
                details=(
                    "NVIDIA showed Kyber at GTC 2025 and its May 2025 post "
                    "says full-scale 800 VDC production will coincide with "
                    "Kyber rack-scale systems in 2027, describing an 800 V "
                    "sidecar powering 576 Rubin Ultra GPUs in a single "
                    "Kyber rack. Later reporting differs on the details: "
                    "TrendForce expects Rubin Ultra racks at about 660 kW, "
                    "and NVIDIA showed Kyber again at GTC 2026 as NVL144. "
                    "SemiAnalysis said on July 5, 2026 that the Kyber NVL144 "
                    "rack had slipped by more than twelve months, to 2028, "
                    "because its midplane circuit board is hard to manufacture; "
                    "press coverage describes 144 Rubin Ultra packages per rack "
                    "at about 600 kW. NVIDIA's reply to the press was 'Our "
                    "roadmap is intact', which neither confirms nor denies the "
                    "report. No newer NVIDIA date for Kyber was found as of late "
                    "November 2026. This twin uses one megawatt, the round "
                    "figure in NVIDIA's copper example, and does not model "
                    "the compute."
                ),
            ),
            CatalogOption(
                id="vera-rubin-800v-option",
                name="Vera Rubin rack with the 800 V power rack",
                summary=(
                    "The first racks able to take 800 V DC, as an option, "
                    "per TrendForce."
                ),
                details=(
                    "TrendForce reported in June 2026 that Vera Rubin "
                    "racks draw about 225 kW, which conventional in-rack "
                    "power supplies can still serve, so the 800 V power rack is an option there and not a "
                    "requirement. NVIDIA's 2026 white paper rates the Vera "
                    "Rubin NVL72 power architecture at up to 330 kW per rack "
                    "with AC or DC input. With DC input the rack still has a "
                    "power shelf: six 15 kW supplies converting 800 V to 54 V "
                    "for the existing busbar, so it is not the native rack this "
                    "twin's map draws. It "
                    "expects adoption to rise with Rubin Ultra in the "
                    "second half of 2027 and to become widespread in 2028."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rack-busbar",
        name="In-rack busbar",
        blurb=(
            "The conductor that carries power up the rack. Its voltage "
            "sets its current, and its current sets its copper."
        ),
        limits="1 MW: 1,250 A at 800 V, about 18,519 A at 54 V (I = P/V)",
        region_ids=["rack-busbar", "ghost-busbar"],
        options=[
            CatalogOption(
                id="busbar-800v",
                name="800 V DC busbar",
                summary="1,250 A for a megawatt.",
                details=(
                    "At this twin's illustrative 3 A per square "
                    "millimetre, each conductor is about 417 square "
                    "millimetres and a two-metre pair holds about 15 kg "
                    "of copper, losing about 258 W as heat at full load. "
                    "NVIDIA has not published Kyber's busbar dimensions. Its "
                    "2026 white paper names 1,250 A breakers for future native "
                    "800 V racks, the same current."
                ),
            ),
            CatalogOption(
                id="busbar-54v",
                name="54 V DC busbar (today's design, the counterfactual)",
                summary="About 18,519 A for the same megawatt.",
                details=(
                    "NVIDIA's claim is that a 1 MW rack at 54 V needs up "
                    "to 200 kg of copper busbar, and a gigawatt data "
                    "centre up to 200,000 kg. This twin's arithmetic, at "
                    "the same current density and length as the 800 V "
                    "case, gives about 6,173 square millimetres per "
                    "conductor, about 221 kg, and about 3.8 kW of "
                    "resistive loss. It is drawn dashed on the map because "
                    "it is not part of the 800 V design."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="point-of-load",
        name="Step-down at the load",
        blurb=(
            "800 V has to become less than a volt. The design does most of "
            "it in one fixed-ratio stage placed beside the chips."
        ),
        limits="64:1, 800 V to 12 V (NVIDIA's white paper)",
        region_ids=["dcdc", "vrm"],
        options=[
            CatalogOption(
                id="llc-64-to-1",
                name="64:1 LLC DC/DC converter",
                summary="One stage from 800 V to about 12 V.",
                details=(
                    "An LLC converter is a resonant DC/DC design: it "
                    "switches at the moments its current or voltage is "
                    "near zero, so it wastes little, and it works best at "
                    "a fixed ratio. NVIDIA's white paper describes a 64-to-1 version with a "
                    "matrix transformer, and claims one more point of "
                    "efficiency and 26% less area near the GPU than converting "
                    "through 50 V first. Those are NVIDIA's claims. "
                    "SemiAnalysis reported in May 2026 that Kyber's on-blade "
                    "module converts 800 V to about 50 V instead, so the single "
                    "stage is NVIDIA's stated design and not yet a shipped "
                    "fact. "
                    "The 97.5% in this twin's ledger is illustrative."
                ),
            ),
            CatalogOption(
                id="dcdc-shelf-800-to-54",
                name="800 V to 54 V DC/DC power shelf (first-step racks)",
                summary=(
                    "The converter in racks that take 800 V today: DC in, "
                    "the existing 54 V busbar out."
                ),
                details=(
                    "NVIDIA's 2026 white paper says current and near-term "
                    "racks accept 800 V DC through a power shelf of six "
                    "15 kW supplies that makes 54 V, so the rack's 54 V "
                    "busbar and everything after it stay as they are. It "
                    "is a DC-to-DC stage, so the count of AC-to-DC "
                    "conversions in the rack is still zero, but it is the "
                    "shelf and the thick busbar the native design removes. "
                    "This twin's map and ledger draw the native design and "
                    "do not include it."
                ),
            ),
            CatalogOption(
                id="vrm",
                name="Voltage regulator at the chip",
                summary="From about 12 V to the GPU's core voltage.",
                details=(
                    "The last stage, common to both architectures: a "
                    "multiphase regulator (often called a VRM, voltage "
                    "regulator module) beside or under the GPU package. "
                    "It is the largest single loss row in both ledgers at "
                    "an illustrative 92%, and 800 V does nothing to it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-semiconductors",
        name="Power semiconductors and power-system partners",
        blurb=(
            "800 V switching depends on wide-bandgap devices, and NVIDIA "
            "does not build the power hardware itself."
        ),
        limits="Partner list from NVIDIA's May 2025 post as updated July 31",
        region_ids=["rectifier", "dcdc"],
        options=[
            CatalogOption(
                id="sic-gan-devices",
                name="Silicon carbide and gallium nitride devices",
                summary=(
                    "Transistors that switch high voltage fast with low loss."
                ),
                details=(
                    "Silicon carbide (SiC) suits the 800 V side and "
                    "gallium nitride (GaN) the fast, lower-voltage side. "
                    "NVIDIA's post names silicon providers Analog Devices, "
                    "Infineon, Innoscience, MPS, Navitas, onsemi, Renesas, "
                    "ROHM, STMicroelectronics and Texas Instruments."
                ),
            ),
            CatalogOption(
                id="power-system-vendors",
                name="Power shelves, racks and facility systems",
                summary="The companies building the hardware to the specification.",
                details=(
                    "NVIDIA's post names Delta, Flex Power, Lead Wealth, "
                    "LITEON and Megmeet for power system components and "
                    "Eaton, Schneider Electric and Vertiv for data-centre "
                    "power systems. Its August 2026 post says more than "
                    "80 companies are building to the specification."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="standards",
        name="Standards and alternatives",
        blurb=(
            "800 V unipolar is NVIDIA's choice, developed with others "
            "through the Open Compute Project. It is not the only "
            "high-voltage DC proposal."
        ),
        limits="OCP white paper March 2026; SST specification v0.3 July 2026 (NVIDIA)",
        region_ids=[],
        options=[
            CatalogOption(
                id="ocp-800vdc",
                name="800 VDC through the Open Compute Project",
                summary=(
                    "Common interfaces so power hardware from different "
                    "vendors works together."
                ),
                details=(
                    "NVIDIA's August 2026 post says NVIDIA, Google and "
                    "Microsoft developed the architecture together through OCP "
                    "and published a joint white paper in March 2026. The paper "
                    "on OCP's site is a community document, Data Center "
                    "Facility: Low Voltage Direct Current Power Distribution, "
                    "version 1.0 of March 30, 2026 and version 1.1.0 of "
                    "September 2, 2026, led by people from ABB, Eaton, Siemens, "
                    "Schneider Electric, UL Solutions and Google with "
                    "contributors from NVIDIA and Microsoft. It surveys several "
                    "DC schemes, 800 V among them, and says it does not promote "
                    "one."
                ),
            ),
            CatalogOption(
                id="plus-minus-400",
                name="±400 V DC",
                summary=(
                    "A bipolar alternative: two 400 V poles around a "
                    "grounded midpoint."
                ),
                details=(
                    "OCP's August 2026 post says the published Mt Diablo "
                    "side-power-rack specification delivers ±400 V today and "
                    "that a Mt Diablo 2.0 will add native 800 V. Pole-to-pole "
                    "it is the same 800 V and the same current; pole-to-earth "
                    "it is half. NVIDIA's white paper grants ±400 V its "
                    "advantages in earthing and fault isolation but chose "
                    "single-ended 800 V because two-pole breakers already exist "
                    "and a midpoint adds a conductor, and it says NVIDIA's rack "
                    "is built to accept either."
                ),
            ),
        ],
    ),
]
