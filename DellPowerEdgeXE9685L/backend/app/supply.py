"""How warm the coolant can be: supply water to GPU die (DCI-383).

The engine's ledger says where each watt goes. This module asks the question
an operator of a warm-water loop asks first: how warm may the supply be before
the GPUs slow down? A GPU's leakage power grows with its own temperature, so
the die temperature is the fixed point of a loop and not one subtraction::

    T_j = T_in + R_eff * P(T_j, f)
    R_eff = R_jc + foul * R_conv + 1 / (2 * m_dot * c_p)
    P(T, f) = P_d0 * f**alpha + L_ref * exp(k * (T - T_ref))

``spec_supply_temperature.md`` in the component has the derivation: when a
fixed point exists (Lemma 1), which one is stable and how far the leakage
multiplies an extra watt (Lemma 2), why a working governor meets its limit
before the loop runs away and the closed form of the clock it chooses
(Lemma 3), and why a cap on watts is the same thing as a second limit on die
temperature (Lemma 4). ``tools/xe9685l_supply_tables.py`` is a second
implementation that shares no code with this one and reaches each figure
another way; ``tests/test_supply.py`` compares the two.

**Nothing here is a Dell or NVIDIA specification except the 1,000 W.** The
leakage share and slope, the die limit, both thermal resistances, the flow to
each plate, the clock exponent and the lowest clock are estimates; each
constant below says what it rests on, and ``sensitivity`` shows how far the
answer moves with each.

Pure: no I/O, no clock, no randomness. The power-on trace does not read this
module and is unchanged by it.
"""

from __future__ import annotations

import math
from typing import NamedTuple, Optional

from .engine import (
    COOLANT_CP_J_PER_KG_K,
    COOLANT_DENSITY_KG_PER_L,
    FLOW_LPM,
    GPU_FULL_WATTS,
    GPUS_PER_SERVER,
)
from .leveling import L
from .models import (
    SupplyConstant,
    SupplyCurvePoint,
    SupplyFoulingRow,
    SupplyLayoutRow,
    SupplyLimits,
    SupplyPlate,
    SupplyReference,
    SupplyResponse,
    SupplySensitivityRow,
)

# --- the estimates --------------------------------------------------------------

#: Of the engine's 20 L/min, the part taken to reach the eight GPU plates; the
#: rest feeds the two processor plates and the NVLink switch plate. An
#: estimate: Dell publishes no flow. With it, the flow-weighted mix of the
#: branch outlets is the engine's own coolant rise (tested).
GPU_FLOW_LPM = 0.8 * FLOW_LPM
#: The die temperature at which the GPU is taken to draw Dell's 1,000 W.
#: An estimate.
T_REF_C = 65.0
#: Leakage's part of the 1,000 W at ``T_REF_C``. An estimate; NVIDIA
#: publishes none.
LEAK_SHARE = 0.12
#: Leakage doubles every this many kelvin. An estimate.
LEAK_DOUBLING_K = 20.0
#: Switching power goes as clock ** ALPHA along the voltage-frequency curve
#: (P ~ f V^2 with V roughly linear in f). An estimate, usually put at 2.5
#: to 3.
ALPHA = 2.6
#: The die temperature the governor holds. An estimate: NVIDIA reports a
#: GPU's thermal limit as a margin read from the part, not as a published
#: temperature.
T_MAX_C = 88.0
#: The lowest clock the governor may choose. An estimate.
CLOCK_MIN = 0.5
#: Die, interface and plate base, K/W. An estimate.
R_JC_K_PER_W = 0.020
#: Plate fins to fluid, clean, K/W. An estimate. Fouling multiplies this
#: term and no other.
R_CONV_K_PER_W = 0.012

LAYOUTS = ("parallel", "series", "series-low-flow")
#: Supply temperatures the curve is drawn at, degrees C.
CURVE_SUPPLIES = tuple(float(t) for t in range(20, 66))
FOULING_ROWS = (1.0, 1.5, 2.0, 3.0)


