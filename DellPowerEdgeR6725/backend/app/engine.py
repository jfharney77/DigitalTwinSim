"""Pure cooling engine for the Dell PowerEdge R6725.

``simulate(cpu, chassis, ashrae)`` returns the deterministic trace of one
order: two processors are picked, Dell's thermal restriction matrix answers
with a fan type or with the words "Require DLC", the room's ASHRAE class is
applied, and then, if the order can be built, the box powers on, ramps to
full load and settles. Same purity rule as every other twin in this repo: no
FastAPI, no IO, no timers, no randomness. The frontend owns the playback
clock, and each ``CoolingState`` is plain data the renderer consumes.

The one idea is that **the processor you pick is also the cooling you pick**.
The verdict is never computed from physics here: it is a lookup in
``matrix.py``, which transcribes Dell's tables. What the engine computes is
the consequence, and it is one line of arithmetic:

    heat_to_liquid + heat_to_air == system_watts          (every step)
    V = Q_air / (rho * c_p * dT)                           (air needed)
    v = V / A                                              (through the face)

with ``A`` the 1U face from Dell's chassis drawing and the same ``V`` through
a face twice as tall for comparison. That comparison is the mechanism behind
the matrix, not a reproduction of it: nothing here predicts which cell reads
"Require DLC".

Sourced (see matrix.py, anatomy.py, sources.json): every verdict, the
processor list and TDPs, the chassis list, the ASHRAE ranges, the 24 slots at
one DIMM per channel, the chassis width and height, the fan-in-standby note.
Illustrative: the watts of everything that is not a processor, the load
fractions, the 20 K air temperature rise, the power-supply pick, the timings.
The twin's reading, not Dell's: that a DLC module takes all of its
processor's heat (real cold plates take most, and Dell publishes no capture
figure for this server).
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit import air

from .leveling import L
from .matrix import (
    AIR,
    AIR_RESTRICTED,
    ASHRAE_BY_ID,
    CHASSIS_BY_ID,
    CHASSIS_IDS,
    CPU_BY_MODEL,
    DEFAULT_ASHRAE,
    DEFAULT_CHASSIS,
    DEFAULT_CPU,
    DERATE_ABOVE_M,
    DERATE_M_PER_C,
    DLC_REQUIRED,
    NOT_LISTED,
    NOT_SUPPORTED,
    RESTRICTED_INLET_C,
    all_verdicts,
    cell,
    class_limit,
    conditions,
    verdict,
)
from .models import AirModel, CoolingState, Order, TableConflict, VerdictCell

# --- Published figures (Dell R6725 Installation and Service Manual, A06) ---
SOCKETS = 2
CHANNELS_PER_SOCKET = 12
DIMM_SLOTS = SOCKETS * CHANNELS_PER_SOCKET   # "24, 288-pin, One DIMM Per Channel"
DIMMS_PER_CHANNEL = 1
#: RDIMM capacities in Table 15, in GB.
DIMM_SIZES_GB = (16, 32, 64, 96, 128, 256)
#: Table 12: chassis width Xb and height Y, in metres.
CHASSIS_WIDTH_M = 0.434
CHASSIS_HEIGHT_M = 0.0428
FACE_AREA_M2 = CHASSIS_WIDTH_M * CHASSIS_HEIGHT_M          # 0.01858 m^2
#: The comparison face: the same width, twice the height. Not a measurement
#: of any 2U product; it is "what height buys", by definition a factor of two.
FACE_AREA_TWO_U_M2 = 2 * FACE_AREA_M2
#: The AC ratings Dell's UK store listed on 2026-12-05, in watts. The manual
#: also lists an 1800 W unit it marks as not available at launch.
STORE_PSU_WATTS = (800, 1100, 1500)

# --- Physical constants ----------------------------------------------------
RHO_AIR = air.CONSTANT_DENSITY  # 1.2 kg/m^3, dry air near 20 C at sea level
CP_AIR = 1005.0    # J/(kg K), specific heat of air at constant pressure

# --- Illustrative figures (nothing below is Dell's) ------------------------
AIR_RISE_K = 20.0           # inlet-to-exhaust rise the airflow is sized for
DIMM_GB_A2 = 64             # the build's module size where the class allows it
DIMM_GB_HOT_CLASS = 32      # A3 and A4 forbid RDIMMs of 64 GB or more
DIMM_WATTS = 6              # one RDIMM under load
DRIVE_WATTS = {             # one drive under load, by chassis
    "8x25-a": 12, "8x25-b": 12, "8xe3s": 14, "no-bp": 0,
    "16xe3s": 14, "4x35": 9, "10x25": 8, "20xe3s": 14,
}
OTHER_WATTS = 120           # fans, board, cards and conversion loss, host on
STANDBY_WATTS = 30          # iDRAC and slow fans on the standby rail
#: Share of full draw at idle, at the ramp step, and at full load.
CPU_LOAD = (0.2, 0.6, 1.0)
REST_LOAD = (0.5, 0.8, 1.0)
#: The twin's reading: a DLC module takes all of its processor's heat.
COLD_PLATE_CAPTURE = 1.0

_CPUS = ["cpu1", "cpu2"]
_COOLERS = ["cooler-cpu1", "cooler-cpu2"]
_DIMMS = ["dimms-cpu1", "dimms-cpu2"]
_TUBES = ["coolant-tubes"]


class Draw(NamedTuple):
    """Electrical draw by consumer, in watts. All of it becomes heat."""

    cpu: int
    memory: int
    drives: int
    other: int

    @property
    def system(self) -> int:
        return self.cpu + self.memory + self.drives + self.other


def dimm_gb_for(ashrae: str) -> int:
    """The module size the build uses: 64 GB, or 32 GB where the class's air
    table rules out RDIMMs of 64 GB and above."""
    return DIMM_GB_A2 if ashrae == "A2" else DIMM_GB_HOT_CLASS


def memory_gb(dimm_gb: int) -> int:
    """Capacity is slots times module size: one DIMM per channel, 24 channels."""
    return DIMM_SLOTS * DIMMS_PER_CHANNEL * dimm_gb


def full_draw(cpu: str, chassis: str) -> Draw:
    """Full-load draw. Processor watts are Dell's TDP; the rest is illustrative."""
    return Draw(
        cpu=SOCKETS * CPU_BY_MODEL[cpu].tdp_watts,
        memory=DIMM_SLOTS * DIMM_WATTS,
        drives=CHASSIS_BY_ID[chassis].drives * DRIVE_WATTS[chassis],
        other=OTHER_WATTS,
    )


