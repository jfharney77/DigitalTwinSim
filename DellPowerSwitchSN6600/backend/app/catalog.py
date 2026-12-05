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

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_SWITCHES = [f"sw-{i}" for i in range(1, 9)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Switch platform",
        blurb=L(
            standard=(
                "One Spectrum-6 switch in two bodies. The liquid-cooled one has "
                "no fans and no power supplies; the air-cooled one has both and "
                "is half as tall again."
            ),
            novice=(
                "The same NVIDIA Spectrum-6 switch comes in two different "
                "cases. The one cooled by liquid has no fans and no power "
                "supplies inside it. The one cooled by air has both, and "
                "is three rack units tall where the other is two."
            ),
            expert=(
                "One Spectrum-6 switch, two bodies: 2RU liquid with no "
                "fans or PSUs, 3RU air with both."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "This is the switch the twin draws. NVIDIA "
                        "describes the SN6600-LD as fully cooled by liquid "
                        "and powered by direct current, at 40 to 60 volts, "
                        "from a metal bar in the rack. Its hardware table "
                        "lists power supplies and fans as not applicable. "
                        "It fits a rack 19 inches wide that follows "
                        "NVIDIA's own rack design, called MGX, version "
                        "1.2. Its typical power use is 3.3 kW with the "
                        "most power-hungry kind of cable module. Dell "
                        "sells it as the PowerSwitch SN6600-LD. This "
                        "switch cannot cool itself or power itself. That "
                        "makes it more a part of a rack than a box you "
                        "could use on its own, and it is why Dell sells a "
                        "ready-built networking rack, PowerRack for "
                        "networking. The DellPowerRack twin in this repo "
                        "covers that rack as a product."
                    ),
                    expert=(
                        "NVIDIA: fully liquid-cooled, 40 to 60 V DC busbar "
                        "power, PSUs and fan units not applicable, 19-inch "
                        "MGX v1.2 rack, typical 3.3 kW with FRO optics. "
                        "Sold by Dell as the PowerSwitch SN6600-LD. It is "
                        "a rack component, hence PowerRack for networking; "
                        "see the DellPowerRack twin."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "The version for rows of network equipment that "
                        "have no liquid cooling. It fits an ordinary "
                        "19-inch rack and plugs into ordinary mains power "
                        "at 200 to 240 volts. With the same cable modules, "
                        "NVIDIA's typical power figure for it is 640 watts "
                        "higher than for the liquid-cooled model. The "
                        "manual does not say exactly where the extra goes. "
                        "But this version has fans, and it converts mains "
                        "power inside its own case, and the other version "
                        "does neither. Its sockets are a type called IHS, "
                        "for integrated heat sink: each cable module has "
                        "metal fins of its own, and the fans blow air "
                        "through them."
                    ),
                    expert=(
                        "The body for uncooled network rows: standard "
                        "19-inch EIA rack, 200 to 240 V AC. Typical power "
                        "is 640 W above the liquid model with the same "
                        "optics; the manual gives no breakdown, but fans "
                        "and in-chassis AC conversion are the difference. "
                        "IHS cages."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="asic",
        name="Switching ASIC",
        blurb=L(
            standard="NVIDIA Spectrum-6, 102.4 Tb/s: the densest heat source in the switch.",
            novice=(
                "The switching chip, NVIDIA's Spectrum-6. It moves 102.4 "
                "terabits of data a second and gives off more heat in a "
                "small space than anything else in the switch."
            ),
            expert=(
                "Spectrum-6, 102.4 Tb/s, the densest heat source."
            ),
        ),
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
                details=L(
                    standard=(
                        "A SerDes (serializer/deserializer) is "
                        + term("SerDes", "the circuit that drives one fast serial lane")
                        + ". Spectrum-6 doubles the per-lane rate of "
                        "Spectrum-4 to the 200G class, which is how 128 "
                        "ports of 800 Gb/s fit on one ASIC. It is the "
                        "switch chip of NVIDIA's Spectrum-X Ethernet "
                        "platform. What Spectrum-X does with it under "
                        "congestion is the DellPowerSwitchSN6000 twin's "
                        "subject, and this twin does not repeat it. The "
                        "ASIC's own wattage is not published; the 1,450 W "
                        "this twin uses at full load is an illustrative "
                        "share of the published 3.3 kW."
                    ),
                    novice=(
                        "Data travels through a switch along many separate "
                        "electrical paths called lanes. The circuit that "
                        "sends and receives on one lane is called a "
                        "SerDes. Spectrum-6 makes each lane twice as fast "
                        "as the earlier Spectrum-4 chip did, and that is "
                        "how 128 connections of 800 gigabits a second each "
                        "fit on a single chip. It is the switch chip in "
                        "NVIDIA's family of Ethernet networking products "
                        "called Spectrum-X. How Spectrum-X behaves when "
                        "the network is overloaded is the subject of the "
                        "DellPowerSwitchSN6000 twin in this repo, and this "
                        "twin does not repeat it. NVIDIA does not publish "
                        "how much power the chip uses on its own. This "
                        "twin uses 1,450 watts at full load, which is an "
                        "illustrative share of the published 3.3 kW for "
                        "the whole switch."
                    ),
                    expert=(
                        "Spectrum-6 doubles Spectrum-4's per-lane SerDes "
                        "rate to the 200G class, fitting 128 x 800 Gb/s on "
                        "one ASIC. It is the Spectrum-X switch chip; "
                        "congestion behaviour is the DellPowerSwitchSN6000 "
                        "twin's subject. ASIC wattage is unpublished; the "
                        "1,450 W used here is an illustrative share of the "
                        "3.3 kW."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="optics",
        name="Ports and optics",
        blurb=L(
            standard=(
                "64 cages, 128 ports of 800 Gb/s, and the choice of module "
                "moves the switch's power by half a kilowatt."
            ),
            novice=(
                "The cable modules that plug into the front. There are 64 "
                "sockets carrying 128 connections of 800 gigabits a "
                "second. Which kind of module is chosen changes the "
                "switch's power use by about half a kilowatt."
            ),
            expert=(
                "64 cages, 128 x 800 Gb/s; module choice moves switch "
                "power by half a kilowatt."
            ),
        ),
        limits="64 OSFP cages, riding-heat-sink type on the liquid-cooled model; 128 x 800 Gb/s",
        region_ids=["cages"],
        options=[
            CatalogOption(
                id="optics-fro",
                name="Fully retimed optics",
                summary="Modules with a retimer in both directions: typical 3.3 kW per switch (NVIDIA).",
                details=L(
                    standard=(
                        "A retimer is "
                        + term(
                            "retimer",
                            "a chip in the module that cleans up and "
                            "re-clocks the signal",
                        )
                        + ". Fully retimed optics (FRO) do that on both "
                        "transmit and receive, which costs watts in every "
                        "module and tolerates the most varied links. This "
                        "is the configuration the twin's trace uses, "
                        "because it is the larger published figure."
                    ),
                    novice=(
                        "A cable module turns the switch's electrical "
                        "signals into light for the cable, and back again. "
                        "Some modules contain a retimer, a chip that "
                        "cleans up the signal and restores its timing. "
                        "Fully retimed optics, shortened to FRO, do this "
                        "both to signals going out and to signals coming "
                        "in. That uses extra power in every module, but it "
                        "copes with the widest variety of cable runs. The "
                        "twin's story uses this kind, because it gives the "
                        "higher of the two power figures NVIDIA publishes."
                    ),
                    expert=(
                        "FRO modules retime both transmit and receive: "
                        "more watts per module, most tolerant of varied "
                        "links. The trace uses this configuration because "
                        "it is the larger published figure."
                    ),
                ),
            ),
            CatalogOption(
                id="optics-tro",
                name="Transmit-retimed optics",
                summary="Retimer on transmit only: typical 2.79 kW per switch (NVIDIA).",
                details=L(
                    standard=(
                        "Transmit-retimed optics (TRO) leave the receive side "
                        "to the switch ASIC's own SerDes. NVIDIA's typical "
                        "figure falls by 510 W, about 8 W per cage, with no "
                        "change to the switch. On a rack of eight that is "
                        "4 kW less heat for the same loop to carry, and by "
                        "the twin's arithmetic about 1.3 degrees C less "
                        "coolant rise."
                    ),
                    novice=(
                        "Transmit-retimed optics, shortened to TRO, clean "
                        "up only the signal going out. The signal coming "
                        "in is left to the switching chip's own receiving "
                        "circuits. Nothing about the switch changes, but "
                        "NVIDIA's typical power figure falls by 510 watts, "
                        "which is about 8 watts for each socket. In a rack "
                        "of eight switches that is 4 kW less heat for the "
                        "same coolant to carry away. By this twin's own "
                        "sums the coolant then warms by about 1.3 degrees "
                        "C less on its way through."
                    ),
                    expert=(
                        "TRO modules leave receive to the ASIC's SerDes. "
                        "Typical power falls 510 W, about 8 W per cage, "
                        "with no change to the switch: 4 kW less on a rack "
                        "of eight and, by the twin's arithmetic, about 1.3 "
                        "degrees C less coolant rise."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="liquid-cooling",
        name="Liquid cooling in the switch",
        blurb=L(
            standard=(
                "The cold-plate circuit and the two couplers it ends at. This "
                "is the only path heat has out of the box."
            ),
            novice=(
                "The route the coolant takes through the switch, across "
                "the metal blocks that sit on the hot parts, and the two "
                "couplers where it enters and leaves. Heat has no other "
                "way out of the box."
            ),
            expert=(
                "The cold-plate circuit and its two couplers: the only "
                "heat exit."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "A cold plate is a block of metal with channels "
                        "for liquid inside it, pressed against a part that "
                        "gets hot. NVIDIA publishes the outside facts "
                        "about this circuit: how much liquid flows, how "
                        "much pressure it loses, how much liquid it holds "
                        "and what the liquid is. It calls the switch fully "
                        "liquid-cooled. It does not publish how the plates "
                        "are laid out inside, so the single strip in this "
                        "twin's drawing stands in for the real thing. The "
                        "liquid is called PG25. It is water with 25% "
                        "propylene glycol mixed in. The glycol keeps it "
                        "from freezing and from corroding the metal, and "
                        "the cost is that it carries slightly less heat "
                        "than plain water."
                    ),
                    expert=(
                        "NVIDIA publishes the circuit's externals (flow, "
                        "pressure drop, volume, coolant) and calls the "
                        "switch fully liquid-cooled; the plate layout is "
                        "unpublished, so the drawn strip is a stand-in. "
                        "Coolant is PG25, 25% propylene glycol in water."
                    ),
                ),
            ),
            CatalogOption(
                id="uqd8-blind-mate",
                name="UQD8 v2 blind-mate couplers",
                summary="One cold and one hot per switch; they connect by seating the chassis.",
                details=L(
                    standard=(
                        "UQD (universal quick disconnect) is an Open Compute "
                        "Project coupling that seals both halves when pulled "
                        "apart, so a switch can be removed without draining "
                        "the rack. Blind-mate means the coupler finds its "
                        "partner on the manifold as the chassis slides in; "
                        "NVIDIA's deployment uses no extension hoses."
                    ),
                    novice=(
                        "UQD stands for universal quick disconnect. It is "
                        "a standard coupling from an industry group, the "
                        "Open Compute Project. When it is pulled apart, "
                        "both halves seal themselves, so a switch can be "
                        "taken out without draining the liquid from the "
                        "whole rack. Blind-mate means the coupler on the "
                        "switch finds its partner on the rack's pipe by "
                        "itself as the switch slides in. Nobody has to "
                        "reach in and connect it, and NVIDIA's way of "
                        "installing the switch uses no extra hoses."
                    ),
                    expert=(
                        "UQD is an OCP coupling that seals both halves on "
                        "separation, so a switch pulls without draining "
                        "the rack. Blind-mate: it mates on insertion, with "
                        "no extension hoses in NVIDIA's deployment."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rack-loop",
        name="Rack coolant loop",
        blurb=L(
            standard=(
                "Manifolds, a coolant distribution unit and facility water: "
                "the plumbing a networking rack never used to need."
            ),
            novice=(
                "The pipework around the switches: pipes up the rack, a "
                "pumping unit and the building's water. A rack of network "
                "switches never used to need any of it."
            ),
            expert=(
                "Manifolds, CDU, facility water: plumbing new to a "
                "networking rack."
            ),
        ),
        limits="Eight parallel branches: flow multiplies by the switch count (45.6 l/min), pressure drop does not",
        region_ids=["manifold-supply", "manifold-return", "cdu", "facility"],
        options=[
            CatalogOption(
                id="manifolds",
                name="Supply and return manifolds",
                summary="Vertical headers with one blind-mate port pair per switch position.",
                details=L(
                    standard=(
                        "The manifolds put the switches in parallel, so each "
                        "sees the same supply temperature and the same "
                        "pressure across it. That is why NVIDIA says to "
                        "multiply flow by the number of switches and notes "
                        "that pressure drop is the same at every rack "
                        "elevation."
                    ),
                    novice=(
                        "The manifolds are the two pipes that run up the "
                        "rack, one bringing cool liquid and one taking "
                        "warm liquid away. Every switch is connected "
                        "between them side by side, not one after another. "
                        "So each switch receives liquid at the same "
                        "temperature and is pushed by the same pressure. "
                        "That is why NVIDIA says to work out the flow by "
                        "multiplying the flow for one switch by the number "
                        "of switches, and notes that the pressure lost is "
                        "the same whether a switch is at the top of the "
                        "rack or the bottom."
                    ),
                    expert=(
                        "The manifolds put the switches in parallel: same "
                        "supply temperature, same differential pressure. "
                        "Hence NVIDIA's rule to multiply flow by switch "
                        "count, and its note that pressure drop is the "
                        "same at every elevation."
                    ),
                ),
            ),
            CatalogOption(
                id="cdu",
                name="Coolant distribution unit",
                summary=(
                    "Pumps, heat exchanger and gas-release valve; fills "
                    "the loop and then runs it."
                ),
                details=L(
                    standard=(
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
                    novice=(
                        "The CDU, or coolant distribution unit, keeps the "
                        "rack's specially treated coolant apart from the "
                        "building's water and moves heat from one to the "
                        "other. Dell announced a CDU called the PowerCool "
                        "C7000 at the same event as the networking rack. "
                        "It is four rack units tall, removes more than 220 "
                        "kW of heat, and works with building water up to "
                        "40 degrees C. Dell has not said whether a "
                        "networking rack has one inside it or shares a "
                        "unit that serves a whole row. Two other twins in "
                        "this repo look closer. PhysicsCDU models how this "
                        "unit balances the heat between its two liquids, "
                        "and DellIR7000 shows a loop like this being "
                        "started up and checked."
                    ),
                    expert=(
                        "The CDU isolates treated coolant from facility "
                        "water and exchanges heat between them. Dell "
                        "announced the PowerCool CDU C7000 (4U, more than "
                        "220 kW, facility water to 40 degrees C) alongside "
                        "the networking rack; in-rack or row unit is "
                        "unpublished. See PhysicsCDU for the two-loop "
                        "balance and DellIR7000 for commissioning."
                    ),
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
        blurb=L(
            standard="No supplies in the switch: 48 V DC arrives on a busbar.",
            novice=(
                "The switch has no power supplies inside it. Electricity "
                "reaches it as 48 volts of direct current from a metal bar "
                "in the rack."
            ),
            expert=(
                "No in-switch PSUs: 48 V DC on a busbar."
            ),
        ),
        limits="40 to 60 V DC input (NVIDIA); shelf count and rating for Dell's networking rack unpublished",
        region_ids=["busbar"],
        options=[
            CatalogOption(
                id="busbar-48v",
                name="48 V DC busbar",
                summary="Rack shelves convert AC once; every switch clips onto the bar.",
                details=L(
                    standard=(
                        "A busbar is a solid conductor running the height of "
                        "the rack. Taking the AC supplies out of the switch "
                        "removes their heat and their fans from the chassis "
                        "and is part of why the liquid-cooled body is 2RU. "
                        "It also means the switch has no power cord: it is "
                        "live when the rack says so, which is what lets the "
                        "rack hold power until coolant flow is verified."
                    ),
                    novice=(
                        "A busbar is a solid metal bar that runs the "
                        "height of the rack and carries the electricity. "
                        "Because the power supplies have been taken out of "
                        "the switch, their heat and their fans are gone "
                        "from the case too, and that is part of why the "
                        "liquid-cooled switch is only two rack units tall. "
                        "It also means the switch has no power cord. It "
                        "has power when the rack gives it power. That is "
                        "what lets the rack hold the power back until it "
                        "has checked that coolant is flowing."
                    ),
                    expert=(
                        "A busbar is a solid full-height conductor. "
                        "Removing the AC supplies removes their heat and "
                        "fans and helps make the body 2RU. With no cord, "
                        "the switch is live when the rack says so, which "
                        "lets the rack hold power until flow is verified."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rack",
        name="Rack configuration",
        blurb=L(
            standard="How many switches share one loop and one busbar.",
            novice=(
                "The number of switches that share one set of coolant "
                "pipes and one power bar."
            ),
            expert=(
                "Switches per loop and busbar."
            ),
        ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "Dell describes a networking rack that is ready to "
                        "use, with the switches, power, cabling and "
                        "cooling designed together and managed through the "
                        "Dell Integrated Rack Controller. News coverage of "
                        "the announcement says each rack holds eight "
                        "PowerSwitch SN6600 switches and switches 800 "
                        "terabits a second. That agrees with the sum: 8 "
                        "times 102.4 is 819.2. This twin draws that rack "
                        "using the liquid-cooled model, the SN6600-LD. "
                        "Dell had said the rack would be available in "
                        "September 2026, and this twin could not confirm "
                        "that it has shipped. The DellPowerRack twin in "
                        "this repo covers the whole family of racks."
                    ),
                    expert=(
                        "Dell: a turnkey networking rack with networking, "
                        "power, cabling and cooling engineered together "
                        "under the Integrated Rack Controller. Coverage "
                        "gives eight SN6600 and 800 Tb/s, matching 8 x "
                        "102.4 = 819.2. Drawn here with the SN6600-LD. "
                        "September 2026 availability was stated; shipment "
                        "unconfirmed. See the DellPowerRack twin."
                    ),
                ),
            ),
            CatalogOption(
                id="dense-sixteen",
                name="Sixteen switches in a 48U rack",
                summary="CoreWeave's reported density: 1.64 Pb/s of switching per rack.",
                details=L(
                    standard=(
                        "CoreWeave says it deploys sixteen SN6600-LD in a "
                        "standard 48U rack as the fabric for Vera Rubin NVL72 "
                        "systems, and credits liquid cooling with doubling "
                        "switching capacity per rack against its air-cooled "
                        "Spectrum-4 generation. By this twin's arithmetic "
                        "that rack needs 91.2 l/min and carries 52.8 kW."
                    ),
                    novice=(
                        "A cloud company, CoreWeave, says it puts sixteen "
                        "SN6600-LD switches into one standard rack 48 "
                        "units tall, as the network for NVIDIA's Vera "
                        "Rubin NVL72 systems. It says that liquid cooling "
                        "let it fit twice the switching capacity in a rack "
                        "compared with the air-cooled switches it used "
                        "before, which were built on the Spectrum-4 chip. "
                        "By this twin's own sums, that rack needs 91.2 "
                        "litres of coolant a minute and gives off 52.8 kW "
                        "of heat."
                    ),
                    expert=(
                        "CoreWeave reports sixteen SN6600-LD in a standard "
                        "48U rack as the Vera Rubin NVL72 fabric, "
                        "crediting liquid cooling with doubling per-rack "
                        "switching capacity over air-cooled Spectrum-4. "
                        "Twin's arithmetic: 91.2 l/min and 52.8 kW."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Software and management",
        blurb=L(
            standard="The network OS on each switch, and the rack controller above them.",
            novice=(
                "The software that runs on each switch and controls it, "
                "and the controller that sits above all the switches and "
                "looks after the rack."
            ),
            expert=(
                "Per-switch NOS and the rack controller above."
            ),
        ),
        limits="One 8-core x86 board and one BMC per switch; Dell's supported NOS list for this model was not confirmed",
        region_ids=["mgmt-board", "rack-controller"],
        options=[
            CatalogOption(
                id="network-os",
                name="Network operating system",
                summary="Runs on the switch's x86 board and programs the Spectrum-6.",
                details=L(
                    standard=(
                        "NVIDIA's Spectrum switches run Cumulus Linux and "
                        "SONiC (Software for Open Networking in the Cloud). "
                        "Which builds Dell supports on the SN6600-LD is not "
                        "something this twin could read from Dell's spec "
                        "sheet, so it is left unstated. The NOS matters to "
                        "the cooling story only in that it also reads the "
                        "board's temperature sensors."
                    ),
                    novice=(
                        "A network operating system, or NOS, is the "
                        "software that runs a switch. NVIDIA's Spectrum "
                        "switches run two: Cumulus Linux, and SONiC, whose "
                        "name stands for Software for Open Networking in "
                        "the Cloud. This twin could not find out from "
                        "Dell's specification sheet which versions Dell "
                        "supports on the SN6600-LD, so it does not say. "
                        "For the story of cooling, the software matters in "
                        "only one way: it is another thing that reads the "
                        "temperature sensors on the board."
                    ),
                    expert=(
                        "Spectrum switches run Cumulus Linux and SONiC. "
                        "Dell's supported builds on the SN6600-LD could "
                        "not be read from its spec sheet and are left "
                        "unstated. For cooling, the NOS matters only as "
                        "another reader of the board temperature sensors."
                    ),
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
        blurb=L(
            standard=(
                "The steps before any power: a pressure check, a flood and "
                "purge, and a leak check."
            ),
            novice=(
                "What has to happen before any power is switched on. The "
                "pressure of the gas the switch was shipped with is "
                "checked. The pipework is filled with coolant and the gas "
                "is driven out. Then every connection is checked for "
                "leaks."
            ),
            expert=(
                "Pre-power steps: pressure check, flood and purge, leak "
                "check."
            ),
        ),
        limits="NVIDIA: flood the cooling system fully before powering on, or risk damage and the warranty",
        region_ids=["cdu", "coldplate", "uqd"],
        options=[
            CatalogOption(
                id="nitrogen-check",
                name="Nitrogen pressure check",
                summary="Modules ship charged to at least 1 psi; a flat one gets a 12-hour hold test.",
                details=L(
                    standard=(
                        "The factory fills the coolant circuit with nitrogen "
                        "so that damage in transit shows as lost pressure. "
                        "Below 1 psi on arrival, NVIDIA's procedure is to "
                        "refill to 50 psi, wait 12 hours and confirm the "
                        "pressure is still above 48 psi before the module is "
                        "used."
                    ),
                    novice=(
                        "At the factory, the switch's coolant circuit is "
                        "filled with nitrogen gas. If the switch is "
                        "damaged on its journey, gas escapes and the "
                        "pressure falls, which shows that something is "
                        "wrong. NVIDIA's procedure covers a switch that "
                        "arrives with less than 1 psi of pressure. It is "
                        "refilled with gas to 50 psi and left for 12 "
                        "hours. The pressure has to be still above 48 psi "
                        "after that wait before the switch may be used."
                    ),
                    expert=(
                        "The circuit ships under nitrogen so transit "
                        "damage shows as lost pressure. Below 1 psi on "
                        "arrival, NVIDIA's procedure is refill to 50 psi, "
                        "hold 12 hours and confirm above 48 psi before "
                        "use."
                    ),
                ),
            ),
            CatalogOption(
                id="flood-and-purge",
                name="Flood and purge",
                summary="The CDU fills the loop and vents the nitrogen until only coolant flows.",
                details=L(
                    standard=(
                        "The nitrogen is not released before insertion. The "
                        "coolant pushes it out through the CDU's gas-release "
                        "valve, which stays open until the flow is free of "
                        "gas. It is the twin's longest stage, because a gas "
                        "pocket over a plate removes no heat and the switch "
                        "has no fan to cover for it."
                    ),
                    novice=(
                        "The nitrogen gas is not let out before the switch "
                        "goes into the rack. The coolant pushes it out. As "
                        "coolant is pumped in, the gas leaves through a "
                        "valve on the pumping unit, and the valve stays "
                        "open until the flowing liquid has no gas left in "
                        "it. This is the longest step in the twin's story, "
                        "for a good reason. A bubble of gas sitting on a "
                        "cold plate takes away no heat, and this switch "
                        "has no fan that could make up for it."
                    ),
                    expert=(
                        "The nitrogen is displaced by coolant through the "
                        "CDU's gas-release valve, which stays open until "
                        "flow is gas-free. The trace's longest stage: a "
                        "gas pocket over a plate removes no heat and there "
                        "is no fan as backup."
                    ),
                ),
            ),
            CatalogOption(
                id="leak-check",
                name="Leak and flow check",
                summary="Every connection checked, and design flow confirmed, before power.",
                details=L(
                    standard=(
                        "NVIDIA's manual says to check all connections for "
                        "leaks before powering on. CoreWeave describes a "
                        "per-rack valve assembly that monitors flow, "
                        "temperature, pressure and leak detection for its "
                        "switch racks; what Dell's networking rack "
                        "instruments is not published."
                    ),
                    novice=(
                        "NVIDIA's manual says to check every connection "
                        "for leaks before switching the power on. The "
                        "cloud company CoreWeave describes a set of valves "
                        "and sensors for each of its switch racks that "
                        "keeps watch on flow, temperature and pressure and "
                        "detects leaks. Dell has not published what "
                        "sensors its networking rack has."
                    ),
                    expert=(
                        "NVIDIA's manual requires a leak check of all "
                        "connections before power. CoreWeave describes a "
                        "per-rack valve assembly monitoring flow, "
                        "temperature, pressure and leaks; Dell's rack "
                        "instrumentation is unpublished."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="services",
        name="Integration and services",
        blurb=L(
            standard="A rack that arrives built, and the site work it still needs.",
            novice=(
                "The rack is delivered already built. This covers that, "
                "and the work the site still has to do when it arrives."
            ),
            expert=(
                "A factory-built rack and its remaining site work."
            ),
        ),
        limits="Not a physical part of the rack",
        region_ids=[],
        options=[
            CatalogOption(
                id="factory-integration",
                name="Factory rack integration",
                summary="Switches, manifolds, busbar and cabling assembled and tested before shipping.",
                details=L(
                    standard=(
                        "Dell positions PowerRack as turnkey, so the choices "
                        "that make a liquid-cooled switch awkward to deploy "
                        "one at a time (manifold, busbar, coupler alignment) "
                        "are made at the factory. The facility still has to "
                        "bring coolant and power to the rack, and the "
                        "flood-and-verify sequence still happens on site."
                    ),
                    novice=(
                        "Dell presents PowerRack as ready to use. A "
                        "liquid-cooled switch is awkward to install one at "
                        "a time, because someone has to choose the coolant "
                        "pipes and the power bar and make sure the "
                        "couplers line up. With a ready-built rack those "
                        "choices are made at the factory. The site still "
                        "has work to do. It has to bring coolant and power "
                        "to the rack, and the steps of filling the "
                        "pipework and checking it still happen on site."
                    ),
                    expert=(
                        "PowerRack is positioned as turnkey, so manifold, "
                        "busbar and coupler alignment are settled at the "
                        "factory. The facility still brings coolant and "
                        "power, and flood-and-verify still happens on "
                        "site."
                    ),
                ),
            ),
        ],
    ),
]