class ThermalChain(NamedTuple):
    """Water to die for one plate."""

    r_jc_k_per_w: float
    r_conv_k_per_w: float            # with fouling already applied
    flow_lpm: float                  # through this plate
    rho_kg_per_l: float
    cp_j_per_kg_k: float
    #: Plates one after another on the path (1 is a plate with its own feed).
    plates: int = 1
    #: True for a plate base at one temperature (effectiveness form); False
    #: for the mean-fluid form the twin uses. A sensitivity only.
    isothermal: bool = False

    @property
    def capacity_w_per_k(self) -> float:
        """m_dot * c_p of the path."""
        return self.flow_lpm / 60.0 * self.rho_kg_per_l * self.cp_j_per_kg_k

    @property
    def r_eff(self) -> float:
        c = self.capacity_w_per_k
        if self.isothermal:
            ntu = 1.0 / (self.r_conv_k_per_w * c)
            return self.r_jc_k_per_w + 1.0 / (c * (1.0 - math.exp(-ntu)))
        return self.r_jc_k_per_w + self.r_conv_k_per_w + 1.0 / (2.0 * c)


class GpuPower(NamedTuple):
    """One GPU's draw as a function of clock and die temperature."""

    p_full_w: float                  # at clock 1 and t_ref_c
    leak_ref_w: float                # at t_ref_c
    t_ref_c: float
    k_per_k: float
    alpha: float
    t_max_c: float
    clock_min: float = CLOCK_MIN
    #: A ceiling on the GPU's watts, or None for no ceiling.
    cap_w: Optional[float] = None

    @property
    def dyn_full_w(self) -> float:
        return self.p_full_w - self.leak_ref_w

    def leakage(self, t_c: float) -> float:
        return self.leak_ref_w * math.exp(self.k_per_k * (t_c - self.t_ref_c))

    def watts(self, t_c: float, clock: float) -> float:
        return self.dyn_full_w * clock ** self.alpha + self.leakage(t_c)


class Operating(NamedTuple):
    """One plate's steady state, unrounded."""

    inlet_c: float
    clock: float
    #: None when no steady temperature exists even at the lowest clock.
    die_c: Optional[float]
    gpu_watts: Optional[float]
    leakage_watts: Optional[float]
    loop_gain: Optional[float]
    #: "full" | "throttled" | "over-limit" | "runaway"
    state: str
    #: What holds the clock down: "none" | "temperature" | "power cap" |
    #: "runaway" (the limit is above the last stable temperature).
    limited_by: str


def chain_for(layout: str = "parallel", foul: float = 1.0, **changes: float) -> ThermalChain:
    """The plate chain for a layout. ``parallel`` gives each GPU its own
    feed. ``series`` puts two plates on each of four paths at the same total
    flow. ``series-low-flow`` puts two on a path and leaves the path at one
    plate's flow, so the eight GPUs get half the flow in all."""
    if layout not in LAYOUTS:
        raise ValueError(f"unknown layout {layout!r}")
    plates = 1 if layout == "parallel" else 2
    paths = GPUS_PER_SERVER if layout != "series" else GPUS_PER_SERVER // 2
    base = ThermalChain(
        r_jc_k_per_w=R_JC_K_PER_W,
        r_conv_k_per_w=R_CONV_K_PER_W,
        flow_lpm=GPU_FLOW_LPM / paths,
        rho_kg_per_l=COOLANT_DENSITY_KG_PER_L,
        cp_j_per_kg_k=COOLANT_CP_J_PER_KG_K,
        plates=plates,
    )._replace(**changes)
    return base._replace(r_conv_k_per_w=base.r_conv_k_per_w * foul)


def gpu_for(cap: bool = False, leak_share: float = LEAK_SHARE,
            doubling_k: float = LEAK_DOUBLING_K, **changes: float) -> GpuPower:
    return GpuPower(
        p_full_w=float(GPU_FULL_WATTS),
        leak_ref_w=GPU_FULL_WATTS * leak_share,
        t_ref_c=T_REF_C,
        k_per_k=math.log(2.0) / doubling_k,
        alpha=ALPHA,
        t_max_c=T_MAX_C,
        cap_w=float(GPU_FULL_WATTS) if cap else None,
    )._replace(**changes)


# --- Lemma 1: the tangency and the runaway inlet -----------------------------------

def tangency(chain: ThermalChain, gpu: GpuPower) -> tuple[float, float]:
    """``(L*, T*)``: the leakage and die temperature at which the loop gain
    is exactly one. Above T* no steady state is stable."""
    l_star = 1.0 / (chain.r_eff * gpu.k_per_k)
    return l_star, gpu.t_ref_c + math.log(l_star / gpu.leak_ref_w) / gpu.k_per_k


