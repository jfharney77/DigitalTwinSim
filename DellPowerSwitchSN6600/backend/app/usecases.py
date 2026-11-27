"""Use-case build sheets for the SN6600-LD twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Flow, power and capacity figures are the twin's own
arithmetic on NVIDIA's per-switch numbers (engine.py). The CoreWeave case is
that company's own published account; the other two are illustrative, not
named customers."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="network-rack-in-a-liquid-row",
        title="A networking rack in a row that is already liquid-cooled",
        summary=(
            "Eight switches in one factory-built rack, on the same coolant "
            "and the same kind of busbar as the GPU racks either side."
        ),
        narrative=[
            (
                "The GPU racks in this row have no fans to speak of and "
                "the hall has little air handling left. An air-cooled "
                "spine rack would be the one thing in the row that still "
                "needs a cold aisle. The alternative is a networking rack "
                "built like its neighbours: eight SN6600-LD, 819.2 Tb/s, "
                "taking 45.6 litres of coolant a minute and returning "
                "26.4 kW of heat to the same loop (twin's arithmetic on "
                "NVIDIA's per-switch figures)."
            ),
            (
                "The change for the network team is the order of work. "
                "The rack is plumbed, flooded and leak-checked before it "
                "is powered, and its uptime now includes the pumps. The "
                "DellIR7000 twin shows that commissioning for a compute "
                "rack and PhysicsCDU what the loop does on a warm day; "
                "this rack is one more branch of both."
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
        summary=(
            "The density CoreWeave reports for its Vera Rubin fabric: "
            "1.64 Pb/s of switching per rack."
        ),
        narrative=[
            (
                "CoreWeave has published that it deploys sixteen "
                "SN6600-LD in a standard 48U rack as the switching fabric "
                "for Vera Rubin NVL72 systems, 1.64 Pb/s per rack, and "
                "that against its air-cooled Spectrum-4 generation this "
                "doubles switching capacity per rack. Those are "
                "CoreWeave's figures. Sixteen air-cooled SN6600 would "
                "need 48U for the chassis alone."
            ),
            (
                "The loop scales with the count. By the twin's "
                "arithmetic sixteen switches need 91.2 litres a minute "
                "and hand back 52.8 kW at the published typical power, "
                "at the same pressure drop as one switch because the "
                "branches are parallel. CoreWeave describes a per-rack "
                "valve assembly watching flow, temperature, pressure and "
                "leaks; with twice the switches behind one loop, that "
                "instrumentation is carrying twice the network."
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
        summary=(
            "The same ASIC and ports with fans, where bringing liquid to "
            "the network row costs more than the space it saves."
        ),
        narrative=[
            (
                "Not every site has coolant where its switches are. An "
                "enterprise hall with liquid at a few GPU racks and the "
                "network in an ordinary air-cooled row would have to "
                "extend the loop, add manifolds and take on the "
                "flood-and-verify procedure for a rack that makes about "
                "26 kW. Here the air-cooled SN6600 is the honest choice: "
                "the same Spectrum-6, the same 128 ports, in a standard "
                "rack on AC power."
            ),
            (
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
