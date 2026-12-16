"""Pure render engine for the Dell Pro Max Micro twin.

``simulate(scenario)`` returns the deterministic trace of one ten-minute
render on a Dell Pro Max Micro (FCM2250) with a Core Ultra 5 235 and an
NVIDIA RTX PRO 4000 Blackwell SFF card, fed by one external adapter. Same
purity rule as every twin: no FastAPI, no IO, no timers, no randomness.

The one idea: two chips, one brick, one breath of air. Each step runs three
stages, in this order:

1. **Shared air.** The card's exhaust warms the processor cooler's inlet by
   ``K_MIX`` of its rise. Each chip is capped by heat at its own limit: the
   processor at Intel's 105 °C, the card at an estimated 87 °C.
2. **The ledger.** Six loads (processor, card, memory, storage, platform,
   ports) are summed against the adapter's rating. ``over_budget_watts`` is
   what they ask beyond it, and :func:`share` removes exactly that.
3. **The sharing rule.** Dell does not publish how this chassis shares power
   between the chips. The twin's rule, labelled as its own assumption
   wherever it appears: ``cpu-first`` cuts the processor's burst down to PL1
   and only then the card, because a 70 W card has no burst to give back;
   ``gpu-first`` and ``proportional`` are shown beside it.

For each chip, delivered + cut by heat + given back to the ledger = demand,
on every step. ``internal_power_supplies`` is counted from the anatomy.
"""

from __future__ import annotations

from typing import NamedTuple

from .anatomy import ANATOMY
from .constants import (
    ADAPTER_180_W,
    ADAPTER_280_W,
    CPU_IDLE_W,
    CPU_PL1_W,
    CPU_PL2_W,
    CPU_TAU_S,
    CPU_TJ_MAX_C,
    CPU_VIEWPORT_W,
    GPU_EXHAUST_K_PER_W,
    GPU_FLOOR_W,
    GPU_IDLE_W,
    GPU_LIMIT_C,
    GPU_RATED_W,
    GPU_VIEWPORT_W,
    K_MIX,
    MEMORY_W,
    PLATFORM_W,
    PORTS_BASE_W,
    PORTS_LOADED_W,
    R_CPU_K_PER_W,
    R_GPU_K_PER_W,
    ROOM_C,
    STORAGE_W,
    volume_l,
)
from .leveling import L
from .models import PowerState

EPS = 1e-9
LOADS = ("cpu", "gpu", "memory", "storage", "platform", "ports")
SHARE_RULES = ("cpu-first", "gpu-first", "proportional")

#: Every trace this twin serves. ``render-280`` is the default.
SCENARIOS: dict[str, dict] = {
    "render-280": dict(adapter=ADAPTER_280_W.value, rule="cpu-first", work="render", ports=PORTS_BASE_W.value),
    "render-180": dict(adapter=ADAPTER_180_W.value, rule="cpu-first", work="render", ports=PORTS_BASE_W.value),
    "render-180-gpu-first": dict(adapter=ADAPTER_180_W.value, rule="gpu-first", work="render", ports=PORTS_BASE_W.value),
    "render-180-proportional": dict(adapter=ADAPTER_180_W.value, rule="proportional", work="render", ports=PORTS_BASE_W.value),
    "ports-loaded": dict(adapter=ADAPTER_180_W.value, rule="cpu-first", work="render", ports=PORTS_LOADED_W.value),
    "burst-only": dict(adapter=ADAPTER_280_W.value, rule="cpu-first", work="compile", ports=PORTS_BASE_W.value),
}
DEFAULT_SCENARIO = "render-280"

TAU = int(CPU_TAU_S.value)

#: The two workloads: (phase, seconds, processor demand, card demand).
WORKLOADS: dict[str, tuple[tuple[str, int, float, float], ...]] = {
    "render": (
        ("idle", 30, CPU_IDLE_W.value, GPU_IDLE_W.value),
        ("viewport", 120, CPU_VIEWPORT_W.value, GPU_VIEWPORT_W.value),
        ("burst", TAU, CPU_PL2_W.value, GPU_RATED_W.value),
        ("sustained", 600 - TAU, CPU_PL1_W.value, GPU_RATED_W.value),
        ("done", 30, CPU_IDLE_W.value, GPU_IDLE_W.value),
    ),
    "compile": (
        ("idle", 30, CPU_IDLE_W.value, GPU_IDLE_W.value),
        ("burst", TAU, CPU_PL2_W.value, GPU_IDLE_W.value),
        ("sustained", 30 - TAU, CPU_PL1_W.value, GPU_IDLE_W.value),
        ("done", 30, CPU_IDLE_W.value, GPU_IDLE_W.value),
    ),
}


