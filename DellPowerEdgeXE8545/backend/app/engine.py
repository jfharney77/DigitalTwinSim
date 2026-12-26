"""Pure engine for the Dell PowerEdge XE8545.

``evaluate(build)`` reads Dell's Table 33 for the build's GPU module through
``twinkit.restrictions.build_ceiling``: the warmest supported inlet at the
build's altitude, and what binds it (ASHRAE A2 for the 40 GB module, the
"Max ambient support limit = 28 °C" cell for the 80 GB one). It then places
the build's inlet against that ceiling and against iDRAC's warning threshold
(38 °C normally, 28 °C with the 80 GB GPUs, Table 33 notes), and adds the
GPU memory and the watts at TDP.

``simulate()`` walks one data hall through an afternoon with both builds in
it: the two orders, the two ceilings, then 25, 28, 30 and 35 °C, and the same
hall at 1,800 m. No FastAPI, no IO, no clock, no randomness (AST-checked).
"""

from __future__ import annotations

from twinkit.restrictions import build_ceiling

from .leveling import L
from .models import BuildRequest, RoomState, Verdict
from .rules import (
    CPU_BY_ID,
    CPU_COUNT,
    DERATE_ABOVE_M,
    GPU_BY_ID,
    GPU_COUNT,
    MAY_LOWER_FROM_C,
    PSU_WATTS,
    REST_OF_SYSTEM_W,
    RESTRICTIONS,
    WARN_EIGHTY_C,
    WARN_NORMAL_C,
    Build,
    check,
    parts_of,
)

GPU_REGIONS = ["gpu1", "gpu2", "gpu3", "gpu4"]
OTHER = {"40": "80", "80": "40"}


def ceiling_of(gpu: str, altitude_m: int = 0) -> tuple[float, float, str, str, str, bool]:
    """(ceiling °C, sea-level ceiling °C, set by, table, Dell's cell note, slope assumed)."""
    c = build_ceiling(RESTRICTIONS, parts_of(Build(gpu=gpu)), altitude_m)
    assert c.limit_c is not None and c.sea_level_c is not None  # both modules have a supported column
    set_by = GPU_BY_ID[gpu].label if c.part else "ASHRAE A2"
    assumed = c.assumed and altitude_m > DERATE_ABOVE_M
    return round(c.limit_c, 2), c.sea_level_c, set_by, c.table, c.note, assumed


def warning_c(gpu: str) -> int:
    return WARN_EIGHTY_C if gpu == "80" else WARN_NORMAL_C


def system_watts(gpu: str, cpu: str) -> int:
    return GPU_COUNT * GPU_BY_ID[gpu].watts + CPU_COUNT * CPU_BY_ID[cpu].watts + REST_OF_SYSTEM_W


def evaluate(build: Build) -> Verdict:
    build = check(build)
    g, p = GPU_BY_ID[build.gpu], CPU_BY_ID[build.cpu]
    ceiling, sea, set_by, table, note, assumed = ceiling_of(build.gpu, build.altitude_m)
    other = OTHER[build.gpu]
    other_ceiling = ceiling_of(other, build.altitude_m)[0]
    in_support = build.inlet_c <= ceiling
    warned = build.inlet_c >= warning_c(build.gpu)
    may_lower = build.gpu == "80" and build.inlet_c >= MAY_LOWER_FROM_C
    status = "out-of-support" if not in_support else "warning" if warned or may_lower else "in-support"
    watts = system_watts(build.gpu, build.cpu)
    return Verdict(
        build=BuildRequest(**build._asdict()),
        gpu_label=g.label, gpu_memory_gb=GPU_COUNT * g.memory_gb, gpu_watts=GPU_COUNT * g.watts,
        cpu_label=f"AMD EPYC {p.id}", cpu_cores=CPU_COUNT * p.cores, cpu_watts=CPU_COUNT * p.watts,
        system_watts=watts, exceeds_one_psu=watts > PSU_WATTS,
        ceiling_c=ceiling, sea_level_ceiling_c=sea, ceiling_set_by=set_by, ceiling_table=table,
        ceiling_note="" if set_by == "ASHRAE A2" else note, slope_assumed=assumed,
        warning_c=warning_c(build.gpu), in_support=in_support, warning_logged=warned,
        gpus_may_lower_power=may_lower, status=status, margin_c=round(ceiling - build.inlet_c, 2),
        other_gpu=other, other_ceiling_c=other_ceiling,
        other_memory_gb=GPU_COUNT * GPU_BY_ID[other].memory_gb,
    )


#: The story: (phase, inlet °C, altitude m, seconds into the afternoon).
HALL = [
    ("two-orders", 22, 0, 0),
    ("two-ceilings", 22, 0, 60),
    ("cool-hall", 25, 0, 3_600),
    ("at-twenty-eight", 28, 0, 7_200),
    ("past-twenty-eight", 30, 0, 9_000),
    ("a2-edge", 35, 0, 12_600),
    ("high-hall", 26, 1_800, 14_400),
]
STORY_CPU = "7763"