def draw_at(full: Draw, level: int) -> Draw:
    """Draw at load level 0 (idle), 1 (ramp) or 2 (full)."""
    return Draw(
        cpu=round(full.cpu * CPU_LOAD[level]),
        memory=round(full.memory * REST_LOAD[level]),
        drives=round(full.drives * REST_LOAD[level]),
        other=full.other,
    )


def split(draw: Draw, liquid: bool) -> tuple[int, int]:
    """(to liquid, to air). With DLC modules the processors' heat goes to the
    cold plates; everything else, and everything in an air build, goes to air.
    The two always sum to the draw."""
    to_liquid = round(draw.cpu * COLD_PLATE_CAPTURE) if liquid else 0
    return to_liquid, draw.system - to_liquid


def air_density(air_model: AirModel, inlet_c: float) -> float:
    """kg/m^3: the constant every served trace uses, or (DCI-320, opt-in) dry
    air at sea level and ``inlet_c``, the ideal gas in ``twinkit.air``."""
    return air.density(0.0, inlet_c) if air_model == "ideal-gas" else RHO_AIR


def airflow_m3s(
    air_watts: float, rise_k: float = AIR_RISE_K, rho: float = RHO_AIR
) -> float:
    """Volume of air per second that carries ``air_watts`` away while warming
    by ``rise_k``: V = Q / (rho * c_p * dT)."""
    return air_watts / (rho * CP_AIR * rise_k)


def face_velocity_ms(
    air_watts: float, area_m2: float = FACE_AREA_M2, rho: float = RHO_AIR
) -> float:
    """Mean speed of that air through a face of ``area_m2``. The whole face
    is used; drives, bezels and connectors block part of a real one, so real
    speeds through the open area are higher."""
    return airflow_m3s(air_watts, rho=rho) / area_m2


def pick_psu(peak_watts: int) -> tuple[int, str]:
    """The smallest store-listed rating one supply of the pair can carry the
    peak with, as a redundant 1+1 pair; failing that, the largest rating with
    both supplies sharing the load (2+0), which the store also sells."""
    for rating in STORE_PSU_WATTS:
        if peak_watts <= rating:
            return rating, "1+1"
    return STORE_PSU_WATTS[-1], "2+0"


def _cell_model(v, with_conflict: bool = False) -> VerdictCell:
    return VerdictCell(
        chassis_id=v.chassis, ashrae=v.ashrae, kind=v.kind, fan=v.fan, max_inlet_c=v.max_inlet_c,
        conflict=_conflict_model(v) if with_conflict else None,
    )


def _reading_words(r) -> tuple[str, str]:
    """One table's answer: (in the table's terms, spelled out)."""
    if r.kind == DLC_REQUIRED:
        return "Require DLC", "liquid cooling is required (Require DLC, Direct Liquid Cooling)"
    if r.kind == NOT_SUPPORTED:
        return "not supported on air", "this processor is not supported with air cooling"
    return (
        f"air, room at most {r.max_inlet_c} °C",
        f"air cooling is allowed, with the room at {r.max_inlet_c} °C or cooler",
    )


def _conflict_model(v) -> TableConflict | None:
    c = v.conflict
    if c is None:
        return None
    first, first_plain = _reading_words(c.matrix)
    other, other_plain = _reading_words(c.air)
    table = c.air.table
    return TableConflict(
        matrix_table=c.matrix.table,
        matrix_kind=c.matrix.kind,
        matrix_max_inlet_c=c.matrix.max_inlet_c,
        air_table=table,
        air_kind=c.air.kind,
        air_max_inlet_c=c.air.max_inlet_c,
        note=L(
            standard=f"Dell's Table 37 says: {first}. Dell's {table} says: {other}. "
            "The twin follows Table 37. Ask Dell before ordering.",
            novice=f"Dell's manual gives two different answers here. Table 37, its grid of "
            f"processors against drive chassis, says {first_plain}. {table}, the table for "
            f"cooling this chassis with air, says {other_plain}. The twin goes by Table 37. "
            f"Ask Dell which is right before you order.",
            expert=f"T37: {first}; {table}: {other}. Twin follows T37; confirm with Dell.",
        ),
    )


def _reason(cpu: str, chassis: str, ashrae: str) -> str:
    part, box = CPU_BY_MODEL[cpu], CHASSIS_BY_ID[chassis]
    v = verdict(cpu, chassis, ashrae)
    where = f"EPYC {part.model} in the {box.label} chassis"
    if v.kind == NOT_LISTED:
        return f"Table 37 has no row for the EPYC {part.model}."
    if ashrae == "A2":
        if v.kind == DLC_REQUIRED:
            return f"Table 37: {where} reads Require DLC."
        if v.kind == AIR_RESTRICTED:
            return f"Table 37: {where} reads {v.fan} fan with the 30 °C mark."
        return f"Table 37: {where} reads {v.fan} fan, supported at 35 °C."
    limit = class_limit(chassis, ashrae)
    if limit is None:
        return f"Air table for the {box.label} chassis: the {ashrae} column reads Not supported."
    if v.refused:
        return (
            f"Air table for the {box.label} chassis, {ashrae} column: a processor over "
            f"{limit} W is not supported, and this one is {part.tdp_watts} W."
        )
    return (
        f"Air table for the {box.label} chassis, {ashrae} column: processors up to "
        f"{limit} W are supported, and this one is {part.tdp_watts} W."
    )