def runaway_inlet(chain: ThermalChain, gpu: GpuPower, clock: float = 1.0) -> float:
    """The warmest plate inlet with a steady die temperature at this clock."""
    l_star, t_star = tangency(chain, gpu)
    return t_star - chain.r_eff * (gpu.dyn_full_w * clock ** gpu.alpha + l_star)


def balance(chain: ThermalChain, gpu: GpuPower, inlet_c: float, clock: float, t_c: float) -> float:
    """g(T): what the chain would make the die, minus the die."""
    return inlet_c + chain.r_eff * gpu.watts(t_c, clock) - t_c


def fixed_point(chain: ThermalChain, gpu: GpuPower, inlet_c: float,
                clock: float = 1.0) -> Optional[float]:
    """The stable steady die temperature, or None when there is none.

    Newton on g from the inlet temperature. g is convex, positive at the
    inlet and falling until T*, so every iterate stays at or below the root
    and the sequence only rises (spec, Lemma 1): no step can leave
    [inlet, T*] except by rounding, and the clamp covers that."""
    if inlet_c > runaway_inlet(chain, gpu, clock):
        return None
    _, t_star = tangency(chain, gpu)
    r, t = chain.r_eff, inlet_c
    for _ in range(200):
        g = balance(chain, gpu, inlet_c, clock, t)
        slope = r * gpu.k_per_k * gpu.leakage(t) - 1.0
        if g <= 0.0 or slope >= 0.0:
            break
        step = -g / slope
        t = min(t + step, t_star)
        if step < 1e-13 * (1.0 + abs(t)):
            break
    return t


def loop_gain(chain: ThermalChain, gpu: GpuPower, t_c: float) -> float:
    """G = R_eff k L(T): the part of a temperature rise the leakage feeds
    back. An extra watt raises the die by R_eff / (1 - G)."""
    return chain.r_eff * gpu.k_per_k * gpu.leakage(t_c)


# --- Lemmas 3 and 4: the governor ---------------------------------------------------

def die_ceiling(chain: ThermalChain, gpu: GpuPower, inlet_c: float) -> tuple[float, str]:
    """The die temperature the governor may not pass at this inlet, and what
    sets it. A steady state always has T = inlet + R P, so a cap on watts is
    a limit on die temperature (Lemma 4); and no stable state lies above T*."""
    ceiling, why = gpu.t_max_c, "temperature"
    _, t_star = tangency(chain, gpu)
    if t_star < ceiling:
        ceiling, why = t_star, "runaway"
    if gpu.cap_w is not None and inlet_c + chain.r_eff * gpu.cap_w < ceiling:
        ceiling, why = inlet_c + chain.r_eff * gpu.cap_w, "power cap"
    return ceiling, why


def governed(chain: ThermalChain, gpu: GpuPower, inlet_c: float) -> Operating:
    """The highest clock whose steady die is at or under the ceiling."""
    r = chain.r_eff
    ceiling, why = die_ceiling(chain, gpu, inlet_c)
    # Switching watts that put the stable root exactly on the ceiling.
    room = (ceiling - inlet_c) / r - gpu.leakage(ceiling)
    if room >= gpu.dyn_full_w:
        clock, state, why = 1.0, "full", "none"
        die = fixed_point(chain, gpu, inlet_c, 1.0)
    elif room >= gpu.dyn_full_w * gpu.clock_min ** gpu.alpha:
        clock, state = (room / gpu.dyn_full_w) ** (1.0 / gpu.alpha), "throttled"
        die = ceiling
    else:
        clock = gpu.clock_min
        die = fixed_point(chain, gpu, inlet_c, clock)
        state = "runaway" if die is None else "over-limit"
    if die is None:
        return Operating(inlet_c, clock, None, None, None, None, state, why)
    watts = (die - inlet_c) / r if state == "throttled" else gpu.watts(die, clock)
    return Operating(inlet_c, clock, die, watts, gpu.leakage(die),
                     loop_gain(chain, gpu, die), state, why)


