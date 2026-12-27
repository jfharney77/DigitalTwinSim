"""What a partly used rack draws, under three placements of the same work (TI-078).

A share of the rack is busy. The work is spread over every node, packed onto
as few nodes as will hold it with the rest left booted and idle, or packed
with the rest powered down to standby. Pure, like the engine, built from the
engine's own per-node budgets and heat ledger; it changes nothing the trace
reports.

Two assumptions carry the answer. A node's power is taken as a straight line
between booted-idle and full load, which real servers do not follow. And an
emptied sled is taken to be one that software can power off and on again: Dell
publishes iDRAC power scripts for PowerEdge servers, but nothing read for this
twin confirms them for the M9825. Every wattage is this twin's estimate.
"""

from __future__ import annotations

import math

from .anatomy import CORES_PER_NODE, NODES_PER_RACK
from .engine import (
    _FULL,
    _LINKED,
    DESIGN_FLOW_LPM,
    NODE_FULL_WATTS,
    coolant_rise_c,
    heat_ledger,
    simulate,
)
from .leveling import L
from .models import PackingResponse, PackingRow

RACK_FULL_WATTS = NODES_PER_RACK * NODE_FULL_WATTS


def restore_minutes() -> int:
    """Minutes from a sled in standby, with shelves and coolant already up, to
    its cores booted and on the network: the trace's own stamps, from the
    shelves energizing to the network links coming up."""
    at = {s.phase: s.elapsed_seconds for s in simulate()}
    return round((at["fabric"] - at["power"]) / 60)


def _between(share: float) -> dict[str, float]:
    """One node's budget by component, ``share`` of the way from idle to full."""
    return {k: _LINKED[k] + share * (_FULL[k] - _LINKED[k]) for k in _FULL}


def _row(
    row_id: str,
    label: str,
    groups: list[tuple[dict, int]],
    standby_nodes: int,
    off: int,
) -> PackingRow:
    """One placement: ``groups`` are (node budget, how many nodes run it).

    Liquid and total are rounded to whole watts and air is the difference, so
    the two exits sum to the load exactly."""
    ledgers = [heat_ledger(budget, n, 0) for budget, n in groups]
    standby_watts = heat_ledger({}, 0, standby_nodes)[0]
    it = round(sum(g[0] for g in ledgers) + standby_watts)
    liquid = round(sum(g[1] for g in ledgers))
    return PackingRow(
        id=row_id,
        label=label,
        nodes_on=NODES_PER_RACK - off,
        nodes_off=off,
        it_watts=it,
        liquid_watts=liquid,
        air_watts=it - liquid,
        percent_of_full=round(it / RACK_FULL_WATTS * 100, 1),
        coolant_rise_c=coolant_rise_c(liquid, DESIGN_FLOW_LPM),
        cores_ready=(NODES_PER_RACK - off) * CORES_PER_NODE,
        restore_minutes=restore_minutes() if off else 0,
    )


def packing(busy: float = 0.5) -> PackingResponse:
    """The three placements when ``busy`` (0 to 1) of the rack's work is running.

    Packing fills whole nodes and leaves at most one partly busy, so all three
    placements do the same amount of work."""
    # Rounded first, so that 36/72 of the rack is 36 nodes and not 37.
    nodes_of_work = round(busy * NODES_PER_RACK, 9)
    full = math.floor(nodes_of_work)
    awake = math.ceil(nodes_of_work)
    part = nodes_of_work - full
    working = [(_FULL, full)]
    if awake > full:
        working.append((_between(part), 1))
    rest = NODES_PER_RACK - awake
    rows = [
        _row("spread", "Spread over every node",
             [(_between(busy), NODES_PER_RACK)], NODES_PER_RACK, 0),
        _row("packed-idle", "Packed, the rest idle",
             working + [(_LINKED, rest)], NODES_PER_RACK, 0),
        # The engine's ledger counts standby on every node with a supply, on
        # or off, on top of the running budget.
        _row("packed-off", "Packed, the rest powered off",
             working, NODES_PER_RACK, rest),
    ]
    idle = _row("idle", "Booted and idle", [(_LINKED, NODES_PER_RACK)], NODES_PER_RACK, 0)
    return PackingResponse(
        busy=busy,
        rows=rows,
        full_watts=RACK_FULL_WATTS,
        idle_watts=idle.it_watts,
        idle_percent=idle.percent_of_full,
        saving_watts=rows[1].it_watts - rows[2].it_watts,
    )


NOTES = [
    L(
        standard=(
            "A booted node with nothing to do still draws a large part of its "
            "full load. Moving the same work onto fewer nodes therefore saves "
            "nothing in this model by itself: the saving comes only from "
            "powering the emptied sleds off. The watts are this twin's "
            "estimates, so read the shape of the answer and treat the "
            "kilowatts as illustrative."
        ),
        novice=(
            "A computer that is switched on but has no work still uses a lot "
            "of electricity, here close to half of what it uses when busy. So "
            "crowding the work onto a few computers does not help on its own: "
            "the others are still on and still drawing that power. The bill "
            "only goes down when the computers with no work are switched off. "
            "The numbers are estimates made for this simulation, so trust the "
            "pattern more than the exact figures."
        ),
        expert=(
            "Idle floor dominates; under a linear model packing is power-neutral "
            "until emptied sleds are off. Watts illustrative."
        ),
    ),
    L(
        standard=(
            "The model draws a straight line between idle and full load. A real "
            "server's power curve is not straight, and its processors have "
            "sleep states this twin leaves out, so spreading and packing will "
            "not come out equal on hardware."
        ),
        novice=(
            "This simulation assumes that a half-busy computer uses exactly "
            "half of the extra power. Real computers are not that tidy, so on "
            "real hardware spreading the work and crowding it together would "
            "give somewhat different numbers."
        ),
        expert=(
            "Linear idle-to-full assumed; real curves and C-states will "
            "separate spread from packed."
        ),
    ),
    L(
        standard=(
            "Powering a sled off means draining its jobs in the scheduler "
            "first, then waiting for it to boot and train its memory when it "
            "is wanted back; the time shown is the trace's own, from shelves on "
            "to network up. Dell publishes scripts that power PowerEdge servers "
            "off and on through iDRAC. Nothing read for this twin confirms that "
            "for the M9825, so it is an assumption here."
        ),
        novice=(
            "Before a computer is switched off, its work has to be moved away. "
            "When it is needed again it takes a while to start up and check its "
            "memory, so its processors are not there right away. Dell offers "
            "ways for software to switch its servers off and on from a "
            "distance. Nobody has confirmed that for this particular model, so "
            "the simulation assumes it."
        ),
        expert=(
            "Drain, then off via iDRAC (Redfish ComputerSystem.Reset; assumed "
            "for M9825). Restore = trace power-to-fabric."
        ),
    ),
]
