"""Pure engine for the Dell Pro Max Slim (model FCS1250).

``simulate()`` returns the deterministic trace of a small-form-factor
workstation going from dark to hours of rendering. Every step keeps one
ledger and names which ceiling holds the processor. No FastAPI, no IO, no
timers, no randomness.

The one idea is that three ceilings bind before the supply's label does:

* **the slot** picks the card: a half-height card fed by the x16 slot alone,
  at most 75 W;
* **the cooler** picks the sustained watts: a 65 W or a 125 W heatsink;
* **the rail** may cap the burst: one 18 A, 12 V rail through the
  processor's regulator is about 194 W at the socket, not 250.

Behind them sits the total, 360 W, which the same sum can also pass.

    DC       = CPU + GPU + rest
    headroom = 360 - DC
    rail     = processor watts / regulator efficiency / 12 V, per rail

``rest`` (90 W) is an estimate, taken from the Tower T2 twin's allowance, and
is read here as *including* the processor regulator's own losses, so that the
rail figure and the sum do not contradict each other. Which rail feeds the
regulator, and whether Dell caps the processor per cooler, are not published:
the first is a setting (``rail``), the second is carried as "open".
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit import eightyplus

from .leveling import L
from .models import (
    AllowanceRow,
    BudgetState,
    BuildRow,
    BuildSummary,
    CardCeiling,
    RegionOverride,
    SupplyUnit,
)


class Psu(NamedTuple):
    id: str
    name: str
    rating_w: int
    rails: dict[str, int]   # amps per 12 V rail


class Cpu(NamedTuple):
    id: str
    name: str
    base_w: int               # Dell's wattage label / Intel's base power
    turbo_w: int | None       # Intel's maximum turbo power; None if not found


class Gpu(NamedTuple):
    id: str
    name: str
    board_w: int
    source: str


class Cooler(NamedTuple):
    id: str
    name: str
    watts: int


# Dell's owner's manual, "Power ratings": rails in amps while operating. The
# US configurator lists only the 360 W unit; the manual also lists 260 W.
PSUS: dict[str, Psu] = {
    p.id: p
    for p in (
        Psu("psu-360", "360 W Platinum", 360, {"12VA": 18, "12VB": 18, "12VC": 13}),
        Psu("psu-260", "260 W Bronze", 260, {"12VA": 18, "12VB": 16}),
    )
}

# Wattage labels are Dell's; maximum turbo power is Intel's product brief.
CPUS: dict[str, Cpu] = {
    c.id: c
    for c in (
        Cpu("ultra5-225", "Core Ultra 5 225", 65, 121),
        Cpu("ultra5-235", "Core Ultra 5 235", 65, 121),
        Cpu("ultra5-235a", "Core Ultra 5 235A", 65, None),
        Cpu("ultra5-245", "Core Ultra 5 245", 65, 121),
        Cpu("ultra5-245k", "Core Ultra 5 245K", 125, 159),
        Cpu("ultra7-265", "Core Ultra 7 265", 65, 182),
        Cpu("ultra7-265k", "Core Ultra 7 265K", 125, 250),
        Cpu("ultra9-285", "Core Ultra 9 285", 65, 182),
        Cpu("ultra9-285k", "Core Ultra 9 285K", 125, 250),
    )
}

# The cards on Dell's US configurator. All are half-height and slot-powered.
GPUS: dict[str, Gpu] = {
    g.id: g
    for g in (
        Gpu("rtx-a400", "RTX A400", 50, "NVIDIA's professional desktop GPU page"),
        Gpu("rtx-a1000", "RTX A1000", 50, "NVIDIA's professional desktop GPU page"),
        Gpu("rtx-pro-2000", "RTX PRO 2000 Blackwell", 70, "NVIDIA's professional desktop GPU page"),
        Gpu("rtx-pro-4000-sff", "RTX PRO 4000 Blackwell SFF Edition", 70, "NVIDIA's professional desktop GPU page"),
        Gpu("radeon-pro-w7400", "Radeon Pro W7400", 55,
            "AMD's product page as summarised by a web search; the page itself did not answer"),
    )
}

COOLERS: dict[str, Cooler] = {
    "65": Cooler("65", "65W CPU Air Cooler", 65),
    "125": Cooler("125", "125W CPU Air Cooler", 125),
}

RAIL_SETTINGS = ("one-rail", "two-rail")

FITTED_PSU = "psu-360"
FITTED_CPU = "ultra9-285k"
FITTED_GPU = "rtx-pro-4000-sff"
#: The defaults of the two settings.
FITTED_COOLER = "125"
CPU_RAIL = "one-rail"

RATING_W = PSUS[FITTED_PSU].rating_w
RAIL_AMPS = PSUS[FITTED_PSU].rails["12VA"]
RAIL_VOLTS = 12
VR_EFFICIENCY = 0.90      # estimate
REST_W = 90               # estimate: everything else, regulator losses included
SLOT_LIMIT_W = 75         # PCI Express x16
CARD_HEIGHT_MM = 68.6     # 2.7 in, NVIDIA's low-profile cards
CHASSIS_WIDTH_MM = 95.0

# 80 PLUS Platinum minimum efficiency at 115 V, with an illustrative estimate
# below 20% load, where nothing is certified. The 20/50/100% points are read
# from twinkit's 80 PLUS table (DCI-275); the curve is the same six points.
_SUPPLY = eightyplus.SupplyCurve(
    grade="platinum", input="115v-internal",
    light_load=((0.00, 0.70), (0.05, 0.78), (0.10, 0.85)),
    light_load_source="estimate: illustrative, nothing is certified below 20 % load",
    light_load_estimated=True,
)
_CURVE: tuple[tuple[float, float], ...] = tuple(eightyplus.points(_SUPPLY))
# The same for the 260 W unit: 80 PLUS Bronze at 115 V certifies 82, 85 and 82%
# at 20, 50 and 100% load. Below 20% is an estimate.
# https://en.wikipedia.org/wiki/80_Plus
_BRONZE_SUPPLY = eightyplus.SupplyCurve(
    grade="bronze", input="115v-internal",
    light_load=((0.00, 0.62), (0.05, 0.70), (0.10, 0.77)),
    light_load_source="estimate: illustrative, nothing is certified below 20 % load",
    light_load_estimated=True,
)
_BRONZE_CURVE: tuple[tuple[float, float], ...] = tuple(eightyplus.points(_BRONZE_SUPPLY))

#: The two units the manual lists, by the value of the ``supply`` setting.
SUPPLIES: dict[str, str] = {"360": "psu-360", "260": "psu-260"}
FITTED_SUPPLY = "360"
_CURVES = {"360": _CURVE, "260": _BRONZE_CURVE}
#: The "everything else" figures the small unit's result is shown at.
ALLOWANCE_CHECK_W = (70, REST_W, 110)

#: When two ceilings are equal, the earlier name is reported.
BURST_ORDER = ("rail", "total", "turbo")
SUSTAINED_ORDER = ("cooler", "rail", "total", "base", "turbo")


def psu_of(supply: str) -> Psu:
    return PSUS[SUPPLIES[supply]]


def efficiency(load_fraction: float, supply: str = FITTED_SUPPLY) -> float:
    curve = _CURVES[supply]
    x = max(0.0, load_fraction)
    if x >= curve[-1][0]:
        return curve[-1][1]
    for (x0, y0), (x1, y1) in zip(curve, curve[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return curve[-1][1]


def rail_cap_amps(rail: str = CPU_RAIL, supply: str = FITTED_SUPPLY) -> int:
    """Current open to the processor. The two-rail split is even, so the
    smaller of 12VA and 12VB limits both halves."""
    rails = psu_of(supply).rails
    if rail == "two-rail":
        return 2 * min(rails["12VA"], rails["12VB"])
    return rails["12VA"]


def rail_cap_w(rail: str = CPU_RAIL, supply: str = FITTED_SUPPLY) -> float:
    """The most the processor's regulator can deliver from its rail or rails."""
    return round(rail_cap_amps(rail, supply) * RAIL_VOLTS * VR_EFFICIENCY, 1)


