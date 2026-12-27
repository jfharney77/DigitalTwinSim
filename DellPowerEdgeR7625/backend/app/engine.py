"""Pure build engine for the Dell PowerEdge R7625.

``simulate(build)`` returns the deterministic trace of one order changing
eight times: the build as picked (by default Dell's own starting build, one
200 W EPYC 9124 in the 12 x 3.5-inch chassis with Riser Config 9), then two
double-wide GPUs tried on it, the second processor, the 24 x 2.5-inch
chassis, Riser Config 4, the GPUs again, an ASHRAE A3 room, and a 360 W
processor. Each step is judged by ``rules.verdict``, which only reads Dell's
rows. No FastAPI, no I/O, no timers, no randomness.

The one idea is that **the socket owns the slots**: with one processor the
riser can only be Config 9 (three slots, 32 lanes, all on processor 1) and
twelve of the 24 DIMM sockets are usable; the second processor unlocks the
other fifteen configurations and the other twelve channels. The counters are
arithmetic on Dell's rows (channels x 4800 MT/s x 8 bytes; lanes per slot
width), never a model of performance.
"""

from __future__ import annotations

from .leveling import L
from .models import Build, BuildRequest, BuildState, Counter, Finding
from .rules import (
    CHASSIS_BY_ID,
    CPU_BY_MODEL,
    DEFAULT_BUILD,
    GPU_LABEL,
    RISER_BY_NUMBER,
    RISER_CPU,
    RULES,
    blocked,
    check,
    configs_selectable,
    dimm_slots_usable,
    gpu_max,
    memory_bandwidth_gbps,
    processors_allowed,
    verdict,
    wired,
)
from .rules import Build as RuleBuild

#: The double-wide GPU the journey adds, and how many.
JOURNEY_GPU = ("dw", 2)
#: The chassis, riser and processor the journey moves to.
JOURNEY_CHASSIS = "24x25"
JOURNEY_RISER = 4
JOURNEY_CPU_UP = "9654"


def to_rules(req: BuildRequest) -> RuleBuild:
    if req.rear not in ("yes", "no"):
        raise KeyError(req.rear)
    return check(RuleBuild(req.sockets, req.cpu, req.chassis, req.riser, req.rear == "yes", req.gpu,
                           req.gpu_count, req.dimm_gb, req.psus, req.ashrae))


def build_model(b: RuleBuild = DEFAULT_BUILD) -> Build:
    cpu, cfg = CPU_BY_MODEL[b.cpu], RISER_BY_NUMBER[b.riser]
    found = verdict(b)
    blocks = [f for f in found if f.verdict == "blocks"]
    refused = bool(blocks)
    return Build(
        sockets=b.sockets, cpu=cpu.model, cpu_cores=cpu.cores, cpu_tdp_watts=cpu.tdp_watts,
        chassis=b.chassis, chassis_label=CHASSIS_BY_ID[b.chassis].label, riser=cfg.number,
        riser_label=cfg.risers, rear=b.rear, gpu=b.gpu, gpu_label=GPU_LABEL[b.gpu], gpu_count=b.gpu_count,
        dimm_gb=b.dimm_gb, psus=b.psus, ashrae=b.ashrae,
        headline=(f"Blocked by {len(blocks)} Dell row{'s' if len(blocks) != 1 else ''}" if refused
                  else f"Buildable: {sum(wired(b)[:2])} slots wired, {dimm_slots_usable(b)} DIMM slots usable"),
        refused=refused,
        reason=(" ".join(f.text for f in blocks) if refused
                else f"Every row allows it: {b.sockets} processor{'s' if b.sockets > 1 else ''}, Config {cfg.number}, {b.ashrae}."),
        findings=[
            Finding(rule=f.rule, verdict=f.verdict, text=f.text, source=RULES[f.rule].source,
                    quote=RULES[f.rule].quote, url=RULES[f.rule].url, verified=RULES[f.rule].verified)
            for f in found
        ],
    )


