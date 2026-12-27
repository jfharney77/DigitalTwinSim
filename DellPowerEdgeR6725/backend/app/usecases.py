"""Three orders an R6725 is considered for, as data.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``).
All three are representative scenarios, not Dell customer accounts. Every
verdict and every outcome figure is read from the engine for the order the
use case names (``tests/test_catalog.py`` re-derives them), so a use case
cannot promise a cooling answer the tables do not give.
"""

from __future__ import annotations

from .engine import build_order, simulate
from .leveling import L
from .models import Order, OrderRequest, Stat, UseCase, UseCaseItem

#: use case id -> the order it describes (cpu, chassis, ashrae).
ORDERS: dict[str, tuple[str, str, str]] = {
    "core-dense-liquid": ("9755", "10x25", "A2"),
    "fast-cores-cool-room": ("9575F", "10x25", "A2"),
    "warm-room-small-cores": ("9115", "no-bp", "A3"),
}


def _outcomes(order: Order, trace) -> list[Stat]:
    last = trace[-1]
    v = order.verdict
    cooling = (
        "Require DLC (Dell's matrix)"
        if order.dlc_required
        else f"{v.fan} fan, inlet up to {v.max_inlet_c} °C (Dell's tables)"
    )
    return [
        Stat(label="Cooling verdict", value=cooling),
        Stat(label="Processor heat", value=f"{last.cpu_watts:,} W at TDP"),
        Stat(label="Heat to liquid", value=f"{last.heat_to_liquid_watts:,} W"),
        Stat(label="Heat to air", value=f"{last.heat_to_air_watts:,} W (illustrative beyond the processors)"),
        Stat(label="Air speed at the 1U face", value=f"{last.face_velocity_ms} m/s (illustrative sizing)"),
        Stat(label="Memory", value=f"{order.dimm_slots} x {order.dimm_gb} GB = {order.memory_gb:,} GB"),
    ]


def _request(case_id: str) -> OrderRequest:
    cpu, chassis, ashrae = ORDERS[case_id]
    return OrderRequest(cpu=cpu, chassis=chassis, ashrae=ashrae)


def _case(case_id: str) -> tuple[Order, list[Stat]]:
    order = build_order(*ORDERS[case_id])
    return order, _outcomes(order, simulate(*ORDERS[case_id]))


_LIQUID, _LIQUID_OUT = _case("core-dense-liquid")
_FAST, _FAST_OUT = _case("fast-cores-cool-room")
_WARM, _WARM_OUT = _case("warm-room-small-cores")