def rail_amps(cpu_w: float, rail: str = CPU_RAIL) -> tuple[float, float]:
    """Processor current on 12VA and on 12VB. The split is even under
    ``two-rail``; the system board's rail is not published and is left out."""
    total = cpu_w / VR_EFFICIENCY / RAIL_VOLTS
    if rail == "two-rail":
        return round(total / 2, 1), round(total / 2, 1)
    return round(total, 1), 0.0


def total_cap_w(gpu_w: float, rest_w: float, supply: str = FITTED_SUPPLY) -> float:
    """What the supply's rating leaves the processor."""
    return max(0.0, psu_of(supply).rating_w - gpu_w - rest_w)


def binding_limit(limits: dict[str, float], order: tuple[str, ...]) -> tuple[float, str]:
    watts = min(limits.values())
    return watts, next(n for n in order if n in limits and limits[n] <= watts + 1e-9)


def burst(cpu: Cpu, rail: str, gpu_w: float, rest_w: float,
          supply: str = FITTED_SUPPLY) -> tuple[float, str]:
    """The processor early in a job: the heatsink is still cold."""
    assert cpu.turbo_w is not None
    return binding_limit(
        {"turbo": float(cpu.turbo_w), "rail": rail_cap_w(rail, supply),
         "total": total_cap_w(gpu_w, rest_w, supply)},
        BURST_ORDER,
    )