def internal_power_supplies(anatomy=ANATOMY) -> int:
    """AC-to-DC supplies drawn inside the chassis. Counted, not declared."""
    return sum(1 for r in anatomy.regions if r.kind == "adapter" and r.zone == "chassis")


# --- shared air --------------------------------------------------------------

def cpu_inlet_c(gpu_w: float) -> float:
    return ROOM_C.value + K_MIX.value * GPU_EXHAUST_K_PER_W.value * gpu_w


def cpu_heat_cap_w(gpu_w: float) -> float:
    return (CPU_TJ_MAX_C.value - cpu_inlet_c(gpu_w)) / R_CPU_K_PER_W.value


def gpu_heat_cap_w() -> float:
    return (GPU_LIMIT_C.value - ROOM_C.value) / R_GPU_K_PER_W.value


# --- the ledger and the rule ---------------------------------------------------

def ledger(loads: dict[str, float], rating: float) -> dict[str, float]:
    """Sum six loads against the adapter. Returns total, headroom and over."""
    total = sum(loads[k] for k in LOADS)
    return {"total": total, "headroom": rating - total, "over": max(0.0, total - rating)}


def share(cpu: float, gpu: float, over: float, rule: str) -> tuple[float, float]:
    """Watts to take back from (processor, card) so the ledger fits.

    ``cpu-first``: the processor's burst down to PL1, then the card down to
    its floor, then the processor below PL1. ``gpu-first``: the card down to
    its floor, then the processor down to PL1, then below. ``proportional``:
    each chip in proportion to what it asks. Removes exactly ``over`` while
    both chips have watts left to give."""
    if over <= EPS:
        return 0.0, 0.0
    if rule == "proportional":
        both = cpu + gpu
        return over * cpu / both, over * gpu / both
    cpu_burst = max(0.0, cpu - CPU_PL1_W.value)
    gpu_room = max(0.0, gpu - GPU_FLOOR_W.value)
    order = (
        [("cpu", cpu_burst), ("gpu", gpu_room), ("cpu", cpu - cpu_burst)]
        if rule == "cpu-first"
        else [("gpu", gpu_room), ("cpu", cpu_burst), ("cpu", cpu - cpu_burst)]
    )
    taken = {"cpu": 0.0, "gpu": 0.0}
    left = over
    for who, room in order:
        cut = min(left, room)
        taken[who] += cut
        left -= cut
        if left <= EPS:
            break
    return taken["cpu"], taken["gpu"]


def settle(cpu_demand: float, gpu_demand: float, fixed: dict[str, float], rating: float, rule: str) -> dict:
    gpu_cap = gpu_heat_cap_w()
    gpu_after_heat = min(gpu_demand, gpu_cap)
    cpu_after_heat = min(cpu_demand, cpu_heat_cap_w(gpu_after_heat))
    asked = {"cpu": cpu_after_heat, "gpu": gpu_after_heat, **fixed}
    book = ledger(asked, rating)
    cpu_back, gpu_back = share(cpu_after_heat, gpu_after_heat, book["over"], rule)
    cpu, gpu = cpu_after_heat - cpu_back, gpu_after_heat - gpu_back
    delivered = ledger({**asked, "cpu": cpu, "gpu": gpu}, rating)
    inlet = cpu_inlet_c(gpu)

    def why(heat: float, back: float) -> str:
        return "adapter" if back > EPS else "heat" if heat > EPS else "demand"

    cpu_heat, gpu_heat = cpu_demand - cpu_after_heat, gpu_demand - gpu_after_heat
    return dict(
        cpu=cpu, gpu=gpu, cpu_heat=cpu_heat, gpu_heat=gpu_heat,
        cpu_back=cpu_back, gpu_back=gpu_back,
        demand=cpu_demand + gpu_demand + sum(fixed.values()),
        system=delivered["total"], headroom=delivered["headroom"], over=book["over"],
        inlet=inlet, cpu_c=inlet + R_CPU_K_PER_W.value * cpu,
        gpu_c=ROOM_C.value + R_GPU_K_PER_W.value * gpu,
        cpu_by=why(cpu_heat, cpu_back), gpu_by=why(gpu_heat, gpu_back),
    )


