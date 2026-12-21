"""Pure power-budget engine for the Dell Pro Max Tower T2.

``simulate()`` returns the deterministic trace of a tower workstation going
from dark to hours of GPU rendering, with every step's power drawn up as a
ledger. Same purity rule as every other twin in this repo: no FastAPI, no
IO, no timers, no randomness — the frontend owns the playback clock, and
each ``BudgetState`` is plain data the renderer consumes.

The one idea is **the power budget**. One supply feeds everything, it has a
rated DC output, and on every step

    DC   = CPU + GPU + rest
    wall = DC / efficiency(DC / rating)
    headroom = rating - DC          over = max(0, DC - rating)

``over_budget_watts`` is zero on every step of the fitted build (by model
constraint as well as by test). ``fit()`` repeats the peak-step sum for
other supplies and cards, which is where the contrast lives: the same card
on the 360 W supply is over budget by arithmetic.

What is published and what is not. The supply ratings, the processors'
base and turbo power and the cards' maximum board power are Dell's, Intel's
and NVIDIA's figures (see anatomy.py sources). The per-step watts between
those limits, the allowance for "the rest", the efficiency curve below 20%
load and the timings are illustrative. Dell publishes no graphics-card
versus supply matrix for this machine, so ``fit()`` is a necessary test —
a sum compared with a rating — and not Dell's configurator.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit import eightyplus

from .leveling import L
from .models import BudgetState, EfficiencyPoint, FitRow


class Psu(NamedTuple):
    id: str
    name: str
    rating_w: int


class Cpu(NamedTuple):
    id: str
    name: str
    base_w: int    # Intel's Processor Base Power
    turbo_w: int   # Intel's Maximum Turbo Power


class Gpu(NamedTuple):
    id: str
    name: str
    board_w: int   # NVIDIA's maximum power consumption for the card


# Dell's spec sheet and owner's manual list 360, 500 and 1500 W supplies, all
# 80 PLUS Platinum. Dell's US configurator also lists a 750 W unit.
PSUS: dict[str, Psu] = {
    p.id: p
    for p in (
        Psu("psu-360", "360 W Platinum", 360),
        Psu("psu-500", "500 W Platinum", 500),
        Psu("psu-750", "750 W Platinum", 750),
        Psu("psu-1500", "1500 W Platinum", 1500),
    )
}

# Intel's product brief for Core Ultra 200S desktop processors.
CPUS: dict[str, Cpu] = {
    c.id: c
    for c in (
        Cpu("ultra5-245", "Core Ultra 5 245", 65, 121),
        Cpu("ultra9-285", "Core Ultra 9 285", 65, 182),
        Cpu("ultra9-285k", "Core Ultra 9 285K", 125, 250),
    )
}

# NVIDIA's professional desktop GPU page (maximum power consumption).
GPUS: dict[str, Gpu] = {
    g.id: g
    for g in (
        Gpu("rtx-a1000", "RTX A1000", 50),
        Gpu("rtx-pro-2000", "RTX PRO 2000 Blackwell", 70),
        Gpu("rtx-pro-4000", "RTX PRO 4000 Blackwell", 145),
        Gpu("rtx-pro-4500", "RTX PRO 4500 Blackwell", 200),
        Gpu("rtx-pro-5000", "RTX PRO 5000 Blackwell", 300),
        Gpu("rtx-pro-6000", "RTX PRO 6000 Blackwell Workstation Edition", 600),
    )
}

# The build the trace plays: the largest supply, the 125 W K-series
# processor Dell runs at 250 W, and the 600 W card.
FITTED_PSU = "psu-1500"
FITTED_CPU = "ultra9-285k"
FITTED_GPU = "rtx-pro-6000"

CPU_PEAK_W = CPUS[FITTED_CPU].turbo_w   # 250
GPU_PEAK_W = GPUS[FITTED_GPU].board_w   # 600

# Everything that is not the processor or the graphics card: motherboard and
# chipset, DDR5, NVMe drives, fans, USB ports. Illustrative allowance, the
# same for every build so the comparison is like for like.
REST_ALLOWANCE_W = 90

# Connector ratings from the PCI Express card specification: a x16 slot can
# deliver up to 75 W, and the 16-pin 12V-2x6 input on a card up to 600 W.
SLOT_LIMIT_W = 75
AUX_LIMIT_W = 600

# 80 PLUS Platinum minimum efficiency at 115 V: 20%, 50% and 100% load
# (90, 92 and 89%), read from twinkit's table (DCI-275), not typed here.
CERTIFIED_POINTS: tuple[tuple[float, float], ...] = tuple(
    eightyplus.points(eightyplus.SupplyCurve("platinum", "115v-internal"))
)
# Below 20% the programme certifies nothing for Platinum; these points are
# an illustrative estimate of how a large supply behaves when barely loaded.
_LIGHT_LOAD_POINTS: tuple[tuple[float, float], ...] = (
    (0.00, 0.70),
    (0.05, 0.78),
    (0.10, 0.85),
)
_CURVE = _LIGHT_LOAD_POINTS + CERTIFIED_POINTS


def _interpolate(curve: tuple[tuple[float, float], ...], load_fraction: float) -> float:
    x = max(0.0, load_fraction)
    if x >= curve[-1][0]:
        return curve[-1][1]
    for (x0, y0), (x1, y1) in zip(curve, curve[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return curve[-1][1]


def efficiency(load_fraction: float) -> float:
    """The supply's conversion efficiency at a DC load given as a fraction of
    its rating: straight lines between the points above. Pure arithmetic."""
    return _interpolate(_CURVE, load_fraction)


def efficiency_curve() -> list[EfficiencyPoint]:
    """The points ``efficiency`` interpolates, as data the page can draw
    (DCI-271): the light-load estimates, then the certified minimums."""
    return [
        EfficiencyPoint(
            load_percent=round(x * 100, 2),
            efficiency_percent=round(y * 100, 2),
            estimated=(x, y) not in CERTIFIED_POINTS,
        )
        for x, y in _CURVE
    ]


# The other edge of the light-load band (TI-017). One Dell 500 W Platinum unit
# (H500ES240-00, tested 2024-08-23 at 115 V) measured 87.09% at 5% load and
# 89.74% at 10%: https://clearesult.com/80plus/sites/80plus/files/manufacturer-certificate/DELL_H500ES240-00_500W_SOCE%207515_Report.pdf
# Nothing says it is a unit this tower ships, so it bounds the estimate and
# does not replace it. From 20% up both edges are the certified minimums.
_LIGHT_LOAD_HIGH_POINTS: tuple[tuple[float, float], ...] = (
    (0.00, 0.70),
    (0.05, 0.8709),
    (0.10, 0.8974),
)
_CURVE_HIGH = _LIGHT_LOAD_HIGH_POINTS + CERTIFIED_POINTS


def efficiency_high(load_fraction: float) -> float:
    """``efficiency`` with the light-load span taken from the one test report."""
    return _interpolate(_CURVE_HIGH, load_fraction)


def peak_dc(cpu_peak_w: int, gpu_peak_w: int, rest_w: int = REST_ALLOWANCE_W) -> int:
    """The worst-case DC load of a build: both big parts at their published
    limits at once, plus the allowance for everything else."""
    return cpu_peak_w + gpu_peak_w + rest_w


def ledger(cpu_w: int, gpu_w: int, rest_w: int, rating_w: int) -> dict[str, float]:
    """One step's power ledger against a supply of the given rating."""
    dc = cpu_w + gpu_w + rest_w
    eta = efficiency(dc / rating_w)
    wall = round(dc / eta) if dc else 0
    return {
        "dc_watts": dc,
        "headroom_watts": rating_w - dc,
        "over_budget_watts": max(0, dc - rating_w),
        "load_percent": round(100 * dc / rating_w),
        "efficiency_percent": round(eta * 100, 1),
        "wall_watts": wall,
        "loss_watts": wall - dc,
    }