def sustained(cpu: Cpu, cooler: Cooler, rail: str, gpu_w: float, rest_w: float,
              supply: str = FITTED_SUPPLY) -> tuple[float, str]:
    """The processor after hours: the heatsink and base power have their say."""
    limits = {
        "cooler": float(cooler.watts),
        "base": float(cpu.base_w),
        "rail": rail_cap_w(rail, supply),
        "total": total_cap_w(gpu_w, rest_w, supply),
    }
    if cpu.turbo_w is not None:
        limits["turbo"] = float(cpu.turbo_w)
    return binding_limit(limits, SUSTAINED_ORDER)


def ledger(cpu_w: float, gpu_w: float, rest_w: float, supply: str = FITTED_SUPPLY) -> dict[str, float]:
    rating_w = psu_of(supply).rating_w
    dc = round(cpu_w + gpu_w + rest_w, 1)
    eta = efficiency(dc / rating_w, supply)
    wall = round(dc / eta) if dc else 0
    return {
        "dc_watts": dc,
        "headroom_watts": round(rating_w - dc, 1),
        "over_budget_watts": round(max(0.0, dc - rating_w), 1),
        "load_percent": round(100 * dc / rating_w),
        "efficiency_percent": round(eta * 100, 1),
        "wall_watts": wall,
        "loss_watts": round(wall - dc, 1),
    }


# --- every build the configurator offers ------------------------------------

OPEN_TURBO_UNKNOWN = "Intel's maximum turbo power for this processor was not found"
OPEN_TOTAL = "the peak sum passes 360 W unless the processor is capped"
OPEN_RAIL = "one 18 A rail would hold the turbo below Intel's figure"
OPEN_COOLER = "Dell does not say which processors may take the 65 W cooler"


def build_row(cpu_id: str, cooler_id: str, gpu_id: str, supply: str = FITTED_SUPPLY) -> BuildRow:
    rating = psu_of(supply).rating_w
    cpu, cooler, gpu = CPUS[cpu_id], COOLERS[cooler_id], GPUS[gpu_id]
    reasons: list[str] = []
    peak = None
    if cpu.turbo_w is None:
        reasons.append(OPEN_TURBO_UNKNOWN)
    else:
        peak = cpu.turbo_w + gpu.board_w + REST_W
        if peak > rating:
            reasons.append(OPEN_TOTAL if rating == RATING_W else OPEN_TOTAL.replace(f"{RATING_W}", f"{rating}"))
        if cpu.turbo_w > rail_cap_w("one-rail", supply):
            reasons.append(OPEN_RAIL)
    if cooler.watts < cpu.base_w:
        reasons.append(OPEN_COOLER)
    return BuildRow(
        cpu_id=cpu.id, cpu_name=cpu.name, base_watts=cpu.base_w, turbo_watts=cpu.turbo_w,
        cooler_watts=cooler.watts, gpu_id=gpu.id, gpu_name=gpu.name, gpu_watts=gpu.board_w,
        peak_dc_watts=peak,
        sustained_cpu_watts=int(min(cpu.base_w, cooler.watts, total_cap_w(gpu.board_w, REST_W, supply))),
        fits_slot=gpu.board_w <= SLOT_LIMIT_W,
        open_reasons=reasons,
        fitted=(cpu_id, cooler_id, gpu_id) == (FITTED_CPU, FITTED_COOLER, FITTED_GPU),
    )