# --- prose ---------------------------------------------------------------------

def _w(x: float) -> str:
    return f"{x:.1f} W"


_LIT = {
    "idle": ["adapter", "dc-in", "cpu", "memory", "storage-a"],
    "viewport": ["adapter", "dc-in", "cpu", "gpu", "memory", "intake", "exhaust"],
    "burst": ["mains", "adapter", "dc-in", "cpu", "gpu", "intake", "exhaust", "memory", "storage-a", "storage-b"],
    "sustained": ["adapter", "dc-in", "cpu", "gpu", "intake", "exhaust", "memory", "storage-a", "storage-b"],
    "done": ["adapter", "dc-in", "cpu"],
}


def _describe(phase: str, s: dict, sc: dict, scenario: str, wh: float) -> tuple[str, str]:
    rating = f"{sc['adapter']:.0f} W"
    rule = sc["rule"]
    whatif = (
        " Dell's page lists the 180 W adapter as an option and does not say which "
        "cards it is sold with, so this pairing is the twin's what-if."
        if sc["adapter"] < 200 and sc["work"] == "render" else ""
    )
    if phase == "idle":
        return (
            f"Idle on the {rating} adapter",
            L(
                novice=(
                    f"The workstation sits at its desktop, fed by its {rating} power brick. The brick "
                    f"is outside the box: the case holds no power supply of its own, which is a "
                    f"big part of how a workstation fits in under three litres. Right now the whole "
                    f"machine asks for {_w(s['system'])}, far below what the brick can give."
                ),
                standard=(
                    f"Idle at the desktop on the {rating} adapter, the only AC-to-DC stage; the "
                    f"2.91-litre chassis holds none. Six loads draw {_w(s['system'])} in all, "
                    f"{_w(s['headroom'])} under the rating.{whatif}"
                ),
                expert=f"Idle: {_w(s['system'])} of {rating}. No internal PSU.",
            ),
        )
    if phase == "viewport":
        return (
            "Viewport work: both chips awake, well inside the brick",
            L(
                novice=(
                    f"The designer spins a 3D model in a viewport. The graphics card wakes up to "
                    f"about {_w(s['gpu'])} and the processor to {_w(s['cpu'])}. Both blow their heat "
                    f"into the same small box. Together the machine draws {_w(s['system'])}, still "
                    f"well inside the {rating} brick."
                ),
                standard=(
                    f"Interactive viewport work: card {_w(s['gpu'])}, processor {_w(s['cpu'])}, "
                    f"{_w(s['system'])} in all against {rating}. Both chips exhaust into the same "
                    f"2.91 litres; the processor's inlet is {s['inlet']:.1f} °C."
                ),
                expert=f"Viewport: CPU {_w(s['cpu'])}, GPU {_w(s['gpu'])}, {_w(s['system'])} / {rating}.",
            ),
        )
    if phase == "burst":
        if s["cpu_back"] > EPS or s["gpu_back"] > EPS:
            return (
                "The render starts: both chips want more than the brick gives",
                L(
                    novice=(
                        f"The render starts. The processor sprints at up to {CPU_PL2_W.value:.0f} watts "
                        f"for its first {TAU} seconds, and the graphics card wants its full "
                        f"{GPU_RATED_W.value:.0f}. Added to everything else, the machine asks for "
                        f"{_w(s['over'] + sc['adapter'])}, which is {_w(s['over'])} more than the "
                        f"{rating} brick can give. Something must give way. Under this run's rule the "
                        f"{'processor gives back' if s['cpu_back'] > EPS else 'card gives back'} "
                        f"{_w(s['cpu_back'] if s['cpu_back'] > EPS else s['gpu_back'])}. Dell does "
                        f"not publish how this machine really shares power; the rule is the twin's."
                    ),
                    standard=(
                        f"The render starts: the processor wants PL2 for its {TAU} s window "
                        f"(capped by heat at {_w(s['cpu'] + s['cpu_back'])}) and the card its "
                        f"{GPU_RATED_W.value:.0f} W. The loads ask {_w(s['over'])} more than the "
                        f"{rating} rating. Under {rule} the processor gives back "
                        f"{_w(s['cpu_back'])} and the card {_w(s['gpu_back'])}, and the ledger "
                        f"closes at {_w(s['system'])}. The sharing rule is the twin's assumption, "
                        f"not Dell's published behaviour.{whatif}"
                    ),
                    expert=(
                        f"Burst on {rating}, {rule}: over {_w(s['over'])}; CPU gives back "
                        f"{_w(s['cpu_back'])}, GPU {_w(s['gpu_back'])}; system {_w(s['system'])}."
                    ),
                ),
            )
        return (
            "The render starts: the brick holds, the shared air trims the burst",
            L(
                novice=(
                    f"The render starts. The processor sprints for its first {TAU} seconds and the "
                    f"card runs flat out at {_w(s['gpu'])}. The machine draws {_w(s['system'])}, and "
                    f"the {rating} brick still has {_w(s['headroom'])} to spare. What trims the "
                    f"sprint is heat, not power: the card's warm exhaust reaches the processor's "
                    f"cooler, so the processor stops at {_w(s['cpu'])} instead of "
                    f"{CPU_PL2_W.value:.0f}."
                ),
                standard=(
                    f"The render starts: processor at its PL2 window, card at {_w(s['gpu'])}. The "
                    f"ledger reads {_w(s['system'])} against {rating}, {_w(s['headroom'])} spare, so "
                    f"over budget is 0. The limit that binds is the shared air: the card's exhaust "
                    f"lifts the processor's inlet to {s['inlet']:.1f} °C, and at Intel's 105 °C the "
                    f"processor holds {_w(s['cpu'])} of the {CPU_PL2_W.value:.0f} W it asks for."
                ),
                expert=(
                    f"Burst on {rating}: system {_w(s['system'])}, over 0; CPU heat-capped at "
                    f"{_w(s['cpu'])} (inlet {s['inlet']:.1f} °C)."
                ),
            ),
        )
    if phase == "sustained":
        cut = s["cpu_back"] + s["gpu_back"]
        tail_std = (
            f" The loads still ask {_w(s['over'])} beyond the rating, and with the processor "
            f"already at PL1 the {rule} rule takes {_w(s['gpu_back'])} from the card and "
            f"{_w(s['cpu_back'])} from the processor."
            if cut > EPS else " Nothing is over budget."
        )
        return (
            "The rest of the render: PL1 and the card at full power"
            if cut <= EPS else "The rest of the render: the ports eat the headroom",
            L(
                novice=(
                    f"After its sprint the processor settles to its steady {_w(s['cpu'])}, and "
                    f"the card keeps running at {_w(s['gpu'])}. The machine draws "
                    f"{_w(s['system'])} from the {rating} brick for the rest of the ten-minute "
                    + ("render, and nothing has to give."
                       if cut <= EPS else
                       f"render. The devices charging from the front ports take {_w(sc['ports'])}, "
                       f"so even now the brick is short, and the card gives back {_w(s['gpu_back'])}.")
                ),
                standard=(
                    f"The remaining {600 - TAU} s of the render: processor at PL1 "
                    f"({_w(s['cpu'])}), card at {_w(s['gpu'])}, ports {_w(sc['ports'])}, "
                    f"{_w(s['system'])} against {rating}." + tail_std
                ),
                expert=(
                    f"Sustained: CPU {_w(s['cpu'])}, GPU {_w(s['gpu'])}, system "
                    f"{_w(s['system'])} / {rating}; over {_w(s['over'])}."
                ),
            ),
        )
    return (
        "Render done",
        L(
            novice=(
                f"The render is finished and the machine goes quiet. Over the whole run the "
                f"sharing rule took back {wh:.2f} watt-hours from the processor."
            ),
            standard=(
                f"Done. Over the run the rule took back {wh:.2f} Wh of processor energy; the "
                f"ledger never delivered more than {rating}."
            ),
            expert=f"Done. CPU given back: {wh:.2f} Wh total.",
        ),
    )


