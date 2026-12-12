"""How close each of the rack's limits is, and by how much (DCI-204).

``cores_supported`` in the engine takes the least of three limits and the
trace reports only the minimum. This module reports all three, the point at
which each would bind, and a fourth row for the air path, which the engine
routes heat into and never limits. Pure, like the engine, and built from the
engine's own functions; it changes nothing the trace reports.

Margins are capacity over the demand of every slot filled, minus one. The
node budget and coolant properties are this twin's estimates and the margins
inherit them; only the shelf rating is Dell's. A processor rating is not a
full-load draw, so a socket figure here means "if the processors draw this".
"""

from __future__ import annotations

from .anatomy import CORES_PER_NODE, NODES_PER_RACK, SOCKETS_PER_NODE
from .engine import (
    COOLANT_CP_J_PER_KG_K,
    COOLANT_DENSITY_KG_PER_L,
    DESIGN_FLOW_LPM,
    MAX_COOLANT_RISE_C,
    NODE_FULL_CPU_WATTS,
    NODE_FULL_WATTS,
    SHELF_WATTS,
    SHELVES_INSTALLED,
    coolant_capacity_watts,
    coolant_rise_c,
    usable_shelf_watts,
)
from .leveling import L
from .models import MarginResponse, MarginRow, ShelfLossRow, SourceLink

#: A node's draw that is not processor heat: memory, I/O and standby.
NODE_OTHER_WATTS = NODE_FULL_WATTS - NODE_FULL_CPU_WATTS
#: The twin's full-load figure per processor.
DEFAULT_SOCKET_W = NODE_FULL_CPU_WATTS // SOCKETS_PER_NODE
#: The sweep the panel tabulates: the twin's figure, the reported 600 W
#: default rating the map cites, and two steps beyond it.
SWEEP_SOCKET_W = (550, 600, 650, 700)

#: Dell's enclosed rear-door heat exchanger, "up to" this much air capacity a
#: rack, as ITPro reported Dell saying it (19 May 2025). Dell has not said the
#: M9825 rack ships with that door, so the figure limits nothing here.
REAR_DOOR_WATTS = 80_000
REAR_DOOR_SOURCE = SourceLink(
    label=(
        "ITPro, 19 May 2025, reporting Dell: the enclosed rear-door heat exchanger "
        "(eRDHx) offers up to 80 kW of air cooling capacity per rack (read through "
        "a summary)"
    ),
    url="https://www.itpro.com/uk/infrastructure/dell-technologies-wants-to-cut-infrastructure-costs-heres-how-it-plans-to-do-it",
)


def _margin(capacity: int, demand: int) -> float:
    return round((capacity / demand - 1) * 100, 1)


def _litre_watts() -> float:
    """Watts one litre a minute carries across the allowed rise."""
    return COOLANT_DENSITY_KG_PER_L / 60.0 * COOLANT_CP_J_PER_KG_K * MAX_COOLANT_RISE_C


def flow_for_all_slots_lpm(socket_w: int) -> float:
    return round(NODES_PER_RACK * SOCKETS_PER_NODE * socket_w / _litre_watts(), 1)


def socket_watts_where_coolant_binds(flow_lpm: int) -> float:
    """Processor watts a socket above which the flow cannot cover every slot."""
    return round(coolant_capacity_watts(flow_lpm) / (NODES_PER_RACK * SOCKETS_PER_NODE), 1)


def socket_watts_where_power_binds(shelves_on: int) -> float:
    per_node = usable_shelf_watts(shelves_on) / NODES_PER_RACK
    return round(max(per_node - NODE_OTHER_WATTS, 0) / SOCKETS_PER_NODE, 1)