def all_builds(supply: str = FITTED_SUPPLY) -> list[BuildRow]:
    return [build_row(c, k, g, supply) for c in CPUS for k in COOLERS for g in GPUS]


def unsupported_count(rows: list[BuildRow]) -> int:
    """Offered builds whose card asks more than the slot can give."""
    return sum(1 for r in rows if r.gpu_watts > SLOT_LIMIT_W)


def build_summary(supply: str = FITTED_SUPPLY) -> BuildSummary:
    rows = all_builds(supply)
    return BuildSummary(
        offered=len(rows),
        unsupported=unsupported_count(rows),
        open=sum(1 for r in rows if r.open_reasons),
    )


def matrix(supply: str = FITTED_SUPPLY) -> list[BuildRow]:
    """Each processor on each cooler with the fitted card, for the page."""
    return [build_row(c, k, FITTED_GPU, supply) for c in CPUS for k in COOLERS]


# --- the smaller unit ----------------------------------------------------------

def supply_unit(supply: str = FITTED_SUPPLY) -> SupplyUnit | None:
    """What the page needs to say about a unit other than the drawn build's.
    ``None`` for the 360 W unit, whose answers this setting does not touch."""
    if supply == FITTED_SUPPLY:
        return None
    unit = psu_of(supply)
    cpu, gpu = CPUS[FITTED_CPU], GPUS[FITTED_GPU]
    allowance = []
    for rest in ALLOWANCE_CHECK_W:
        watts, by = burst(cpu, CPU_RAIL, gpu.board_w, rest, supply)
        allowance.append(AllowanceRow(rest_watts=rest, cpu_watts=watts, cpu_binding=by,
                                      assumed=rest == REST_W))
    cards = [
        CardCeiling(gpu_id=g.id, gpu_name=g.name, gpu_watts=g.board_w,
                    cpu_watts=burst(cpu, CPU_RAIL, g.board_w, REST_W, supply)[0])
        for g in GPUS.values()
    ]
    return SupplyUnit(
        id=unit.id, name=unit.name, rating_watts=unit.rating_w, rails=dict(unit.rails),
        note=L(
            standard=(
                "This unit is not on the US configurator as read on 2026-12-10. Dell's owner's manual lists "
                "it and names no card for it, so whether Dell ships it beside a 70 W card is not confirmed. "
                "What the firmware caps the processor at is not published either: these watts are the "
                "arithmetic of the rating."
            ),
            novice=(
                "This smaller supply is not on the US configurator that was read for this page. Dell's "
                "manual lists it but does not say which graphics cards come with it, so this pairing may not "
                "be one you can buy. Dell also does not say how the machine holds the processor back; the "
                "numbers here are simply what is left of 260 watts."
            ),
        ),
        allowance=allowance,
        cards=cards,
        regions=[
            RegionOverride(id="psu", label="260 W Bronze supply", description=L(
                standard=(
                    "The 260 W 80 PLUS Bronze unit in Dell's owner's manual: 90 to 264 V, 4.2 A maximum "
                    "input, rails of 18 A on 12VA and 16 A on 12VB. Not on the US configurator."
                ),
                novice=(
                    "The smaller power supply, which gives up to 260 watts. It is in Dell's manual but was "
                    "not on the US configurator."
                ),
            )),
            RegionOverride(id="rail-12vb", label="12VB · 16 A", description=L(
                standard=(
                    "The second rail, 16 A on this unit. With the processor split across both rails each "
                    f"half is held to 16 A, {rail_cap_w('two-rail', supply):g} W in all; the total binds "
                    "long before that."
                ),
                novice=(
                    "The second output line, a little smaller on this supply at 16 amps. It is not what "
                    "limits the processor here: the supply's total is."
                ),
            )),
            RegionOverride(id="rail-12vc", label="no 12VC", description=L(
                standard="The 260 W unit has no third rail: the manual lists 12VA and 12VB only.",
                novice="The smaller supply has two output lines, so this third one does not exist on it.",
            )),
        ],
    )


# --- the trace ---------------------------------------------------------------

_BASE = ["ac-inlet", "psu", "rail-12va", "rail-12vb", "rail-12vc", "board"]