# --- the trace -----------------------------------------------------------------

def simulate(scenario: str = DEFAULT_SCENARIO) -> list[PowerState]:
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario {scenario!r}")
    sc = SCENARIOS[scenario]
    fixed_base = {"memory": MEMORY_W.value, "storage": STORAGE_W.value, "platform": PLATFORM_W.value}
    supplies = internal_power_supplies()
    states: list[PowerState] = []
    elapsed = 0
    given_back_wh = 0.0
    for i, (phase, seconds, cpu_d, gpu_d) in enumerate(WORKLOADS[sc["work"]]):
        fixed = {**fixed_base, "ports": sc["ports"]}
        s = settle(cpu_d, gpu_d, fixed, sc["adapter"], sc["rule"])
        given_back_wh += s["cpu_back"] * seconds / 3600.0
        label, description = _describe(phase, s, sc, scenario, given_back_wh)
        states.append(
            PowerState(
                step=i,
                phase=phase,
                label=label,
                description=description,
                active_regions=list(_LIT[phase]) + (["usb-front", "devices"] if sc["ports"] > PORTS_BASE_W.value else []),
                scenario=scenario,
                share_rule=sc["rule"],
                adapter_rating_watts=sc["adapter"],
                cpu_demand_watts=cpu_d,
                gpu_demand_watts=gpu_d,
                memory_watts=fixed["memory"],
                storage_watts=fixed["storage"],
                platform_watts=fixed["platform"],
                ports_watts=fixed["ports"],
                cpu_watts=s["cpu"],
                gpu_watts=s["gpu"],
                cpu_heat_cut_watts=s["cpu_heat"],
                gpu_heat_cut_watts=s["gpu_heat"],
                cpu_given_back_watts=s["cpu_back"],
                gpu_given_back_watts=s["gpu_back"],
                demand_watts=s["demand"],
                system_watts=s["system"],
                headroom_watts=s["headroom"],
                over_budget_watts=s["over"],
                internal_power_supplies=supplies,
                cpu_inlet_c=s["inlet"],
                cpu_c=s["cpu_c"],
                gpu_c=s["gpu_c"],
                cpu_limited_by=s["cpu_by"],
                gpu_limited_by=s["gpu_by"],
                cpu_given_back_wh_total=given_back_wh,
                elapsed_seconds=elapsed,
                duration_seconds=seconds,
                cycle_cost={"burst": 4, "sustained": 3}.get(phase, 1),
            )
        )
        elapsed += seconds
    return states