USE_CASES: list[UseCase] = [
    UseCase(
        id="core-dense-liquid",
        title="As many cores per rack unit as the product allows",
        summary=(
            "A virtualization estate wants 256 cores in every rack unit, and the "
            "site already has a liquid loop at the rack."
        ),
        narrative=[
            L(
                novice=(
                    "The team wants to pack as much computing as it can into each "
                    "slot of the rack, so it picks the 128-core EPYC 9755 and puts "
                    "two in every server. Each one gives off 500 watts when busy. "
                    "For this server with ten small drives at the front, Dell's "
                    "table does not name a fan for that processor. It says "
                    "Require DLC: the processors must be cooled by liquid."
                ),
                standard=(
                    "Two 128-core EPYC 9755 processors per 1U, 500 W each. In the "
                    "10 x 2.5-inch chassis Dell's thermal restriction matrix "
                    "reads Require DLC for this processor, so the order carries "
                    "two DLC modules and the rack must supply coolant."
                ),
                expert="2x EPYC 9755 (500 W) in the 10 x 2.5-inch chassis: Table 37 reads Require DLC.",
            ),
            L(
                novice=(
                    f"So the decision to buy the biggest processor was also a "
                    f"decision about the building: the rack needs pipes with "
                    f"cooling liquid in them. In return the fans have much less to "
                    f"do. In the twin's model {_LIQUID_OUT[2].value} of heat leaves "
                    f"in the liquid and the fans carry what is left. A team with no "
                    f"liquid at the rack has two honest options: a different drive "
                    f"layout in which Dell allows this processor on air in a cooler "
                    f"room, or a cooler processor."
                ),
                standard=(
                    f"The processor pick is a facility decision. With the loop in "
                    f"place the model sends {_LIQUID_OUT[2].value} to liquid and "
                    f"leaves the fans the rest. Without one, the alternatives are a "
                    f"chassis column where the matrix supports this processor on "
                    f"air at 30 °C with the HPR Platinum fan, or a lower bin."
                ),
                expert=(
                    f"{_LIQUID_OUT[2].value} to liquid in the model. No loop: a "
                    f"30 °C HPR Platinum column, or a lower bin."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="processors", option_id="bin-500w", qty=2,
                        rationale="128 cores each; the bin that decides everything below."),
            UseCaseItem(category_id="thermal-configuration", option_id="dlc-module", qty=2,
                        rationale="Not a preference: the matrix requires it for this processor in this chassis."),
            UseCaseItem(category_id="chassis", option_id="chassis-10x25", qty=1,
                        rationale="Ten SAS/SATA bays for boot and local data."),
            UseCaseItem(category_id="ashrae-class", option_id="ashrae-a2", qty=1,
                        rationale="An ordinary data hall; the air left in the box still has to meet it."),
            UseCaseItem(category_id="memory", option_id="rdimm-64gb", qty=24,
                        rationale="Every channel populated, air-cooled as on every build."),
            UseCaseItem(category_id="power-supplies", option_id="psu-1500", qty=2,
                        rationale=f"The model's peak fits one supply of the pair ({_LIQUID.psu_mode})."),
        ],
        outcomes=_LIQUID_OUT,
        order=_request("core-dense-liquid"),
    ),
    UseCase(
        id="fast-cores-cool-room",
        title="Fast cores on air, paid for by the room",
        summary=(
            "A database licensed per core wants the 64-core high-frequency part "
            "and has no liquid at the rack."
        ),
        narrative=[
            L(
                novice=(
                    "Some software is paid for by the core, so the team wants "
                    "fewer, faster cores: the EPYC 9575F, 64 cores at 400 watts. "
                    "There is no liquid at the rack. Dell's table allows this "
                    "processor on air in this chassis, with the stronger HPR "
                    "Silver fan, but it carries a mark: the air going into the "
                    "server must be no warmer than 30 °C. The normal limit for "
                    "this class of room is 35 °C."
                ),
                standard=(
                    "Two EPYC 9575F (64 cores, 400 W) in the 10 x 2.5-inch "
                    "chassis. The matrix supports them on air with the HPR Silver "
                    "fan and the 30 °C mark, five degrees under class A2."
                ),
                expert="2x EPYC 9575F (400 W): HPR Silver fan, inlet max 30 °C in the 10 x 2.5-inch chassis.",
            ),
            L(
                novice=(
                    f"So this order stays on air, and the cost moves to the room: "
                    f"it has to be kept five degrees cooler for as long as these "
                    f"servers are in it, which costs energy every hour. In the "
                    f"twin's model the fans must push air through the thin front "
                    f"of the server at {_FAST_OUT[4].value.split(' ')[0]} metres a "
                    f"second to carry {_FAST_OUT[3].value.split(' (')[0]} away."
                ),
                standard=(
                    f"Air holds, and the room pays: five degrees of inlet "
                    f"headroom are gone for the life of the server. The model "
                    f"puts {_FAST_OUT[3].value.split(' (')[0]} in air at "
                    f"{_FAST_OUT[4].value.split(' ')[0]} m/s through the 1U face."
                ),
                expert=(
                    f"{_FAST_OUT[3].value.split(' (')[0]} to air, "
                    f"{_FAST_OUT[4].value.split(' ')[0]} m/s at the face (model); "
                    f"inlet capped at 30 °C."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="processors", option_id="bin-320-400w", qty=2,
                        rationale="64 fast cores each keeps the per-core license count down."),
            UseCaseItem(category_id="thermal-configuration", option_id="heat-sink", qty=2,
                        rationale="The matrix supports this bin on air in this chassis."),
            UseCaseItem(category_id="fans", option_id="fan-hpr-silver", qty=4,
                        rationale="The fan type the matrix names for this cell."),
            UseCaseItem(category_id="chassis", option_id="chassis-10x25", qty=1,
                        rationale="Ten SAS/SATA bays for the database's local volumes."),
            UseCaseItem(category_id="ashrae-class", option_id="ashrae-a2", qty=1,
                        rationale="Ordered as A2, operated at 30 °C or below because of the mark."),
            UseCaseItem(category_id="memory", option_id="rdimm-64gb", qty=24,
                        rationale="Every channel populated."),
        ],
        outcomes=_FAST_OUT,
        order=_request("fast-cores-cool-room"),
    ),
    UseCase(
        id="warm-room-small-cores",
        title="A warm room, and the processors it leaves you",
        summary=(
            "A branch site with a room that reaches 40 °C needs a small "
            "two-socket server with network storage."
        ),
        narrative=[
            L(
                novice=(
                    "This server is going into a small room without proper "
                    "cooling, where the air can reach 40 °C. That is ASHRAE class "
                    "A3. Warm air carries heat away poorly, so Dell's table for "
                    "this class sets a limit on the processors. In the version of "
                    "the server with no drive bays the limit is 240 watts, and the "
                    "team picks the 16-core EPYC 9115 at 125 watts, well inside "
                    "it."
                ),
                standard=(
                    "ASHRAE A3, 40 °C, in the no-backplane chassis. Dell's air "
                    "table supports processors up to 240 W there; the order uses "
                    "two EPYC 9115 at 125 W with the HPR Silver fan."
                ),
                expert="A3, no backplane: limit 240 W, 2x EPYC 9115 (125 W), HPR Silver fan.",
            ),
            L(
                novice=(
                    f"The warm room takes more than processors away. The same "
                    f"table rules out memory modules of 64 GB or more, graphics "
                    f"cards, and plug-in cards that use more than 25 watts, and it "
                    f"requires both power supplies. So this server has "
                    f"{_WARM.memory_gb:,} GB of memory, made of {_WARM.dimm_gb} GB "
                    f"modules. The choice of room wrote most of the parts list."
                ),
                standard=(
                    f"The class has conditions: no RDIMM of 64 GB or more, no GPU, "
                    f"no card over 25 W, two supplies required. Memory is "
                    f"{_WARM.dimm_slots} x {_WARM.dimm_gb} GB, {_WARM.memory_gb:,} "
                    f"GB. Here the room, not the processor, picked the rest of "
                    f"the order."
                ),
                expert=(
                    f"A3 conditions: DIMMs under 64 GB ({_WARM.memory_gb:,} GB "
                    f"total), no GPU, cards up to 25 W, 2 PSUs."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="processors", option_id="bin-125w", qty=2,
                        rationale="Inside the 240 W limit the A3 table sets for this chassis."),
            UseCaseItem(category_id="thermal-configuration", option_id="heat-sink", qty=2,
                        rationale="Air only; no liquid at a branch site."),
            UseCaseItem(category_id="fans", option_id="fan-hpr-silver", qty=4,
                        rationale="The A3 table says the HPR Silver fan is needed."),
            UseCaseItem(category_id="chassis", option_id="chassis-no-bp", qty=1,
                        rationale="No local drives; storage is on the network."),
            UseCaseItem(category_id="ashrae-class", option_id="ashrae-a3", qty=1,
                        rationale="The room reaches 40 °C."),
            UseCaseItem(category_id="memory", option_id="rdimm-32gb", qty=24,
                        rationale="The largest module the class allows."),
            UseCaseItem(category_id="power-supplies", option_id="psu-800", qty=2,
                        rationale="Two supplies are a condition of the class."),
        ],
        outcomes=_WARM_OUT,
        order=_request("warm-room-small-cores"),
    ),
]
