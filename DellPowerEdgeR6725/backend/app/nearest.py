"""The nearest orders Dell's tables allow on air (DCI-299).

When an order's cell reads Require DLC, Not supported or No matrix row, the
next question is what the smallest change is that gives an air-cooled server.
This module answers it with a search over ``matrix.py`` and nothing else:
every candidate is one ``verdict()`` lookup, and no candidate is computed from
physics.

The ranking is lexicographic, on purpose. There is no exchange rate between a
core and a degree, so none is invented; the criteria are compared in order:

1. fewest things changed (processor, chassis, room class);
2. cores (more cores sorts first, fewer last);
3. drive bays lost;
4. degrees the inlet ceiling falls below the order's class maximum;
5. fan tier (Standard, then HPR Silver, then HPR Platinum).

Ties keep the manual's column order, then the store's processor order.

What the ranking does not know: how fast a processor is, what anything costs,
and whether a drive from one chassis fits another. Cores are a count, not a
speed. A move to a chassis with a different drive type is flagged
(``drive_type_changed``) and not ranked on it, because the tables do not say
what the buyer's drives are worth.

Pure: no I/O, no clock, no randomness (AST-checked in ``tests/test_nearest.py``).
"""

from __future__ import annotations

from .engine import _cell_model
from .leveling import L
from .matrix import (
    AIR,
    AIR_RESTRICTED,
    ASHRAE_BY_ID,
    ASHRAE_IDS,
    CHASSIS,
    CHASSIS_BY_ID,
    CHASSIS_IDS,
    CPU_BY_MODEL,
    CPUS,
    FAN_TIERS,
    Verdict,
    verdict,
)
from .models import Move, NearestResponse

CHANGE_KINDS = ("cpu", "chassis", "class")
#: The room is usually not the buyer's to change, so the class is kept unless
#: the caller says otherwise.
DEFAULT_KEEP = frozenset({"class"})
DEFAULT_LIMIT = 5

#: The drive type of each chassis, read off the manual's own column names
#: (``matrix.CHASSIS`` labels). "none" is the no-backplane column.
DRIVE_TYPE = {
    "8x25-a": "2.5-inch",
    "8x25-b": "2.5-inch",
    "8xe3s": "E3.S",
    "no-bp": "none",
    "16xe3s": "E3.S",
    "4x35": "3.5-inch",
    "10x25": "2.5-inch",
    "20xe3s": "E3.S",
}

_ON_AIR = (AIR, AIR_RESTRICTED)


def on_air(v: Verdict) -> bool:
    return v.kind in _ON_AIR


def at_full_class(v: Verdict) -> bool:
    """On air with the inlet allowed up to the class's own maximum."""
    return on_air(v) and v.max_inlet_c == ASHRAE_BY_ID[v.ashrae].max_c


def _changes(cpu: str, chassis: str, ashrae: str, v: Verdict) -> list[str]:
    differs = {"cpu": v.cpu != cpu, "chassis": v.chassis != chassis, "class": v.ashrae != ashrae}
    return [k for k in CHANGE_KINDS if differs[k]]


def _cost(cpu: str, chassis: str, ashrae: str, v: Verdict) -> tuple[int, ...]:
    """The lexicographic cost of moving from the order to ``v``'s order."""
    part, box = CPU_BY_MODEL[cpu], CHASSIS_BY_ID[chassis]
    return (
        len(_changes(cpu, chassis, ashrae, v)),
        part.cores - CPU_BY_MODEL[v.cpu].cores,
        max(0, box.drives - CHASSIS_BY_ID[v.chassis].drives),
        max(0, ASHRAE_BY_ID[ashrae].max_c - int(v.max_inlet_c or 0)),
        FAN_TIERS.index(v.fan),
        CHASSIS_IDS.index(v.chassis),
        [c.model for c in CPUS].index(v.cpu),
        ASHRAE_IDS.index(v.ashrae),
    )


def _fan_words(v: Verdict) -> str:
    cap = "max " if v.kind == AIR_RESTRICTED else ""
    return f"{v.fan} fan, {cap}{v.max_inlet_c} °C"