def build_order(
    cpu: str = DEFAULT_CPU, chassis: str = DEFAULT_CHASSIS, ashrae: str = DEFAULT_ASHRAE
) -> Order:
    """The order and Dell's verdict on it. ``KeyError`` for an unknown id."""
    part, box, klass = CPU_BY_MODEL[cpu], CHASSIS_BY_ID[chassis], ASHRAE_BY_ID[ashrae]
    v = verdict(cpu, chassis, ashrae)
    dimm = dimm_gb_for(ashrae)
    psu, mode = (0, "") if v.refused else pick_psu(full_draw(cpu, chassis).system)
    return Order(
        cpu_model=part.model,
        cpu_cores=part.cores,
        cpu_tdp_watts=part.tdp_watts,
        cpu_group=part.group,
        chassis_id=box.id,
        chassis_label=box.label,
        drive_bays=box.drives,
        ashrae=klass.id,
        class_max_inlet_c=klass.max_c,
        verdict=_cell_model(v),
        dlc_required=v.dlc_required,
        refused=v.refused,
        reason=_reason(cpu, chassis, ashrae),
        conditions=[] if v.refused else list(conditions(ashrae)),
        dimm_slots=DIMM_SLOTS,
        dimm_gb=dimm,
        memory_gb=memory_gb(dimm),
        psu_watts=psu,
        psu_mode=mode,
        alternatives=[_cell_model(a, with_conflict=True) for a in all_verdicts(cpu)],
        conflict=_conflict_model(v),
    )


def _state(
    step: int, draw: Draw, liquid: bool, plates: int, rho: float = RHO_AIR, **kw
) -> CoolingState:
    """Build a state, deriving the split and the airflow from the draw so no
    step can state them independently."""
    to_liquid, to_air = split(draw, liquid)
    return CoolingState(
        step=step,
        cpu_watts=draw.cpu,
        memory_watts=draw.memory,
        drives_watts=draw.drives,
        other_watts=draw.other,
        system_watts=draw.system,
        heat_to_liquid_watts=to_liquid,
        heat_to_air_watts=to_air,
        cpu_to_liquid_watts=to_liquid,
        cpu_to_air_watts=draw.cpu - to_liquid,
        cold_plates=plates,
        airflow_m3h=round(airflow_m3s(to_air, rho=rho) * 3600, 1),
        face_velocity_ms=round(face_velocity_ms(to_air, rho=rho), 2),
        face_velocity_two_u_ms=round(face_velocity_ms(to_air, FACE_AREA_TWO_U_M2, rho), 2),
        all_air_velocity_ms=round(face_velocity_ms(draw.system, rho=rho), 2),
        **kw,
    )


_OFF = Draw(0, 0, 0, 0)


def _w(n: int) -> str:
    return f"{n:,}"


# --- The three configurator steps ------------------------------------------


def _pick_step(o: Order) -> CoolingState:
    m, cores, tdp, both = o.cpu_model, o.cpu_cores, o.cpu_tdp_watts, SOCKETS * o.cpu_tdp_watts
    return _state(
        0, _OFF, False, 0,
        phase="pick-cpu",
        label=f"Two EPYC {m} processors picked: {tdp} W each",
        description=L(
            novice=(
                f"Someone is ordering a server on Dell's website. The server is the "
                f"PowerEdge R6725, a flat box 42.8 millimetres tall that slides into a "
                f"data center rack, and this one is being built with the "
                f"{o.chassis_label} drive layout. The first big choice is the "
                f"processors, the parts that do the computing. Two AMD EPYC {m} "
                f"processors are picked. Each has {cores} cores and is rated at "
                f"{tdp} watts. That rating, called thermal design power or TDP, is "
                f"the heat the processor gives off when it works flat out, so the "
                f"two together make {_w(both)} watts of heat inside a very thin box. "
                f"Dell offers processors for this server from 125 to 500 watts. "
                f"Nothing has been built yet, so every counter reads zero. The next "
                f"choice on the order looks like a separate one, but it is not: the "
                f"processor that was just picked decides how the box has to be "
                f"cooled."
            ),
            standard=(
                f"An order for a PowerEdge R6725 is open on Dell's configurator, in "
                f"the {o.chassis_label} chassis. Two AMD EPYC {m} processors go in: "
                f"{cores} cores and a thermal design power (TDP) of {tdp} W each, so "
                f"{_w(both)} W of processor heat at full load in a chassis 42.8 mm "
                f"tall. Dell lists processors for this server from 125 W to 500 W. "
                f"Nothing is built and every watt counter reads zero. The next line "
                f"of the order is not a free choice: Dell's thermal restriction "
                f"matrix answers it from this pick."
            ),
            expert=(
                f"Order open: 2x EPYC {m} ({cores}C, {tdp} W TDP), {o.chassis_label} "
                f"chassis. {_w(both)} W of package heat in 1U. Counters zero."
            ),
        ),
        active_regions=list(_CPUS),
        elapsed_seconds=0,
    )


