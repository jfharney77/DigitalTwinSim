"""Every model constant with units and a source — the suite's honesty
rule. Values from published documentation cite it; everything else says
``estimate`` and the UI badges derived readouts.
"""

from __future__ import annotations

from twinkit import eightyplus, fluids

from .models import Constant

# Vasudevan & Fan, ECTC 2008 (Intel / Lamar University), read 2026-12-05.
_VF2008 = "https://www.lamar.edu/engineering/_files/documents/mechanical/dr.-fan-publications/2008/Fan%202008_13%20ECTC_3.pdf"  # noqa: E501

#: The temperature the loop's density constant is read at.
WATER_REF_C = 25.0

CONSTANTS: dict[str, Constant] = {
    # --- Silicon power ----------------------------------------------------
    "cpu_idle_fraction": Constant(
        value=0.15, unit="fraction of TDP", source="estimate", estimated=True,
        blurb="CPU package power at 0% utilization.",
    ),
    "gpu_idle_fraction": Constant(
        value=0.10, unit="fraction of TDP", source="estimate", estimated=True,
        blurb="GPU power at 0% utilization — why an idle AI server still draws ~1 kW.",
    ),
    "util_exponent": Constant(
        value=1.3, unit="—", source="estimate — DVFS-shaped curve", estimated=True,
        blurb="Nonlinearity of power vs utilization.",
    ),
    "nic_w": Constant(
        value=30, unit="W", source="estimate — spec 01 names 25–35 W for 400G-class NICs",
        estimated=True,
        blurb="Per-NIC power, 400 Gb/s class. Eight of them matter.",
    ),
    "dimm_bank_w": Constant(
        value=100, unit="W", source="estimate — 32 DIMMs at moderate activity",
        estimated=True,
        blurb="Whole memory complex, modeled flat.",
    ),
    "base_w": Constant(
        value=150, unit="W", source="estimate — board, BMC, VRs, NVMe",
        estimated=True,
        blurb="Fixed platform power per chassis.",
    ),
    # --- XE9712 tray & rack -----------------------------------------------
    "tray_gpu_w": Constant(
        value=1400, unit="W",
        source="estimate — model share that folds tray VR losses into the GPU; trade press reports about 1,200 W per Blackwell GPU in GB200 NVL72",
        estimated=True,
        blurb="Per-GPU power in a compute tray (4 per tray).",
    ),
    "tray_cpu_w": Constant(
        value=300, unit="W", source="estimate — Grace-class CPU (2 per tray)",
        estimated=True,
        blurb="Per-CPU power in a compute tray.",
    ),
    "tray_base_w": Constant(
        value=200, unit="W", source="estimate", estimated=True,
        blurb="Per-tray board, DPU, and NVMe power.",
    ),
    "nvswitch_tray_w": Constant(
        value=500, unit="W", source="estimate — 9 NVLink switch trays per rack",
        estimated=True,
        blurb="Per-NVLink-switch-tray power.",
    ),
    "nvswitch_trays": Constant(
        value=9, unit="trays",
        source="NVIDIA technical blog, GB200 NVL72 — nine NVLink switch trays (https://developer.nvidia.com/blog/nvidia-gb200-nvl72-delivers-trillion-parameter-llm-training-and-real-time-inference/)", estimated=False,
        blurb="NVLink switch trays in the rack.",
    ),
    "pump_w_max": Constant(
        value=1500, unit="W", source="estimate — in-rack CDU pump pair",
        estimated=True,
        blurb="Rack CDU pump power at full flow.",
    ),
    "residual_air_fraction": Constant(
        value=0.12, unit="fraction",
        source="estimate — spec 01 names 10–15%", estimated=True,
        blurb="Share of rack heat the cold plates miss; it still hits the room.",
    ),
    "rack_air_mover_w_per_w": Constant(
        value=0.06, unit="W per W of air-side heat",
        source="estimate — small tray fans moving the residual air share; charged so the rack's cooling overhead counts fans and pumps the way the air-cooled boxes do",
        estimated=True,
        blurb="Tray-fan power per watt of heat the cold plates miss (XE9712).",
    ),
    "water_rho": Constant(
        value=fluids.rho(fluids.WATER, WATER_REF_C) / 1000.0, unit="kg/L",
        source="NIST Chemistry WebBook, water at 0.101325 MPa and 25 °C, read from twinkit/fluids.py",
        estimated=False,
        blurb="Density of the coolant (treated as water) at 25 °C.",
    ),
    "water_cp": Constant(
        value=4186, unit="J/(kg·K)",
        source="specific heat of water — physical constant", estimated=False,
        blurb="Specific heat capacity of the coolant (treated as water).",
    ),
    "coolant_throttle_c": Constant(
        value=65, unit="°C", source="estimate — cold-plate return limit",
        estimated=True,
        blurb="Coolant return temperature above which trays throttle.",
    ),
    "coolant_trip_c": Constant(
        value=75, unit="°C", source="estimate", estimated=True,
        blurb="Coolant return temperature that trips the rack off.",
    ),
    "tray_weight_kg": Constant(
        value=30, unit="kg",
        source="Dell PowerEdge XE9712 spec sheet, April 2026 — sled weight 30 kg (https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe9712-spec-sheet.pdf)",
        estimated=False,
        blurb="Per-tray weight, for the IR7000 floor-loading advisory.",
    ),
    "rack_fixed_weight_kg": Constant(
        value=1050, unit="kg",
        source="derived — Dell XE9712 spec sheet cabinet wet weight 1,590 kg minus 18 sleds at 30 kg (https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe9712-spec-sheet.pdf)",
        estimated=False,
        blurb="Rack, power shelves, switch trays, manifolds and coolant — everything but the compute sleds.",
    ),
    "rack_weight_limit_kg": Constant(
        value=1000, unit="kg",
        source="estimate — raised-floor point-load class", estimated=True,
        blurb="Advisory rack weight before floor loading needs review.",
    ),
    "tray_coolant_lpm": Constant(
        value=8, unit="L/min", source="estimate — per-tray coolant demand at full load",
        estimated=True,
        blurb="Coolant flow one tray wants at full power.",
    ),
    "restricted_flow_fraction": Constant(
        value=0.2, unit="fraction of a clear tray's equal share",
        source="estimate — how much flow a pinched quick disconnect or fouled cold plate still passes",
        estimated=True,
        blurb="Flow a restricted tray still gets; the other trays share the rest.",
    ),
    "coolant_tau": Constant(
        value=60, unit="s", source="estimate — loop water volume / flow",
        estimated=True,
        blurb="First-order lag of the coolant return temperature.",
    ),
    # --- Air cooling (XE7745 / XE9680) -------------------------------------
    "fan_count_7745": Constant(
        value=16, unit="fans", source="estimate — scaled-up 4U fan wall",
        estimated=True,
        blurb="Fan-wall population, XE7745.",
    ),
    "fan_count_9680": Constant(
        value=16, unit="fans", source="estimate — 6U high-static wall",
        estimated=True,
        blurb="Fan-wall population, XE9680.",
    ),
    "fan_pmax_w": Constant(
        value=30, unit="W", source="estimate — spec 01: fan overhead at full bore is hundreds of watts",
        estimated=True,
        blurb="Per-fan power at 100% rpm, XE7745.",
    ),
    "fan_pmax_9680_w": Constant(
        value=90, unit="W",
        source="estimate — high-static dual-rotor fans; sized so an 8-GPU SXM box spends roughly 5% (700 W parts, cool room) to 15% (1000 W parts, fans pinned) of IT power on air, the range commonly quoted for air-cooled HGX servers. Verify against Dell's XE9680 power data",
        estimated=True,
        blurb="Per-fan power at 100% rpm, XE9680 (6U high-static wall).",
    ),
    "fan_floor_pct": Constant(
        value=30, unit="% rpm", source="estimate — GPU boxes idle loud",
        estimated=True,
        blurb="Fan floor while powered on.",
    ),
    "fan_kp": Constant(
        value=1.0, unit="%rpm per K per tick", source="estimate", estimated=True,
        blurb=(
            "Gain of the default fan law, rpm += kp × error each tick: an "
            "integral controller, not the proportional one it was first "
            "called (DCI-098)."
        ),
    ),
    # --- Fan loop PI option (DCI-098) -------------------------------------
    # Used only when the config's fan_controller is "pi" or "pi-fixed"; the
    # default law above is untouched. The integral time is the cooled
    # part's own thermal time constant. Design choices, not vendor firmware.
    "fan_pi_lambda": Constant(
        value=2.0, unit="×",
        source=(
            "estimate: design choice, loop gain Kc·g giving a closed-loop "
            "time constant of tau/2 (docs/spec_fan_loop.md)"
        ),
        estimated=True,
        blurb="Target loop gain of the scheduled PI fan controller.",
    ),
    "fan_pi_kc_fixed": Constant(
        value=1.5, unit="%rpm per K",
        source="estimate: design choice for the fixed-gain PI (DCI-098)",
        estimated=True,
        blurb="Proportional gain of the fixed-gain PI fan controller.",
    ),
    "fan_pi_kc_min": Constant(
        value=0.2, unit="%rpm per K",
        source="estimate: lower clamp of the scheduled gain (DCI-098)",
        estimated=True,
        blurb="Smallest gain the scheduled PI may use.",
    ),
    "fan_pi_kc_max": Constant(
        value=40.0, unit="%rpm per K",
        source="estimate: upper clamp of the scheduled gain (DCI-098)",
        estimated=True,
        blurb="Largest gain the scheduled PI may use.",
    ),
    "fan_ghat_delta_pct": Constant(
        value=0.5, unit="% rpm",
        source=(
            "estimate: a numerical setting, the half-step of the central "
            "difference that measures the plant gain"
        ),
        estimated=True,
        blurb="Step used to differentiate steady temperature by fan speed.",
    ),
    "gpu_r_th_pcie": Constant(
        value=0.09, unit="K/W", source="estimate — passive PCIe card sink in a duct",
        estimated=True,
        blurb="GPU junction-to-air thermal resistance, PCIe card (XE7745).",
    ),
    "gpu_r_th_sxm": Constant(
        value=0.05, unit="K/W", source="estimate — massive SXM heatsink, 6U duct",
        estimated=True,
        blurb="GPU junction-to-air thermal resistance, SXM module (XE9680).",
    ),
    "hgx_board_per_gpu_w": Constant(
        value=100, unit="W", source="estimate — NVSwitches + VRs on the HGX baseboard, per GPU",
        estimated=True,
        blurb="Baseboard overhead attributed to each SXM GPU.",
    ),
    "stall_power_fraction": Constant(
        value=0.65, unit="fraction",
        source="estimate — a data-starved GPU busy-waits at most of its fed power",
        estimated=True,
        blurb="Share of the demanded-minus-delivered utilization gap that still burns power.",
    ),
    "gpu_r_th_liquid": Constant(
        value=0.018, unit="K/W", source="estimate — cold plate", estimated=True,
        blurb="GPU junction-to-coolant thermal resistance.",
    ),
    "cpu_r_th": Constant(
        value=0.10, unit="K/W", source="estimate", estimated=True,
        blurb="CPU junction-to-air thermal resistance.",
    ),
    "gpu_tau": Constant(
        value=20, unit="s", source="estimate", estimated=True,
        blurb="First-order thermal time constant, GPU.",
    ),
    "cpu_tau": Constant(
        value=20, unit="s", source="estimate", estimated=True,
        blurb="First-order thermal time constant, CPU.",
    ),
    "positional_preheat_c": Constant(
        value=1.1, unit="°C per slot", source="estimate — spec 01 GPU inlet preheat",
        estimated=True,
        blurb="Extra inlet preheat per riser position, front slot to worst slot (XE7745).",
    ),
    "gpu_target_c": Constant(
        value=78, unit="°C", source="estimate", estimated=True,
        blurb="Fan controller's GPU target.",
    ),
    "gpu_throttle_c": Constant(
        value=90, unit="°C", source="estimate", estimated=True,
        blurb="GPU throttle threshold.",
    ),
    "cpu_target_c": Constant(
        value=85, unit="°C", source="estimate", estimated=True,
        blurb="Fan controller's CPU target.",
    ),
    "air_cp": Constant(
        value=1005, unit="J/(kg·K)", source="specific heat of air — physical constant",
        estimated=False,
        blurb="Specific heat capacity of air.",
    ),
    # --- Performance proxy --------------------------------------------------
    "tokens_per_gpu": Constant(
        value=120, unit="tokens/s",
        source="estimate — proxy scale, not a benchmark", estimated=True,
        blurb="Training-throughput proxy per fully-fed GPU at 100% effective utilization.",
    ),
    # --- Pace model (MODEL.md) ---------------------------------------------
    "dvfs_exponent": Constant(
        value=2.5, unit="—",
        source=(
            "estimate — dynamic CMOS power is C·V²·f; with voltage scaled in "
            "step with frequency the exponent is 3, with voltage pinned it is "
            "1, and leakage and the voltage floor pull a real part below 3. "
            "2.5 sits inside the 2 to 3 range the tests sweep"
        ),
        estimated=True,
        blurb="How steeply GPU power falls with clock: power goes as clock to this power.",
    ),
    "mem_bound_fraction": Constant(
        value=0.3, unit="fraction of a step",
        source=(
            "estimate — share of a training step limited by memory bandwidth "
            "rather than core clock; the lessons hold from 0 to 0.6, which "
            "the tests sweep"
        ),
        estimated=True,
        blurb="Share of a training step that does not slow when the clock is cut.",
    ),
    "clamp_floor": Constant(
        value=0.2, unit="fraction of demanded power",
        source="estimate, an engine choice — the throttle never cuts a GPU below a fifth of its demand",
        estimated=True,
        blurb="Lowest power clamp the throttle applies.",
    ),
    "steer_margin_c": Constant(
        value=1.0, unit="K",
        source=(
            "estimate, an engine choice — the optimizer holds the worst seat this far "
            "under the throttle threshold so the cap never trips the throttle"
        ),
        estimated=True,
        blurb="Headroom the steering optimizer keeps under the throttle threshold.",
    ),
    "hgx_preheat_c": Constant(
        value=4.0, unit="°C",
        source="estimate — air reaching the HGX board has passed the front of the chassis",
        estimated=True,
        blurb="Inlet preheat ahead of the XE9680's GPU baseboard.",
    ),
    # --- Solder-wear ledger (MODEL.md section 2) ----------------------------
    # Norris-Landzberg: N_f ∝ ΔT^-n · f^m · exp(Ea/k / Tmax). Both sets were
    # read in Vasudevan & Fan, "An Acceleration Model for Lead-Free (SAC)
    # Solder Joint Reliability under Thermal Cycling", ECTC 2008, eqs. 4-5,
    # which quotes them from Pan et al. (SMTA 2005, pp. 876-883; not read)
    # and Norris & Landzberg (IBM J. Res. Dev. 13(3), 1969; not read).
    "fatigue_sac_n": Constant(
        value=2.65, unit="—",
        source=(
            _VF2008 + " eq. 5, quoting Pan et al. 2005 for SnAgCu"
        ),
        estimated=False,
        blurb="SAC solder: how steeply life falls with the size of a temperature swing.",
    ),
    "fatigue_sac_m": Constant(
        value=0.136, unit="—",
        source=(
            _VF2008 + " eq. 5. Pan et al. fitted this exponent to dwell time, "
            "not frequency; it is applied to frequency here, which matches "
            "when the hot dwell is nearly the whole cycle (MODEL.md 2.4)"
        ),
        estimated=False,
        blurb="SAC solder: how much a slower cycle costs per cycle.",
    ),
    "fatigue_sac_ea_over_k": Constant(
        value=2185, unit="K",
        source=_VF2008 + " eq. 5, quoting Pan et al. 2005",
        estimated=False,
        blurb="SAC solder: how much a hotter peak costs per cycle.",
    ),
    "fatigue_snpb_n": Constant(
        value=1.9, unit="—",
        source=(
            _VF2008 + " eq. 4 (Norris & Landzberg 1969, tin-lead). Its eq. 12 "
            "refits 17 SAC test pairs in the frequency form and returns the "
            "same three values"
        ),
        estimated=False,
        blurb="Tin-lead solder: swing-size exponent.",
    ),
    "fatigue_snpb_m": Constant(
        value=1.0 / 3.0, unit="—", source=_VF2008 + " eq. 4", estimated=False,
        blurb="Tin-lead solder: frequency exponent.",
    ),
    "fatigue_snpb_ea_over_k": Constant(
        value=1414, unit="K", source=_VF2008 + " eq. 4", estimated=False,
        blurb="Tin-lead solder: peak-temperature term.",
    ),
    "fatigue_ref_dt": Constant(
        value=45, unit="K",
        source="estimate, a chosen reference: one full swing of an air-cooled 1 kW SXM GPU (0.05 K/W × 900 W)",
        estimated=True,
        blurb="Reference cycle: its temperature swing.",
    ),
    "fatigue_ref_f": Constant(
        value=1, unit="cycles/day", source="estimate, a chosen reference", estimated=True,
        blurb="Reference cycle: one a day.",
    ),
    "fatigue_ref_tmax_c": Constant(
        value=85, unit="°C", source="estimate, a chosen reference", estimated=True,
        blurb="Reference cycle: its peak temperature.",
    ),
    "fatigue_gate_k": Constant(
        value=0.5, unit="K",
        source="estimate, an engine choice — swings smaller than this are not counted, so rounding and throttle dither stay out",
        estimated=True,
        blurb="Smallest swing the wear ledger counts.",
    ),
    # --- Protection ---------------------------------------------------------
    "psu_trip_fraction": Constant(
        value=1.05, unit="× capacity", source="estimate", estimated=True,
        blurb="Sustained load fraction that trips the PSU group.",
    ),
    "psu_trip_seconds": Constant(
        value=30, unit="s", source="estimate", estimated=True,
        blurb="Overcurrent persistence before the trip.",
    ),
}