def _note(v: Verdict) -> str:
    """One sentence naming the table the move's cell was read from."""
    box = CHASSIS_BY_ID[v.chassis]
    if v.ashrae == "A2":
        return f"Table 37, EPYC {v.cpu} in {box.label}: {_fan_words(v)}."
    return (
        f"{box.air_table}, {v.ashrae} column, EPYC {v.cpu} in {box.label}: "
        f"{_fan_words(v)}; the fan is the stronger of that table's and Table 37's."
    )


def _move(cpu: str, chassis: str, ashrae: str, v: Verdict) -> Move:
    part, box = CPU_BY_MODEL[v.cpu], CHASSIS_BY_ID[v.chassis]
    return Move(
        cpu_model=part.model,
        cpu_cores=part.cores,
        cpu_tdp_watts=part.tdp_watts,
        chassis_id=box.id,
        chassis_label=box.label,
        drive_bays=box.drives,
        ashrae=v.ashrae,
        cell=_cell_model(v, with_conflict=True),
        cores_delta=part.cores - CPU_BY_MODEL[cpu].cores,
        bays_delta=box.drives - CHASSIS_BY_ID[chassis].drives,
        inlet_cap_c=int(v.max_inlet_c or 0),
        changes=_changes(cpu, chassis, ashrae, v),
        drive_type_changed=DRIVE_TYPE[box.id] != DRIVE_TYPE[chassis],
        note=_note(v),
    )


def _candidates(
    cpu: str, chassis: str, ashrae: str, keep: frozenset[str], full_class: bool
) -> list[Verdict]:
    """Every other order the tables allow on air, cheapest first."""
    wanted = at_full_class if full_class else on_air
    found = []
    for part in CPUS:
        for box in CHASSIS:
            for klass in ASHRAE_IDS:
                v = verdict(part.model, box.id, klass)
                changed = _changes(cpu, chassis, ashrae, v)
                if not changed or not wanted(v) or keep.intersection(changed):
                    continue
                found.append(v)
    return sorted(found, key=lambda v: _cost(cpu, chassis, ashrae, v))


def nearest(
    cpu: str,
    chassis: str,
    ashrae: str,
    *,
    limit: int = DEFAULT_LIMIT,
    keep: frozenset[str] = DEFAULT_KEEP,
    full_class: bool = False,
    include_current: bool = False,
) -> list[Move]:
    """The nearest air orders to one order, cheapest first, at most ``limit``.

    ``keep`` names what must not change ("cpu", "chassis", "class").
    ``full_class`` keeps only cells whose inlet ceiling is the class maximum.
    An order that already has what was asked for returns nothing, unless
    ``include_current`` is set: then it comes first, with no changes, followed
    by its neighbours. ``KeyError`` for an id the tables do not name, and
    ``ValueError`` for a ``keep`` entry that is not one of the three.
    """
    unknown = set(keep) - set(CHANGE_KINDS)
    if unknown:
        raise ValueError(f"keep takes {CHANGE_KINDS}, not {sorted(unknown)}")
    own = verdict(cpu, chassis, ashrae)
    satisfied = at_full_class(own) if full_class else on_air(own)
    if satisfied and not include_current:
        return []
    moves = [_move(cpu, chassis, ashrae, own)] if satisfied else []
    moves += [_move(cpu, chassis, ashrae, v) for v in _candidates(cpu, chassis, ashrae, keep, full_class)]
    return moves[: max(0, limit)]


def best_by_change(
    cpu: str, chassis: str, ashrae: str, *, keep: frozenset[str] = DEFAULT_KEEP, full_class: bool = False
) -> list[Move]:
    """The cheapest move for each set of things changed (processor only,
    chassis only, both, ...), in the same order as ``nearest``. Empty when the
    order already has what was asked for."""
    own = verdict(cpu, chassis, ashrae)
    if at_full_class(own) if full_class else on_air(own):
        return []
    seen: set[tuple[str, ...]] = set()
    best = []
    for v in _candidates(cpu, chassis, ashrae, frozenset(keep), full_class):
        kinds = tuple(_changes(cpu, chassis, ashrae, v))
        if kinds not in seen:
            seen.add(kinds)
            best.append(_move(cpu, chassis, ashrae, v))
    return best