def _matrix_step(o: Order) -> CoolingState:
    m, tdp, ch = o.cpu_model, o.cpu_tdp_watts, o.chassis_label
    code = cell(o.cpu_model, o.chassis_id)
    first = verdict(o.cpu_model, o.chassis_id, "A2")   # Table 37 is the A2 reading
    air_columns = sum(1 for c in CHASSIS_IDS if cell(o.cpu_model, c) not in ("", "D"))
    lit = _CPUS + _COOLERS + ["fans"]
    plates = 0
    if first.kind == NOT_LISTED:
        label = "Dell's matrix has no row for this processor"
        text = L(
            novice=(
                f"Dell's manual has a table that says how each processor has to be "
                f"cooled in each version of this server. Dell's UK shop sells the "
                f"EPYC {m} for this server, but that table (in revision A06 of the "
                f"manual) has no line for it. Every answer this twin gives is copied "
                f"from that table. With no line to copy, the twin has no answer, and "
                f"it does not invent one by looking at similar processors."
            ),
            standard=(
                f"Dell's UK store lists the EPYC {m} ({tdp} W) for this server, but "
                f"the thermal restriction matrix in the manual (Rev. A06) has no row "
                f"for it. The twin's verdicts are transcriptions of that matrix, so "
                f"it has none to give here and does not make one up from the "
                f"neighbouring rows."
            ),
            expert=f"EPYC {m} ({tdp} W): on the UK store, no row in Table 37 (A06). No verdict given.",
        )
    elif first.kind == DLC_REQUIRED:
        plates = SOCKETS
        lit = lit + _TUBES
        label = "Dell's matrix: this processor in this chassis requires liquid"
        text = L(
            novice=(
                f"Dell's manual has a table with a line for every processor and a "
                f"column for every drive layout. Find the EPYC {m} and the {ch} "
                f"chassis, and the box where they meet says Require DLC. DLC means "
                f"direct liquid cooling. On most servers a block of metal fins "
                f"called a heat sink sits on each processor, and fans blow air "
                f"through it. Here the table says that is not allowed for this "
                f"processor in this chassis. So the order changes by itself: the two "
                f"heat sinks come off and two DLC modules go on. A DLC module is a "
                f"metal plate that sits on the processor with liquid running through "
                f"it, with two tubes that lead out of the back of the server and a "
                f"sensor that watches for leaks. The fans stay, because the memory, "
                f"the drives and the cards are still cooled by air. Nobody chose "
                f"liquid as a separate option. Choosing this {tdp} watt processor "
                f"chose it. The same table lets this processor run on air in "
                f"{air_columns} of its eight chassis columns."
            ),
            standard=(
                f"Dell's thermal restriction matrix has a row for every processor "
                f"and a column for every drive chassis. The cell for the EPYC {m} in "
                f"the {ch} chassis reads Require DLC: direct liquid cooling. So the "
                f"order changes. The two heat sinks come off the list and two DLC "
                f"modules go on: a cold plate on each processor, coolant tubes "
                f"routed to the rear of the chassis, and a leak sensor cabled to the "
                f"board. The fans stay, because the memory, drives and cards are "
                f"still cooled by air. The {tdp} W processor picked the coolant. The "
                f"same matrix lets this processor run on air in {air_columns} of its "
                f"eight chassis columns, so the answer belongs to the processor and "
                f"the chassis together."
            ),
            expert=(
                f"Table 37, EPYC {m} x {ch}: Require DLC. 2 DLC modules replace the "
                f"heat sinks; fans stay for the rest. Air is allowed in "
                f"{air_columns} of 8 chassis columns."
            ),
        )
    else:
        restricted = first.kind == AIR_RESTRICTED
        label = (
            f"Dell's matrix: air with the {first.fan} fan, inlet capped at {RESTRICTED_INLET_C} °C"
            if restricted
            else f"Dell's matrix: air, with the {first.fan} fan"
        )
        mark_n = (
            f"with a mark that means the air going in must be no warmer than "
            f"{RESTRICTED_INLET_C} °C, five degrees cooler than this class of room "
            f"normally allows"
            if restricted
            else "with no mark, which means the air going in can be as warm as 35 °C"
        )
        mark_s = (
            f"with the manual's two-asterisk mark: supported on air only up to a "
            f"{RESTRICTED_INLET_C} °C inlet, five degrees under the 35 °C of ASHRAE "
            f"class A2"
            if restricted
            else "with no mark: supported on air up to the 35 °C of ASHRAE class A2"
        )
        sink_s = (
            f"Dell's UK configurator selects a heat sink it labels for processors of "
            f"240 W or less, and this one is {tdp} W."
            if tdp <= 240
            else (
                f"Dell's UK configurator shows one heat sink, labelled for processors "
                f"of 240 W or less, and the manual lists a single T-type heat sink "
                f"that supports all TDPs. The two do not agree on what a {tdp} W "
                f"part gets, and the twin does not guess."
            )
        )
        text = L(
            novice=(
                f"Dell's manual has a table with a line for every processor and a "
                f"column for every drive layout. Find the EPYC {m} and the {ch} "
                f"chassis, and the box where they meet names a fan: the {first.fan} "
                f"fan, {mark_n}. So this order stays on air. A block of metal fins "
                f"called a heat sink sits on each processor, and the fans blow air "
                f"from the front of the server through the fins and out of the back. "
                f"No liquid is needed and none is fitted. The table has three fan "
                f"types, Standard, HPR Silver and HPR Platinum, and the hotter the "
                f"processor the stronger the fan it asks for. This processor is "
                f"{tdp} watts."
            ),
            standard=(
                f"Dell's thermal restriction matrix has a row for every processor "
                f"and a column for every drive chassis. The cell for the EPYC {m} in "
                f"the {ch} chassis reads {first.fan} fan, {mark_s}. Each processor "
                f"gets a heat sink and no liquid is fitted. The matrix names three "
                f"fan types (Standard, HPR Silver, HPR Platinum) and asks for a "
                f"stronger one as the processor's watts rise. {sink_s}"
            ),
            expert=(
                f"Table 37, EPYC {m} x {ch}: {first.fan} fan, "
                f"{'max 30' if restricted else '35'} °C. Heat sinks, no DLC. Cell {code}."
            ),
        )
    return _state(
        1, _OFF, False, plates,
        phase="thermal-config",
        label=label,
        description=text,
        active_regions=lit,
        elapsed_seconds=60,
        cycle_cost=3,
    )