# --- watts into seconds --------------------------------------------------------

#: The phases that are the job. Idle and viewport time is not work to finish.
JOB_PHASES = ("burst", "sustained")


class Stretch(NamedTuple):
    """The part of a step :func:`time_cost` reads; a ``PowerState`` has it too."""

    phase: str
    duration_seconds: int
    cpu_watts: float
    gpu_watts: float


def value_baseline(scenario: str) -> list[Stretch]:
    """The run ``scenario`` is compared with: the same work and the same port
    load on the 280 W adapter."""
    sc = SCENARIOS[scenario]
    fixed = {"memory": MEMORY_W.value, "storage": STORAGE_W.value, "platform": PLATFORM_W.value, "ports": sc["ports"]}
    out: list[Stretch] = []
    for phase, seconds, cpu_d, gpu_d in WORKLOADS[sc["work"]]:
        s = settle(cpu_d, gpu_d, fixed, ADAPTER_280_W.value, sc["rule"])
        out.append(Stretch(phase, seconds, s["cpu"], s["gpu"]))
    return out


def time_cost(trace, baseline, exponent: float) -> dict[str, float]:
    """Extra seconds ``trace`` needs to finish the job ``baseline`` finishes,
    for a job bound to the processor (``cpu``) or to the card (``gpu``).

    A chip's work rate is ``(watts / reference) ** exponent``; the reference
    cancels. The work the baseline did and ``trace`` did not is finished at
    the end, at the rate ``trace`` is running by then (its last job step)."""
    if [(s.phase, s.duration_seconds) for s in trace] != [(s.phase, s.duration_seconds) for s in baseline]:
        raise ValueError("only traces of the same workload are compared")
    pairs = [(s, b) for s, b in zip(trace, baseline) if s.phase in JOB_PHASES]
    out: dict[str, float] = {}
    for chip, field in (("cpu", "cpu_watts"), ("gpu", "gpu_watts")):
        shortfall = sum(
            (getattr(b, field) ** exponent - getattr(s, field) ** exponent) * s.duration_seconds
            for s, b in pairs
        )
        out[chip] = max(0.0, shortfall) / getattr(pairs[-1][0], field) ** exponent
    return out


def job_seconds(trace) -> int:
    return sum(s.duration_seconds for s in trace if s.phase in JOB_PHASES)


VOLUME_L = volume_l()