def fit(psu_id: str, cpu_id: str, gpu_id: str) -> FitRow:
    """The peak-step sum for one build, compared with its supply's rating."""
    psu, cpu, gpu = PSUS[psu_id], CPUS[cpu_id], GPUS[gpu_id]
    dc = peak_dc(cpu.turbo_w, gpu.board_w)
    return FitRow(
        psu_id=psu.id, psu_name=psu.name, psu_rating_watts=psu.rating_w,
        cpu_id=cpu.id, cpu_name=cpu.name, cpu_peak_watts=cpu.turbo_w,
        gpu_id=gpu.id, gpu_name=gpu.name, gpu_peak_watts=gpu.board_w,
        rest_watts=REST_ALLOWANCE_W,
        peak_dc_watts=dc,
        headroom_watts=psu.rating_w - dc,
        over_budget_watts=max(0, dc - psu.rating_w),
        fits=dc <= psu.rating_w,
        fitted=(psu_id, cpu_id, gpu_id) == (FITTED_PSU, FITTED_CPU, FITTED_GPU),
    )


def wall_watts(psu_id: str, dc_w: float, *, high: bool = False) -> float | None:
    """Unrounded wall draw of a supply at a DC load; ``None`` when the load is
    above its rating, because that supply cannot run it."""
    rating = PSUS[psu_id].rating_w
    if dc_w > rating:
        return None
    if dc_w <= 0:
        return 0.0
    return dc_w / (efficiency_high if high else efficiency)(dc_w / rating)