def _class_step(o: Order) -> CoolingState:
    m, tdp, ch, cls = o.cpu_model, o.cpu_tdp_watts, o.chassis_label, o.ashrae
    klass = ASHRAE_BY_ID[cls]
    limit = class_limit(o.chassis_id, cls)
    plates = SOCKETS if cell(o.cpu_model, o.chassis_id) == "D" else 0
    mem = f"{o.dimm_slots} slots, one per memory channel, each with a {o.dimm_gb} GB module: {_w(o.memory_gb)} GB"
    rng = (
        f"{klass.min_c} to {klass.max_c} °C at or below {DERATE_ABOVE_M} m, less 1 °C for "
        f"every {DERATE_M_PER_C} m above that"
    )
    if o.verdict.kind == NOT_LISTED:
        label = "No verdict, so no build"
        text = L(
            novice=(
                f"The order also names the kind of room the server will live in, "
                f"here ASHRAE class {cls}, which allows air up to {klass.max_c} °C. "
                f"But without a line in Dell's table for the EPYC {m} there is "
                f"nothing to check the room against: no fan type and no temperature "
                f"limit. The twin stops here and does not switch the server on. To "
                f"know how this processor must be cooled, ask Dell or look for a "
                f"newer revision of the manual."
            ),
            standard=(
                f"The order names ASHRAE class {cls} ({klass.max_c} °C). With no "
                f"matrix row for the EPYC {m} there is no fan type or inlet limit to "
                f"hold the class against, so the twin stops here and powers nothing "
                f"on. A later revision of the manual, or Dell, would settle it."
            ),
            expert=f"Class {cls}, no matrix row for EPYC {m}: no verdict, trace ends.",
        )
        lit = ["fans", "drives"]
    elif o.refused and limit is None:
        label = f"Refused: this chassis is not supported at {cls}"
        text = L(
            novice=(
                f"The order names the kind of room the server will live in. ASHRAE "
                f"class {cls} is a hot one: the air going into the server can reach "
                f"{klass.max_c} °C. Dell's table for the {ch} chassis says Not "
                f"supported in that column, for every part, whatever processor is "
                f"picked. So the order is refused. The twin does not build the "
                f"server and nothing is switched on."
            ),
            standard=(
                f"The order names ASHRAE class {cls}: continuous operation from "
                f"{rng}. Dell's air table for the {ch} chassis reads Not supported "
                f"in the {cls} column for every row. The order is refused as "
                f"picked, and the twin powers nothing on."
            ),
            expert=f"Class {cls} x {ch}: column reads Not supported. Refused; trace ends.",
        )
        lit = ["fans", "drives"]
    elif o.refused:
        label = f"Refused: over {limit} W is not supported at {cls} in this chassis"
        text = L(
            novice=(
                f"The order names the kind of room the server will live in. ASHRAE "
                f"class {cls} is a hot one: the air going into the server can reach "
                f"{klass.max_c} °C. Hot air cools badly, so Dell's table for the "
                f"{ch} chassis sets a limit for this class: a processor of more than "
                f"{limit} watts is not supported. The EPYC {m} is {tdp} watts. The "
                f"order is refused, the same way Dell's own configurator would turn "
                f"it down, and nothing is switched on. Dell's air tables do not say "
                f"whether a liquid-cooled build could run in this class, so the twin "
                f"does not claim it could."
            ),
            standard=(
                f"The order names ASHRAE class {cls}: continuous operation from "
                f"{rng}. Dell's air table for the {ch} chassis says a processor "
                f"over {limit} W is not supported at {cls}, and the EPYC {m} is "
                f"{tdp} W. The order is refused as picked and the twin powers "
                f"nothing on. The tables are air restrictions; what was read does "
                f"not say whether a DLC build may run at {cls}, so the twin does "
                f"not claim it."
            ),
            expert=f"Class {cls} x {ch}: CPU > {limit} W not supported; EPYC {m} is {tdp} W. Refused.",
        )
        lit = ["fans", "drives"] + _CPUS
    elif cls != "A2":
        label = f"ASHRAE {cls}: accepted at {klass.max_c} °C, with conditions"
        listed = " ".join(o.conditions)
        text = L(
            novice=(
                f"The order names the kind of room the server will live in. ASHRAE "
                f"class {cls} is a hot one: the air going into the server can reach "
                f"{klass.max_c} °C. Dell's table for the {ch} chassis allows "
                f"processors of up to {limit} watts in this class, and the EPYC {m} "
                f"is {tdp} watts, so the order is accepted. Hot air comes at a "
                f"price, though, and the same table lists what the class takes "
                f"away. {listed} That is why the memory on this order is made of "
                f"{o.dimm_gb} GB modules: {mem}."
            ),
            standard=(
                f"The order names ASHRAE class {cls}: continuous operation from "
                f"{rng}. Dell's air table for the {ch} chassis supports processors "
                f"up to {limit} W at {cls}, and the EPYC {m} is {tdp} W, so the "
                f"order stands with the {o.verdict.fan} fan. The class has "
                f"conditions. {listed} Memory on this order: {mem}."
            ),
            expert=(
                f"Class {cls} x {ch}: limit {limit} W, EPYC {m} at {tdp} W accepted, "
                f"{o.verdict.fan} fan, {o.dimm_gb} GB DIMMs ({_w(o.memory_gb)} GB). "
                f"Conditions apply."
            ),
        )
        lit = ["fans", "drives"] + _DIMMS
    elif o.dlc_required:
        label = "ASHRAE A2 chosen: the air left in the box must still meet it"
        text = L(
            novice=(
                f"The order names the kind of room the server will live in. ASHRAE "
                f"class A2 is the ordinary data center class: Dell allows the air "
                f"going into the server to be anywhere from {klass.min_c} to "
                f"{klass.max_c} °C, a little less high up a mountain. With liquid on "
                f"the processors, their heat no longer depends on that air. "
                f"Everything else in the box still does: the memory, the drives, "
                f"the cards and the power supplies. Dell's tables about air "
                f"temperature are written for air-cooled builds. What was read does "
                f"not give a temperature range for the liquid itself, so the twin "
                f"states none. Memory on this order: {mem}."
            ),
            standard=(
                f"The order names ASHRAE class A2: continuous operation from {rng}. "
                f"With DLC modules fitted the processors' heat no longer depends on "
                f"the room's air; the memory, drives, cards and supplies still do. "
                f"Dell's air tables are written for air-cooled builds, and what was "
                f"read gives no inlet or coolant range for the DLC build, so the "
                f"twin states none. Memory on this order: {mem}."
            ),
            expert=(
                f"Class A2 ({klass.min_c} to {klass.max_c} °C). DLC build: no "
                f"published inlet or coolant range read. {o.dimm_slots} x "
                f"{o.dimm_gb} GB = {_w(o.memory_gb)} GB."
            ),
        )
        lit = ["fans", "drives"] + _DIMMS
    else:
        cap = o.verdict.max_inlet_c
        restricted = o.verdict.kind == AIR_RESTRICTED
        label = (
            f"ASHRAE A2 allows 35 °C; this build is held to {cap} °C"
            if restricted
            else f"ASHRAE A2: inlet air up to {cap} °C"
        )
        held_n = (
            f"This build does not get the whole range. The mark in Dell's table "
            f"holds it to {cap} °C, so the room has to be kept five degrees cooler "
            f"than the class allows for as long as this server is in it."
            if restricted
            else f"The table put no mark on this build, so it may use the whole range, up to {cap} °C."
        )
        held_s = (
            f"The matrix cell for the EPYC {m} carries the {cap} °C mark, so this build may not use "
            f"the top five degrees of the class: the room, not the server, pays "
            f"for the processor."
            if restricted
            else f"The matrix cell for the EPYC {m} carries no mark, so the order stands at the full {cap} °C."
        )
        text = L(
            novice=(
                f"The order names the kind of room the server will live in. ASHRAE "
                f"class A2 is the ordinary data center class: Dell allows the air "
                f"going into the server to be anywhere from {klass.min_c} to "
                f"{klass.max_c} °C, a little less high up a mountain. {held_n} "
                f"Memory on this order: {mem}."
            ),
            standard=(
                f"The order names ASHRAE class A2: continuous operation from {rng}. "
                f"{held_s} Memory on this order: {mem}."
            ),
            expert=(
                f"Class A2, inlet limit {cap} °C for EPYC {m} in this chassis. "
                f"{o.dimm_slots} x {o.dimm_gb} GB = {_w(o.memory_gb)} GB."
            ),
        )
        lit = ["fans", "drives"] + _DIMMS
    return _state(
        2, _OFF, False, plates,
        phase="ambient-class",
        label=label,
        description=text,
        active_regions=lit,
        elapsed_seconds=120,
        cycle_cost=2,
    )


