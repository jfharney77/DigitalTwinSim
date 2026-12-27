"""Use-case build sheets for the SN6600-LD twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Flow, power and capacity figures are the twin's own
arithmetic on NVIDIA's per-switch numbers (engine.py). The CoreWeave case is
that company's own published account; the other two are illustrative, not
named customers."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="network-rack-in-a-liquid-row",
        title="A networking rack in a row that is already liquid-cooled",
        summary=L(
            standard=(
                "Eight switches in one factory-built rack, on the same coolant "
                "and the same kind of busbar as the GPU racks either side."
            ),
            novice=(
                "Eight switches in one rack that is built at the factory. "
                "The rack uses the same coolant, and the same kind of "
                "metal power bar, as the racks of GPU servers standing on "
                "either side of it."
            ),
            expert=(
                "Eight switches in a factory-built rack on the same "
                "coolant and busbar type as the neighbouring GPU racks."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "The GPU racks in this row have no fans to speak of and "
                    "the hall has little air handling left. An air-cooled "
                    "spine rack would be the one thing in the row that still "
                    "needs a cold aisle. The alternative is a networking rack "
                    "built like its neighbours: eight SN6600-LD, 819.2 Tb/s, "
                    "taking 45.6 litres of coolant a minute and returning "
                    "26.4 kW of heat to the same loop (twin's arithmetic on "
                    "NVIDIA's per-switch figures)."
                ),
                novice=(
                    "The racks of GPU servers in this row are cooled by "
                    "liquid and have almost no fans, and the hall has very "
                    "little air cooling left. A rack of air-cooled network "
                    "switches would be the only thing in the row that "
                    "still needed a supply of cold air. The other choice "
                    "is a networking rack built the same way as its "
                    "neighbours. It has eight SN6600-LD switches and moves "
                    "819.2 terabits a second. It takes 45.6 litres of "
                    "coolant a minute and gives 26.4 kW of heat back to "
                    "the same pipes. Those last figures are this twin's "
                    "own sums, worked out from NVIDIA's figures for one "
                    "switch."
                ),
                expert=(
                    "The row's GPU racks are effectively fanless and the "
                    "hall has little air handling left; an air-cooled "
                    "spine rack would be the one thing still needing a "
                    "cold aisle. The alternative: eight SN6600-LD, 819.2 "
                    "Tb/s, 45.6 l/min and 26.4 kW into the same loop "
                    "(twin's arithmetic on NVIDIA's per-switch figures)."
                ),
            ),
            L(
                standard=(
                    "The change for the network team is the order of work. "
                    "The rack is plumbed, flooded and leak-checked before it "
                    "is powered, and its uptime now includes the pumps. The "
                    "DellIR7000 twin shows that commissioning for a compute "
                    "rack and PhysicsCDU what the loop does on a warm day; "
                    "this rack is one more branch of both."
                ),
                novice=(
                    "For the team that runs the network, what changes is "
                    "the order in which things are done. The rack is "
                    "connected to the pipes, filled with coolant and "
                    "checked for leaks before it is powered on. And "
                    "whether the network stays up now depends on the pumps "
                    "as well. Two other twins in this repo show the same "
                    "things for a rack of servers. DellIR7000 shows the "
                    "starting up and checking of the pipework, and "
                    "PhysicsCDU shows what the cooling does on a warm day. "
                    "This rack is one more branch of both."
                ),
                expert=(
                    "The network team's order of work changes: plumb, "
                    "flood and leak-check before power, and uptime now "
                    "includes the pumps. DellIR7000 shows that "
                    "commissioning for a compute rack and PhysicsCDU the "
                    "loop on a warm day; this rack is one more branch of "
                    "both."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="rack", option_id="powerrack-eight", qty=1,
                rationale="One factory-integrated networking rack (announced; September 2026 stated).",
            ),
            UseCaseItem(
                category_id="platform", option_id="sn6600-ld", qty=8,
                rationale="Eight switches at 102.4 Tb/s: 819.2 Tb/s in 16U.",
            ),
            UseCaseItem(
                category_id="optics", option_id="optics-fro", qty=512,
                rationale="64 modules per switch; fully retimed, the larger published power figure.",
            ),
            UseCaseItem(
                category_id="rack-loop", option_id="cdu", qty=1,
                rationale="45.6 l/min and 26.4 kW: a small share of a 220 kW-class unit.",
            ),
            UseCaseItem(
                category_id="power", option_id="busbar-48v", qty=1,
                rationale="The switches have no supplies of their own.",
            ),
            UseCaseItem(
                category_id="commissioning", option_id="flood-and-purge", qty=1,
                rationale="Before any power, on site, once per rack.",
            ),
        ],
        outcomes=[
            Stat(label="Switching capacity", value="819.2 Tb/s in one rack"),
            Stat(label="Heat to room air", value="0 W by the twin's ledger (chassis-skin loss unmodelled)"),
            Stat(label="Fans in the rack's switches", value="0 (eight air-cooled SN6600 would have 40)"),
            Stat(label="Coolant", value="45.6 l/min, about 8.7 °C rise"),
        ],
    ),
    UseCase(
        id="sixteen-in-48u",
        title="Sixteen switches in one 48U rack",
        summary=L(
            standard=(
                "The density CoreWeave reports for its Vera Rubin fabric: "
                "1.64 Pb/s of switching per rack."
            ),
            novice=(
                "How tightly the cloud company CoreWeave says it packs the "
                "network for its Vera Rubin systems: 1.64 petabits of "
                "switching a second in one rack."
            ),
            expert=(
                "CoreWeave's reported Vera Rubin fabric density: 1.64 Pb/s "
                "per rack."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "CoreWeave has published that it deploys sixteen "
                    "SN6600-LD in a standard 48U rack as the switching fabric "
                    "for Vera Rubin NVL72 systems, 1.64 Pb/s per rack, and "
                    "that against its air-cooled Spectrum-4 generation this "
                    "doubles switching capacity per rack. Those are "
                    "CoreWeave's figures. Sixteen air-cooled SN6600 would "
                    "need 48U for the chassis alone."
                ),
                novice=(
                    "The cloud company CoreWeave has published how it uses "
                    "this switch. It puts sixteen SN6600-LD switches into "
                    "one standard rack 48 units tall, as the network for "
                    "NVIDIA's Vera Rubin NVL72 systems. That is 1.64 "
                    "petabits a second in a rack. It says this is twice "
                    "the switching capacity in a rack that it got from the "
                    "air-cooled switches it used before, built on the "
                    "Spectrum-4 chip. Those figures are CoreWeave's. "
                    "Sixteen of the air-cooled SN6600 would take up all 48 "
                    "units with their cases alone."
                ),
                expert=(
                    "CoreWeave has published that it deploys sixteen "
                    "SN6600-LD in a standard 48U rack for Vera Rubin "
                    "NVL72, 1.64 Pb/s per rack, double its air-cooled "
                    "Spectrum-4 generation. CoreWeave's figures. Sixteen "
                    "air-cooled SN6600 need 48U for chassis alone."
                ),
            ),
            L(
                standard=(
                    "The loop scales with the count. By the twin's "
                    "arithmetic sixteen switches need 91.2 litres a minute "
                    "and hand back 52.8 kW at the published typical power, "
                    "at the same pressure drop as one switch because the "
                    "branches are parallel. CoreWeave describes a per-rack "
                    "valve assembly watching flow, temperature, pressure and "
                    "leaks; with twice the switches behind one loop, that "
                    "instrumentation is carrying twice the network."
                ),
                novice=(
                    "The cooling has to grow with the number of switches. "
                    "By this twin's sums, sixteen switches need 91.2 "
                    "litres of coolant a minute and give back 52.8 kW of "
                    "heat at the typical power NVIDIA publishes. The "
                    "pressure needed to push the liquid through is the "
                    "same as for one switch, because the switches are "
                    "connected side by side. CoreWeave describes a set of "
                    "valves and sensors on each rack that watches the "
                    "flow, temperature and pressure and detects leaks. "
                    "With twice as many switches depending on one set of "
                    "pipes, those sensors are protecting twice as much of "
                    "the network."
                ),
                expert=(
                    "The loop scales with count: by the twin's arithmetic "
                    "sixteen switches need 91.2 l/min and return 52.8 kW "
                    "at typical power, at one switch's pressure drop "
                    "because the branches are parallel. CoreWeave's "
                    "per-rack valve assembly then instruments twice the "
                    "network behind one loop."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="rack", option_id="dense-sixteen", qty=1,
                rationale="Sixteen 2RU switches: 32U of a 48U rack.",
            ),
            UseCaseItem(
                category_id="platform", option_id="sn6600-ld", qty=16,
                rationale="16 x 102.4 Tb/s = 1,638.4 Tb/s.",
            ),
            UseCaseItem(
                category_id="liquid-cooling", option_id="uqd8-blind-mate", qty=32,
                rationale="One cold and one hot coupler per switch.",
            ),
            UseCaseItem(
                category_id="rack-loop", option_id="manifolds", qty=1,
                rationale="Sixteen parallel branches: 91.2 l/min at an unchanged 16.5 psi.",
            ),
            UseCaseItem(
                category_id="commissioning", option_id="leak-check", qty=1,
                rationale="32 couplers to check before power.",
            ),
        ],
        outcomes=[
            Stat(label="Switching capacity", value="1.64 Pb/s per rack (CoreWeave)"),
            Stat(label="Coolant flow", value="91.2 l/min (twin's arithmetic)"),
            Stat(label="Heat to liquid", value="52.8 kW at typical power (twin's arithmetic)"),
        ],
    ),
    UseCase(
        id="no-coolant-in-the-network-row",
        title="A network row with no coolant: choosing the air-cooled body",
        summary=L(
            standard=(
                "The same ASIC and ports with fans, where bringing liquid to "
                "the network row costs more than the space it saves."
            ),
            novice=(
                "The same switching chip and the same connections, in a "
                "case cooled by fans. This is for sites where piping "
                "liquid to the network equipment would cost more than the "
                "rack space it would save."
            ),
            expert=(
                "Same ASIC and ports, air cooled, where plumbing the "
                "network row costs more than the space saved."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "Not every site has coolant where its switches are. An "
                    "enterprise hall with liquid at a few GPU racks and the "
                    "network in an ordinary air-cooled row would have to "
                    "extend the loop, add manifolds and take on the "
                    "flood-and-verify procedure for a rack that makes about "
                    "26 kW. Here the air-cooled SN6600 is the honest choice: "
                    "the same Spectrum-6, the same 128 ports, in a standard "
                    "rack on AC power."
                ),
                novice=(
                    "Not every site has cooling liquid where its switches "
                    "are. Picture a company's data hall with liquid piped "
                    "to a few racks of GPU servers, and the network "
                    "equipment in an ordinary air-cooled row. To use the "
                    "liquid-cooled switch, the company would have to "
                    "extend the pipes, add the pipes that run up the rack, "
                    "and take on the whole routine of filling and "
                    "checking, all for a rack that gives off about 26 kW. "
                    "Here the air-cooled SN6600 is the honest choice. It "
                    "has the same Spectrum-6 chip and the same 128 "
                    "connections, and it goes in a standard rack on "
                    "ordinary mains power."
                ),
                expert=(
                    "Not every site has coolant at its switches. An "
                    "enterprise hall with liquid at a few GPU racks would "
                    "have to extend the loop, add manifolds and adopt "
                    "flood-and-verify for a rack of about 26 kW. The "
                    "air-cooled SN6600 is the honest choice: same "
                    "Spectrum-6, same 128 ports, standard rack, AC power."
                ),
            ),
            L(
                standard=(
                    "The price is written in NVIDIA's own table. Eight "
                    "air-cooled switches are 24U where the liquid-cooled "
                    "ones are 16U, carry 40 fan units, and at typical power "
                    "put 31.5 kW into the room's air where the liquid-cooled "
                    "rack puts 26.4 kW into water. What they get in return "
                    "is independence: each switch cools itself, can be "
                    "powered on a bench, and does not go down with a pump. "
                    "The DellPowerSwitchZ9964F twin's Z9964F-ON and "
                    "Z9964FL-ON are the same fork on Broadcom silicon."
                ),
                novice=(
                    "What that choice costs can be read from NVIDIA's own "
                    "table. Eight air-cooled switches take up 24 rack "
                    "units, where the liquid-cooled ones take 16. They "
                    "have 40 fan units between them. At typical power they "
                    "put 31.5 kW of heat into the air of the room, where "
                    "the liquid-cooled rack puts 26.4 kW into water. What "
                    "the buyer gets in return is independence. Each switch "
                    "cools itself, can be switched on by itself on a "
                    "workbench, and does not stop working if a pump fails. "
                    "The DellPowerSwitchZ9964F twin in this repo shows the "
                    "same two-way choice for a switch built on a chip from "
                    "Broadcom, in its Z9964F-ON and Z9964FL-ON models."
                ),
                expert=(
                    "The price is in NVIDIA's table: eight air-cooled "
                    "switches are 24U against 16U, carry 40 fan units and "
                    "put 31.5 kW into room air against 26.4 kW into water. "
                    "The return is independence: self-cooled, "
                    "bench-powerable, immune to a pump failure. The "
                    "Z9964F-ON and Z9964FL-ON are the same fork on "
                    "Broadcom silicon."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="sn6600-air", qty=8,
                rationale="3RU each, five fan units and four AC supplies per switch.",
            ),
            UseCaseItem(
                category_id="asic", option_id="spectrum-6", qty=8,
                rationale="The same 102.4 Tb/s chip either way.",
            ),
            UseCaseItem(
                category_id="optics", option_id="optics-fro", qty=512,
                rationale="Fully retimed, so the comparison with the liquid-cooled rack is like for like: 3.94 kW typical per switch.",
            ),
            UseCaseItem(
                category_id="management", option_id="network-os", qty=8,
                rationale="Software is unchanged by the choice of body.",
            ),
        ],
        outcomes=[
            Stat(label="Rack space for eight", value="24U (liquid-cooled: 16U)"),
            Stat(label="Fan units", value="40 (liquid-cooled: 0)"),
            Stat(label="Heat to room air", value="about 31.5 kW at NVIDIA's typical power with fully retimed optics"),
            Stat(label="Coolant plumbing", value="none"),
        ],
    ),
]