EXPLAIN_TITLE = L(
    novice="Why a processor with more cores can be the one that fits",
    plain="Why a processor with more cores can fit where a smaller one does not",
    standard="Why the bigger processor fits",
    technical="Why a higher core count can clear the matrix",
    expert="Matrix rows are keyed on TDP group, not cores",
)

EXPLAIN = L(
    novice=(
        "Dell's table does not look at how many cores a processor has. A core is "
        "one of the working units inside a processor, and more of them usually "
        "means more work done at once. The table looks at something else: how "
        "much heat the processor gives off, in watts. It sorts the processors "
        "into groups by that heat, and every processor in a group gets the same "
        "row of answers. So a processor with more cores and less heat can be "
        "allowed on air in a server where one with fewer cores and more heat "
        "needs liquid. This list only says what the table allows. It does not "
        "say which processor is faster, and it knows nothing about prices."
    ),
    plain=(
        "Dell's table groups processors by the heat they give off (their TDP, in "
        "watts), not by their core count. Every processor in a group gets the "
        "same row of answers. That is why a processor with more cores but fewer "
        "watts can stay on air in a chassis where a hotter one with fewer cores "
        "needs liquid. The list only repeats what the table allows. It does not "
        "tell you which processor is faster or what either costs."
    ),
    standard=(
        "Table 37's rows are groups by TDP and cTDP range, not by core count. "
        "The 160-core EPYC 9845 is a 390 W part in group E (320 to 400 W); the "
        "128-core 9755 is a 500 W part in group G (450 to 500 W). The list says "
        "what the table allows and nothing about the two parts' speed or price."
    ),
    technical=(
        "Table 37 keys each row on a CPU group defined by TDP and cTDP range, so "
        "core count never enters the lookup: the 390 W EPYC 9845 (160 cores) "
        "reads group E's row and the 500 W 9755 (128 cores) reads group G's. "
        "The ranking is over table cells only; it carries no performance or "
        "price data."
    ),
    expert=(
        "T37 rows = TDP/cTDP groups. 9845: 390 W, group E; 9755: 500 W, group G. "
        "Cores are not an input. No perf or price in the ranking."
    ),
)

RANKING = L(
    novice=(
        "How the list is sorted: first the orders that change the fewest things. "
        "Among those, the ones that keep the most cores, then the ones that keep "
        "the most drive bays, then the ones that let the room be warmest, then "
        "the ones with the plainest fan. Each rule is only used to break a tie "
        "in the rule before it."
    ),
    plain=(
        "Sorted by fewest changes first, then by cores kept, then by drive bays "
        "kept, then by how warm the room may be, then by fan type. A later rule "
        "only breaks ties in the earlier ones."
    ),
    standard=(
        "Ranked by fewest changes, then cores, then drive bays lost, then "
        "degrees of inlet lost, then fan tier. Each criterion only breaks ties "
        "in the one before; no core is traded against a degree."
    ),
    technical=(
        "Lexicographic order: number of changes, cores (more first), bays lost, "
        "inlet ceiling below the class maximum, fan tier; ties in Table 37's "
        "column order. No weights, so no exchange rate between criteria."
    ),
    expert="Lexicographic: changes, cores, bays lost, inlet lost, fan tier. Unweighted.",
)


def build_nearest(
    cpu: str, chassis: str, ashrae: str, *, keep: frozenset[str] = DEFAULT_KEEP, limit: int = DEFAULT_LIMIT
) -> NearestResponse:
    """What ``/api/nearest`` serves for one order."""
    own = verdict(cpu, chassis, ashrae)
    return NearestResponse(
        cpu=cpu,
        chassis=chassis,
        ashrae=ashrae,
        verdict=_cell_model(own),
        class_max_inlet_c=ASHRAE_BY_ID[ashrae].max_c,
        keep=[k for k in CHANGE_KINDS if k in keep],
        moves=nearest(cpu, chassis, ashrae, keep=keep, limit=limit),
        full_class=best_by_change(cpu, chassis, ashrae, keep=keep, full_class=True),
        ranking=RANKING,
        explain_title=EXPLAIN_TITLE,
        explain=EXPLAIN,
    )
