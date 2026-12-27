"""Every model constant in one place, each with units and a source — the
spec's editable data file (§2), moved to backend data so the tests can
validate the table itself and the frontend receives it over the wire.

``source`` is honest per the repo's no-invented-specs rule: values taken
from Dell's published documentation cite it; everything else says
``estimate`` and the UI badges readouts that derive from estimates. Refine
against the Dell R760 Technical Guide over time — changing a value here
changes behavior without touching engine code (spec §9.5).
"""

from __future__ import annotations

from twinkit import air, eightyplus

from .models import Constant

CONSTANTS: dict[str, Constant] = {
    # --- CPU -------------------------------------------------------------
    "cpu_idle_fraction": Constant(
        value=0.15, unit="fraction of TDP",
        source="estimate — spec §3.1 gives 12–18%", estimated=True,
        blurb="CPU package power at 0% utilization, as a fraction of TDP.",
    ),
    "cpu_util_exponent": Constant(
        value=1.4, unit="—",
        source="estimate — spec §4 realistic power curve", estimated=True,
        blurb="Nonlinearity of power vs utilization: P = idle + (TDP−idle)·util^k.",
    ),
    "cpu_boost_multiplier": Constant(
        value=1.15, unit="× TDP",
        source="estimate — spec §3.1 turbo excursion", estimated=True,
        blurb="Short-excursion boost above TDP at 100% utilization.",
    ),
    "cpu_boost_seconds": Constant(
        value=60, unit="s",
        source="estimate — spec §3.1", estimated=True,
        blurb="How long boost holds before settling to TDP.",
    ),
    "cpu_r_th_hp": Constant(
        value=0.145, unit="K/W",
        source="estimate — high-performance heatsink", estimated=True,
        blurb="CPU junction-to-air thermal resistance, HP heatsink.",
    ),
    "cpu_r_th_std": Constant(
        value=0.22, unit="K/W",
        source="estimate — standard heatsink", estimated=True,
        blurb="CPU junction-to-air thermal resistance, standard heatsink.",
    ),
    "heatsink_ref_cfm": Constant(
        value=120, unit="CFM",
        source="estimate — chassis airflow at which the cpu_r_th values hold",
        estimated=True,
        blurb="Reference total airflow for the CPU heatsink resistances.",
    ),
    "heatsink_flow_exponent": Constant(
        value=0.65, unit="—",
        source="estimate — forced-convection fin resistance ∝ velocity^-n, n≈0.5–0.8",
        estimated=True,
        blurb="How strongly heatsink resistance rises as airflow falls.",
    ),
    "cpu_tau": Constant(
        value=20, unit="s",
        source="estimate — spec §5.2", estimated=True,
        blurb="First-order thermal time constant, CPU silicon + heatsink.",
    ),
    "cpu_target_c": Constant(
        value=85, unit="°C",
        source="estimate — spec §5.3 controller target", estimated=True,
        blurb="Fan controller's CPU temperature target.",
    ),
    "cpu_throttle_c": Constant(
        value=98, unit="°C",
        source="estimate — spec §5.5 Tjmax proxy", estimated=True,
        blurb="CPU throttle threshold (proxy for Tjmax minus margin).",
    ),
    "cpu_shutdown_c": Constant(
        value=105, unit="°C",
        source="estimate — spec §5.5", estimated=True,
        blurb="Sustained CPU temperature that forces emergency power-off.",
    ),
    # --- Memory ----------------------------------------------------------
    "dimm_idle_w": Constant(
        value=1.5, unit="W", source="estimate — spec §3.2", estimated=True,
        blurb="Per-DIMM power at idle.",
    ),
    "dimm_active_w": Constant(
        value=4.0, unit="W", source="estimate — spec §3.2", estimated=True,
        blurb="Per-DIMM power at full memory-bandwidth utilization.",
    ),
    "dimm_airflow_penalty": Constant(
        value=0.05, unit="fraction", source="estimate — spec §3.2", estimated=True,
        blurb="Airflow penalty when all 32 DIMM slots are populated.",
    ),
    # --- Storage ---------------------------------------------------------
    "hdd_active_w": Constant(value=8.0, unit="W", source="estimate — spec §3.3", estimated=True, blurb="3.5-inch HDD active power."),
    "hdd_idle_w": Constant(value=5.0, unit="W", source="estimate — spec §3.3", estimated=True, blurb="3.5-inch HDD idle power."),
    "ssd_active_w": Constant(value=4.0, unit="W", source="estimate — spec §3.3", estimated=True, blurb="2.5-inch SATA/SAS SSD active power."),
    "ssd_idle_w": Constant(value=2.0, unit="W", source="estimate — spec §3.3", estimated=True, blurb="2.5-inch SSD idle power."),
    "nvme_active_w": Constant(value=12.0, unit="W", source="estimate — spec §3.3", estimated=True, blurb="NVMe drive active power."),
    "nvme_idle_w": Constant(value=5.0, unit="W", source="estimate — spec §3.3", estimated=True, blurb="NVMe drive idle power."),
    "drive_airflow_penalty": Constant(
        value=0.005, unit="fraction/drive", source="estimate — spec §3.3", estimated=True,
        blurb="Airflow penalty per populated front-bay drive (capped at 15%).",
    ),
    "drive_tau": Constant(
        value=300, unit="s", source="estimate — spec §5.2", estimated=True,
        blurb="First-order thermal time constant, drive group.",
    ),
    # --- GPU -------------------------------------------------------------
    "gpu_dw_tdp": Constant(
        value=300, unit="W",
        source=(
            "Dell R760 spec sheet lists up to 2 x 350 W double-wide GPUs; "
            "this model uses a 300 W-class card, inside that ceiling — "
            "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r760-spec-sheet.pdf"
        ),
        estimated=False,
        blurb="Double-wide GPU TDP class modeled (Dell's ceiling is 350 W per card).",
    ),
    "gpu_sw_tdp": Constant(
        value=75, unit="W",
        source=(
            "Dell R760 spec sheet — up to 6 x 75 W single-wide GPUs — "
            "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r760-spec-sheet.pdf"
        ),
        estimated=False,
        blurb="Single-wide accelerator TDP class modeled.",
    ),
    "gpu_idle_fraction": Constant(
        value=0.10, unit="fraction of TDP", source="estimate", estimated=True,
        blurb="GPU power at 0% utilization, as a fraction of TDP.",
    ),
    "gpu_r_th": Constant(
        value=0.12, unit="K/W", source="estimate", estimated=True,
        blurb="GPU junction-to-air thermal resistance.",
    ),
    "gpu_tau": Constant(
        value=20, unit="s", source="estimate — spec §5.2", estimated=True,
        blurb="First-order thermal time constant, GPU silicon + heatsink.",
    ),
    "gpu_target_c": Constant(
        value=80, unit="°C", source="estimate", estimated=True,
        blurb="Fan controller's GPU temperature target.",
    ),
    "gpu_throttle_c": Constant(
        value=92, unit="°C", source="estimate", estimated=True,
        blurb="GPU throttle threshold.",
    ),
    # --- Platform --------------------------------------------------------
    "platform_base_w": Constant(
        value=60, unit="W", source="estimate — board, iDRAC, VRs, misc", estimated=True,
        blurb="Fixed platform power: motherboard, BMC, voltage regulation.",
    ),
    # --- Fans ------------------------------------------------------------
    "fan_count": Constant(
        value=6, unit="fans",
        source=(
            "Dell R760 spec sheet — up to 6 hot-plug fans (Standard, HPR "
            "Silver or HPR Gold) — https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r760-spec-sheet.pdf"
        ),
        estimated=False,
        blurb="Fan-wall population in the standard chassis.",
    ),
    "fan_pmax_gold_w": Constant(
        value=25, unit="W", source="estimate — spec §5.3", estimated=True,
        blurb="Per-fan power at 100% rpm, high-performance (Gold) kit.",
    ),
    "fan_pmax_std_w": Constant(
        value=15, unit="W", source="estimate — spec §5.3", estimated=True,
        blurb="Per-fan power at 100% rpm, standard kit.",
    ),
    "fan_cfm_gold": Constant(
        value=30, unit="CFM/fan", source="estimate", estimated=True,
        blurb="Per-fan airflow at 100% rpm, Gold kit.",
    ),
    "fan_cfm_std": Constant(
        value=22, unit="CFM/fan", source="estimate", estimated=True,
        blurb="Per-fan airflow at 100% rpm, standard kit.",
    ),
    "fan_floor_pct": Constant(
        value=15, unit="% rpm", source="estimate — spec §5.3", estimated=True,
        blurb="Idle fan floor.",
    ),
    "fan_floor_gpu_pct": Constant(
        value=30, unit="% rpm", source="estimate — spec §5.3", estimated=True,
        blurb="Fan floor when any double-wide GPU is present.",
    ),
    "fan_kp": Constant(
        value=3.0, unit="%rpm per K per tick", source="estimate", estimated=True,
        blurb=(
            "Gain of the default fan law, rpm += kp × error each tick. It "
            "adds to the last speed, so it is an integral controller, not "
            "the proportional one it was first called (DCI-098)."
        ),
    ),
    # --- Fan loop PI option (DCI-098) -------------------------------------
    # Used only when ServerConfig.fan_controller is "pi" or "pi-fixed". The
    # integral time is the part's own thermal time constant (cpu_tau or
    # gpu_tau), which cancels the thermal pole. None of these is Dell's
    # firmware: iDRAC's fan tables and PID settings are not published.
    "fan_pi_lambda": Constant(
        value=2.0, unit="×",
        source=(
            "estimate: design choice, loop gain Kc·g giving a closed-loop "
            "time constant of tau/2 = 10 s (docs/spec_fan_loop.md)"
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
        blurb="Smallest gain the scheduled PI may use (low fan speed, steep plant).",
    ),
    "fan_pi_kc_max": Constant(
        value=40.0, unit="%rpm per K",
        source="estimate: upper clamp of the scheduled gain (DCI-098)",
        estimated=True,
        blurb="Largest gain the scheduled PI may use (fans near full speed, flat plant).",
    ),
    "fan_ghat_delta_pct": Constant(
        value=0.5, unit="% rpm",
        source=(
            "estimate: a numerical setting, the half-step of the central "
            "difference that measures the plant gain"
        ),
        estimated=True,
        blurb="Step used to differentiate steady die temperature by fan speed.",
    ),
    "lane_a_share": Constant(
        value=0.6, unit="fraction", source="estimate — spec §5.1 lane split", estimated=True,
        blurb="Share of total airflow through the CPU/DIMM lane (rest is PCIe/GPU lane).",
    ),
    # --- Illustrative air field and margin display (DCI-010) --------------
    "air_dead_lane_flow_fraction": Constant(
        value=0.25, unit="fraction of a live lane's flow",
        source=(
            "estimate: a stopped rotor blocks most of its opening, and the "
            "neighbouring fans still draw some air through and around it; "
            "no published R760 figure was found. Used only by the "
            "illustrative air field, never by the engine's temperatures"
        ),
        estimated=True,
        blurb="Airflow through the lane behind a dead fan, relative to a live lane.",
    ),
    "air_lateral_mix_fraction": Constant(
        value=0.08, unit="fraction of lane flow per map column",
        source=(
            "estimate: shrouds keep the lanes mostly separate, so a small "
            "sideways exchange per 2.5 map units; chosen so a hot pocket "
            "blurs over about two lanes by the rear. Used only by the "
            "illustrative air field"
        ),
        estimated=True,
        blurb="Share of the air neighbouring lanes swap per column of the air field.",
    ),
    "air_heatsink_ntu": Constant(
        value=0.7, unit="dimensionless (NTU = hA / (m_dot * cp))",
        source=(
            "estimate, derived from this model's own constants: if half of "
            "cpu_r_th_hp (0.145 K/W) is fin-to-air convection, hA = 1 / "
            "0.0725 = 13.8 W/K at heatsink_ref_cfm; one CPU's share of that "
            "air is 120 CFM x lane_a_share 0.6 / 2 = 36 CFM = 0.0204 kg/s, "
            "m_dot*cp = 20.5 W/K, so NTU = 0.67. The half is a guess. Used "
            "only by the illustrative air field"
        ),
        estimated=True,
        blurb="How much of its possible heat pickup a live lane's air gets from a surface.",
    ),
    "throttle_warn_margin_c": Constant(
        value=8, unit="K",
        source=(
            "estimate: a display choice, the margin below the throttle "
            "threshold at which the bar and the ring change to the warning "
            "colour; not a Dell threshold"
        ),
        estimated=True,
        blurb="Margin to the throttle threshold inside which the display warns.",
    ),
    # --- Air & environment ----------------------------------------------
    "air_cp": Constant(
        value=1005, unit="J/(kg·K)",
        source="specific heat of air — physical constant", estimated=False,
        blurb="Specific heat capacity of air at constant pressure.",
    ),
    # The constant-mode figures live in twinkit.air (DCI-320); the served
    # values are unchanged, bit for bit.
    "air_density_sl": Constant(
        value=air.CONSTANT_DENSITY, unit="kg/m³",
        source="air density at sea level, ~20 °C — physical constant", estimated=False,
        blurb="Air density at sea level.",
    ),
    "altitude_density_per_km": Constant(
        value=air.CONSTANT_LAPSE_PER_KM, unit="fraction/1000 m",
        source="≈9% density loss per 1000 m — standard atmosphere approx.",
        estimated=False,
        blurb="Air-density derate per 1000 m of altitude.",
    ),
    "cfm_to_m3s": Constant(
        value=0.000472, unit="(m³/s)/CFM",
        source="unit conversion — exact", estimated=False,
        blurb="Cubic feet per minute to cubic metres per second.",
    ),
    "inlet_shutdown_c": Constant(
        value=55, unit="°C", source="estimate — spec §5.5", estimated=True,
        blurb="Effective inlet temperature that forces emergency power-off.",
    ),
    "ashrae_a2_recommended_c": Constant(
        value=27, unit="°C",
        source="ASHRAE A2 recommended envelope upper bound", estimated=False,
        blurb="Upper bound of the ASHRAE-recommended inlet band (annotated on the slider).",
    ),
    "ashrae_a2_allowable_c": Constant(
        value=35, unit="°C",
        source="ASHRAE A2 allowable envelope upper bound", estimated=False,
        blurb="Upper bound of the ASHRAE A2 allowable inlet band.",
    ),
    "derate_start_m": Constant(
        value=900, unit="m",
        source=(
            "Dell R760 environmental specifications (ASHRAE A2) — maximum "
            "temperature is reduced by 1 °C/300 m above 900 m — "
            "https://www.dell.com/support/manuals/en-us/poweredge-r760/per760_ism_pub/environmental-specifications?guid=guid-11193b30-1caa-4e7b-900f-bc79a66398ad&lang=en-us"
        ),
        estimated=False,
        blurb="Altitude above which supported ambient derates.",
    ),
    # --- PSU -------------------------------------------------------------
    "psu_overcurrent_trip_fraction": Constant(
        value=1.05, unit="× capacity", source="estimate — spec §3.5", estimated=True,
        blurb="Sustained load fraction that trips a PSU.",
    ),
    "psu_overcurrent_trip_seconds": Constant(
        value=30, unit="s", source="estimate — spec §3.5", estimated=True,
        blurb="How long overcurrent must persist before the trip.",
    ),
    # --- PSU hot spare (DCI-065) ----------------------------------------
    "psu_hot_spare_wake_fraction": Constant(
        value=0.50, unit="× capacity",
        source=(
            "Dell PowerEdge R760 Installation and Service Manual, Hot spare "
            "feature: by default the redundant PSU becomes active if the "
            "load on the active PSU is more than 50 percent of PSU rated "
            "power wattage (read 2026-12-09) — "
            "https://www.dell.com/support/manuals/en-us/poweredge-r760/per760_ism_pub/hot-spare-feature?guid=guid-2eb2af3f-236e-4eee-a8d6-488afba1c293&lang=en-us"
        ),
        estimated=False,
        blurb="Load on the active PSU above which the sleeping PSU wakes.",
    ),
    "psu_hot_spare_sleep_fraction": Constant(
        value=0.20, unit="× capacity",
        source=(
            "Dell PowerEdge R760 Installation and Service Manual, Hot spare "
            "feature: by default the redundant PSU returns to sleep if the "
            "load on the active PSU falls below 20 percent of PSU rated "
            "power wattage (read 2026-12-09). With both awake each carries "
            "half, so this is 40 percent of one rating in total DC load; "
            "that reading of the sentence is this model's — "
            "https://www.dell.com/support/manuals/en-us/poweredge-r760/per760_ism_pub/hot-spare-feature?guid=guid-2eb2af3f-236e-4eee-a8d6-488afba1c293&lang=en-us"
        ),
        estimated=False,
        blurb="Load on each active PSU below which one goes back to sleep.",
    ),
    "power_cap_step_down": Constant(
        value=0.02, unit="fraction",
        source=(
            "estimate — how much of the processor and GPU power the cap takes "
            "off each second while the wall is over it; Dell publishes no "
            "response time for iDRAC power capping"
        ),
        estimated=True,
        blurb="Power cap: clamp step down per second while over the cap.",
    ),
    "power_cap_step_up": Constant(
        value=0.002, unit="fraction",
        source="estimate — this model's recovery step; no published figure",
        estimated=True,
        blurb="Power cap: clamp step back up per second when there is room.",
    ),
    "power_cap_hysteresis_w": Constant(
        value=20.0, unit="W",
        source=(
            "estimate — chosen larger than the wall watts one step up can add "
            "(under 17 W in any build), so the clamp cannot hunt; not a Dell "
            "figure"
        ),
        estimated=True,
        blurb="Power cap: wall watts of room needed before power is given back.",
    ),
    "power_cap_release_s": Constant(
        value=30.0, unit="s",
        source=(
            "estimate — longer than the fan loop's ring (about 20 s here), so "
            "the cap and the fan controller cannot hunt against each other; "
            "not a Dell figure"
        ),
        estimated=True,
        blurb="Power cap: seconds of room needed before power is given back.",
    ),
    "power_cap_guard_w": Constant(
        value=15.0, unit="W",
        source=(
            "estimate — how far under the cap the clamp aims once it is "
            "holding something back, so the fan loop's ripple stays below the "
            "cap; not a Dell figure"
        ),
        estimated=True,
        blurb="Power cap: wall watts aimed under the cap while capping.",
    ),
    "psu_sleep_w": Constant(
        value=0.0, unit="W",
        source=(
            "estimate — neither Dell's R760 hot spare page nor KB 000202926 "
            "gives the wall draw of a PSU in the sleep state; 0 is a "
            "placeholder, not a measurement, and the build panel lets the "
            "reader raise it to see how few watts cancel the saving"
        ),
        estimated=True,
        blurb="Wall draw of a PSU asleep under hot spare (default for the build).",
    ),
    "shutdown_sustain_seconds": Constant(
        value=5, unit="s", source="estimate", estimated=True,
        blurb="How long critical CPU overtemp must persist before power-off.",
    ),
    # --- Contained cold aisle (DCI-078, recirculation_mode="aisle") -------
    "aisle_fan_shutoff_pa": Constant(
        value=150, unit="Pa",
        source=(
            "estimate: the pressure at which one server's fan wall at 100% "
            "rpm moves no air. No R760 figure is published. Siddarth, "
            "Eiland, Fernandes and Agonafer (ITHERM 2018, 'Impact of Static "
            "Pressure Differential Between Supply Air and Return Exhaust on "
            "Server Level Performance', read 2026-12-10) measured flow "
            "reversal in a 60 mm server fan once the pressure across it "
            "passed 0.61 inH2O (152 Pa); this model takes 150 Pa as the "
            "R760 fan wall's shut-off, scaling with rpm squared (fan law) — "
            "https://par.nsf.gov/servlets/purl/10065917. Dell's 2009 white "
            "paper 'IT Equipment Response to External Pressure' gives the "
            "curve's shape (no flow at shut-off, the curve shifting up and "
            "right with speed) and no figure — "
            "https://i.dell.com/sites/csdocuments/Business_solutions_whitepapers_Documents/en/us/equipment-response-pressure.pdf"
        ),
        estimated=True,
        blurb="Pressure a server's fans can hold at full speed with no flow (aisle mode).",
    ),
    "aisle_discharge_coeff": Constant(
        value=0.61, unit="—",
        source=(
            "estimate: the sharp-edged orifice coefficient (about 0.6 to 0.63 "
            "per the Wikipedia 'Orifice plate' article, read 2026-12-10) "
            "applied to every gap in the containment, which are not "
            "sharp-edged orifices — https://en.wikipedia.org/wiki/Orifice_plate"
        ),
        estimated=True,
        blurb="Discharge coefficient of the containment's equivalent leak orifice.",
    ),
    "aisle_leak_area_m2": Constant(
        value=0.03, unit="m²",
        source=(
            "estimate, sized from one published reading: Tatchell-Evans et al. "
            "(Applied Energy 186, 2017, read 2026-12-10) report Arghode's "
            "measurement that about 10% of the air supplied to a contained "
            "cold aisle bypassed the racks at 6.2 Pa, and up to 20% bypass "
            "through the racks themselves at typical aisle pressures of 2 to "
            "20 Pa. For a row of 20 R760s pulling about 0.6 m³/s, 10% at "
            "6.2 Pa through a 0.61 orifice is 0.03 m² — "
            "https://eprints.whiterose.ac.uk/101005/11/1-s2.0-S0306261916303968-main.pdf"
        ),
        estimated=True,
        blurb="Default equivalent leak area of the containment for the row (aisle mode).",
    ),
    "aisle_row_servers": Constant(
        value=20, unit="servers",
        source="estimate: a 42U rack holds about twenty 2U servers",
        estimated=True,
        blurb="Default number of identical servers the contained aisle feeds (aisle mode).",
    ),
    "aisle_supply_ratio": Constant(
        value=1.0, unit="fraction",
        source=(
            "model definition: cooling-unit supply as a fraction of what the "
            "row's fans move at full speed in free air; at 1 or more the "
            "aisle can never be starved"
        ),
        estimated=False,
        blurb="Default cooling-unit supply relative to the row's free-air fan flow (aisle mode).",
    ),
    "aisle_scan_step_pct": Constant(
        value=0.25, unit="% rpm",
        source=(
            "estimate: a numerical setting, the grid on which the steady fan "
            "speeds are searched for more than one stable operating point"
        ),
        estimated=True,
        blurb="Grid step of the search for stable fan speeds (aisle mode).",
    ),
}

# PSU efficiency curve: (load fraction of active capacity, efficiency).
# The 10/20/50/100% points are the 80 PLUS Titanium minimums for 230 V
# internal redundant supplies (90/94/96/91%); the 0% point is an estimate.
# Linear interpolation between points, flat beyond the ends. Dell ships the
# R760 with both Titanium (700/1100/1800/2800 W) and Platinum (800/1400/
# 2400 W) supplies; the model applies the one Titanium curve to every
# capacity — a labeled simplification.
# The certified points are read from twinkit's 80 PLUS table (DCI-275), not
# typed here; the list is the same five points as before.
PSU_SUPPLY = eightyplus.SupplyCurve(
    grade="titanium", input="230v-redundant",
    light_load=((0.0, 0.85),),
    light_load_source="estimate: the programme certifies nothing below 10 % load",
    light_load_estimated=True,
)
PSU_EFFICIENCY_CURVE: list[tuple[float, float]] = eightyplus.points(PSU_SUPPLY)

PSU_CURVE_SOURCE = (
    "estimate — 80 PLUS Titanium 230 V redundant minimums (90/94/96/91% at "
    "10/20/50/100% load) applied to every PSU size; Dell's 800/1400/2400 W "
    "R760 supplies are Platinum-rated and run about two points lower"
)


def value(name: str) -> float:
    """Shorthand the engine uses; keeps call sites terse."""
    return CONSTANTS[name].value