# PSU efficiency (load fraction → efficiency), Titanium-class.
# The 10/20/50/100% points are read from twinkit's 80 PLUS table (DCI-275),
# row Titanium, 230 V internal redundant; the list is the same five points as
# before. 94 % at full load is above that row's 91 % minimum and has no
# source, so it sits in above_minimum, marked open for the owner.
PSU_SUPPLY = eightyplus.SupplyCurve(
    grade="titanium", input="230v-redundant",
    light_load=((0.0, 0.85),),
    light_load_source="estimate: Titanium certifies nothing below 10 % load",
    light_load_estimated=True,
    above_minimum=((1.00, 0.94),),
    above_minimum_reason=(
        "OPEN (DCI-275), no source: the twin's earlier figure, kept so its "
        "served numbers do not move. Titanium's certified minimum at full load "
        "is 91 %; PSU_CERTIFIED_CURVE is that curve, opt-in. The owner decides"
    ),
)
PSU_EFFICIENCY_CURVE: list[tuple[float, float]] = eightyplus.points(PSU_SUPPLY)
#: Opt-in (DCI-275): the same supply at its certificate, 91 % at full load.
#: ``SystemConfig.psu_curve = "certified"`` selects it.
PSU_CERTIFIED_CURVE: list[tuple[float, float]] = eightyplus.points(
    PSU_SUPPLY._replace(above_minimum=(), above_minimum_reason=""))

PSU_CURVE_SOURCE = "estimate — Titanium-class approximation"


def value(name: str) -> float:
    return CONSTANTS[name].value