def full_clock_inlet(chain: ThermalChain, gpu: GpuPower) -> float:
    """The warmest plate inlet at which the governor leaves the clock at 1."""
    _, t_star = tangency(chain, gpu)
    top = min(gpu.t_max_c, t_star)
    limit = top - chain.r_eff * (gpu.dyn_full_w + gpu.leakage(top))
    if gpu.cap_w is not None and gpu.cap_w > gpu.dyn_full_w:
        # Full clock under the cap needs L(T) <= cap - P_d0.
        t_cap = gpu.t_ref_c + math.log((gpu.cap_w - gpu.dyn_full_w) / gpu.leak_ref_w) / gpu.k_per_k
        limit = min(limit, t_cap - chain.r_eff * gpu.cap_w)
    return limit


def floor_inlet(chain: ThermalChain, gpu: GpuPower) -> float:
    """The warmest plate inlet at which the lowest clock still holds the
    ceiling. Past it the die is over its limit and the GPU would shut down."""
    _, t_star = tangency(chain, gpu)
    top = min(gpu.t_max_c, t_star)
    return top - chain.r_eff * (gpu.dyn_full_w * gpu.clock_min ** gpu.alpha + gpu.leakage(top))


def blind_die(chain: ThermalChain, gpu: GpuPower, inlet_c: float) -> float:
    """The die temperature a model with constant watts would report."""
    return inlet_c + chain.r_eff * gpu.p_full_w


# --- plates in series -------------------------------------------------------------

def march(chain: ThermalChain, gpu: GpuPower, supply_c: float) -> list[Operating]:
    """Every plate on one path, each fed by the one before: inlet plus
    P / (m_dot c_p). Stops at a plate with no steady state."""
    out: list[Operating] = []
    inlet = supply_c
    for _ in range(chain.plates):
        point = governed(chain, gpu, inlet)
        out.append(point)
        if point.gpu_watts is None:
            break
        inlet += point.gpu_watts / chain.capacity_w_per_k
    return out


def _bisect(holds, lo: float, hi: float) -> float:
    """The last point of [lo, hi] at which ``holds`` is true, for a
    condition that is true below a threshold and false above it."""
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if holds(mid):
            lo = mid
        else:
            hi = mid
    return lo


def full_clock_limit(chain: ThermalChain, gpu: GpuPower) -> float:
    """The warmest supply at which every plate on the path runs full clock."""
    alone = full_clock_inlet(chain, gpu)
    if chain.plates == 1:
        return alone

    def holds(supply: float) -> bool:
        return all(p.state == "full" for p in march(chain, gpu, supply))

    # The last plate's inlet is above the supply, so the answer is below the
    # single-plate limit, and by no more than the path's whole rise.
    return _bisect(holds, alone - 100.0, alone)


def runaway_supply(chain: ThermalChain, gpu: GpuPower) -> float:
    """The warmest supply at which every plate has a steady state at full
    clock with no governor acting."""
    alone = runaway_inlet(chain, gpu, 1.0)
    if chain.plates == 1:
        return alone

    def holds(supply: float) -> bool:
        inlet = supply
        for _ in range(chain.plates):
            die = fixed_point(chain, gpu, inlet, 1.0)
            if die is None:
                return False
            inlet += gpu.watts(die, 1.0) / chain.capacity_w_per_k
        return True

    return _bisect(holds, alone - 150.0, alone)


def floor_limit(chain: ThermalChain, gpu: GpuPower) -> float:
    """The warmest supply at which every plate holds its ceiling."""
    alone = floor_inlet(chain, gpu)
    if chain.plates == 1:
        return alone

    def holds(supply: float) -> bool:
        return all(p.state in ("full", "throttled") for p in march(chain, gpu, supply))

    return _bisect(holds, alone - 100.0, alone)


def blind_limit(chain: ThermalChain, gpu: GpuPower) -> float:
    """Where a model with constant watts would put the full-clock limit:
    the last plate's inlet is the supply plus the rise of the plates before
    it, each at the full watts."""
    upstream = (chain.plates - 1) * gpu.p_full_w / chain.capacity_w_per_k
    return gpu.t_max_c - chain.r_eff * gpu.p_full_w - upstream


# --- the served answer ------------------------------------------------------------

def _r(value: Optional[float], places: int) -> Optional[float]:
    return None if value is None else round(value, places)