def _state(step, phase, label, description, active, cpu_w, gpu_w, rest_w, binding,
           rail, unsupported, elapsed, cycle_cost=1, supply=FITTED_SUPPLY) -> BudgetState:
    primary, second = rail_amps(cpu_w, rail)
    return BudgetState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        cpu_watts=cpu_w,
        gpu_watts=gpu_w,
        rest_watts=rest_w,
        psu_rating_watts=psu_of(supply).rating_w,
        cpu_binding=binding,
        primary_rail_amps=primary,
        second_rail_amps=second,
        slot_headroom_watts=SLOT_LIMIT_W - gpu_w,
        unsupported_configurations=unsupported,
        elapsed_seconds=elapsed,
        cycle_cost=cycle_cost,
        **ledger(cpu_w, gpu_w, rest_w, supply),
    )


_CEILING = {
    "turbo": "Intel's turbo limit",
    "rail": "the 18 A rail",
    "total": "the supply's 360 W total",
    "cooler": "the cooler",
    "base": "the processor's base power",
}


def _quiet_steps(s) -> list[BudgetState]:
    """Firmware, boot and idle: no ceiling is near, so either unit reads the same."""
    quiet = _BASE + ["cpu", "ddr5", "gpu", "pcie-slot"]
    return [
        s(2, "post", "Firmware checks the machine", L(
            standard=(
                "Firmware trains the memory and finds the card and drives. About 92 W (illustrative). The "
                "card idles in its slot, which is the only thing that will ever power it."
            ),
            novice=(
                "A small built-in program checks the parts before the operating system starts. About 92 "
                "watts. The graphics card rests in its slot, which supplies all of its power: it has no "
                "cable of its own."
            ),
            expert="POST, ~92 W DC. Card slot-fed.",
        ), _BASE + ["cpu", "ddr5", "gpu", "pcie-slot"], 45, 12, 35, "none", 20),
        s(3, "boot", "The operating system boots from NVMe", L(
            standard="The operating system loads from the M.2 drive: about 100 W (illustrative).",
            novice=(
                "The operating system loads from the solid-state drive. About 100 watts, well inside what "
                "the supply can give."
            ),
            expert="Boot, ~100 W DC.",
        ), _BASE + ["cpu", "ddr5", "nvme", "gpu", "pcie-slot"], 40, 15, 45, "none", 45, 2),
        s(4, "idle", "Idle at the desktop", L(
            standard=(
                "Idle: about 55 W (illustrative). None of the three ceilings is near, so an idle machine "
                "says nothing about them."
            ),
            novice=(
                "The desktop is up and the machine waits, using about 55 watts. None of the limits this "
                "page is about is anywhere close."
            ),
            expert="Idle ~55 W DC.",
        ), list(quiet), 10, 10, 35, "none", 75),
    ]