def limit_rows(
    socket_w: int = DEFAULT_SOCKET_W,
    flow_lpm: int = DESIGN_FLOW_LPM,
    shelves_on: int = SHELVES_INSTALLED,
) -> MarginResponse:
    """Every limit at one setting, with the binding one marked."""
    node_cpu = SOCKETS_PER_NODE * socket_w
    node_w = node_cpu + NODE_OTHER_WATTS
    usable = usable_shelf_watts(shelves_on)
    coolant = coolant_capacity_watts(flow_lpm)
    by_power = usable // node_w
    by_coolant = coolant // node_cpu
    nodes = min(NODES_PER_RACK, by_power, by_coolant)
    # Slots bind unless watts or coolant cover fewer nodes than there are.
    if nodes == NODES_PER_RACK:
        binding = "slots"
    else:
        binding = "coolant" if by_coolant <= by_power else "power"
    air_demand = NODES_PER_RACK * NODE_OTHER_WATTS
    rows = [
        MarginRow(
            id="slots", label="Slots", nodes=NODES_PER_RACK,
            binding=binding == "slots",
        ),
        MarginRow(
            id="power", label="Power shelves", nodes=by_power,
            capacity_watts=usable, demand_watts=NODES_PER_RACK * node_w,
            margin_percent=_margin(usable, NODES_PER_RACK * node_w),
            binds_above_socket_watts=socket_watts_where_power_binds(shelves_on),
            binding=binding == "power",
        ),
        MarginRow(
            id="coolant", label="Coolant", nodes=by_coolant,
            capacity_watts=coolant, demand_watts=NODES_PER_RACK * node_cpu,
            margin_percent=_margin(coolant, NODES_PER_RACK * node_cpu),
            binds_above_socket_watts=socket_watts_where_coolant_binds(flow_lpm),
            binds_below_flow_lpm=flow_for_all_slots_lpm(socket_w),
            binding=binding == "coolant",
        ),
        MarginRow(
            id="air", label="Air, at a rear door", nodes=REAR_DOOR_WATTS // NODE_OTHER_WATTS,
            capacity_watts=REAR_DOOR_WATTS, demand_watts=air_demand,
            margin_percent=_margin(REAR_DOOR_WATTS, air_demand),
            counted=False, source=REAR_DOOR_SOURCE,
        ),
    ]
    return MarginResponse(
        socket_watts=socket_w,
        flow_lpm=flow_lpm,
        shelves_on=shelves_on,
        rows=rows,
        binding=binding,
        cores_supported=nodes * CORES_PER_NODE,
        coolant_rise_c=coolant_rise_c(NODES_PER_RACK * node_cpu, flow_lpm),
        max_coolant_rise_c=MAX_COOLANT_RISE_C,
    )


def socket_sweep(flow_lpm: int = DESIGN_FLOW_LPM) -> list[MarginResponse]:
    return [limit_rows(w, flow_lpm) for w in SWEEP_SOCKET_W]


def shelf_loss_rows(socket_w: int = DEFAULT_SOCKET_W) -> list[ShelfLossRow]:
    """Five, four and three shelves on, under both ways of counting the
    reserve: still held back (the engine's rule), or spent on the failure."""
    node_w = SOCKETS_PER_NODE * socket_w + NODE_OTHER_WATTS
    out = []
    for on in (SHELVES_INSTALLED, SHELVES_INSTALLED - 1, SHELVES_INSTALLED - 2):
        held = min(NODES_PER_RACK, usable_shelf_watts(on) // node_w)
        spent = min(NODES_PER_RACK, on * SHELF_WATTS // node_w)
        out.append(ShelfLossRow(
            shelves_on=on,
            nodes_reserve_held=held,
            cores_reserve_held=held * CORES_PER_NODE,
            nodes_reserve_spent=spent,
            cores_reserve_spent=spent * CORES_PER_NODE,
        ))
    return out


NOTES = [
    L(
        standard=(
            "A margin is how much more a limit could carry than every slot needs. "
            "The shelf rating is Dell's; the node's watts, the coolant flow and its "
            "allowed rise are this twin's estimates, and the margins inherit them. "
            "A processor's rating is not what it draws, so a socket figure here "
            "means: if the processors draw this much."
        ),
        novice=(
            "Each bar answers one question: if every slot were full and busy, how "
            "much room would be left? Only the size of one power shelf comes from "
            "Dell. How much each computer draws and how fast the cooling liquid "
            "flows are estimates made for this simulation, so read the room left "
            "as an estimate too."
        ),
        expert="Margin = capacity / 72-node demand - 1. Shelf rating Dell; node budget and loop estimated.",
    ),
    L(
        standard=(
            "The air row does not limit anything the twin counts. Its figure is "
            "Dell's enclosed rear-door heat exchanger, up to 80 kW a rack as ITPro "
            "reported it; Dell has not said that an M9825 rack carries that door."
        ),
        novice=(
            "The last bar is about the heat left in the air, which a special back "
            "door on the rack can soak up. The door's size is a figure Dell gave "
            "for its best door, as a news site reported it. Nobody has said this "
            "rack comes with that door, so the simulation does not count it."
        ),
        expert="Air row uncounted: eRDHx up to 80 kW (ITPro, reporting Dell); fitment unpublished.",
    ),
    L(
        standard=(
            "The engine keeps one shelf in reserve even after a shelf has failed, "
            "so its rule strands cores on the first failure. Spending the reserve "
            "on the failure, which is what a spare is for, keeps every node up "
            "until a second shelf is lost. Both readings are shown."
        ),
        novice=(
            "The rack keeps one power shelf as a spare. When a shelf breaks, you "
            "can use the spare and carry on, or insist on still keeping one spare "
            "and switch some computers off. The table shows both choices."
        ),
        expert="Shelf loss shown both ways: N+1 re-held (engine rule) or reserve spent.",
    ),
]
