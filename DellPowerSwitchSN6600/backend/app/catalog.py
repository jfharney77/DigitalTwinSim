"""Component catalog for the PowerSwitch SN6600-LD twin — backend data, not
frontend code, exactly like the other twins. Categories map onto the rack
map's regions via ``region_ids`` so the UI can light up where an option
lives. Copy is written for a technically skilled reader new to liquid-cooled
networking: UQD, CDU, PG25, busbar, retimed optics and riding heat sinks are
spelled out on first use. Figures come from NVIDIA's SN6000 hardware manual,
Dell's PowerRack announcement and its coverage, or the twin's own arithmetic
(engine.py); claims are labeled as whose they are, and what is unpublished
is said to be."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_SWITCHES = [f"sw-{i}" for i in range(1, 9)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Switch platform",
        blurb=(
            "One Spectrum-6 switch in two bodies. The liquid-cooled one has "
            "no fans and no power supplies; the air-cooled one has both and "
            "is half as tall again."
        ),
        limits="Same ASIC, same 128 x 800 Gb/s; they differ in cooling, height, weight, power feed and rack type",
        region_ids=[*_SWITCHES, "asic"],
        options=[
            CatalogOption(
                id="sn6600-ld",
                name="SN6600-LD — 2RU, fully liquid-cooled",
                summary=(
                    "The switch this twin draws: 2RU, 33 kg, 48 V busbar, "
                    "two UQD8 couplers, no fan units and no power supplies "
                    "(NVIDIA)."
                ),
                details=(
                    "NVIDIA describes the SN6600-LD as a fully liquid-cooled "
                    "switch with a 40 to 60 V DC busbar power design, and "
                    "its hardware table lists power supply units and fan "
                    "units as not applicable. It mounts in a 19-inch MGX "
                    "v1.2 rack (MGX is NVIDIA's modular rack reference "
                    "design) and draws a typical 3.3 kW with fully retimed "
                    "optics. Dell sells it as the PowerSwitch SN6600-LD. "
                    "Because it cannot cool or power itself, it is a rack "
                    "component more than a standalone box, which is why "
                    "Dell's PowerRack for networking exists; the sibling "
                    "DellPowerRack twin covers that rack as a product."
                ),
            ),
            CatalogOption(
                id="sn6600-air",
                name="SN6600 — 3RU, air-cooled",
                summary=(
                    "The same ASIC and ports in a 3RU, 52 kg chassis with "
                    "five fan units and four AC supplies; typical 3.94 kW "
                    "(NVIDIA)."
                ),
                details=(
                    "The body for network rows that have no coolant. It "
                    "fits a standard 19-inch EIA rack and takes 200 to "
                    "240 V AC. NVIDIA's typical power is 640 W higher than "
                    "the liquid-cooled model's with the same optics; the "
                    "manual does not break the difference down, but fans "
                    "and in-chassis AC conversion are the parts the other "
                    "body does not have. Its cages are IHS type (integrated "
                    "heat sink): each module carries its own fins for the "
                    "fans to blow through."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="asic",
        name="Switching ASIC",
        blurb="NVIDIA Spectrum-6, 102.4 Tb/s: the densest heat source in the switch.",
        limits="One ASIC per SN6600; the 5U SN6800-LD carries four for 409.6 Tb/s",
        region_ids=["asic"],
        options=[
            CatalogOption(
                id="spectrum-6",
                name="NVIDIA Spectrum-6",
                summary=(
                    "102.4 Tb/s on one chip with 200G-class SerDes, twice "
                    "the Spectrum-4."
                ),
                details=(
                    "A SerDes (serializer/deserializer) is the circuit that "
                    "drives one fast serial lane. Spectrum-6 doubles the "
                    "per-lane rate of Spectrum-4 to the 200G class, which "
                    "is how 128 ports of 800 Gb/s fit on one ASIC. It is "
                    "the switch chip of NVIDIA's Spectrum-X Ethernet "
                    "platform. What Spectrum-X does with it under "
                    "congestion is the DellPowerSwitchSN6000 twin's "
                    "subject, and this twin does not repeat it. The ASIC's "
                    "own wattage is not published; the 1,450 W this twin "
                    "uses at full load is an illustrative share of the "
                    "published 3.3 kW."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="optics",
        name="Ports and optics",
        blurb=(
            "64 cages, 128 ports of 800 Gb/s, and the choice of module "
            "moves the switch's power by half a kilowatt."
        ),
        limits="64 OSFP cages, riding-heat-sink type on the liquid-cooled model; 128 x 800 Gb/s",
        region_ids=["cages"],
        options=[
            CatalogOption(
                id="optics-fro",
                name="Fully retimed optics",
                summary="Modules with a retimer in both directions: typical 3.3 kW per switch (NVIDIA).",
                details=(
                    "A retimer is a chip in the module that cleans up and "
                    "re-clocks the signal. Fully retimed optics (FRO) do "
                    "that on both transmit and receive, which costs watts "
                    "in every module and tolerates the most varied links. "
                    "This is the configuration the twin's trace uses, "
                    "because it is the larger published figure."
                ),
            ),
            CatalogOption(
                id="optics-tro",
                name="Transmit-retimed optics",
                summary="Retimer on transmit only: typical 2.79 kW per switch (NVIDIA).",
                details=(
                    "Transmit-retimed optics (TRO) leave the receive side "
                    "to the switch ASIC's own SerDes. NVIDIA's typical "
                    "figure falls by 510 W, about 8 W per cage, with no "
                    "change to the switch. On a rack of eight that is "
                    "4 kW less heat for the same loop to carry, and by "
                    "the twin's arithmetic about 1.3 degrees C less "
                    "coolant rise."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="liquid-cooling",
        name="Liquid cooling in the switch",
        blurb=(
            "The cold-plate circuit and the two couplers it ends at. This "
            "is the only path heat has out of the box."
        ),
        limits="PG25, 5.7 l/min per switch, 16.5 psi drop, 340 ml, 5 bar working pressure, supply 17 to 45 degrees C (NVIDIA)",
        region_ids=["coldplate", "uqd", "cages", "asic", "mgmt-board"],
        options=[
            CatalogOption(
                id="cold-plate-circuit",
                name="Cold-plate circuit",
                summary=(
                    "Plates on the ASIC, the cages and the board, holding "
                    "340 ml of coolant per switch."
                ),
                details=(
                    "A cold plate is a metal block with coolant channels, "
                    "pressed against a hot part. NVIDIA publishes the "
                    "circuit's outside (flow, pressure drop, volume, "
                    "coolant) and calls the switch fully liquid-cooled; it "
                    "does not publish the plate layout, so the single "
                    "strip in this twin's drawing is a stand-in. The "
                    "coolant is PG25, 25% propylene glycol in water, "
                    "which resists freezing and corrosion at a small cost "
                    "in heat capacity."
                ),
            ),
            CatalogOption(
                id="uqd8-blind-mate",
                name="UQD8 v2 blind-mate couplers",
                summary="One cold and one hot per switch; they connect by seating the chassis.",
                details=(
                    "UQD (universal quick disconnect) is an Open Compute "
                    "Project coupling that seals both halves when pulled "
                    "apart, so a switch can be removed without draining "
                    "the rack. Blind-mate means the coupler finds its "
                    "partner on the manifold as the chassis slides in; "
                    "NVIDIA's deployment uses no extension hoses."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rack-loop",
        name="Rack coolant loop",
        blurb=(
            "Manifolds, a coolant distribution unit and facility water: "
            "the plumbing a networking rack never used to need."
        ),
        limits="Eight parallel branches: flow multiplies by the switch count (45.6 l/min), pressure drop does not",
        region_ids=["manifold-supply", "manifold-return", "cdu", "facility"],
        options=[
            CatalogOption(
                id="manifolds",
                name="Supply and return manifolds",
                summary="Vertical headers with one blind-mate port pair per switch position.",
                details=(
                    "The manifolds put the switches in parallel, so each "
                    "sees the same supply temperature and the same "
                    "pressure across it. That is why NVIDIA says to "
                    "multiply flow by the number of switches and notes "
                    "that pressure drop is the same at every rack "
                    "elevation."
                ),
            ),
            CatalogOption(
                id="cdu",
                name="Coolant distribution unit",
                summary=(
                    "Pumps, heat exchanger and gas-release valve; fills "
                    "the loop and then runs it."
                ),
                details=(
                    "The CDU keeps the rack's treated coolant separate "
                    "from the building's water and moves heat between "
                    "them. Dell announced the PowerCool CDU C7000 (4U, "
                    "more than 220 kW, facility water up to 40 degrees C) "
                    "at the same event as the networking rack; whether a "
                    "networking PowerRack carries one or shares a row "
                    "unit is not published. The PhysicsCDU app models "
                    "this unit's two-loop heat balance, and DellIR7000 "
                    "the commissioning of such a loop."
                ),
            ),
            CatalogOption(
                id="facility-water",
                name="Facility water",
                summary="The building loop that takes the rack's 26 kW.",
                details=(
                    "With an allowed supply of up to 45 degrees C at the "
                    "switch, the loop can reject heat to warm facility "
                    "water without mechanical chilling for much of the "
                    "year. A networking rack is a small load beside a GPU "
                    "rack, so it usually joins a loop sized for those."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb="No supplies in the switch: 48 V DC arrives on a busbar.",
        limits="40 to 60 V DC input (NVIDIA); shelf count and rating for Dell's networking rack unpublished",
        region_ids=["busbar"],
        options=[
            CatalogOption(
                id="busbar-48v",
                name="48 V DC busbar",
                summary="Rack shelves convert AC once; every switch clips onto the bar.",
                details=(
                    "A busbar is a solid conductor running the height of "
                    "the rack. Taking the AC supplies out of the switch "
                    "removes their heat and their fans from the chassis "
                    "and is part of why the liquid-cooled body is 2RU. "
                    "It also means the switch has no power cord: it is "
                    "live when the rack says so, which is what lets the "
                    "rack hold power until coolant flow is verified."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rack",
        name="Rack configuration",
        blurb="How many switches share one loop and one busbar.",
        limits="2RU each; Dell quotes eight per networking rack, CoreWeave reports sixteen in 48U",
        region_ids=_SWITCHES,
        options=[
            CatalogOption(
                id="powerrack-eight",
                name="Dell PowerRack for networking — eight switches",
                summary=(
                    "Eight SN6600 for a little over 800 Tb/s, factory "
                    "integrated; announced May 2026 for September 2026."
                ),
                details=(
                    "Dell describes a turnkey networking rack with "
                    "networking, power, cabling and cooling engineered "
                    "together and managed through the Dell Integrated "
                    "Rack Controller. Coverage of the announcement gives "
                    "eight PowerSwitch SN6600 per rack and 800 Tb/s, "
                    "which matches 8 x 102.4 = 819.2. This twin draws "
                    "that rack with the liquid-cooled SN6600-LD. Dell had "
                    "stated September 2026 availability; this twin could "
                    "not confirm shipment. See the DellPowerRack twin for "
                    "the rack family."
                ),
            ),
            CatalogOption(
                id="dense-sixteen",
                name="Sixteen switches in a 48U rack",
                summary="CoreWeave's reported density: 1.64 Pb/s of switching per rack.",
                details=(
                    "CoreWeave says it deploys sixteen SN6600-LD in a "
                    "standard 48U rack as the fabric for Vera Rubin NVL72 "
                    "systems, and credits liquid cooling with doubling "
                    "switching capacity per rack against its air-cooled "
                    "Spectrum-4 generation. By this twin's arithmetic "
                    "that rack needs 91.2 l/min and carries 52.8 kW."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Software and management",
        blurb="The network OS on each switch, and the rack controller above them.",
        limits="One 8-core x86 board and one BMC per switch; Dell's supported NOS list for this model was not confirmed",
        region_ids=["mgmt-board", "rack-controller"],
        options=[
            CatalogOption(
                id="network-os",
                name="Network operating system",
                summary="Runs on the switch's x86 board and programs the Spectrum-6.",
                details=(
                    "NVIDIA's Spectrum switches run Cumulus Linux and "
                    "SONiC (Software for Open Networking in the Cloud). "
                    "Which builds Dell supports on the SN6600-LD is not "
                    "something this twin could read from Dell's spec "
                    "sheet, so it is left unstated. The NOS matters to "
                    "the cooling story only in that it also reads the "
                    "board's temperature sensors."
                ),
            ),
            CatalogOption(
                id="rack-controller",
                name="Dell Integrated Rack Controller",
                summary="Rack-level management, shared with Dell's compute racks.",
                details=(
                    "Dell says its networking racks are managed "
                    "consistently alongside compute through the "
                    "Integrated Rack Controller with OpenManage "
                    "Enterprise. In the twin's trace it is where verified "
                    "flow is known before the busbar is energized. That "
                    "interlock is the twin's reading of NVIDIA's "
                    "flood-before-power instruction, not a published "
                    "Dell sequence."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="commissioning",
        name="Commissioning",
        blurb=(
            "The steps before any power: a pressure check, a flood and "
            "purge, and a leak check."
        ),
        limits="NVIDIA: flood the cooling system fully before powering on, or risk damage and the warranty",
        region_ids=["cdu", "coldplate", "uqd"],
        options=[
            CatalogOption(
                id="nitrogen-check",
                name="Nitrogen pressure check",
                summary="Modules ship charged to at least 1 psi; a flat one gets a 12-hour hold test.",
                details=(
                    "The factory fills the coolant circuit with nitrogen "
                    "so that damage in transit shows as lost pressure. "
                    "Below 1 psi on arrival, NVIDIA's procedure is to "
                    "refill to 50 psi, wait 12 hours and confirm the "
                    "pressure is still above 48 psi before the module is "
                    "used."
                ),
            ),
            CatalogOption(
                id="flood-and-purge",
                name="Flood and purge",
                summary="The CDU fills the loop and vents the nitrogen until only coolant flows.",
                details=(
                    "The nitrogen is not released before insertion. The "
                    "coolant pushes it out through the CDU's gas-release "
                    "valve, which stays open until the flow is free of "
                    "gas. It is the twin's longest stage, because a gas "
                    "pocket over a plate removes no heat and the switch "
                    "has no fan to cover for it."
                ),
            ),
            CatalogOption(
                id="leak-check",
                name="Leak and flow check",
                summary="Every connection checked, and design flow confirmed, before power.",
                details=(
                    "NVIDIA's manual says to check all connections for "
                    "leaks before powering on. CoreWeave describes a "
                    "per-rack valve assembly that monitors flow, "
                    "temperature, pressure and leak detection for its "
                    "switch racks; what Dell's networking rack "
                    "instruments is not published."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="services",
        name="Integration and services",
        blurb="A rack that arrives built, and the site work it still needs.",
        limits="Not a physical part of the rack",
        region_ids=[],
        options=[
            CatalogOption(
                id="factory-integration",
                name="Factory rack integration",
                summary="Switches, manifolds, busbar and cabling assembled and tested before shipping.",
                details=(
                    "Dell positions PowerRack as turnkey, so the choices "
                    "that make a liquid-cooled switch awkward to deploy "
                    "one at a time (manifold, busbar, coupler alignment) "
                    "are made at the factory. The facility still has to "
                    "bring coolant and power to the rack, and the "
                    "flood-and-verify sequence still happens on site."
                ),
            ),
        ],
    ),
]