def simulate(cooler: str = FITTED_COOLER, rail: str = CPU_RAIL,
             supply: str = FITTED_SUPPLY) -> list[BudgetState]:
    """Dark to hours of rendering on the fitted build, under one choice of
    cooler, rail feed and supply."""
    cpu = CPUS[FITTED_CPU]
    gpu = GPUS[FITTED_GPU]
    heatsink = COOLERS[cooler]
    bad = unsupported_count(all_builds(supply))
    if supply != FITTED_SUPPLY:
        return _simulate_small(cooler, rail, supply, bad)

    prep_w, prep_by = burst(cpu, rail, 15, 75)
    ramp_w, ramp_by = burst(cpu, rail, 45, 85)
    peak_w, peak_by = burst(cpu, rail, gpu.board_w, REST_W)
    long_w, long_by = sustained(cpu, heatsink, rail, gpu.board_w, REST_W)
    peak = ledger(peak_w, gpu.board_w, REST_W)
    long = ledger(long_w, gpu.board_w, REST_W)
    amps = rail_amps(peak_w, rail)[0]
    feed = "two 18 A rails" if rail == "two-rail" else "one 18 A rail"

    loaded = _BASE + ["cpu", f"cooler-{cooler}", "ddr5", "nvme", "gpu", "pcie-slot",
                      "sys-fan"]
    quiet = _BASE + ["cpu", "ddr5", "gpu", "pcie-slot"]

    def s(step, phase, label, description, active, c, g, r, by, elapsed, cost=1):
        return _state(step, phase, label, description, active, c, g, r, by, rail, bad, elapsed, cost)

    peak_label = (
        "Peak — the rail, not the processor, sets the burst" if peak_by == "rail"
        else "Peak — the supply's total leaves the processor what the card does not take"
    )
    long_label = f"Hours in — the {heatsink.watts} W cooler sets the watts"

    return [
        s(0, "off", "Plugged in and off", L(
            standard=(
                "A small workstation, 95 mm wide, plugged in and off. This build has a Core Ultra 9 285K "
                f"on the {heatsink.name}, a half-height RTX PRO 4000 Blackwell SFF Edition and Dell's 360 W "
                "supply, whose manual lists three 12 V rails: 18 A, 18 A and 13 A. Every counter reads zero."
            ),
            novice=(
                "This is a slim desktop workstation, only 95 millimetres wide, about the width of a hand. "
                "It is plugged in and switched off. Inside are a powerful processor, the Core Ultra 9 285K, "
                f"a metal cooler sold as the {heatsink.name}, a short graphics card and a 360 watt power "
                "supply. Three limits will matter later, and none of them is the number printed on the "
                "supply. All the counters read zero."
            ),
            expert=f"Off. 285K, {heatsink.watts} W cooler, PRO 4000 SFF, 360 W (12 V: 18/18/13 A).",
        ), [], 0, 0, 0, "none", 0),
        s(1, "power", "Power on — the supply's rails come up", L(
            standard=(
                "The supply's 12 V rails come up and the board and fans start. The sum is about 38 W "
                "(illustrative). The wall figure is the sum divided by the supply's efficiency at that load."
            ),
            novice=(
                "The power button. The supply starts turning mains electricity into the steady 12 volt kind "
                "the parts use, along separate lines called rails. Very little is being drawn yet, about "
                "38 watts. The wall always gives a little more than the parts receive."
            ),
            expert="Rails up, ~38 W DC.",
        ), list(_BASE), 5, 8, 25, "none", 2, 2),
        *_quiet_steps(s),
        s(5, "prepare", f"The job starts — the processor bursts to {prep_w:g} W", L(
            standard=(
                f"A render starts and the processor goes first. It asks for Intel's 250 W and gets "
                f"{prep_w:g} W, held by {_CEILING[prep_by]}. The regulator draws from {feed}, taken here "
                "at 90% efficiency (both the feed and the efficiency are assumptions)."
            ),
            novice=(
                f"A big job starts. The processor would like to use 250 watts and gets {prep_w:g}. What "
                f"holds it there is {_CEILING[prep_by]}. Which of the supply's lines feeds the processor "
                "is not something Dell has published, so this page assumes it and lets you change it."
            ),
            expert=f"CPU burst {prep_w:g} W, bound by {prep_by}.",
        ), _BASE + ["cpu", f"cooler-{cooler}", "ddr5", "nvme", "gpu", "pcie-slot", "sys-fan"],
            prep_w, 15, 75, prep_by, 90),
        s(6, "ramp", "The graphics card ramps inside its slot", L(
            standard=(
                f"The card climbs to about 45 W, all of it through the x16 slot. The processor holds "
                f"{ramp_w:g} W, held by {_CEILING[ramp_by]}."
            ),
            novice=(
                f"The graphics card takes on work. All its power arrives through the slot it sits in, which "
                f"can give at most 75 watts. The processor is at {ramp_w:g} watts."
            ),
            expert=f"GPU ~45 W slot-fed; CPU {ramp_w:g} W ({ramp_by}).",
        ), list(loaded), ramp_w, 45, 85, ramp_by, 105),
        s(7, "peak", peak_label, L(
            standard=(
                f"All at once: the card at its 70 W, {SLOT_LIMIT_W - gpu.board_w} W under the slot's limit; "
                f"the processor at {peak_w:g} W, held by {_CEILING[peak_by]} and not by its own 250 W; "
                f"{REST_W} W for the rest (an estimate). The sum is {peak['dc_watts']:g} W of 360, "
                f"{peak['headroom_watts']:g} W spare, with {amps:g} A on 12VA. Without any cap the same "
                "build would ask 410 W."
            ),
            novice=(
                f"This is the busiest moment. The graphics card uses its full 70 watts, which its slot can "
                f"just carry. The processor gets {peak_w:g} watts instead of 250, because of "
                f"{_CEILING[peak_by]}. With {REST_W} watts guessed for everything else, the machine uses "
                f"{peak['dc_watts']:g} of the supply's 360 watts. If nothing held the processor back, the "
                "same parts would ask for 410, more than the supply can give."
            ),
            expert=(
                f"CPU {peak_w:g} ({peak_by}) + GPU 70 + rest {REST_W} = {peak['dc_watts']:g}/360 W; "
                f"12VA {amps:g} A. Uncapped: 410 W."
            ),
        ), list(loaded), peak_w, gpu.board_w, REST_W, peak_by, 108),
        s(8, "sustained", long_label, L(
            standard=(
                f"Hours later the heatsink is warm and the processor is at {long_w:g} W, held by "
                f"{_CEILING[long_by]}. The card is still at 70 W. The sum is {long['dc_watts']:g} W. The "
                "change is drawn here as one step; the chart below shows how it unfolds."
            ),
            novice=(
                f"Hours into the job the cooler has warmed up, and the processor runs at {long_w:g} watts. "
                f"The thing holding it there is {_CEILING[long_by]}. The graphics card is still at full "
                f"power, and the machine uses {long['dc_watts']:g} watts in all."
            ),
            expert=f"CPU {long_w:g} ({long_by}); DC {long['dc_watts']:g} W held.",
        ), list(loaded), long_w, gpu.board_w, REST_W, long_by, 10908, 6),
        s(9, "done", "The job ends — and two questions stay open", L(
            standard=(
                "Back to idle. Every build the configurator offers has a card the slot can power. Two "
                "questions Dell has not answered remain: which rail feeds the processor, and whether the "
                "firmware lowers the processor's limits for the cooler or the chassis."
            ),
            novice=(
                "The job ends and the machine rests again. Every graphics card Dell offers here can be "
                "powered by the slot. Two things are still unknown from Dell's own documents: which of the "
                "supply's lines feeds the processor, and whether the machine is set to hold the processor "
                "back on its own."
            ),
            expert="Idle. Unsupported builds 0. Open: CPU rail mapping; per-cooler PL1/PL2.",
        ), list(quiet), 10, 10, 35, "none", 10925),
    ]