def _plate(chain: ThermalChain, gpu: GpuPower, p: Operating) -> SupplyPlate:
    gain = p.loop_gain
    return SupplyPlate(
        inlet_c=round(p.inlet_c, 2),
        clock=round(p.clock, 4),
        die_c=_r(p.die_c, 2),
        gpu_watts=_r(p.gpu_watts, 1),
        leakage_watts=_r(p.leakage_watts, 1),
        loop_gain=_r(gain, 4),
        amplification=None if gain is None or gain >= 1.0 else round(1.0 / (1.0 - gain), 3),
        blind_die_c=round(blind_die(chain, gpu, p.inlet_c), 2),
        state=p.state,
        limited_by=p.limited_by,
    )


def limits(chain: ThermalChain, gpu: GpuPower) -> SupplyLimits:
    l_star, t_star = tangency(chain, gpu)
    return SupplyLimits(
        r_eff_k_per_w=round(chain.r_eff, 5),
        capacity_w_per_k=round(chain.capacity_w_per_k, 2),
        leak_star_w=round(l_star, 1),
        t_star_c=round(t_star, 2),
        full_clock_limit_c=round(full_clock_limit(chain, gpu), 2),
        runaway_supply_c=round(runaway_supply(chain, gpu), 2),
        floor_limit_c=round(floor_limit(chain, gpu), 2),
        blind_limit_c=round(blind_limit(chain, gpu), 2),
    )


def curve(chain: ThermalChain, gpu: GpuPower) -> list[SupplyCurvePoint]:
    out = []
    for supply in CURVE_SUPPLIES:
        plates = march(chain, gpu, supply)
        last = plates[-1]
        out.append(SupplyCurvePoint(
            supply_c=supply,
            clock=round(last.clock, 4),
            first_clock=round(plates[0].clock, 4),
            die_c=_r(last.die_c, 2),
            gpu_watts=_r(last.gpu_watts, 1),
            state=last.state,
        ))
    return out


#: One change from the defaults at a time: (id, what the reader sees, chain
#: changes, GPU changes).
SENSITIVITIES: tuple[tuple[str, str, dict, dict], ...] = (
    ("leak-8", "Leakage 8 % of the 1,000 W at 65 °C", {}, {"leak_share": 0.08}),
    ("leak-16", "Leakage 16 %", {}, {"leak_share": 0.16}),
    ("leak-20", "Leakage 20 %", {}, {"leak_share": 0.20}),
    ("doubling-15", "Leakage doubles every 15 K", {}, {"doubling_k": 15.0}),
    ("doubling-30", "Leakage doubles every 30 K", {}, {"doubling_k": 30.0}),
    ("tmax-83", "Die limit 83 °C", {}, {"t_max_c": 83.0}),
    ("tmax-93", "Die limit 93 °C", {}, {"t_max_c": 93.0}),
    ("rjc-015", "Die to plate 0.015 K/W", {"r_jc_k_per_w": 0.015}, {}),
    ("rjc-025", "Die to plate 0.025 K/W", {"r_jc_k_per_w": 0.025}, {}),
    ("flow-075", "Three quarters of the flow", {"flow_scale": 0.75}, {}),
    ("flow-150", "One and a half times the flow", {"flow_scale": 1.5}, {}),
    ("isothermal", "Plate base at one temperature", {"isothermal": True}, {}),
)


def sensitivity(layout: str, foul: float, cap: bool) -> list[SupplySensitivityRow]:
    rows = []
    for sid, label, chain_changes, gpu_changes in SENSITIVITIES:
        changes = dict(chain_changes)
        scale = changes.pop("flow_scale", None)
        chain = chain_for(layout, foul, **changes)
        if scale is not None:
            chain = chain._replace(flow_lpm=chain.flow_lpm * scale)
        gpu = gpu_for(cap, **gpu_changes)
        rows.append(SupplySensitivityRow(
            id=sid,
            label=label,
            full_clock_limit_c=round(full_clock_limit(chain, gpu), 1),
            runaway_supply_c=round(runaway_supply(chain, gpu), 1),
        ))
    return rows


def fouling_rows(layout: str, cap: bool) -> list[SupplyFoulingRow]:
    gpu = gpu_for(cap)
    rows = []
    for m in FOULING_ROWS:
        chain = chain_for(layout, m)
        l_star, t_star = tangency(chain, gpu)
        rows.append(SupplyFoulingRow(
            foul=m,
            r_eff_k_per_w=round(chain.r_eff, 5),
            leak_star_w=round(l_star, 1),
            t_star_c=round(t_star, 1),
            runaway_supply_c=round(runaway_supply(chain, gpu), 1),
            full_clock_limit_c=round(full_clock_limit(chain, gpu), 1),
        ))
    return rows