def annual_kwh(
    psu: str, idle_dc: float, load_dc: float,
    idle_hours: float, load_hours: float, days: float,
) -> float | None:
    """Wall energy over a year of like days: hours per day at the idle load
    and at the working load. ``None`` when either load is above the rating."""
    idle, load = wall_watts(psu, idle_dc), wall_watts(psu, load_dc)
    if idle is None or load is None:
        return None
    return days * (idle_hours * idle + load_hours * load) / 1000


def upgrade_room(psu: str, cpu: str) -> Gpu | None:
    """The largest card in the list that ``fit()`` accepts on this supply with
    this processor; ``None`` when none does. A power sum, nothing more."""
    ok = [g for g in GPUS.values() if fit(psu, cpu, g.id).fits]
    return max(ok, key=lambda g: g.board_w) if ok else None


# The builds the trace page compares: every supply at least once, each with
# a build that fits and one that does not, ending on the fitted build.
MATRIX_BUILDS: tuple[tuple[str, str, str], ...] = (
    ("psu-360", "ultra5-245", "rtx-a1000"),
    ("psu-360", "ultra9-285", "rtx-pro-2000"),
    ("psu-360", "ultra9-285", "rtx-pro-4000"),
    ("psu-360", "ultra9-285k", "rtx-pro-6000"),
    ("psu-500", "ultra9-285", "rtx-pro-4500"),
    ("psu-500", "ultra9-285k", "rtx-pro-4500"),
    ("psu-750", "ultra9-285k", "rtx-pro-5000"),
    ("psu-750", "ultra9-285k", "rtx-pro-6000"),
    ("psu-1500", "ultra9-285k", "rtx-pro-6000"),
)


def fit_matrix() -> list[FitRow]:
    return [fit(*build) for build in MATRIX_BUILDS]


_BASE = ["ac-inlet", "psu", "rail-12v", "board"]
_LOADED = _BASE + [
    "cpu", "cpu-cooler", "ddr5", "nvme", "gpu", "pcie-slot", "gpu-cables",
]


def _state(
    step: int,
    phase: str,
    label: str,
    description: str,
    active: list[str],
    cpu_w: int,
    gpu_w: int,
    rest_w: int,
    elapsed: int,
    cycle_cost: int = 1,
) -> BudgetState:
    rating = PSUS[FITTED_PSU].rating_w
    return BudgetState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        cpu_watts=cpu_w,
        gpu_watts=gpu_w,
        rest_watts=rest_w,
        psu_rating_watts=rating,
        elapsed_seconds=elapsed,
        cycle_cost=cycle_cost,
        **ledger(cpu_w, gpu_w, rest_w, rating),
    )


