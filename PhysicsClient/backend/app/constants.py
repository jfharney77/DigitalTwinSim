"""Every model constant in one place, each with units and a source — the
suite's honesty rule (physics_specs/BUILD_PLAN.md): values from published
documentation cite it; everything else says ``estimate`` and the UI badges
readouts that derive from estimates. Changing a value here changes
behavior without touching engine code.
"""

from __future__ import annotations

import math
from typing import NamedTuple

from twinkit import eightyplus

from .models import Constant

CONSTANTS: dict[str, Constant] = {
    # --- CPU power limits (the core laptop lesson, spec 07) ---------------
    "cpu_idle_fraction": Constant(
        value=0.08, unit="fraction of PL1",
        source="estimate — mobile silicon idles lower than server parts",
        estimated=True,
        blurb="CPU package power at 0% utilization, as a fraction of PL1.",
    ),
    "cpu_util_exponent": Constant(
        value=1.4, unit="—",
        source="estimate — same DVFS-shaped curve as the R760 thermal twin",
        estimated=True,
        blurb="Nonlinearity of power vs utilization.",
    ),
    "pl2_multiplier": Constant(
        value=1.6, unit="× PL1",
        source="estimate — mobile PL2 commonly 1.5–2× PL1", estimated=True,
        blurb="Burst power limit as a multiple of the sustained limit.",
    ),
    "pl2_tau_s": Constant(
        value=28, unit="s",
        source="estimate — spec 07 names τ ≈ 28 s (Intel's default tau)",
        estimated=True,
        blurb="How long PL2 boost holds after a load step before PL1 binds.",
    ),
    "cpu_r_th": Constant(
        value=0.35, unit="K/W",
        source="estimate — laptop heat pipe + fin stack", estimated=True,
        blurb="CPU junction-to-air thermal resistance, laptop.",
    ),
    "cpu_r_th_desktop": Constant(
        value=0.22, unit="K/W",
        source="estimate — tower cooler", estimated=True,
        blurb="CPU junction-to-air thermal resistance, desktop tower cooler.",
    ),
    "cpu_tau": Constant(
        value=15, unit="s", source="estimate — thin silicon, small sink",
        estimated=True,
        blurb="First-order thermal time constant, CPU.",
    ),
    "cpu_target_c": Constant(
        value=85, unit="°C", source="estimate", estimated=True,
        blurb="Fan controller's CPU temperature target.",
    ),
    "cpu_throttle_c": Constant(
        value=100, unit="°C", source="estimate — mobile Tjmax proxy",
        estimated=True,
        blurb="CPU throttle threshold.",
    ),
    # --- GPU --------------------------------------------------------------
    "gpu_idle_fraction": Constant(
        value=0.06, unit="fraction of TGP", source="estimate", estimated=True,
        blurb="GPU power at 0% utilization, as a fraction of TGP.",
    ),
    "gpu_r_th": Constant(
        value=0.28, unit="K/W", source="estimate — shared heat-pipe assembly",
        estimated=True,
        blurb="GPU junction-to-air thermal resistance, laptop.",
    ),
    "gpu_r_th_promax": Constant(
        value=0.36, unit="K/W",
        source="estimate — thinner workstation chassis, smaller heat-pipe assembly than the gaming laptop",
        estimated=True,
        blurb="GPU junction-to-air thermal resistance, Pro Max Plus.",
    ),
    "gpu_r_th_desktop": Constant(
        value=0.13, unit="K/W",
        source="estimate — triple-fan desktop card cooler", estimated=True,
        blurb="GPU junction-to-air thermal resistance, desktop card.",
    ),
    "gpu_boost_multiplier": Constant(
        value=1.15, unit="× TGP",
        source="estimate — Dynamic-Boost-style excursion above TGP", estimated=True,
        blurb="Short GPU power excursion above TGP during the boost window.",
    ),
    "gpu_tau": Constant(
        value=15, unit="s", source="estimate", estimated=True,
        blurb="First-order thermal time constant, GPU.",
    ),
    "gpu_target_c": Constant(
        value=80, unit="°C", source="estimate", estimated=True,
        blurb="Fan controller's GPU temperature target.",
    ),
    "gpu_throttle_c": Constant(
        value=87, unit="°C", source="estimate — mobile GPU throttle point",
        estimated=True,
        blurb="GPU throttle threshold.",
    ),
    # --- Shared thermal budget (the laptop personality, spec 07) ----------
    "budget_laptop_base_w": Constant(
        value=140, unit="W",
        source="estimate — combined heat-pipe dissipation, 16-class chassis",
        estimated=True,
        blurb="Sustained CPU+GPU+NPU heat a laptop chassis can dissipate in balanced mode.",
    ),
    "budget_per_gpu_tier_w": Constant(
        value=0.55, unit="W per TGP watt",
        source="estimate — bigger GPU ships with a bigger fin stack",
        estimated=True,
        blurb="Extra sustained budget per watt of configured GPU TGP.",
    ),
    "budget_quiet_factor": Constant(
        value=0.62, unit="fraction", source="estimate", estimated=True,
        blurb="Quiet mode's share of the balanced thermal budget (fans capped).",
    ),
    "budget_perf_factor": Constant(
        value=1.18, unit="fraction", source="estimate", estimated=True,
        blurb="Performance mode's multiple of the balanced budget (louder, hotter skin allowed).",
    ),
    "on_lap_budget_factor": Constant(
        value=0.70, unit="fraction",
        source="estimate — blocked bottom intake", estimated=True,
        blurb="Thermal-budget derate when the bottom intake is blocked (on-lap).",
    ),
    # --- Skin temperature (absent from servers — spec 07) -----------------
    "skin_cap_c": Constant(
        value=46, unit="°C",
        source="estimate — spec 07 names 45–48 °C as the human-contact cap",
        estimated=True,
        blurb=(
            "Skin-temperature hard cap; overrides fan logic and cuts power "
            "limits. Compared with the surface temperature, or with what "
            "the hand feels on the palm rest when the build sets the cap on "
            "contact temperature. One number for every material: no "
            "touch-temperature standard's table is applied."
        ),
    ),
    "skin_tau": Constant(
        value=120, unit="s", source="estimate — chassis metal is slow",
        estimated=True,
        blurb="First-order time constant of the skin/chassis zone.",
    ),
    "skin_r_th": Constant(
        value=0.10, unit="K/W", source="estimate", estimated=True,
        blurb="Skin rise above ambient per watt of sustained internal heat, laptop.",
    ),
    "skin_r_th_desktop": Constant(
        value=0.02, unit="K/W", source="estimate — big case, side panel",
        estimated=True,
        blurb="Panel rise per watt, desktop — never binding, drawn for contrast.",
    ),
    "skin_ref_c": Constant(
        value=33, unit="°C",
        source="estimate — resting surface temperature of a hand or forearm indoors",
        estimated=True,
        blurb="Temperature of the skin that touches the shell, for the contact-temperature formula (DCI-105).",
    ),
    # --- Battery (spec 07 shared client extension) ------------------------
    "discharge_efficiency": Constant(
        value=0.92, unit="fraction",
        source="estimate — spec 07 names ~0.92", estimated=True,
        blurb="Fraction of stored Wh delivered to the system on discharge.",
    ),
    "charge_heat_fraction": Constant(
        value=0.10, unit="fraction of charge W",
        source="estimate — spec 07 names ~10%", estimated=True,
        blurb="Charging inefficiency that becomes heat inside the chassis.",
    ),
    "charge_rate_max_w": Constant(
        value=90, unit="W", source="estimate — ExpressCharge-class ceiling",
        estimated=True,
        blurb="Maximum power the charger may push into the pack.",
    ),
    "charge_taper_pct": Constant(
        value=80, unit="%", source="estimate — Li-ion CV taper", estimated=True,
        blurb="Charge level above which the charge rate tapers linearly to zero.",
    ),
    "battery_health_r_heat_w": Constant(
        value=2.0, unit="W at full discharge",
        source="estimate — worn pack, higher internal resistance", estimated=True,
        blurb="Extra internal-resistance heat at 80% health under full discharge.",
    ),
    "charger_efficiency": Constant(
        value=0.90, unit="fraction",
        source="estimate — GaN/brick adapter class", estimated=True,
        blurb="Wall-to-DC conversion efficiency of the laptop power adapter.",
    ),
    # --- Fans & acoustics -------------------------------------------------
    "fan_count_laptop": Constant(
        value=2, unit="fans", source="dual-fan layout, m16/18-class chassis",
        estimated=False,
        blurb="Blower pair in the laptop chassis.",
    ),
    "fan_count_desktop": Constant(
        value=4, unit="fans", source="estimate — tower intake/exhaust/CPU/GPU",
        estimated=True,
        blurb="Case + cooler fans modeled in the tower.",
    ),
    "fan_pmax_laptop_w": Constant(
        value=5, unit="W", source="estimate — high-static-pressure blower",
        estimated=True,
        blurb="Per-fan power at 100% rpm, laptop blower.",
    ),
    "fan_pmax_desktop_w": Constant(
        value=6, unit="W", source="estimate", estimated=True,
        blurb="Per-fan power at 100% rpm, tower fan.",
    ),
    "fan_floor_pct": Constant(
        value=20, unit="% rpm", source="estimate", estimated=True,
        blurb="Idle fan floor while powered on.",
    ),
    "fan_kp": Constant(
        value=1.2, unit="%rpm per K per tick", source="estimate", estimated=True,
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
    # Acoustics (DCI-064). A first-order model: one source for the fan set,
    # level against speed from the fan law for sound power, added to the room
    # as energy. It ignores the shift in A-weighting as blade-pass frequency
    # moves with speed, and tones.
    "fan_noise_max_dba": Constant(
        value=52, unit="dB(A)",
        source="estimate — ~52 dB(A) at full blower, the figure this model has always used",
        estimated=True,
        blurb="Fan noise alone at 100% rpm (L_max), all fans as one source.",
    ),
    "fan_noise_k_db": Constant(
        value=50, unit="dB",
        source=(
            "estimate — the fan law for sound power at fixed size, "
            "L2 = L1 + 50·log10(n2/n1), which is sound power scaling with "
            "speed to the fifth power. Seen only as excerpts of fan-law "
            "reference sheets in search results; no primary reference "
            "(ASHRAE Handbook, AMCA 301) was opened for this model"
        ),
        estimated=True,
        blurb=(
            "Slope of fan noise per decade of speed (per unit of log10 speed): halving the speed "
            "cuts 15.05 dB. A central value; real blowers are roughly 40 "
            "to 60 dB per decade (that range is an estimate too)."
        ),
    ),
    "room_dba": Constant(
        value=20, unit="dB(A)",
        source="estimate — a quiet office at night; about 35 dB(A) for an open office in use",
        estimated=True,
        blurb=(
            "Background level of the room. Fan and room add as energy, "
            "10·log10(10^(L_fan/10) + 10^(L_room/10)), so the meter never "
            "reads below the room. A scenario may set its own "
            "(environment.roomDba)."
        ),
    ),
    "quiet_fan_cap_pct": Constant(
        value=55, unit="% rpm", source="estimate", estimated=True,
        blurb="Fan ceiling in quiet mode — the cap that costs FPS.",
    ),
    # --- Base platform ----------------------------------------------------
    "base_laptop_w": Constant(
        value=12, unit="W",
        source="estimate — display, board, VRs, wireless", estimated=True,
        blurb="Fixed platform power, laptop (display dominates).",
    ),
    "base_desktop_w": Constant(
        value=25, unit="W", source="estimate — board, pumps, RGB, VRs",
        estimated=True,
        blurb="Fixed platform power, tower (no display).",
    ),
    "ram_w_per_16gb": Constant(
        value=1.5, unit="W", source="estimate", estimated=True,
        blurb="Memory power per 16 GB populated.",
    ),
    "nvme_w_each": Constant(
        value=3.0, unit="W", source="estimate — mixed idle/active", estimated=True,
        blurb="Per-NVMe average power.",
    ),
    # --- All-in-one (DCI-162) ---------------------------------------------
    # The panel's watts are a config field (DeviceConfig.panel_w), not a
    # constant. Together these give about 15 W for board, memory, SSD, fan and
    # Wi-Fi, DCI-162's estimate for the platform.
    "base_aio_w": Constant(
        value=9, unit="W",
        source="estimate — board, voltage regulators and Wi-Fi of an all-in-one",
        estimated=True,
        blurb="Fixed platform power, all-in-one, without memory, storage, fan or panel.",
    ),
    "fan_count_aio": Constant(
        value=1, unit="fans", source="estimate — one blower behind the panel",
        estimated=True,
        blurb="Blowers modeled in the all-in-one.",
    ),
    "fan_pmax_aio_w": Constant(
        value=2, unit="W", source="estimate — small blower", estimated=True,
        blurb="Fan power at 100% rpm, all-in-one.",
    ),
    "cpu_r_th_aio": Constant(
        value=0.55, unit="K/W",
        source="estimate — a blower-cooled heat sink behind a panel, between the laptop's and the tower's cooling",
        estimated=True,
        blurb="CPU junction-to-air thermal resistance, all-in-one.",
    ),
    "aio_panel_preheat_r": Constant(
        value=0.2, unit="K/W",
        source="estimate — the share of the panel's heat that reaches the CPU's intake air",
        estimated=True,
        blurb="Rise of the air at the CPU's heat sink per watt of panel power, all-in-one.",
    ),
    "skin_r_th_aio": Constant(
        value=0.08, unit="K/W", source="estimate — a 24-inch shell, larger than a laptop's", estimated=True,
        blurb="Rear-shell rise above ambient per watt of wall draw, all-in-one (the supply is inside). No touch cap acts on it.",
    ),
    # --- NPU (Pro Max Plus personality, spec 07) --------------------------
    "npu_max_w": Constant(
        value=40, unit="W",
        source=(
            "estimate of typical single-stream inference draw — the Qualcomm "
            "AI 100 PC Inference Card is reported at a 75 W thermal design "
            "power (https://www.laptopmag.com/laptops/dells-new-laptop-ditches-gpu-for-npu); Dell publishes no sustained figure"
        ),
        estimated=True,
        blurb="Discrete NPU card (Qualcomm AI 100 PC Inference Card) power at full inference load; reported card TDP is 75 W.",
    ),
    "npu_idle_w": Constant(
        value=3, unit="W", source="estimate", estimated=True,
        blurb="NPU card idle power.",
    ),
    # --- Inference engines: tokens/s at full engine power (spec 07) -------
    "tokps_cpu": Constant(
        value=6, unit="tokens/s",
        source=(
            "estimate — ~13B-class local LLM, 4-bit weights, on a mobile "
            "CPU; the same model at the same precision is assumed on all "
            "three engines so the comparison isolates the silicon"
        ),
        estimated=True,
        blurb="Token rate with the LLM preset running on the CPU (~13B-class model, 4-bit weights).",
    ),
    "tokps_gpu": Constant(
        value=45, unit="tokens/s",
        source=(
            "estimate — same ~13B-class model at 4-bit weights as the CPU "
            "and NPU legs, so the engine comparison is not a quantization "
            "comparison"
        ),
        estimated=True,
        blurb="Token rate on the discrete GPU (~13B-class model, 4-bit weights).",
    ),
    "tokps_npu": Constant(
        value=30, unit="tokens/s",
        source=(
            "estimate — same order as StorageReview's measured ~30 tokens/s "
            "on Llama 3.1 8B at batch 1 on this card (https://www.storagereview.com/review/dell-pro-max-16-plus-with-qualcomm-aic100-review-excellent-workstation-experimental-accelerator); the 13B-class "
            "model here is illustrative"
        ),
        estimated=True,
        blurb="Token rate on the discrete NPU — slower than the GPU, far better per joule.",
    ),
    # --- FPS proxy --------------------------------------------------------
    "fps_ref": Constant(
        value=120, unit="FPS", source="estimate — proxy scale, not a benchmark",
        estimated=True,
        blurb="FPS at 100% of configured TGP delivered; scales with delivered power^0.8.",
    ),
    "fps_exponent": Constant(
        value=0.8, unit="—", source="estimate — diminishing returns of GPU watts",
        estimated=True,
        blurb="FPS vs delivered-power nonlinearity.",
    ),
    # --- Dust on the fins (TI-031) ----------------------------------------
    "dust_budget_exponent": Constant(
        value=0.8, unit="—",
        source=(
            "estimate — the Reynolds-number exponent of the Dittus-Boelter correlation "
            "for turbulent flow in smooth tubes (Nu = 0.023 Re^0.8 Pr^n), "
            "https://en.wikipedia.org/wiki/Nusselt_number, read 2026-12-12. A laptop's narrow "
            "fin passages may run laminar, where the exponent is lower (0.5 on a flat plate)"
        ),
        estimated=True,
        blurb="How the sustained thermal budget scales with the airflow dust leaves.",
    ),
    # --- Protection -------------------------------------------------------
    "battery_shutdown_pct": Constant(
        value=2, unit="%", source="estimate — OS emergency hibernate point",
        estimated=True,
        blurb="Charge level at which the device powers off on battery.",
    ),
    "psu_trip_fraction": Constant(
        value=1.1, unit="× capacity", source="estimate", estimated=True,
        blurb="Sustained desktop-PSU load fraction that trips protection.",
    ),
    "psu_trip_seconds": Constant(
        value=20, unit="s", source="estimate", estimated=True,
        blurb="How long overcurrent must persist before the desktop PSU trips.",
    ),
    # --- Device-class rows (DCI-292) ----------------------------------------
    "skin_area_ref_mm2": Constant(
        value=71_145, unit="mm²",
        source="the Dell Pro Max 14 (MC14250) footprint, 313.00 x 227.30 mm (dell.com, app/pm14.py); "
               "estimate — that skin_r_th describes this shell is this model's choice",
        estimated=True,
        blurb="Footprint of the shell skin_r_th is taken to describe. A shell with a stated area gets skin_r_th x this / its area.",
    ),
    "dvfs_exponent": Constant(
        value=2.5, unit="—",
        source="estimate — dynamic power ~ N x f^a with a between 2 and 3; the suite's shared figure",
        estimated=True,
        blurb="How steeply a chip's power rises with its clock. Sets the clock a power cap allows.",
    ),
    "gpu_core_full_clock_w": Constant(
        value=115 / 3328, unit="W",
        source="estimate — NVIDIA's 115 W top figure for the RTX PRO 2000 Blackwell spread over its "
               "3,328 CUDA cores; NVIDIA publishes no per-core power or clock ceiling",
        estimated=True,
        blurb="Watts one GPU core takes at the clock ceiling. Below cores x this, the GPU's clock is held down by its power.",
    ),
    "gpu_ref_cores": Constant(
        value=2560, unit="—",
        source="NVIDIA RTX PRO 1000 Blackwell, 2,560 CUDA cores (NVIDIA comparison page, app/pmp14.py); "
               "its use as the 100 % mark is this model's",
        estimated=False,
        blurb="The core count whose render rate at the clock ceiling reads 100.",
    ),
}

# Desktop PSU efficiency curve (load fraction → efficiency), 80 Plus
# Gold-class approximation; linear interpolation, flat beyond the ends.
# The 20/50/100% points are read from twinkit's 80 PLUS table (DCI-275): the
# list is the same five points as before. 90 / 92 / 89 % is Gold only at
# 230 V EU internal; at 115 V the same figures are Platinum and Gold is
# 87 / 90 / 87 %. The label "Gold-class" therefore holds only for a 230 V
# supply. Which one the tower has is an owner decision (DCI-275): adopting
# Gold at 115 V would move every served wall-power figure of the tower.
PSU_SUPPLY = eightyplus.SupplyCurve(
    grade="gold", input="230v-internal",
    light_load=((0.0, 0.80), (0.10, 0.87)),
    light_load_source="estimate: Gold certifies nothing below 20 % load",
    light_load_estimated=True,
)
PSU_EFFICIENCY_CURVE: list[tuple[float, float]] = eightyplus.points(PSU_SUPPLY)

PSU_CURVE_SOURCE = "estimate — 80 Plus Gold-class approximation"

# The all-in-one's internal supplies (DCI-162): the 80 PLUS thresholds for
# 115 V internal supplies at 20 / 50 / 100 % load. They are the minimums a
# supply must meet to carry the badge, not measurements of Dell's supply; the
# curve is flat below 20 % (an estimate: the programme sets nothing there).
# The rows are read from twinkit's 80 PLUS table (DCI-275); same points.
# "gold" is the tower's opt-in: Gold at 115 V, 87 / 90 / 87 %, beside the
# default PSU_SUPPLY above, whose 90 / 92 / 89 % is Gold at 230 V only.
PSU_CLASS_CURVES: dict[str, list[tuple[float, float]]] = {
    grade: eightyplus.points(eightyplus.SupplyCurve(grade=grade, input="115v-internal"))
    for grade in ("bronze", "gold", "platinum")
}
PSU_CLASS_SOURCE = (
    "80 PLUS 115 V internal non-redundant thresholds (Wikipedia, '80 Plus', "
    "https://en.wikipedia.org/wiki/80_Plus, read 2026-12-11): minimums for the "
    "badge, not measurements of any Dell supply"
)


# --- Shell materials (DCI-105) ---------------------------------------------
# Thermal effusivity e = sqrt(k·ρ·c) decides what a hand feels in the first
# seconds of a touch. Aluminium's row was read (Wikipedia "Aluminium", read
# 2026-12-09: 237 W/(m·K), 2.699 g/cm³, 24.20 J/(mol·K) over 26.982 g/mol =
# 897 J/(kg·K)); it is the pure metal, and a wrought alloy such as 6061
# conducts roughly a third less. The other rows are textbook-order values
# that were not re-read for this model and are marked as estimates. Skin
# varies with blood flow and site, roughly 1,000 to 1,800 W·s^½/(m²·K);
# SKIN_EFFUSIVITY_RANGE carries that span so the sensitivity can be shown.

class ShellMaterialProps(NamedTuple):
    label: str
    k_w_mk: float          # thermal conductivity, W/(m·K)
    rho_kg_m3: float       # density, kg/m³
    c_j_kgk: float         # specific heat, J/(kg·K)
    source: str
    estimated: bool


SHELL_MATERIALS: dict[str, ShellMaterialProps] = {
    "aluminium": ShellMaterialProps(
        "Aluminium", 237.0, 2699.0, 897.0,
        "Wikipedia, 'Aluminium' infobox (pure metal, 20 °C), read 2026-12-09: "
        "https://en.wikipedia.org/wiki/Aluminium",
        False,
    ),
    "magnesium-alloy": ShellMaterialProps(
        "Magnesium alloy", 96.0, 1800.0, 1000.0,
        "estimate — textbook-order values for a wrought magnesium alloy, not re-read",
        True,
    ),
    "glass": ShellMaterialProps(
        "Glass", 1.0, 2500.0, 840.0,
        "estimate — textbook-order values for soda-lime glass, not re-read",
        True,
    ),
    "abs": ShellMaterialProps(
        "ABS plastic", 0.17, 1050.0, 1400.0,
        "estimate — textbook-order values for ABS, not re-read",
        True,
    ),
}

SKIN = ShellMaterialProps(
    "Skin", 0.37, 1100.0, 3400.0,
    "estimate — textbook-order values for skin near 33 °C, not re-read; "
    "Wikipedia's 'Thermal effusivity' table (read 2026-12-09) lists skin at "
    "1.0 and aluminium at 23.7 kJ/(m²·K·s^½), the same order as the 1,180 "
    "and 23,950 computed here",
    True,
)

# Skin effusivity's plausible span, W·s^½/(m²·K) — an estimate.
SKIN_EFFUSIVITY_RANGE: tuple[float, float] = (1000.0, 1800.0)

CONTACT_FORMULA_SOURCE = (
    "Interface temperature of two semi-infinite bodies, "
    "T = (e1·T1 + e2·T2)/(e1 + e2) with e = sqrt(k·ρ·c): Wikipedia, "
    "'Thermal effusivity', read 2026-12-09: "
    "https://en.wikipedia.org/wiki/Thermal_effusivity"
)

# Touch-temperature limits, for reference only: the engine does not use them.
# These are SURFACE temperatures for thermal energy class TS1, by material and
# by how long the part is touched, as abridged in UL's technical brief on
# IEC 62368-1 ("derived from Table 42"; Flore Chiang, 22 October 2010). The
# brief was read on 2026-12-09; the standard itself and ISO 13732-1, which
# the brief says the limits are based on, were not opened. Table numbering
# and values may differ in later editions.
TOUCH_LIMITS_SOURCE = (
    "UL technical brief 'IEC 62368-1: Touch Temperature Limits' (Flore "
    "Chiang, 22 October 2010), abridged from the standard's Table 42, read "
    "2026-12-09: https://japan.ul.com/wp-content/uploads/sites/27/2014/06/1_techbrief_touchtemp.pdf "
    "— the standard itself was not opened"
)
# (contact duration, metal °C, plastic and rubber °C)
TOUCH_LIMITS_TS1: list[tuple[str, float, float]] = [
    ("longer than 1 min", 48.0, 48.0),
    ("10 s to 1 min", 51.0, 60.0),
    ("1 s to 10 s", 60.0, 77.0),
    ("less than 1 s", 70.0, 94.0),
]


def effusivity(k_w_mk: float, rho_kg_m3: float, c_j_kgk: float) -> float:
    """Thermal effusivity, W·s^½/(m²·K)."""
    return math.sqrt(k_w_mk * rho_kg_m3 * c_j_kgk)


def shell_effusivity(material: str) -> float | None:
    """Effusivity of a shell material, or None when the material is not stated."""
    m = SHELL_MATERIALS.get(material)
    return effusivity(m.k_w_mk, m.rho_kg_m3, m.c_j_kgk) if m else None


SKIN_EFFUSIVITY = effusivity(SKIN.k_w_mk, SKIN.rho_kg_m3, SKIN.c_j_kgk)


def value(name: str) -> float:
    """Shorthand the engine uses; keeps call sites terse."""
    return CONSTANTS[name].value


# --- Postures (DCI-317) -------------------------------------------------------
# What each way of using a machine does to it. Every figure is this model's
# estimate: Dell publishes no power limit by posture, and no Dell document
# read for this model says where the Dell 16 Plus 2-in-1's vents are. The
# "lap" factor is the on_lap_budget_factor the engine always had.

class PostureRule(NamedTuple):
    label: str
    budget_factor: float      # share of the desk budget the silicon keeps
    touched_surface: str      # "palmrest" | "bottom" | "none"
    contact_minutes: float    # how long a person stays on that surface
    intake_open: bool
    needs_hinge: bool         # only a 360-degree hinge reaches it
    source: str
    estimated: bool


_POSTURE_EST = "estimate — this model's; Dell publishes no power limit by posture"

POSTURE_RULES: dict[str, PostureRule] = {
    "desk": PostureRule("Laptop on a desk", 1.00, "palmrest", 30.0, True, False, _POSTURE_EST, True),
    "lap": PostureRule(
        "Laptop on a lap", CONSTANTS["on_lap_budget_factor"].value, "bottom", 30.0, False, False,
        "estimate — the on_lap_budget_factor this model has always used", True,
    ),
    "tent": PostureRule("Tent", 1.00, "none", 0.0, True, True, _POSTURE_EST, True),
    "stand": PostureRule(
        "Stand, keyboard face down", 1.00, "none", 0.0, True, True,
        _POSTURE_EST + "; assumes the intake is on the bottom cover, which then faces up", True,
    ),
    "tablet-held": PostureRule(
        "Tablet, held", 0.55, "bottom", 20.0, False, True,
        _POSTURE_EST + "; assumes the base cover's intake is pressed to the back of the lid", True,
    ),
    "tablet-flat": PostureRule(
        "Tablet, flat on a table", 0.70, "none", 0.0, False, True,
        _POSTURE_EST + "; taken as the lap figure, the intake being covered the same way", True,
    ),
}


def posture_rule(posture: str) -> PostureRule:
    return POSTURE_RULES[posture]