# --- The five steps in the rack ---------------------------------------------


def _air_line(s: CoolingState) -> str:
    return (
        f"{_w(s.heat_to_air_watts)} W in air needs about {s.airflow_m3h} m³/h at a "
        f"{AIR_RISE_K:.0f} K rise (illustrative): {s.face_velocity_ms} m/s through the "
        f"whole 1U face, {s.face_velocity_two_u_ms} m/s through a face twice as tall"
    )


def _run_steps(o: Order, rho: float = RHO_AIR) -> list[CoolingState]:
    liquid = o.dlc_required
    plates = SOCKETS if liquid else 0
    full = full_draw(o.cpu_model, o.chassis_id)
    idle, ramp = draw_at(full, 0), draw_at(full, 1)
    tubes = _TUBES if liquid else []
    platform = ["psus", "idrac", "fans"] + _CPUS + _COOLERS + _DIMMS + tubes + ["boss"]
    if o.drive_bays:
        platform = platform + ["drives"]
    busy = platform + ["ocp-nic"]
    m, tdp, both = o.cpu_model, o.cpu_tdp_watts, SOCKETS * o.cpu_tdp_watts
    psu = f"two {_w(o.psu_watts)} W supplies ({o.psu_mode}, illustrative pick)"

    def state(i: int, draw: Draw, **kw) -> CoolingState:
        return _state(i, draw, liquid, plates, rho, **kw)

    # Numbers first, so the prose can only quote what the arithmetic produced.
    n4 = state(4, idle, phase="power-on", label="", description="", active_regions=[], elapsed_seconds=0)
    n5 = state(5, ramp, phase="load", label="", description="", active_regions=[], elapsed_seconds=0)
    n6 = state(6, full, phase="load", label="", description="", active_regions=[], elapsed_seconds=0)

    standby = state(
        3, Draw(0, 0, 0, STANDBY_WATTS),
        phase="power-on",
        label="AC applied: iDRAC wakes and the fans turn slowly",
        description=L(
            novice=(
                f"The server has been built, shipped and slid into a rack, and its "
                f"two power cords go in. It has {psu}. Only a trickle of power flows "
                f"at first, enough to start one small computer inside the server "
                f"called iDRAC, which lets a person far away check on the machine "
                f"and switch it on. The fans are already turning slowly; Dell's "
                f"manual says they do even in standby. The processors are off. The "
                f"box draws about {STANDBY_WATTS} watts (an illustrative figure) and "
                f"all of that heat leaves in the air."
                + (
                    " At the back, two coolant tubes are joined to the rack's "
                    "liquid pipes: cool liquid will come in through one and warm "
                    "liquid will leave through the other."
                    if liquid
                    else ""
                )
            ),
            standard=(
                f"The server is racked and both cords go in: {psu}. The standby "
                f"rail comes up and iDRAC, the management controller on the DC-SCM "
                f"card, boots before the host. Dell's manual notes that the cooling "
                f"fans turn at low speed even in standby. The processors are off. "
                f"The draw is about {STANDBY_WATTS} W (illustrative), all leaving "
                f"in air."
                + (
                    " The two coolant tubes at the rear are coupled to the rack's "
                    "loop: cold coolant in through one, warm coolant out through "
                    "the other."
                    if liquid
                    else ""
                )
            ),
            expert=(
                f"Standby: iDRAC up, fans at low speed, host off, ~{STANDBY_WATTS} W to air. "
                f"PSUs {o.psu_watts} W {o.psu_mode}."
                + (" Coolant tubes coupled." if liquid else "")
            ),
        ),
        active_regions=["psus", "idrac", "fans"] + tubes,
        elapsed_seconds=300,
        cycle_cost=2,
    )

    host_on = n4.model_copy(update=dict(
        label="Host on and idle",
        description=L(
            novice=(
                f"The power button is pressed and the whole server wakes: both "
                f"processors, the {o.dimm_slots} memory modules, the drives and the "
                f"fans. It is not doing any work yet. Idle, the box draws about "
                f"{_w(n4.system_watts)} watts (illustrative), and every watt a "
                f"computer draws ends up as heat that has to be taken away. "
                + (
                    f"This is the first step where the heat goes two ways. The "
                    f"{_w(n4.heat_to_liquid_watts)} watts from the processors go into "
                    f"the liquid in the cold plates and leave through the tubes. The "
                    f"other {_w(n4.heat_to_air_watts)} watts leave in the air the "
                    f"fans push through the box."
                    if liquid
                    else f"On this build all {_w(n4.heat_to_air_watts)} watts leave in the "
                    f"air the fans push from the front of the box to the back."
                )
            ),
            standard=(
                f"The host powers on: both processors, {o.dimm_slots} DIMMs, the "
                f"drives and the fan wall. At idle the box draws about "
                f"{_w(n4.system_watts)} W (illustrative), and all of it is heat. "
                + (
                    f"The split appears: {_w(n4.heat_to_liquid_watts)} W from the "
                    f"processors into the cold plates, {_w(n4.heat_to_air_watts)} W "
                    f"into the air. The two always add up to the draw."
                    if liquid
                    else f"All {_w(n4.heat_to_air_watts)} W leave in air, front to rear."
                )
            ),
            expert=(
                f"Idle: {_w(n4.system_watts)} W. Liquid {_w(n4.heat_to_liquid_watts)} W, "
                f"air {_w(n4.heat_to_air_watts)} W."
            ),
        ),
        active_regions=platform,
        elapsed_seconds=480,
        cycle_cost=2,
    ))

    rising = n5.model_copy(update=dict(
        label=f"Load rising: processors at {round(100 * CPU_LOAD[1])}% of TDP",
        description=L(
            novice=(
                f"Work arrives over the network and the processors start to climb "
                f"towards their rated power. They are now at "
                f"{round(100 * CPU_LOAD[1])} percent of it, {_w(n5.cpu_watts)} watts "
                f"between them, and the whole box draws {_w(n5.system_watts)} watts. "
                + (
                    f"The liquid takes the processors' {_w(n5.heat_to_liquid_watts)} "
                    f"watts. The air is left with {_w(n5.heat_to_air_watts)} watts, "
                    f"which has hardly moved, because the parts that are heating up "
                    f"are the ones with liquid on them."
                    if liquid
                    else f"All of it has to leave in air, so the fans speed up. "
                    f"{_air_line(n5)}."
                )
            ),
            standard=(
                f"Load arrives and package power ramps: {_w(n5.cpu_watts)} W in the "
                f"two processors ({round(100 * CPU_LOAD[1])}% of TDP), "
                f"{_w(n5.system_watts)} W in the box. "
                + (
                    f"Liquid carries {_w(n5.heat_to_liquid_watts)} W and air "
                    f"{_w(n5.heat_to_air_watts)} W. The air's share barely moves "
                    f"with load, because the load is in the processors."
                    if liquid
                    else f"All of it leaves in air. {_air_line(n5)}."
                )
            ),
            expert=(
                f"Ramp: CPU {_w(n5.cpu_watts)} W, system {_w(n5.system_watts)} W. "
                f"Liquid {_w(n5.heat_to_liquid_watts)} W, air {_w(n5.heat_to_air_watts)} W, "
                f"{n5.face_velocity_ms} m/s at the 1U face."
            ),
        ),
        active_regions=busy,
        elapsed_seconds=600,
        cycle_cost=2,
    ))

    flat_out = n6.model_copy(update=dict(
        label=f"Full load: {_w(both)} W in the two processors",
        description=L(
            novice=(
                f"Both processors are now working flat out at their rated {tdp} "
                f"watts each, {_w(both)} watts together. With the memory, the "
                f"drives, the fans and the rest, the box draws "
                f"{_w(n6.system_watts)} watts. "
                + (
                    f"The cold plates take the processors' {_w(n6.heat_to_liquid_watts)} "
                    f"watts away in liquid. The fans only have to deal with "
                    f"{_w(n6.heat_to_air_watts)} watts. {_air_line(n6)}. "
                    f"If every watt had to leave in air instead, the air would have "
                    f"to move through the thin front of this server at "
                    f"{n6.all_air_velocity_ms} metres a second. That is the job the "
                    f"liquid took over."
                    if liquid
                    else f"Every one of them leaves in air. {_air_line(n6)}. "
                    f"A server twice as tall moves the same air at half the speed, "
                    f"which is why the same processor is easier to cool in a taller "
                    f"box, and why a thin one runs out of air first."
                )
            ),
            standard=(
                f"Both processors at TDP: {_w(both)} W. With memory, drives, fans "
                f"and conversion loss (illustrative) the box draws "
                f"{_w(n6.system_watts)} W. "
                + (
                    f"The cold plates carry {_w(n6.heat_to_liquid_watts)} W and the "
                    f"fans are left with {_w(n6.heat_to_air_watts)} W. "
                    f"{_air_line(n6)}. On air alone the same box would "
                    f"need {n6.all_air_velocity_ms} m/s through the 1U face."
                    if liquid
                    else f"All of it leaves in air. {_air_line(n6)}. Height "
                    f"is the lever: the same watts through twice the face need half "
                    f"the speed."
                )
            ),
            expert=(
                f"TDP: CPU {_w(both)} W, system {_w(n6.system_watts)} W. Liquid "
                f"{_w(n6.heat_to_liquid_watts)} W, air {_w(n6.heat_to_air_watts)} W: "
                f"{n6.airflow_m3h} m³/h, {n6.face_velocity_ms} m/s (1U), "
                f"{n6.face_velocity_two_u_ms} m/s (2x). All-air: {n6.all_air_velocity_ms} m/s."
            ),
        ),
        active_regions=busy,
        elapsed_seconds=720,
        cycle_cost=3,
    ))

    share = round(100 * n6.heat_to_liquid_watts / n6.system_watts)
    cap = o.verdict.max_inlet_c
    steady = n6.model_copy(update=dict(
        step=7,
        phase="steady",
        label=(
            "Steady: the processors' heat leaves in liquid, the rest in air"
            if liquid
            else "Steady: every watt leaves in air through a 1U face"
        ),
        description=L(
            novice=(
                (
                    f"Some minutes later the temperatures have stopped changing. The "
                    f"server draws {_w(n6.system_watts)} watts and gives off exactly "
                    f"that much heat: {_w(n6.heat_to_liquid_watts)} watts in liquid, "
                    f"about {share} percent, and {_w(n6.heat_to_air_watts)} watts in "
                    f"air. Add the two and you get the draw, on this step and on "
                    f"every other. The liquid was not an extra. It came with the "
                    f"EPYC {m}, because Dell's table says this processor in this "
                    f"chassis needs it. The watts for everything except the "
                    f"processors are illustrative, and the twin treats the cold "
                    f"plates as taking all of the processors' heat, which real ones "
                    f"do not quite do."
                    if liquid
                    else f"Some minutes later the temperatures have stopped changing. "
                    f"The server draws {_w(n6.system_watts)} watts and gives off "
                    f"exactly that much heat, all of it in air, with the "
                    f"{o.verdict.fan} fan Dell's table asked for and air going in at "
                    f"no more than {cap} °C. No liquid was needed, and that too was "
                    f"decided by the processor: the EPYC {m} is {tdp} watts, and "
                    f"Dell's table says that much can be cooled by air in this "
                    f"chassis. The watts for everything except the processors are "
                    f"illustrative."
                )
            ),
            standard=(
                (
                    f"Steady state: {_w(n6.system_watts)} W in, "
                    f"{_w(n6.heat_to_liquid_watts)} W out in liquid ({share}%) and "
                    f"{_w(n6.heat_to_air_watts)} W out in air, summing to the draw as "
                    f"on every step. The cold plates came with the EPYC {m}: Dell's "
                    f"matrix requires them for this processor in this chassis. "
                    f"Non-processor watts are illustrative, and the all-of-the-"
                    f"processor's-heat capture is the twin's reading; Dell publishes "
                    f"no capture figure for this server."
                    if liquid
                    else f"Steady state: {_w(n6.system_watts)} W in and "
                    f"{_w(n6.heat_to_air_watts)} W out in air, with the "
                    f"{o.verdict.fan} fan and an inlet of at most {cap} °C. No "
                    f"liquid, and the processor decided that too: Dell's matrix "
                    f"supports the {tdp} W EPYC {m} on air in this chassis. "
                    f"Non-processor watts are illustrative."
                )
            ),
            expert=(
                f"Steady: {_w(n6.system_watts)} W = {_w(n6.heat_to_liquid_watts)} W liquid + "
                f"{_w(n6.heat_to_air_watts)} W air. EPYC {m}, "
                + ("DLC required." if liquid else f"{o.verdict.fan} fan, inlet max {cap} °C.")
            ),
        ),
        active_regions=busy,
        elapsed_seconds=1620,
        cycle_cost=5,
    ))
    return [standby, host_on, rising, flat_out, steady]


def simulate(
    cpu: str = DEFAULT_CPU, chassis: str = DEFAULT_CHASSIS, ashrae: str = DEFAULT_ASHRAE,
    air_model: AirModel = "constant",
) -> list[CoolingState]:
    """One order, from the processor pick to steady state, as pure data. A
    refused order ends at the step that refuses it. ``air_model="ideal-gas"``
    (DCI-320) sizes the airflow for air at the order's own class limit, the
    warmest inlet the class allows, in place of 1.2 kg/m^3."""
    order = build_order(cpu, chassis, ashrae)
    steps = [_pick_step(order), _matrix_step(order), _class_step(order)]
    if not order.refused:
        steps += _run_steps(order, air_density(air_model, order.class_max_inlet_c))
    return steps