def _fmt(c: float) -> str:
    return f"{c:g}"


def _state(v40: Verdict, v80: Verdict) -> str:
    def one(v: Verdict) -> str:
        if not v.in_support:
            return "out of support"
        if v.status == "warning":
            return "in support, iDRAC warns"
        return "in support"
    return f"40 GB {one(v40)}, 80 GB {one(v80)}"


def _text(phase: str, inlet: int, alt: int, v40: Verdict, v80: Verdict) -> tuple[str, str, list[str]]:
    c40, c80 = _fmt(v40.ceiling_c), _fmt(v80.ceiling_c)
    gap = _fmt(v40.ceiling_c - v80.ceiling_c)
    if phase == "two-orders":
        return (
            f"Two orders: {v40.gpu_memory_gb} GB or {v80.gpu_memory_gb} GB of GPU memory",
            L(
                novice=(
                    f"The same server, ordered two ways. Both have four NVIDIA A100 GPUs wired "
                    f"to each other with no switch in between. One order takes the 40 GB GPU, "
                    f"the other the 80 GB one, so the server holds {v40.gpu_memory_gb} GB or "
                    f"{v80.gpu_memory_gb} GB of GPU memory. The bigger GPU is also rated "
                    f"100 W hotter, so the four of them make {v40.gpu_watts:,} W or "
                    f"{v80.gpu_watts:,} W of heat."
                ),
                standard=(
                    f"Four A100 SXM4 modules either way: 40 GB at 400 W or 80 GB at 500 W "
                    f"(Table 1). That is {v40.gpu_memory_gb} or {v80.gpu_memory_gb} GB of GPU "
                    f"memory, and {v40.gpu_watts:,} or {v80.gpu_watts:,} W of GPU heat. With two "
                    f"280 W EPYC 7763s and the twin's {REST_OF_SYSTEM_W} W for the rest, about "
                    f"{v40.system_watts:,} and {v80.system_watts:,} W, more than one 2,400 W "
                    f"supply carries either way."
                ),
                expert=(
                    f"4x A100 SXM4: 40 GB/400 W ({v40.gpu_memory_gb} GB, {v40.gpu_watts} W) vs "
                    f"80 GB/500 W ({v80.gpu_memory_gb} GB, {v80.gpu_watts} W); system ~"
                    f"{v40.system_watts}/{v80.system_watts} W."
                ),
            ),
            GPU_REGIONS,
        )
    if phase == "two-ceilings":
        return (
            f"Twice the GPU memory, {gap} °C less room: {c40} °C against {c80} °C",
            L(
                novice=(
                    f"Dell's thermal table gives each GPU the warmest room it is supported in. "
                    f"The 40 GB GPU is fine anywhere in the normal data-center range, up to "
                    f"{c40} °C. The 80 GB GPU is not: Dell supports it only up to {c80} °C. "
                    f"Twice the memory costs {gap} degrees of room. iDRAC, the server's "
                    f"management chip, knows it too: with the 80 GB GPUs it starts warning at "
                    f"{v80.warning_c} °C instead of {v40.warning_c}."
                ),
                standard=(
                    f"Table 33: the 400 W A100 40 GB is Supported in every column, so ASHRAE A2 "
                    f"binds at {c40} °C. The 500 W A100 80 GB is Not supported at A2 and carries "
                    f"\"Max ambient support limit = {c80} °C\". Twice the GPU memory, {gap} °C "
                    f"less room; iDRAC's warning threshold moves from {v40.warning_c} to "
                    f"{v80.warning_c} °C with the 80 GB GPUs."
                ),
                expert=(
                    f"T33: 40 GB std @ A2 -> {c40} °C; 80 GB NS @ A2, max {c80} °C. "
                    f"iDRAC warn {v40.warning_c} -> {v80.warning_c} °C."
                ),
            ),
            GPU_REGIONS + ["gpu-fans"],
        )
    if phase == "cool-hall":
        return (
            f"The hall at {inlet} °C: {_state(v40, v80)}",
            L(
                novice=(
                    f"A cool hall at {inlet} °C. Both servers are inside what Dell supports: "
                    f"the 40 GB one has {_fmt(v40.margin_c)} degrees to spare, the 80 GB one "
                    f"{_fmt(v80.margin_c)}."
                ),
                standard=(
                    f"Inlet {inlet} °C: margin {_fmt(v40.margin_c)} °C on the 40 GB build and "
                    f"{_fmt(v80.margin_c)} °C on the 80 GB build. Neither iDRAC warns."
                ),
                expert=f"{inlet} °C: margins {_fmt(v40.margin_c)} / {_fmt(v80.margin_c)} °C.",
            ),
            ["gpu-fans"],
        )
    if phase == "at-twenty-eight":
        return (
            f"The hall at {inlet} °C: {_state(v40, v80)}",
            L(
                novice=(
                    f"The afternoon warms the hall to {inlet} °C. The 80 GB server is now at "
                    f"the very edge of what Dell supports. Its iDRAC logs a warning, and Dell "
                    f"says the GPUs may cut their own power to protect themselves, which makes "
                    f"them slower. The 40 GB server still has {_fmt(v40.margin_c)} degrees to "
                    f"spare and logs nothing."
                ),
                standard=(
                    f"Inlet {inlet} °C: the 80 GB build is at its {c80} °C ceiling. With the "
                    f"80 GB GPUs iDRAC warns from {v80.warning_c} °C, and Dell's note says "
                    f"\"It is possible the GPUs may lower power consumption to avoid thermal "
                    f"damage\". The 40 GB build has {_fmt(v40.margin_c)} °C left and no warning."
                ),
                expert=f"{inlet} °C: 80 GB at ceiling, iDRAC warns, GPUs may lower power; 40 GB +{_fmt(v40.margin_c)}.",
            ),
            GPU_REGIONS,
        )
    if phase == "past-twenty-eight":
        return (
            f"The hall at {inlet} °C: {_state(v40, v80)}",
            L(
                novice=(
                    f"At {inlet} °C the 80 GB server is outside what Dell supports. Nothing "
                    f"in it has broken, but the room is now warmer than Dell's table allows "
                    f"for that GPU. The 40 GB server in the same hall is still fine."
                ),
                standard=(
                    f"Inlet {inlet} °C: {_fmt(-v80.margin_c)} °C past the 80 GB build's "
                    f"{c80} °C. Table 33's 30 °C column says \"Not supported\" for it. The 40 GB "
                    f"build is in support with {_fmt(v40.margin_c)} °C left."
                ),
                expert=f"{inlet} °C: 80 GB out by {_fmt(-v80.margin_c)}; 40 GB +{_fmt(v40.margin_c)}.",
            ),
            GPU_REGIONS,
        )
    if phase == "a2-edge":
        return (
            f"The hall at {inlet} °C: {_state(v40, v80)}",
            L(
                novice=(
                    f"At {inlet} °C even the 40 GB server reaches the top of the normal "
                    f"data-center range Dell supports it in. Its iDRAC still does not warn: "
                    f"that only starts at {v40.warning_c} °C."
                ),
                standard=(
                    f"Inlet {inlet} °C: the 40 GB build is at ASHRAE A2's maximum, "
                    f"{c40} °C, with no warning (its threshold is {v40.warning_c} °C). The "
                    f"80 GB build is {_fmt(-v80.margin_c)} °C out."
                ),
                expert=f"{inlet} °C: 40 GB at A2 max; 80 GB out by {_fmt(-v80.margin_c)}.",
            ),
            GPU_REGIONS,
        )
    # high-hall
    return (
        f"The same hall at {alt:,} m, {inlet} °C: {_state(v40, v80)}",
        L(
            novice=(
                f"Now put the same hall {alt:,} m up a mountain, where the air is thinner and "
                f"carries less heat. Dell takes 1 degree off the limit for every 300 m above "
                f"900 m, so the 40 GB server's limit falls to {c40} °C. Dell prints that slope "
                f"for the normal range only; the twin applies the same slope to the 80 GB "
                f"limit, which then falls to {c80} °C. At {inlet} °C the 80 GB server is "
                f"already out of support."
            ),
            standard=(
                f"At {alt:,} m Table 28 takes 1 °C per 300 m above 900 m off A2: the 40 GB "
                f"build's ceiling is {c40} °C. The same slope on the 80 GB cell (the twin's "
                f"assumption; Dell prints no slope for it) gives {c80} °C, so a {inlet} °C "
                f"hall is out of support for it and in support for the 40 GB build."
            ),
            expert=f"{alt} m: A2 {c40} °C; 80 GB {c80} °C (slope assumed); {inlet} °C inlet.",
        ),
        GPU_REGIONS,
    )


def simulate() -> list[RoomState]:
    """The story trace: one hall, both builds, seven moments."""
    out: list[RoomState] = []
    for phase, inlet, alt, t in HALL:
        v40 = evaluate(Build(gpu="40", cpu=STORY_CPU, inlet_c=inlet, altitude_m=alt))
        v80 = evaluate(Build(gpu="80", cpu=STORY_CPU, inlet_c=inlet, altitude_m=alt))
        label, text, lit = _text(phase, inlet, alt, v40, v80)
        out.append(RoomState(
            step=len(out), phase=phase, label=label, description=text, active_regions=lit,
            inlet_c=float(inlet), altitude_m=alt, forty=v40, eighty=v80,
            ceiling40_c=v40.ceiling_c, ceiling80_c=v80.ceiling_c, elapsed_seconds=t,
            cycle_cost=2 if phase == "two-ceilings" else 1,
        ))
    return out


__all__ = ["HALL", "STORY_CPU", "ceiling_of", "evaluate", "simulate", "system_watts", "warning_c"]