def _absent(b: RuleBuild) -> list[str]:
    """Regions wired only to an empty socket."""
    if b.sockets == 2:
        return []
    return ["cpu2", "dimms-cpu2"] + [r for r, cpus in RISER_CPU.items() if cpus == (2,)]


def _state(step: int, phase: str, b: RuleBuild, label: str, description: str, lit: list[str],
           cost: int = 2) -> BuildState:
    m = build_model(b)
    s1, s2, l1, l2 = wired(b)
    slots = dimm_slots_usable(b)
    blocks = sum(1 for f in m.findings if f.verdict == "blocks")
    a2, dw = gpu_max(b, "a2"), gpu_max(b, "dw")
    allowed = len(processors_allowed(b.ashrae))
    counters = [
        Counter(label="Dell rows blocking this build", value=str(blocks), hero=True),
        Counter(label="sockets filled", value=f"{b.sockets} of 2"),
        Counter(label="DIMM slots usable", value=f"{slots} of 24"),
        Counter(label="memory bandwidth (12 x 4800 MT/s x 8 B per socket)", value=f"{memory_bandwidth_gbps(b):.1f} GB/s"),
        Counter(label="slots wired to CPU 1 / CPU 2", value=f"{s1} / {s2}"),
        Counter(label="lanes wired to CPU 1 / CPU 2", value=f"{l1} / {l2}"),
        Counter(label="riser configs selectable", value=f"{len(configs_selectable(b.sockets))} of 16"),
        Counter(label="double-wide GPUs allowed", value=str(dw)),
        Counter(label="A2 GPUs allowed", value=str(a2)),
        Counter(label=f"store processors allowed in {b.ashrae}", value=f"{allowed} of 18"),
    ]
    return BuildState(
        step=step, phase=phase, label=label, description=description, active_regions=lit,
        absent_regions=_absent(b), elapsed_seconds=step * 60, build=m, sockets_filled=b.sockets,
        dimm_slots_usable=slots, memory_bandwidth_gbps=memory_bandwidth_gbps(b), memory_gb=slots * b.dimm_gb,
        slots_cpu1=s1, slots_cpu2=s2, lanes_cpu1=l1, lanes_cpu2=l2,
        configs_selectable=len(configs_selectable(b.sockets)), a2_gpus_allowed=a2, dw_gpus_allowed=dw,
        processors_allowed_in_room=allowed, blocking_rules=blocks, counters=counters, cycle_cost=cost,
    )


def _blocks_text(b: RuleBuild) -> str:
    texts = [f.text for f in verdict(b) if f.verdict == "blocks"]
    return " ".join(texts) if texts else "No row blocks it."


def _risers_lit(b: RuleBuild) -> list[str]:
    return [r for r, cpus in RISER_CPU.items() if any(c <= b.sockets for c in cpus)]