def simulate() -> list[BudgetState]:
    """Dark to hours of rendering, every step a closed power ledger."""
    cpu = CPUS[FITTED_CPU]
    gpu = GPUS[FITTED_GPU]
    return [
        _state(
            0, "off", "Under the desk, switched off",
            L(
                novice=(
                    "The tower stands under a desk, plugged into the wall and "
                    "switched off. Inside it is one box that matters more "
                    "than it looks: the power supply. It turns the wall's "
                    "electricity into the kind the parts use, and it can "
                    "only deliver so much. In this machine the limit is "
                    "1,500 watts, the largest of the supplies Dell offers "
                    "for this model. That choice was made on the order form, "
                    "before the machine was built. Every counter reads zero. "
                    "One of them, the watts over budget, is meant to stay "
                    "there for the whole story."
                ),
                plain=(
                    "A tower workstation, plugged in and off. Its power "
                    "supply is rated for 1,500 W of output, the largest of "
                    "the options Dell lists for the Pro Max Tower T2 (the "
                    "others are 360 W, 500 W and, on Dell's US configurator, "
                    "750 W). The rating is the ceiling for everything inside "
                    "the case added together, and it was fixed when the "
                    "machine was ordered. The counters read zero. (A real "
                    "supply draws a little standby power when off; the trace "
                    "leaves it out.)"
                ),
                standard=(
                    "A fixed tower, plugged in and off. This build has the "
                    "1,500 W supply, a Core Ultra 9 285K and an RTX PRO 6000 "
                    "Blackwell Workstation Edition: the largest supply, the "
                    "hungriest processor and the hungriest card Dell lists "
                    "for the Pro Max Tower T2. The supply's rating is the one "
                    "number every other part has to fit under, and it was "
                    "chosen at purchase. The ledger this trace keeps is DC "
                    "load = CPU + GPU + rest, headroom = rating minus that, "
                    "and one counter that exists to be zero: watts over "
                    "budget. Standby draw while off is real and small, and "
                    "is not modelled."
                ),
                technical=(
                    "Soft-off. Build: 1500 W 80 PLUS Platinum supply, Core "
                    "Ultra 9 285K (125 W base, 250 W turbo), RTX PRO 6000 "
                    "Blackwell WS (600 W). Ledger per step: dc = cpu + gpu + "
                    "rest; headroom = rating - dc; over = max(0, dc - "
                    "rating), constrained to 0. Standby rail not modelled."
                ),
                expert="Off. 1500 W / 285K / RTX PRO 6000. Ledger zeroed; over-budget pinned to 0.",
            ),
            [], 0, 0, 0, 0,
        ),
        _state(
            1, "power",
            L(
                standard="Power on — the supply's 12 V rails come up",
                novice="The power button — the supply wakes and feeds the board",
            ),
            L(
                novice=(
                    "Someone presses the power button. The supply starts "
                    "converting the wall's alternating current into steady "
                    "12 volt power and sends it to the motherboard, which "
                    "wakes the fans and the small chips that run the board. "
                    "Almost nothing is being used yet: about 40 watts out of "
                    "1,500. Notice a second number, the watts taken from the "
                    "wall. It is always a little higher than what the parts "
                    "receive, because the supply loses some energy as heat "
                    "while converting. When a big supply is this lightly "
                    "loaded, that loss is a large share."
                ),
                plain=(
                    "The supply brings up its 12 V outputs and the "
                    "motherboard, fans and controllers start. The DC load is "
                    "about 40 W (illustrative), under 3% of the rating. The "
                    "wall draw is higher than the DC load because no supply "
                    "converts perfectly: wall power is DC power divided by "
                    "efficiency. A 1,500 W supply at 3% load is far below "
                    "the range where its efficiency is certified, so the "
                    "share lost as heat is at its largest here."
                ),
                standard=(
                    "The supply's 12 V rails come up and the board, fans and "
                    "controllers start: about 40 W of DC load (illustrative) "
                    "against a 1,500 W rating. The wall figure is the DC "
                    "load divided by the supply's efficiency at that load. "
                    "80 PLUS Platinum certifies 90%, 92% and 89% at 20%, 50% "
                    "and 100% load (115 V); below 20% nothing is certified, "
                    "and the twin uses an illustrative curve that falls "
                    "away. That is the quiet cost of a big supply: the "
                    "headroom that will matter later is paid for with poor "
                    "efficiency whenever the machine is doing little."
                ),
                technical=(
                    "Main rails up; board, fans, controllers. dc ~40 W "
                    "(illustrative), ~3% load. wall = dc / eta(load); eta "
                    "pinned to Platinum's 115 V points at 20/50/100% "
                    "(90/92/89%), illustrative below 20%. Light-load "
                    "efficiency is the cost of oversizing."
                ),
                expert="Rails up, ~40 W DC, ~3% load. wall = dc/eta; eta uncertified below 20%.",
            ),
            list(_BASE), 5, 10, 25, 2,
        ),
        _state(
            2, "post", "Firmware trains the memory and finds the devices",
            L(
                novice=(
                    "Before the operating system starts, a small built-in "
                    "program called firmware checks the machine. It wakes "
                    "the processor, tests and tunes the memory, and finds "
                    "the graphics card and the drives. The processor works "
                    "moderately hard for this, and the graphics card is "
                    "awake but resting. A resting card takes so little that "
                    "the slot it is plugged into can power it alone; its "
                    "separate power cables are not needed yet. The total is "
                    "about 135 watts, still under a tenth of what the supply "
                    "can give."
                ),
                plain=(
                    "Firmware runs its power-on self-test: it brings up the "
                    "processor, trains the DDR5 memory (tunes the timing of "
                    "each module) and enumerates the graphics card and the "
                    "NVMe drives. The idle card draws about 25 W, which the "
                    "PCIe slot can supply by itself (a x16 slot is good for "
                    "75 W), so the auxiliary graphics cables carry nothing "
                    "yet. DC load is about 135 W (illustrative), 9% of the "
                    "rating."
                ),
                standard=(
                    "POST: the processor comes out of reset, firmware trains "
                    "the DDR5 and enumerates the PCIe devices. The card is "
                    "present but idle at about 25 W, inside the 75 W a x16 "
                    "slot can deliver, so its auxiliary cables are dark: "
                    "they light in this trace only when the card asks for "
                    "more than the slot gives. DC load is about 135 W "
                    "(illustrative), 9% of the rating, with headroom of "
                    "1,365 W. Nothing so far would trouble the smallest "
                    "supply Dell offers; the difference between supplies "
                    "does not show at boot."
                ),
                technical=(
                    "POST: CPU out of reset, DDR5 training, PCIe "
                    "enumeration. GPU idle ~25 W, within the slot's 75 W; "
                    "aux cables unloaded. dc ~135 W (illustrative), 9% "
                    "load. A 360 W unit would carry this step too."
                ),
                expert="POST. ~135 W DC. GPU slot-fed, aux dark. Supplies indistinguishable here.",
            ),
            _BASE + ["cpu", "ddr5", "gpu", "pcie-slot"], 65, 25, 45, 22,
            cycle_cost=2,
        ),
        _state(
            3, "boot", "The operating system boots from NVMe",
            L(
                novice=(
                    "The operating system loads from the solid-state drive: "
                    "Windows 11 or a version of Linux, depending on how the "
                    "machine was ordered. The drive is busy, the processor "
                    "is busy in short bursts, and the graphics card draws "
                    "the first picture on the monitor. The whole machine is "
                    "using about 140 watts. A reading lamp's worth of that "
                    "is being lost as heat inside the supply."
                ),
                plain=(
                    "The OS boots from the M.2 NVMe drive (Dell offers "
                    "Windows 11 and Linux on this model). Processor, memory, "
                    "drive and the card's display output are all active, "
                    "none of them heavily: about 140 W of DC load "
                    "(illustrative). The wall draw is roughly a fifth higher "
                    "than that, because the supply is still below a tenth "
                    "of its rating."
                ),
                standard=(
                    "The OS boots from NVMe. Everything is awake and nothing "
                    "is working hard: about 140 W of DC load (illustrative), "
                    "a little over 9% of the rating. The ledger still "
                    "closes the same way it will at full load: three terms "
                    "summed, the sum subtracted from the rating, and the "
                    "wall draw found by dividing by an efficiency that is "
                    "still in the uncertified part of the curve."
                ),
                technical=(
                    "Boot from M.2 NVMe. dc ~140 W (illustrative), ~9% "
                    "load, eta ~84% (illustrative region). Ledger identities "
                    "unchanged from idle to full load."
                ),
                expert="Boot from NVMe. ~140 W DC, ~9% load.",
            ),
            _BASE + ["cpu", "ddr5", "nvme", "gpu", "pcie-slot"], 55, 30, 55, 50,
            cycle_cost=2,
        ),
        _state(
            4, "idle", "Idle at the desktop — the budget almost untouched",
            L(
                novice=(
                    "The desktop appears and the machine settles. This is "
                    "how a workstation spends much of its life: waiting. The "
                    "processor sips power, the graphics card holds a still "
                    "picture, and the total is about 85 watts. The supply "
                    "could give nearly eighteen times that. If idling were "
                    "all this machine ever did, the smallest supply would "
                    "have been plenty, and it would even waste a little "
                    "less, because supplies work most efficiently when they "
                    "are moderately loaded, and this one is barely loaded "
                    "at all."
                ),
                plain=(
                    "At the idle desktop the processor and the card both "
                    "drop to their low-power states: about 85 W of DC load "
                    "(illustrative), under 6% of the rating, with more than "
                    "1,400 W of headroom. This is the honest cost of a large "
                    "supply. At 6% load its efficiency is at its worst "
                    "(about 79% here, illustrative), where a 360 W supply "
                    "carrying the same 85 W would be above 20% load and "
                    "inside its certified range."
                ),
                standard=(
                    "Idle: about 85 W DC (illustrative), under 6% of the "
                    "rating, headroom above 1,400 W. Two things are worth "
                    "seeing here. First, idle says nothing about which "
                    "supply a build needs; all four would carry it. Second, "
                    "headroom is not free. A 1,500 W supply at 6% load sits "
                    "in the worst part of its efficiency curve (about 79% in "
                    "this model, illustrative), while the same 85 W on the "
                    "360 W supply would be 24% load, inside the certified "
                    "90% region. The big supply is bought for the next four "
                    "steps, and it pays for them here."
                ),
                technical=(
                    "Idle: dc ~85 W (illustrative), <6% load, eta ~79% "
                    "(illustrative; uncertified below 20%). The same load is "
                    "24% of a 360 W unit, inside Platinum's certified range. "
                    "Oversizing costs light-load efficiency."
                ),
                expert="Idle ~85 W DC, <6% load, eta ~79% (illustrative). Oversizing tax.",
            ),
            _BASE + ["cpu", "ddr5", "gpu", "pcie-slot"], 15, 25, 45, 80,
        ),
        _state(
            5, "prepare", "The job starts — the processor bursts to 250 W",
            L(
                novice=(
                    "Someone starts a big job: rendering a film-quality "
                    "image, or training an AI model. The first part of the "
                    "work belongs to the processor. It has to load the "
                    "scene from the drive and organise it before the "
                    "graphics card can begin. The processor jumps to its "
                    "top power, 250 watts, and its cooler speeds up to carry "
                    "the heat away. The label on this processor says 125 "
                    "watts, but that is its everyday figure; chips like "
                    "this are allowed to use about twice as much when "
                    "working flat out, and Dell says this tower lets it do "
                    "so for as long as it likes. The total is now about 365 "
                    "watts. Notice that this is already more than the "
                    "smallest supply could give."
                ),
                plain=(
                    "A render or training job starts, and the first stage "
                    "is processor work: reading the scene from NVMe and "
                    "building the data structures the card will use. The "
                    "Core Ultra 9 285K goes to its maximum turbo power, "
                    "250 W (Intel's figure; its base power is 125 W). Dell's "
                    "spec sheet says this tower runs a 125 W processor at "
                    "250 W with unlimited turbo duration, so this is not a "
                    "brief spike. DC load is about 365 W (illustrative): "
                    "already past the 360 W supply's whole rating, with the "
                    "card still idle."
                ),
                standard=(
                    "The job starts on the processor: scene load and "
                    "acceleration-structure build. The 285K goes to Intel's "
                    "maximum turbo power of 250 W, twice its 125 W base "
                    "power, and Dell's spec sheet states the tower supports "
                    "a 125 W processor running at 250 W with unlimited turbo "
                    "duration (Dell's claim). So the 250 W is a level the "
                    "supply must be able to hold, not a transient to ride "
                    "out. DC load is about 365 W (illustrative). The card "
                    "has not started, and the sum already exceeds the 360 W "
                    "supply's rating: with this processor, that supply is "
                    "out of budget before any graphics card is counted."
                ),
                technical=(
                    "CPU-bound prepare: 285K at MTP 250 W (PBP 125 W); Dell "
                    "states unlimited turbo duration at 250 W, so treat it "
                    "as continuous. GPU ~45 W, slot-fed. dc ~365 W "
                    "(illustrative), 24% load, inside the certified "
                    "efficiency range for the first time. Exceeds a 360 W "
                    "rating with the GPU idle."
                ),
                expert="Prepare: CPU at 250 W MTP, held (Dell: unlimited tau). ~365 W DC, GPU idle.",
            ),
            _BASE + ["cpu", "cpu-cooler", "ddr5", "nvme", "gpu", "pcie-slot"],
            cpu.turbo_w, 45, 70, 95,
        ),
        _state(
            6, "ramp", "The graphics card ramps — its own cables start to carry",
            L(
                novice=(
                    "Now the graphics card takes over the heavy work and "
                    "its power climbs quickly. The slot it sits in can give "
                    "it at most 75 watts, which is nowhere near enough, so "
                    "the rest arrives through separate cables that run "
                    "straight from the power supply to the card. In the "
                    "drawing those cables light up for the first time. The "
                    "card is at about 380 watts and still rising, the "
                    "processor is still at 250, and the total is about 715 "
                    "watts: nearly half of what the supply can give, and "
                    "close to the load at which it wastes the least."
                ),
                plain=(
                    "The card starts rendering and its draw climbs past "
                    "what the slot can deliver (75 W), so the auxiliary "
                    "graphics cables from the supply now carry most of its "
                    "power. Mid-ramp it is at about 380 W, with the "
                    "processor still at 250 W: about 715 W of DC load "
                    "(illustrative), 48% of the rating. That is close to "
                    "the 50% point where a Platinum supply is certified at "
                    "92%, its best. A 500 W supply would be over budget "
                    "here, and a 750 W one would be nearly full."
                ),
                standard=(
                    "The card ramps. Above 75 W the slot is not enough and "
                    "the auxiliary cables carry the difference, which is "
                    "why they light on this step and not before. Mid-ramp "
                    "the card is near 380 W with the processor still held "
                    "at 250 W: about 715 W DC (illustrative), 48% of the "
                    "rating, beside the 50% point where Platinum certifies "
                    "92%. The supplies now separate. This sum is over the "
                    "500 W rating and within 35 W of the 750 W one, and the "
                    "card is not yet at two-thirds of its board power."
                ),
                technical=(
                    "GPU ramp ~380 W: slot (75 W max) plus auxiliary cables. "
                    "CPU held at 250 W. dc ~715 W (illustrative), 48% load, "
                    "eta ~92%. Exceeds 500 W; 35 W under 750 W."
                ),
                expert="Ramp: GPU ~380 W via slot + aux, CPU 250 W. ~715 W DC, 48% load.",
            ),
            list(_LOADED), cpu.turbo_w, 380, 85, 110,
        ),
        _state(
            7, "peak", "Peak — processor and card at their limits together, and the budget holds",
            L(
                novice=(
                    "This is the moment the supply was chosen for. The "
                    "graphics card reaches its full power, 600 watts, while "
                    "the processor is still at its 250. Add about 90 watts "
                    "for everything else and the machine needs 940 watts. "
                    "The supply can give 1,500, so 560 watts are left over, "
                    "and the over-budget counter still reads zero. Now do "
                    "the same sum for the other supplies Dell offers. The "
                    "360 watt one is short by 580 watts: the card alone "
                    "needs more than it can give. The 500 is short by 440, "
                    "and the 750 by 190. No setting or software changes "
                    "that. The supply picked on the order form decided "
                    "which cards this machine could ever run."
                ),
                plain=(
                    "Both big parts are at their published limits at once: "
                    "the card at 600 W (NVIDIA's maximum for the RTX PRO "
                    "6000 Blackwell Workstation Edition) and the processor "
                    "at 250 W. With a 90 W allowance for everything else "
                    "the DC load is 940 W. Against the 1,500 W rating that "
                    "leaves 560 W of headroom, and over budget is 0. The "
                    "same sum against the other supplies gives 580 W over "
                    "on the 360 W unit, 440 W over on the 500 W and 190 W "
                    "over on the 750 W. That is arithmetic on published "
                    "ratings, not a compatibility table; Dell does not "
                    "publish one for this machine."
                ),
                standard=(
                    "The worst case, both at once: 250 W of processor, "
                    "600 W of card (NVIDIA's maximum power for the RTX PRO "
                    "6000 Blackwell Workstation Edition) and a 90 W "
                    "allowance for the rest (illustrative). DC load 940 W, "
                    "63% of the 1,500 W rating, headroom 560 W, over budget "
                    "0. This is the step the supply was bought for, and the "
                    "contrast is a subtraction: the same 940 W is 580 W "
                    "over the 360 W supply, 440 W over the 500 W and 190 W "
                    "over the 750 W. The card's 600 W by itself is more "
                    "than the two smaller supplies can deliver in total. "
                    "Nothing in firmware or software raises a supply's "
                    "rating, so the choice made at purchase bounds every "
                    "card this chassis will ever hold, unless the supply "
                    "itself is replaced. From the wall this is a little "
                    "over 1 kW, about 9 A on a 115 V circuit."
                ),
                technical=(
                    "Peak: cpu 250 (MTP) + gpu 600 (max board power) + rest "
                    "90 (illustrative allowance) = 940 W DC; 63% load, "
                    "headroom 560 W, over 0; eta ~91%, wall ~1.03 kW. Same "
                    "sum vs other ratings: 360 W, -580; 500 W, -440; 750 W, "
                    "-190. GPU alone exceeds the 360 and 500 W ratings. "
                    "Necessary condition only: connectors, transients and "
                    "per-rail current limits are Dell's to qualify and are "
                    "not modelled."
                ),
                expert="Peak 250 + 600 + 90 = 940 W DC on 1500 W: headroom 560, over 0. 360/500/750 W: -580/-440/-190.",
            ),
            list(_LOADED), cpu.turbo_w, gpu.board_w, REST_ALLOWANCE_W, 112,
        ),
        _state(
            8, "sustained", "Three hours in — the peak is the continuous load",
            L(
                novice=(
                    "Three hours later the job is still running, and "
                    "nothing has eased off. In many computers the processor "
                    "would have been made to slow down after the first "
                    "minute. Dell says this one is allowed to keep going at "
                    "full power indefinitely, and the graphics card renders "
                    "at full power for as long as there is work. So the "
                    "supply is not surviving a brief surge; it is carrying "
                    "940 watts hour after hour. A supply's rating is meant "
                    "for exactly that: what it can deliver continuously. "
                    "Over these three hours about 90 watts have been lost "
                    "as heat inside the supply the whole time, on top of "
                    "the 940 the parts turned into heat themselves. The "
                    "over-budget counter has not moved from zero."
                ),
                plain=(
                    "Three hours into the render the ledger is unchanged: "
                    "250 W of processor, 600 W of card, 90 W of everything "
                    "else, 940 W in total. Dell's unlimited-turbo statement "
                    "means the processor has no time limit that would pull "
                    "it back to 125 W, so the peak is also the continuous "
                    "load. That is the figure a supply's rating is about. "
                    "Headroom is still 560 W and over budget is still 0. "
                    "The supply itself has been dissipating about 90 W as "
                    "heat throughout, which the chassis fans also have to "
                    "remove."
                ),
                standard=(
                    "Three hours in, the load is what it was at the peak: "
                    "940 W DC. On a platform that enforced Intel's base "
                    "power after a turbo window, the processor would have "
                    "dropped to 125 W and the sum to 815 W. Dell states "
                    "unlimited turbo duration at 250 W for this tower "
                    "(Dell's claim), so the twin holds the processor there "
                    "and sizes against the sum of maxima as a continuous "
                    "load, which is what a supply rating describes. It is "
                    "the longest stage of the trace because it is the one "
                    "that tests the rating: seconds at 940 W prove little, "
                    "hours do. Headroom 560 W, over budget 0, on every "
                    "minute of it."
                ),
                technical=(
                    "Sustained: 940 W DC held ~3 h (illustrative duration). "
                    "No PL1 fallback assumed, per Dell's unlimited-turbo "
                    "statement; with a tau-limited CPU the sum would be "
                    "815 W. Supply loss ~90 W continuous. Max dwell: the "
                    "rating is a continuous figure and this is the stage "
                    "that exercises it."
                ),
                expert="Sustained 940 W DC for hours (no PL1 fallback, per Dell). Headroom 560, over 0. Max dwell.",
            ),
            list(_LOADED), cpu.turbo_w, gpu.board_w, REST_ALLOWANCE_W, 10912,
            cycle_cost=6,
        ),
        _state(
            9, "done", "The job ends — back to idle, the ceiling unchanged",
            L(
                novice=(
                    "The job finishes. The graphics card and the processor "
                    "drop back to resting, the fans slow, and the machine "
                    "returns to about 85 watts, the same as before the job "
                    "began. The supply's limit is exactly what it was at "
                    "the start, 1,500 watts, because nothing that happened "
                    "could change it. At no point did the machine ask for "
                    "more than the supply could give. With a smaller supply "
                    "this same job could not have been run with this card "
                    "at all, and that was settled the day the machine was "
                    "ordered."
                ),
                plain=(
                    "The render completes and the draw falls back to idle: "
                    "about 85 W (illustrative), the auxiliary cables "
                    "unloaded again. The rating has been 1,500 W on every "
                    "step and over budget has been 0 on every step. The "
                    "lowest headroom of the run was 560 W. The same run on "
                    "the 750 W supply would have needed 190 W it does not "
                    "have."
                ),
                standard=(
                    "The job ends and the machine returns to idle draw, "
                    "about 85 W (illustrative). Across the whole trace the "
                    "rating never changed, the DC load was always the sum "
                    "of its three terms, headroom never fell below 560 W "
                    "and over budget never left zero. That zero was not "
                    "earned during the run. It was earned on the order "
                    "form, by choosing the one supply whose rating exceeds "
                    "the sum of this processor's and this card's limits."
                ),
                technical=(
                    "Done: back to ~85 W DC (illustrative), aux unloaded. "
                    "Trace-wide: rating constant, dc = cpu + gpu + rest, "
                    "min headroom 560 W, over = 0 on all steps."
                ),
                expert="Done: idle draw. Min headroom 560 W; over-budget 0 throughout.",
            ),
            _BASE + ["cpu", "ddr5", "gpu", "pcie-slot"], 15, 25, 45, 10930,
        ),
    ]