def layout_rows(foul: float, cap: bool) -> list[SupplyLayoutRow]:
    gpu = gpu_for(cap)
    rows = []
    for name in LAYOUTS:
        chain = chain_for(name, foul)
        rows.append(SupplyLayoutRow(
            id=name,
            label=LAYOUT_LABELS[name],
            plates_per_path=chain.plates,
            path_flow_lpm=round(chain.flow_lpm, 2),
            full_clock_limit_c=round(full_clock_limit(chain, gpu), 1),
            runaway_supply_c=round(runaway_supply(chain, gpu), 1),
        ))
    return rows


LAYOUT_LABELS = {
    "parallel": "Each GPU plate on its own feed",
    "series": "Two plates on a path, same total flow",
    "series-low-flow": "Two plates on a path, half the total flow",
}

_EST = "estimate"

CONSTANTS = [
    SupplyConstant(
        id="gpu-watts", label="GPU at full clock, die at 65 °C",
        value=f"{GPU_FULL_WATTS:,} W", basis="Dell, through a summary",
        note="Dell's technical guide gives 1,000 W for each HGX B200 GPU; it "
             "was read through a reseller's summary. Taking it at a 65 °C die "
             "is this twin's estimate.",
    ),
    SupplyConstant(
        id="leak-share", label="Leakage share at 65 °C",
        value=f"{LEAK_SHARE:.0%}".replace("%", " %"), basis=_EST,
        note="NVIDIA publishes no leakage figure for the B200.",
    ),
    SupplyConstant(
        id="leak-slope", label="Leakage doubles every",
        value=f"{LEAK_DOUBLING_K:g} K", basis=_EST, note="",
    ),
    SupplyConstant(
        id="alpha", label="Switching power goes as clock to the power",
        value=f"{ALPHA:g}", basis=_EST, note="",
    ),
    SupplyConstant(
        id="t-max", label="Die limit the governor holds",
        value=f"{T_MAX_C:g} °C", basis=_EST,
        note="NVIDIA reports a GPU's thermal limit as a margin read from the "
             "part (T.Limit), not as a published temperature.",
    ),
    SupplyConstant(
        id="clock-min", label="Lowest clock",
        value=f"{CLOCK_MIN:g}", basis=_EST, note="",
    ),
    SupplyConstant(
        id="r-jc", label="Die to plate base",
        value=f"{R_JC_K_PER_W:.3f} K/W", basis=_EST, note="",
    ),
    SupplyConstant(
        id="r-conv", label="Plate to fluid, clean",
        value=f"{R_CONV_K_PER_W:.3f} K/W", basis=_EST,
        note="Fouling multiplies this term only.",
    ),
    SupplyConstant(
        id="flow", label="Flow to the eight GPU plates",
        value=f"{GPU_FLOW_LPM:g} of {FLOW_LPM:g} L/min", basis=_EST,
        note="The 20 L/min is the twin's illustrative figure; Dell publishes "
             "no flow.",
    ),
    SupplyConstant(
        id="coolant", label="Coolant density and specific heat",
        value=f"{COOLANT_DENSITY_KG_PER_L:.4f} kg/L, "
              f"{COOLANT_CP_J_PER_KG_K / 1000:.3f} kJ/(kg·K)",
        basis="Dow",
        note="Dow's table for 30 % propylene glycol at 40 °C, standing in for "
             "PG25.",
    ),
]

REFERENCES = [
    SupplyReference(
        id="dell-cdu", temperature_c=40.0,
        label="Dell: its PowerCool CDU C7000 takes facility water up to 40 °C",
        note="Facility side of a CDU, written about another rack. Not a "
             "supply temperature for this server.",
        basis="Dell",
    ),
    SupplyReference(
        id="nvidia-rubin", temperature_c=45.0,
        label="NVIDIA: Rubin-generation coolant up to 45 °C",
        note="A later GPU generation than the B200 in this server.",
        basis="NVIDIA",
    ),
]

