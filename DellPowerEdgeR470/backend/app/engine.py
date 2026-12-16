"""Pure rule-check engine for the Dell PowerEdge R470.

``validate(cfg)`` says whether Dell's thermal tables support a configuration
(processor, front cage, fan, heat sink, ambient, and for warm rooms the
RDIMM size, GPU or DPU and power supply count) and names the rule that
decides. ``simulate()`` walks a fixed sequence of configurations through it.
Same purity rule as every twin: no FastAPI, no IO, no timers, no randomness.

The one idea: **in 1U the front of the box chooses the back.** Dell's Table 3
runs a 250 W processor on standard fans behind eight E3.S drives and asks
for the high-performance silver fans behind ten 2.5-inch drives; a processor
over 250 W needs the remote heat sink; 350 W needs the remote heat sink and
the silver fans.

The rules, in a fixed order (the first that refuses decides):

1. ``not-listed``: the processor has no row in Table 3 -> unknown.
2. ``heatsink``: over 250 W on the extended heat sink -> not supported
   (Table 2 and its note).
3. ``fan``: Table 3's cell for this processor and cage asks for HPR silver
   fans and the build has standard fans -> not supported.
4. ``ambient``: at A3 or A4, a processor above the air-restriction page's
   limit for the cage -> not supported.
5. ``memory``, ``gpu``, ``psu``: at A3 or A4, the same page refuses an RDIMM
   of 128 GB or more, a GPU or DPU, and a single power supply, in that order.
6. ``tables-disagree``: Table 3 says standard fans suffice, but a note under
   Table 4 puts this cage's standard-fan ceiling below the processor's TDP
   (6731P, 245 W, behind ten 2.5-inch drives) -> unknown, both named.

The verdict reads the cells through the shared ``twinkit.restrictions``
``build_verdict``; this module adds only the order and the heat-sink rule,
which Table 2 states by TDP rather than per cell.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.restrictions import NOT_SUPPORTED, STD, build_verdict

from .airflow import K, allowed_w, crossing, curve
from .leveling import L
from .matrix import (
    CAGE,
    CPU,
    EXTENDED_HSK_MAX_W,
    HPR,
    HPR_AND_REMOTE_AT_W,
    MATRICES,
    NOTE_350,
    NOTE_E3S,
    NOTE_HSK,
    NOTE_SFF10,
    NOTE_WARM_DIMM,
    NOTE_WARM_GPU,
    NOTE_WARM_PSU,
    T2,
    T3,
    T_AIR_A3,
    T_AIR_A4,
    WARM_CONDITIONS,
    WARM_NOT_ASKED,
    WARM_RDIMM_REFUSED_GB,
    CPUS,
    in_table,
)
from .models import AirflowCurve, AirflowPoint, CpuRow, RuleState, Verdict

FANS = ("std", "hpr-silver")
HEATSINKS = ("extended", "remote")


class Config(NamedTuple):
    cpu: str
    cage: str
    fan: str = "std"
    heatsink: str = "extended"
    ambient: str = "A2"
    dimm_gb: int = 64       # capacity of each RDIMM
    gpu: bool = False       # a GPU or DPU fitted
    psus: int = 2


def _note_for(cage_id: str) -> str:
    return {"e3s-8": NOTE_E3S, "sff-8": NOTE_E3S, "sff-10": NOTE_SFF10}.get(cage_id, "")


def validate(cfg: Config) -> Verdict:
    if cfg.cpu not in CPU or cfg.cage not in CAGE or cfg.fan not in FANS or cfg.heatsink not in HEATSINKS:
        raise ValueError(f"not a configuration Dell offers: {cfg}")
    if cfg.dimm_gb <= 0 or cfg.psus not in (1, 2):
        raise ValueError(f"not a memory size or power supply count: {cfg}")
    cpu, cage = CPU[cfg.cpu], CAGE[cfg.cage]
    tdp = cpu.tdp_w

    def out(status: str, rule: str, reason: str, table: str, limit: int | None,
            conditions: tuple[str, ...] = ()) -> Verdict:
        return Verdict(
            status=status, rule=rule, reason=reason, table=table,
            limit_w=limit or 0, headroom_w=(limit - tdp) if limit else 0,
            tdp_w=tdp, conditions=list(conditions),
        )

    def supported(rule: str, table: str, limit: int | None) -> Verdict:
        reason = "Every rule read is met."
        if cfg.ambient == "A2":
            if cfg.gpu:
                reason += (" That does not judge the GPU or DPU: Table 3 is the non-GPU table"
                           " and no 35 °C GPU rule was read.")
            return out("supported", rule, reason, table, limit)
        reason = (f"Every rule read is met, including {cfg.ambient}'s conditions: "
                  f"{', '.join(WARM_CONDITIONS)}. Not asked here, though Dell's warm-room page "
                  f"(read through a summary) also lists them: {WARM_NOT_ASKED[cfg.ambient]}.")
        return out("supported", rule, reason, table, limit, WARM_CONDITIONS)

    if not in_table(cfg.cpu):
        return out("unknown", "not-listed",
                   f"The {cfg.cpu} is on Dell's configurator but has no row in Table 3.", T3, None)
    if tdp > EXTENDED_HSK_MAX_W and cfg.heatsink == "extended":
        return out("not_supported", "heatsink", f"Table 2: Remote HSK >250 W. {NOTE_HSK}", T2, EXTENDED_HSK_MAX_W)
    bv = build_verdict(MATRICES[cfg.cage], [cfg.cpu], cfg.ambient)
    a2 = MATRICES[cfg.cage].parts[cfg.cpu]["A2"].verdict
    if a2 == HPR and cfg.fan == "std":
        reason = "Table 3 asks for HPR SLVR fans for this processor behind this cage."
        if tdp >= HPR_AND_REMOTE_AT_W:
            reason += " " + NOTE_350
        return out("not_supported", "fan", reason, T3, cage.note_std_fan_w)
    if bv.verdict == NOT_SUPPORTED:
        limit = cage.a3_max_w if cfg.ambient == "A3" else cage.a4_max_w
        return out("not_supported", "ambient", f"{cfg.ambient}: {bv.note}.", bv.table, limit)
    if cfg.ambient != "A2":
        air = T_AIR_A3 if cfg.ambient == "A3" else T_AIR_A4

        def refuse(rule: str, line: str, has: str) -> Verdict:
            return out("not_supported", rule,
                       f"{cfg.ambient}: Dell's warm-room page says \"{line}\" This build has {has}.",
                       air, None)

        if cfg.dimm_gb >= WARM_RDIMM_REFUSED_GB:
            return refuse("memory", NOTE_WARM_DIMM, f"{cfg.dimm_gb} GB RDIMMs")
        if cfg.gpu:
            return refuse("gpu", NOTE_WARM_GPU, "a GPU or DPU")
        if cfg.psus < 2:
            return refuse("psu", NOTE_WARM_PSU, "one PSU")
    if a2 == STD and cfg.fan == "std" and cage.note_std_fan_w and tdp > cage.note_std_fan_w:
        return out("unknown", "tables-disagree",
                   f"Table 3 lists standard fans for the {cfg.cpu} here, but Dell's note says: "
                   f"\"{_note_for(cfg.cage)}\"", T3, cage.note_std_fan_w)
    # Supported: report the tightest limit that applies.
    limits = []
    if cfg.ambient != "A2":
        limits.append((cage.a3_max_w if cfg.ambient == "A3" else cage.a4_max_w, "ambient", bv.table))
    if cfg.heatsink == "extended":
        limits.append((EXTENDED_HSK_MAX_W, "heatsink", T2))
    if cfg.fan == "std" and cage.note_std_fan_w:
        limits.append((cage.note_std_fan_w, "fan", T3))
    if limits:
        limit, rule, table = min(limits)
        return supported(rule, table, limit)
    return supported("none", T3, None)


class Beat(NamedTuple):
    phase: str
    label: str
    description: str
    cfg: Config
    regions: tuple[str, ...]
    cycle_cost: int = 1


_FRONT = ("front-cage", "cpu", "heatsink", "fans")


def _beats() -> list[Beat]:
    return [
        Beat("default", "Dell's default: a 150 W processor", L(
            novice=(
                "This is the server as Dell's shop first offers it: one "
                "Intel Xeon 6 processor using 150 watts, eight slim E3.S "
                "drives at the front, the standard fans and the standard "
                "heat sink. Dell's tables support it with 100 watts to "
                "spare under the 250-watt limit for this heat sink and "
                "these fans."
            ),
            standard=(
                "Dell's default build: 6505P (12 cores, 150 W), the 8 x E3.S "
                "cold-aisle cage, standard fans, the extended heat sink, A2. "
                "Supported; the tightest limits read are 250 W, for the "
                "extended heat sink and for standard fans behind this cage: "
                "100 W spare."
            ),
            expert="6505P 150 W, 8 x E3.S, STD, extended, A2: supported, 100 W spare.",
        ), Config("6505P", "e3s-8"), _FRONT),
        Beat("two-cages", "250 W behind eight E3.S drives: standard fans will do", L(
            novice=(
                "Now a bigger processor, the 6730P at 250 watts, still on "
                "the standard fans behind the eight E3.S drives. Dell's "
                "table says that is fine, and one of Dell's notes says "
                "250 watts is exactly the limit for this front with these "
                "fans. Nothing to spare."
            ),
            standard=(
                "The 6730P (32 cores, 250 W), standard fans, 8 x E3.S. "
                "Table 3: STD. Dell's note: \"System can support CPU TDP up "
                "to 250 W with extended heatsink and STD fan in 8x EDSFF "
                "E3.S cold aisle config\". Supported, 0 W spare."
            ),
            expert="6730P 250 W, 8 x E3.S, STD: supported, 0 W spare (note limit 250 W).",
        ), Config("6730P", "e3s-8"), _FRONT),
        Beat("two-cages", "The same processor behind ten 2.5-inch drives: not on standard fans", L(
            novice=(
                "Change only the front: ten ordinary 2.5-inch drives "
                "instead of eight slim ones. The same processor and the "
                "same fans are now not supported. Dell's table asks for "
                "the stronger silver fans here, and Dell's note puts the "
                "limit on standard fans behind this front at 225 watts, "
                "25 watts below this processor. The front of the server "
                "has decided what the back needs."
            ),
            standard=(
                "Only the cage changes, to 10 x 2.5-inch SAS/SATA. Table 3 "
                "now asks for HPR SLVR fans for the 6730P, and Dell's note "
                "caps standard fans behind this cage at 225 W: 25 W over. "
                "Not supported. The front cage has chosen the fan."
            ),
            expert="6730P, 10 x 2.5-inch, STD: not supported (Table 3 HPR SLVR; note 225 W, -25 W).",
        ), Config("6730P", "sff-10"), ("front-cage", "fans", "cpu"), 4),
        Beat("two-cages", "Silver fans fix it", L(
            novice=(
                "Fit the high-performance silver fans and the same build "
                "is supported again. They are a small extra on Dell's "
                "order page."
            ),
            standard="The same build with HPR SLVR fans: Table 3's cell is met. Supported.",
            expert="6730P, 10 x 2.5-inch, HPR SLVR: supported.",
        ), Config("6730P", "sff-10", fan="hpr-silver"), ("fans",)),
        Beat("350w", "350 W on the extended heat sink: refused first by the heat sink", L(
            novice=(
                "Now the biggest processor, the 6787P at 350 watts. On the "
                "standard heat sink it is refused before the fans are even "
                "looked at: Dell's table says anything over 250 watts needs "
                "the remote heat sink."
            ),
            standard=(
                "6787P (86 cores, 350 W) on the extended heat sink. Table 2: "
                "\"Remote HSK >250 W\". Not supported; the heat-sink rule "
                "binds first, 100 W over its 250 W."
            ),
            expert="6787P 350 W, extended HSK: not supported (Table 2), -100 W.",
        ), Config("6787P", "e3s-8"), ("cpu", "heatsink")),
        Beat("350w", "Remote heat sink, standard fans: refused by the fans", L(
            novice=(
                "With the remote heat sink fitted, the heat sink rule is "
                "met, but the fans are not: Dell says 350 watts needs the "
                "remote heat sink and the silver fans together."
            ),
            standard=(
                "Remote heat sink, standard fans. Table 3 asks for HPR SLVR "
                "for the 6787P in every column, and Dell's note: \"Remote "
                "heatsink and HPR SLVR fan is required for 350 W CPU TDP\". "
                "Not supported."
            ),
            expert="6787P, remote, STD: not supported (Table 3 + 350 W note).",
        ), Config("6787P", "e3s-8", heatsink="remote"), ("heatsink", "fans")),
        Beat("350w", "Remote heat sink and silver fans: supported", L(
            novice="Both together, and the 350-watt processor is supported at 35 degrees.",
            standard="Remote heat sink and HPR SLVR fans: supported at A2 (35 °C).",
            expert="6787P, remote, HPR SLVR, A2: supported.",
        ), Config("6787P", "e3s-8", fan="hpr-silver", heatsink="remote"), ("cpu", "heatsink", "fans")),
        Beat("ambient", "A warmer room: 250 W is refused at A3", L(
            novice=(
                "Rooms differ. Dell sells this server for rooms up to 40 "
                "degrees, called A3, and 45, called A4. In a 40-degree room "
                "Dell's page on hot rooms refuses any processor above 225 "
                "watts behind eight E3.S drives, whatever fans are fitted."
            ),
            standard=(
                "The 6730P with silver fans in an A3 (40 °C) room. Dell's "
                "air-restriction page: above 225 W not supported in this "
                "cage at A3. Not supported, 25 W over."
            ),
            expert="6730P, 8 x E3.S, HPR, A3: not supported (A3 limit 225 W).",
        ), Config("6730P", "e3s-8", fan="hpr-silver", ambient="A3"), ("front-cage", "cpu")),
        Beat("ambient", "225 W at A3: supported, nothing spare", L(
            novice=(
                "A 225-watt processor, the 6521P, is allowed in the same "
                "warm room, with nothing to spare. Dell also lists other "
                "conditions for warm rooms, such as no very large memory "
                "sticks and two power supplies."
            ),
            standard=(
                "The 6521P (225 W) at A3 behind 8 x E3.S: supported, 0 W "
                "spare, on the conditions the page lists (no RDIMM of 128 "
                "GB or more, no GPU or DPU, two PSUs)."
            ),
            expert="6521P 225 W, A3: supported, 0 W spare (+ A3 conditions).",
        ), Config("6521P", "e3s-8", ambient="A3"), ("cpu",)),
        Beat("gaps", "Where Dell's tables disagree", L(
            novice=(
                "Dell's own documents do not always agree. The 6731P uses "
                "245 watts. Dell's table says standard fans are fine for it "
                "behind ten 2.5-inch drives, but Dell's note says standard "
                "fans there stop at 225 watts. The twin does not pick one: "
                "it answers unknown and shows both."
            ),
            standard=(
                "6731P (245 W), 10 x 2.5-inch, standard fans. Table 3 lists "
                "STD; the note under Table 4 caps STD behind this cage at "
                "225 W. The twin returns unknown and names both, rather "
                "than choosing."
            ),
            expert="6731P 245 W, 10 x 2.5-inch, STD: Table 3 STD vs note 225 W -> unknown.",
        ), Config("6731P", "sff-10"), ("front-cage", "fans", "cpu")),
        Beat("gaps", "A processor the table leaves out", L(
            novice=(
                "And one processor Dell sells, the 6503P, has no row in the "
                "table at all. The twin will not guess: unknown."
            ),
            standard="The 6503P (135 W) is on the configurator and not in Table 3: unknown, not guessed.",
            expert="6503P: no Table 3 row -> unknown.",
        ), Config("6503P", "e3s-8"), ("cpu",)),
    ]


def simulate() -> list[RuleState]:
    out = []
    for i, b in enumerate(_beats()):
        v = validate(b.cfg)
        cpu = CPU[b.cfg.cpu]
        out.append(RuleState(
            step=i, phase=b.phase, label=b.label, description=b.description,  # type: ignore[arg-type]
            active_regions=list(b.regions),
            cpu=cpu.model, cpu_kind=cpu.kind, cores=cpu.cores, tdp_w=cpu.tdp_w,
            cage=b.cfg.cage, cage_label=CAGE[b.cfg.cage].label,
            fan=b.cfg.fan, heatsink=b.cfg.heatsink, ambient=b.cfg.ambient,
            verdict=v,
            illustrative_allowed_w=round(allowed_w(b.cfg.cage), 1) if b.cfg.fan == "std" and allowed_w(b.cfg.cage) else 0.0,
            supported=1 if v.status == "supported" else 0,
            headroom_w=v.headroom_w,
            cycle_cost=b.cycle_cost,
        ))
    return out


def airflow_curves() -> list[AirflowCurve]:
    """The fitted drawing for the two cages Dell's notes name (illustrative)."""
    return [
        AirflowCurve(
            cage=cage, label=CAGE[cage].label, k=round(K[cage], 4),
            crossing_q=round(crossing(K[cage]), 4), allowed_w=round(allowed_w(cage), 1),
            points=[AirflowPoint(q=round(q, 3), fan_dp=round(f, 4), system_dp=round(sd, 4)) for q, f, sd in curve(cage)],
        )
        for cage in ("e3s-8", "sff-10")
    ]


def cpu_rows() -> list[CpuRow]:
    """Every processor on the configurator with Table 3's fan per cage."""
    rows = []
    for c in CPUS:
        listed = in_table(c.model)
        fans = {
            cage: ("STD" if MATRICES[cage].parts[c.model]["A2"].verdict == STD else "HPR SLVR") if listed else ""
            for cage in CAGE
        }
        rows.append(CpuRow(model=c.model, kind=c.kind, cores=c.cores, tdp_w=c.tdp_w, in_table=listed, fans=fans))
    return rows