def _simulate_small(cooler: str, rail: str, supply: str, bad: int) -> list[BudgetState]:
    """The same job on the manual's smaller unit, where the total binds first."""
    cpu = CPUS[FITTED_CPU]
    gpu = GPUS[FITTED_GPU]
    heatsink = COOLERS[cooler]
    unit = psu_of(supply)
    rating = unit.rating_w

    prep_w, prep_by = burst(cpu, rail, 15, 75, supply)
    ramp_w, ramp_by = burst(cpu, rail, 45, 85, supply)
    peak_w, peak_by = burst(cpu, rail, gpu.board_w, REST_W, supply)
    long_w, long_by = sustained(cpu, heatsink, rail, gpu.board_w, REST_W, supply)
    peak = ledger(peak_w, gpu.board_w, REST_W, supply)
    long = ledger(long_w, gpu.board_w, REST_W, supply)
    amps = rail_amps(peak_w, rail)[0]
    ceiling = dict(_CEILING, total=f"the supply's {rating} W total")

    live = [r for r in _BASE if r != "rail-12vc"]
    loaded = live + ["cpu", f"cooler-{cooler}", "ddr5", "nvme", "gpu", "pcie-slot", "sys-fan"]

    def s(step, phase, label, description, active, c, g, r, by, elapsed, cost=1):
        return _state(step, phase, label, description, [a for a in active if a != "rail-12vc"],
                      c, g, r, by, rail, bad, elapsed, cost, supply)

    long_label = (
        f"Hours in — the {heatsink.watts} W cooler sets the watts" if long_by == "cooler"
        else "Hours in — the supply's total still sets the watts"
    )

    return [
        s(0, "off", "Plugged in and off", L(
            standard=(
                "The same small workstation with the manual's other supply, the 260 W Bronze unit, with "
                "rails of 18 A and 16 A. It is not on the US configurator, and Dell does not say which "
                "cards it ships beside. Every counter reads zero."
            ),
            novice=(
                "The same slim computer with a smaller power supply, rated at 260 watts. Dell's manual "
                "lists it, but it was not on the US configurator, so this pairing may not be on sale. It "
                "is plugged in and switched off, and all the counters read zero."
            ),
            expert="Off. 285K, PRO 4000 SFF, 260 W Bronze (18/16 A). Not on the US configurator.",
        ), [], 0, 0, 0, "none", 0),
        s(1, "power", "Power on — the supply's rails come up", L(
            standard=(
                "The two 12 V rails come up and the board and fans start. The sum is about 38 W "
                "(illustrative). A Bronze unit loses more on the way than the Platinum one does."
            ),
            novice=(
                "The power button. This supply has two output lines. About 38 watts are drawn, and because "
                "it is a less efficient model, a little more of the wall's power is lost as heat."
            ),
            expert="Two rails up, ~38 W DC, Bronze losses.",
        ), list(_BASE), 5, 8, 25, "none", 2, 2),
        *_quiet_steps(s),
        s(5, "prepare", f"The job starts — the processor bursts to {prep_w:g} W", L(
            standard=(
                f"A render starts and the processor goes first. It asks for Intel's 250 W and gets "
                f"{prep_w:g} W, held by {ceiling[prep_by]}: with the card still nearly idle, that is what "
                "is left. No rail comes close."
            ),
            novice=(
                f"A big job starts. The processor would like to use 250 watts and gets {prep_w:g}, because "
                f"of {ceiling[prep_by]}. On this supply it makes no difference how the processor is wired: "
                "there simply is not enough in total."
            ),
            expert=f"CPU burst {prep_w:g} W, bound by {prep_by}.",
        ), loaded, prep_w, 15, 75, prep_by, 90),
        s(6, "ramp", "The graphics card ramps inside its slot", L(
            standard=(
                f"The card climbs to about 45 W and the rest to 85 W. The processor gives the watts up and "
                f"holds {ramp_w:g} W, held by {ceiling[ramp_by]}."
            ),
            novice=(
                f"As the graphics card takes on work, the processor has to give power back. It drops to "
                f"{ramp_w:g} watts."
            ),
            expert=f"GPU ~45 W; CPU {ramp_w:g} W ({ramp_by}).",
        ), loaded, ramp_w, 45, 85, ramp_by, 105),
        s(7, "peak", "Peak — the supply's total leaves the processor what the card does not take", L(
            standard=(
                f"All at once: the card at {gpu.board_w} W, {REST_W} W for the rest (an estimate), and so "
                f"{peak_w:g} W for the processor, under its {cpu.base_w} W base power and far under its "
                f"turbo. The sum is {peak['dc_watts']:g} of {rating} W with {amps:g} A on 12VA. Here the "
                "label on the supply is the first ceiling."
            ),
            novice=(
                f"The busiest moment. The graphics card takes {gpu.board_w} watts and everything else is "
                f"guessed at {REST_W}, so the processor gets the {peak_w:g} watts that are left. That is "
                "less than its everyday rating. On this supply the number printed on the box is what holds "
                "the machine back."
            ),
            expert=(
                f"CPU {peak_w:g} ({peak_by}) + GPU {gpu.board_w} + rest {REST_W} = "
                f"{peak['dc_watts']:g}/{rating} W; 12VA {amps:g} A."
            ),
        ), loaded, peak_w, gpu.board_w, REST_W, peak_by, 108),
        s(8, "sustained", long_label, L(
            standard=(
                f"Hours later the processor is at {long_w:g} W, held by {ceiling[long_by]}. The card is "
                f"still at {gpu.board_w} W. The sum is {long['dc_watts']:g} W."
            ),
            novice=(
                f"Hours into the job the processor runs at {long_w:g} watts. The thing holding it there is "
                f"{ceiling[long_by]}. The machine uses {long['dc_watts']:g} watts in all."
            ),
            expert=f"CPU {long_w:g} ({long_by}); DC {long['dc_watts']:g} W held.",
        ), loaded, long_w, gpu.board_w, REST_W, long_by, 10908, 6),
        s(9, "done", "The job ends — and two questions stay open", L(
            standard=(
                "Back to idle. Two questions remain for this unit: whether Dell ships it with a 70 W card, "
                "and what the firmware really caps the processor at."
            ),
            novice=(
                "The job ends and the machine rests. Two things are not known: whether Dell sells this "
                "smaller supply with a card this big, and how hard the machine actually holds the "
                "processor back."
            ),
            expert="Idle. Open: 260 W card pairing; firmware cap.",
        ), live + ["cpu", "ddr5", "gpu", "pcie-slot"], 10, 10, 35, "none", 10925),
    ]