def simulate(b: RuleBuild = DEFAULT_BUILD) -> list[BuildState]:
    cpu, cfg = CPU_BY_MODEL[b.cpu], RISER_BY_NUMBER[b.riser]
    s1, s2, l1, l2 = wired(b)
    steps: list[BuildState] = []

    # 0. The build as picked.
    one = b.sockets == 1
    steps.append(_state(
        0, "start", b,
        label=(f"Dell's starting build: one EPYC {cpu.model}, Riser Config {cfg.number}"
               if b == DEFAULT_BUILD else f"The build as picked: {b.sockets} x EPYC {cpu.model}, Riser Config {cfg.number}"),
        description=L(
            novice=(
                f"This is a PowerEdge R7625, a server two rack units tall with room for two AMD "
                f"processors. The order starts with {b.sockets} EPYC {cpu.model} "
                f"({cpu.cores} cores, {cpu.tdp_watts} watts) in the {CHASSIS_BY_ID[b.chassis].label} "
                f"chassis, with riser configuration {cfg.number}. A riser is a small board that holds "
                f"expansion cards, and every slot on it is wired to one particular processor. "
                + (f"With one processor, the other socket is empty, and so is everything wired to it: "
                   f"this build has {s1 + s2} card slots and {dimm_slots_usable(b)} of its 24 memory "
                   f"slots in use. An empty socket is not just fewer cores."
                   if one else
                   f"Both sockets are filled, so slots on both processors count: {s1} on the first and "
                   f"{s2} on the second.")
                + f" Dell's rows say: {_blocks_text(b)}"
            ),
            standard=(
                f"{b.sockets} x EPYC {cpu.model} ({cpu.cores}C, {cpu.tdp_watts} W) in the "
                f"{CHASSIS_BY_ID[b.chassis].label} chassis, Riser Config {cfg.number} ({cfg.risers}), "
                f"{b.dimm_gb} GB RDIMMs, {b.psus} supply, {b.ashrae}. Manual Table 2 wires {s1} slot(s) "
                f"({l1} lanes) to processor 1 and {s2} ({l2} lanes) to processor 2; "
                f"{dimm_slots_usable(b)} of 24 DIMM sockets are usable, {memory_bandwidth_gbps(b):.1f} GB/s "
                f"at 4800 MT/s. " + (f"Config {cfg.number} is the only one-processor row in Table 2. " if one else "")
                + f"Dell's rows: {_blocks_text(b)}"
            ),
            expert=(
                f"{b.sockets}P {cpu.model}, Cfg {cfg.number}: slots {s1}/{s2}, lanes {l1}/{l2}, "
                f"{dimm_slots_usable(b)} DIMMs, {memory_bandwidth_gbps(b):.1f} GB/s. {_blocks_text(b)}"
            ),
        ),
        lit=["cpu1", "dimms-cpu1"] + (["cpu2", "dimms-cpu2"] if not one else []) + _risers_lit(b),
        cost=2,
    ))

    # 1. Two double-wide GPUs, tried on the build as picked.
    kind, n = JOURNEY_GPU
    g = b._replace(gpu=kind, gpu_count=n)
    steps.append(_state(
        1, "add-gpu", g,
        label=("Two double-wide GPUs: blocked" if blocked(g) else "Two double-wide GPUs: allowed"),
        description=L(
            novice=(
                f"Now the buyer wants to add two big graphics cards, the double-wide kind used for AI "
                f"work. The server's manual has a table for each riser configuration listing which cards "
                f"fit and how many. Here is what Dell's rows say about this build: {_blocks_text(g)} "
                f"The cards need slots that are wired to a processor and big enough to hold them."
            ),
            standard=(
                f"Two double-wide GPUs are added. {RISER_BY_NUMBER[g.riser].table} lists the cards each "
                f"riser configuration takes; Config {g.riser} allows {RISER_BY_NUMBER[g.riser].dw_max} "
                f"double-wide card(s). Dell's rows: {_blocks_text(g)}"
            ),
            expert=f"+2 DW GPU on Cfg {g.riser}, {g.chassis}: {_blocks_text(g)}",
        ),
        lit=_risers_lit(g),
        cost=3,
    ))

    # 2. The second processor. A two-processor build needs a two-processor
    # riser configuration; Config 9 is the only one-processor row.
    riser2 = b.riser if RISER_BY_NUMBER[b.riser].cpus == 2 else 2
    two = b._replace(sockets=2, riser=riser2)
    t1, t2, tl1, tl2 = wired(two)
    steps.append(_state(
        2, "second-socket", two,
        label=(f"The second processor: {dimm_slots_usable(two)} DIMM slots, "
               f"{len(configs_selectable(2))} riser configurations, slots on both sockets"),
        description=L(
            novice=(
                f"A second EPYC {cpu.model} goes into the empty socket. Everything that was wired to it "
                f"comes to life. The memory slots beside it can now be used, so the server goes from "
                f"{dimm_slots_usable(b)} to {dimm_slots_usable(two)} usable memory slots, and from "
                f"{memory_bandwidth_gbps(b):.1f} to {memory_bandwidth_gbps(two):.1f} gigabytes a second of "
                f"memory bandwidth. The riser cards wired to the second processor work too, so instead "
                f"of one riser configuration there are {len(configs_selectable(2))} to choose from. This "
                f"build moves to configuration {riser2}: {t1} slots on the first processor and {t2} on the "
                f"second. The socket owned all of that; it was only waiting for a processor."
            ),
            standard=(
                f"A second EPYC {cpu.model}. Its twelve channels come with it: {dimm_slots_usable(b)} → "
                f"{dimm_slots_usable(two)} usable DIMM sockets and {memory_bandwidth_gbps(b):.1f} → "
                f"{memory_bandwidth_gbps(two):.1f} GB/s (12 x 4800 MT/s x 8 B per socket). Table 2's {len(configs_selectable(2))} two-processor riser configurations "
                f"become selectable; the twin moves to Config {riser2} ({RISER_BY_NUMBER[riser2].risers}): "
                f"{t1} slots ({tl1} lanes) on processor 1, {t2} ({tl2} lanes) on processor 2. The slots, "
                f"the channels and the configurations belonged to the socket."
            ),
            expert=(
                f"2P: {dimm_slots_usable(two)} DIMMs, {memory_bandwidth_gbps(two):.1f} GB/s, "
                f"{len(configs_selectable(2))} configs, Cfg {riser2} slots {t1}/{t2} lanes {tl1}/{tl2}."
            ),
        ),
        lit=["cpu2", "dimms-cpu2", "riser3", "riser4", "riser2"],
        cost=3,
    ))

    # 3. The chassis.
    ch = two._replace(chassis=JOURNEY_CHASSIS)
    steps.append(_state(
        3, "chassis", ch,
        label=f"The {CHASSIS_BY_ID[JOURNEY_CHASSIS].label} chassis: the 12 x 3.5-inch GPU line stops binding",
        description=L(
            novice=(
                f"The buyer swaps the front of the server for the {CHASSIS_BY_ID[JOURNEY_CHASSIS].label} "
                f"chassis. Dell's guide (which this twin could not open, so the line is quoted from the "
                f"plan) says graphics cards are not supported with the 12 big 3.5-inch drives; with small "
                f"drives that line no longer applies. Dell's rows now say: {_blocks_text(ch)}"
            ),
            standard=(
                f"The {CHASSIS_BY_ID[JOURNEY_CHASSIS].label} chassis. The technical guide's line \"GPU is not "
                f"supported on 12x3.5-inch configurations\" (quoted by DCI-122, not re-read) stops binding. "
                f"Dell's rows: {_blocks_text(ch)}"
            ),
            expert=f"Chassis {JOURNEY_CHASSIS}: 12x3.5 GPU rule (guide, reading) released. {_blocks_text(ch)}",
        ),
        lit=["drives"],
    ))

    # 4. The riser that takes two double-wide cards.
    rs = ch._replace(riser=JOURNEY_RISER)
    cfg4 = RISER_BY_NUMBER[JOURNEY_RISER]
    r1, r2, rl1, rl2 = wired(rs)
    steps.append(_state(
        4, "riser", rs,
        label=f"Riser Config {JOURNEY_RISER}: {cfg4.dw_max} double-wide GPUs allowed",
        description=L(
            novice=(
                f"Now the risers. Configuration {JOURNEY_RISER} uses risers with full-length slots wide "
                f"enough for a double-wide graphics card, and Dell's card table for it allows "
                f"{cfg4.dw_max} of them. It wires {r1} slots to the first processor and {r2} to the "
                f"second. Configuration 5 has more wide slots, but Dell's table for it allows only "
                f"{RISER_BY_NUMBER[5].dw_max} double-wide card."
            ),
            standard=(
                f"Riser Config {JOURNEY_RISER} ({cfg4.risers}): {r1} slots ({rl1} lanes) on processor 1 and "
                f"{r2} ({rl2} lanes) on processor 2. Its full-length card table ({cfg4.table}) allows "
                f"{cfg4.dw_max} double-wide GPUs; Config 5, the widest by lanes, allows "
                f"{RISER_BY_NUMBER[5].dw_max} (Table 10)."
            ),
            expert=f"Cfg {JOURNEY_RISER}: slots {r1}/{r2}, lanes {rl1}/{rl2}, DW max {cfg4.dw_max} (Cfg 5: {RISER_BY_NUMBER[5].dw_max}).",
        ),
        lit=["riser1", "riser2", "riser3", "riser4"],
    ))

    # 5. The GPUs again.
    gp = rs._replace(gpu=kind, gpu_count=n)
    steps.append(_state(
        5, "gpus", gp,
        label=("Two double-wide GPUs: allowed" if not blocked(gp) else "Two double-wide GPUs: still blocked"),
        description=L(
            novice=(
                f"The two big graphics cards go in again. This time Dell's rows say: {_blocks_text(gp)} "
                f"It took a second processor, a different front, and a different set of risers. None of "
                f"those is a graphics card, and all of them were needed for one."
            ),
            standard=(
                f"The two double-wide GPUs again, now on two processors, the {CHASSIS_BY_ID[gp.chassis].label} "
                f"chassis and Config {gp.riser}. Dell's rows: {_blocks_text(gp)} The GPUs needed the "
                f"socket, the chassis and the riser first."
            ),
            expert=f"2 DW GPU, 2P, {gp.chassis}, Cfg {gp.riser}: {_blocks_text(gp)}",
        ),
        lit=["riser1", "riser4", "cpu1", "cpu2"],
        cost=3,
    ))

    # 6. The room.
    rm = gp._replace(ashrae="A3")
    steps.append(_state(
        6, "room", rm,
        label=f"ASHRAE A3: {len(processors_allowed('A3'))} of 18 processors, no GPU",
        description=L(
            novice=(
                f"The server is moving to a warmer room, ASHRAE class A3, where the air coming in may "
                f"reach 40 °C. Dell's manual has a list for that room. It says no graphics card of any "
                f"kind, no processor over 200 watts, no memory module over 32 GB, no rear drives, and two "
                f"power supplies. Of the 18 processors Dell's shop sells for this server, only "
                f"{len(processors_allowed('A3'))} are 200 watts or less. Dell's rows now say: {_blocks_text(rm)}"
            ),
            standard=(
                f"The room becomes ASHRAE A3 (5 to 40 °C). The manual's A3 list: no SW or DW GPGPU, CPU TDP "
                f"over 200 W not supported, DIMMs over 32 GB not supported, no rear drives, two PSUs. "
                f"{len(processors_allowed('A3'))} of the 18 store processors pass "
                f"({', '.join(processors_allowed('A3'))}). Dell's rows: {_blocks_text(rm)}"
            ),
            expert=f"A3: {len(processors_allowed('A3'))}/18 CPUs, 0 GPUs. {_blocks_text(rm)}",
        ),
        lit=["fans", "drives"],
        cost=2,
    ))

    # 7. A 360 W processor, in that room.
    up = rm._replace(cpu=JOURNEY_CPU_UP)
    hot = CPU_BY_MODEL[JOURNEY_CPU_UP]
    in_a2 = not any(f.rule == "hot-cpu" for f in verdict(up._replace(ashrae="A2")) if f.verdict == "blocks")
    steps.append(_state(
        7, "cpu-up", up,
        label=f"A {hot.tdp_watts} W EPYC {hot.model}: blocked in A3, allowed in A2",
        description=L(
            novice=(
                f"Last, the buyer wants more cores: the {hot.cores}-core EPYC {hot.model}, {hot.tdp_watts} "
                f"watts each. In the warm A3 room Dell's list refuses any processor over 200 watts, so "
                f"this one is refused there too. In an ordinary A2 room it would be "
                f"{'allowed' if in_a2 else 'refused'}. Dell's rows now say: {_blocks_text(up)}"
            ),
            standard=(
                f"The EPYC {hot.model} ({hot.cores}C, {hot.tdp_watts} W) in A3: \"CPU TDP greater than 200W "
                f"are not supported.\" In A2 the processor rule does not apply "
                f"({'allowed' if in_a2 else 'refused'}). Dell's rows: {_blocks_text(up)}"
            ),
            expert=f"{hot.model} {hot.tdp_watts} W @A3: blocked; @A2: {'ok' if in_a2 else 'blocked'}. {_blocks_text(up)}",
        ),
        lit=["cpu1", "cpu2"],
        cost=2,
    ))
    return steps