_BASE_CHAIN = chain_for()
_BASE_GPU = gpu_for()
_BASE_LIMIT = full_clock_limit(_BASE_CHAIN, _BASE_GPU)
_BASE_RUNAWAY = runaway_supply(_BASE_CHAIN, _BASE_GPU)
_AT_45 = governed(_BASE_CHAIN, _BASE_GPU, 45.0)
_BLIND_GAP_45 = _AT_45.die_c - blind_die(_BASE_CHAIN, _BASE_GPU, 45.0)
_AMP_AT_LIMIT = 1.0 / (1.0 - loop_gain(_BASE_CHAIN, _BASE_GPU, T_MAX_C))
_CAP_LIMIT = full_clock_limit(_BASE_CHAIN, gpu_for(cap=True))
_SERIES_LIMIT = full_clock_limit(chain_for("series"), _BASE_GPU)
_SERIES_LOW_LIMIT = full_clock_limit(chain_for("series-low-flow"), _BASE_GPU)
_FOULED_LIMIT = full_clock_limit(chain_for(foul=2.0), _BASE_GPU)

TITLE = "How warm the coolant can be"

NOTES = [
    L(
        standard=(
            f"A GPU leaks more current as it warms, so its watts rise with its own "
            f"temperature and the die settles where the two agree. With a clean "
            f"plate on its own feed, full clocks hold up to {_BASE_LIMIT:.1f} °C "
            f"supply. A model that kept the GPU at 1,000 W would read the die "
            f"{_BLIND_GAP_45:.1f} K cool at 45 °C. Near the {T_MAX_C:g} °C limit "
            f"each extra watt counts {_AMP_AT_LIMIT:.2f} times. Every input but "
            f"the 1,000 W is an estimate."
        ),
        novice=(
            f"A chip wastes a little electricity as heat even when it is doing "
            f"nothing, and it wastes more of it the hotter it gets. So a warm chip "
            f"makes itself warmer still, until the cooling water carries the heat "
            f"off as fast as it is made. In this simulation the chips keep full "
            f"speed while the water arriving is {_BASE_LIMIT:.1f} °C or cooler. "
            f"Past that they slow themselves down to stay under {T_MAX_C:g} °C. "
            f"Only the 1,000 watts is Dell's number; the rest are careful guesses."
        ),
        plain=(
            f"Some of a GPU's power is leakage, and leakage grows as the chip "
            f"heats up. That makes a loop: more heat, more watts, more heat. The "
            f"chip settles where the loop balances. Here that keeps full speed up "
            f"to {_BASE_LIMIT:.1f} °C water, with a clean cold plate fed on its "
            f"own. Ignore leakage and you would think the chip was "
            f"{_BLIND_GAP_45:.1f} degrees cooler than it is at 45 °C. The 1,000 W "
            f"is Dell's; the other inputs are estimates."
        ),
        technical=(
            f"Die temperature is the stable fixed point of T = T_in + R_eff P(T, f) "
            f"with exponential leakage. Clean plate, own feed: full clock to "
            f"{_BASE_LIMIT:.1f} °C supply; a constant-power model under-reads the "
            f"die by {_BLIND_GAP_45:.1f} K at 45 °C; loop gain at {T_MAX_C:g} °C "
            f"multiplies a heat step by {_AMP_AT_LIMIT:.2f}. All inputs except "
            f"1,000 W are estimates."
        ),
        expert=(
            f"Fixed point of T = T_in + R_eff P(T, f), leakage exponential. Full "
            f"clock to {_BASE_LIMIT:.1f} °C; constant-power error "
            f"{_BLIND_GAP_45:.1f} K at 45 °C; 1/(1-G) = {_AMP_AT_LIMIT:.2f} at "
            f"{T_MAX_C:g} °C. Estimates except 1,000 W."
        ),
    ),
    L(
        standard=(
            f"Above {_BASE_RUNAWAY:.1f} °C supply there is no steady temperature at "
            f"full clock: the leakage adds heat faster than the plate removes it. "
            f"A working governor never gets there, because it gives up clock to "
            f"hold the die at its limit, so runaway shows as lost speed and not "
            f"lost hardware. A plate fouled to twice its convection resistance "
            f"moves the full-clock limit to {_FOULED_LIMIT:.1f} °C."
        ),
        novice=(
            f"If the water were warmer than {_BASE_RUNAWAY:.1f} °C and nothing "
            f"stepped in, the chip would keep heating without end. Something does "
            f"step in: the chip slows its own clock so it makes less heat. You "
            f"lose speed and keep the chip. Dirt inside the cold plate makes all "
            f"of this happen sooner: with the plate half blocked, full speed ends "
            f"at {_FOULED_LIMIT:.1f} °C."
        ),
        plain=(
            f"Past {_BASE_RUNAWAY:.1f} °C water the loop has no balance point at "
            f"full speed, which is thermal runaway. The GPU's governor slows the "
            f"clock long before that, so what you see is a slower GPU. A cold "
            f"plate fouled to double its resistance to the water cuts the "
            f"full-speed limit to {_FOULED_LIMIT:.1f} °C."
        ),
        technical=(
            f"The fixed point disappears above {_BASE_RUNAWAY:.1f} °C supply at "
            f"full clock (loop gain reaches one). The governor meets the die limit "
            f"first whenever the limit is below the tangency temperature, so the "
            f"cost is clock. Doubling the convection resistance moves the "
            f"full-clock limit to {_FOULED_LIMIT:.1f} °C."
        ),
        expert=(
            f"No root above {_BASE_RUNAWAY:.1f} °C at f = 1 (G = 1 at T*). "
            f"T_max < T*, so the governor binds first. 2x R_conv: limit "
            f"{_FOULED_LIMIT:.1f} °C."
        ),
    ),
    L(
        standard=(
            f"Two things the sources do not settle move the answer as well. A summary of Dell's guide counts four GPU coolant "
            f"loops for eight GPUs; if that means two plates on a path, the second "
            f"GPU's limit is {_SERIES_LIMIT:.1f} °C at the same total flow and "
            f"{_SERIES_LOW_LIMIT:.1f} °C at half of it. And if 1,000 W is a "
            f"ceiling the GPU enforces, it gives up clock above "
            f"{_CAP_LIMIT:.1f} °C supply to stay under it."
        ),
        novice=(
            f"Two facts are not published, and both matter. One is the plumbing: "
            f"if the water passes through two chips one after the other, the "
            f"second chip gets water the first has already warmed, and its "
            f"full-speed limit drops to {_SERIES_LIMIT:.1f} °C, or to "
            f"{_SERIES_LOW_LIMIT:.1f} °C if less water flows. The other is "
            f"whether 1,000 watts is the most a chip may ever draw. If it is, the "
            f"chip starts slowing once the water passes {_CAP_LIMIT:.1f} °C."
        ),
        plain=(
            f"Two unknowns move the limit too. If two GPU plates share "
            f"one water path, the second one's full-speed limit is "
            f"{_SERIES_LIMIT:.1f} °C at the same total flow, "
            f"{_SERIES_LOW_LIMIT:.1f} °C at half. If 1,000 W is a hard cap, the "
            f"GPU starts trading speed for watts above {_CAP_LIMIT:.1f} °C water."
        ),
        technical=(
            f"Unsettled by the sources: plate layout and whether 1,000 W is a cap. "
            f"Two plates in series: downstream limit {_SERIES_LIMIT:.1f} °C at "
            f"equal total flow, {_SERIES_LOW_LIMIT:.1f} °C at half. A 1,000 W cap "
            f"is a die-temperature limit of inlet + R_eff x 1,000 W and binds "
            f"above {_CAP_LIMIT:.1f} °C supply."
        ),
        expert=(
            f"Open: layout and cap. Series pair: {_SERIES_LIMIT:.1f} °C (equal "
            f"total flow), {_SERIES_LOW_LIMIT:.1f} °C (half). 1,000 W cap binds "
            f"above {_CAP_LIMIT:.1f} °C."
        ),
    ),
]


def supply_response(supply_c: float = 40.0, foul: float = 1.0,
                    layout: str = "parallel", cap: bool = False) -> SupplyResponse:
    chain = chain_for(layout, foul)
    gpu = gpu_for(cap)
    return SupplyResponse(
        title=TITLE,
        supply_c=supply_c,
        foul=foul,
        layout=layout,
        cap=cap,
        plates=[_plate(chain, gpu, p) for p in march(chain, gpu, supply_c)],
        limits=limits(chain, gpu),
        curve=curve(chain, gpu),
        fouling=fouling_rows(layout, cap),
        layouts=layout_rows(foul, cap),
        sensitivity=sensitivity(layout, foul, cap),
        constants=CONSTANTS,
        references=REFERENCES,
        notes=NOTES,
    )
