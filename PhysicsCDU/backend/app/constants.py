"""Every model constant in one place, each with units and a source.

``source`` is honest per the repo's no-invented-specs rule. The PowerCool
CDU C7000 and PowerRack were announced at Dell Technologies World in May
2026 (C7000 general availability Q3 2026; PowerRack for compute at
announcement, networking September 2026, storage 2H 2026). The Integrated
Rack Controller is older — announced November 2025, available December
2025 — and got a new release at the same event. Public detail is
press-release depth, so most physics constants here are estimates and
say so. The handful of reported figures (rated capacity class, form
factor) cite the announcement coverage. Changing a value here changes
behavior without touching engine code.
"""

from __future__ import annotations

from .models import Constant

CONSTANTS: dict[str, Constant] = {
    # --- Heat exchanger ----------------------------------------------------
    "hx_rated_kw": Constant(
        value=220, unit="kW",
        source="Dell DTW 2026 announcement (Dell PowerRack blog, May 2026; "
               "also DCD / Techzine): the C7000 'cools more than 220 kW in "
               "a 4U form factor' for Vera Rubin NVL72-class racks — "
               "https://www.dell.com/en-us/blog/dell-powerrack-transforms-ai-infrastructure-with-scalable-compute-networking-storage/",
        estimated=False,
        blurb="Nameplate heat-moving capacity class of the CDU.",
    ),
    "hx_ua0_kw_per_k": Constant(
        value=47.3, unit="kW/K",
        source="estimate, calibrated: the clean conductance that gives a "
               "3.0 K approach at the design point (220 kW, 340 L/min of "
               "PG25, facility branch wide open at a 6 K rise) in the "
               "counterflow effectiveness-NTU model; cross-checked by "
               "Q ÷ LMTD in tests/test_hx.py. Dell publishes no approach "
               "for the C7000. Liquid-to-liquid CDUs of other makes are "
               "rated at 4–5 K: Delta's SuperCDU-1200 specification "
               "lists 1200 kW at a 5 °C approach with 1200 L/min on each "
               "side and 900 kW at 4 °C with 1350 L/min of 25% PG "
               "(https://deltapowersolutions.com/en/mcis/liquid-to-liquid-coolant-distribution-unit-1200kw-specifications.php, "
               "page opened), and tests/test_hx.py reproduces that "
               "table's three rows from its first with this model's flow "
               "law to within 0.25 K. 3 K is a tighter exchanger than "
               "Delta's, inside the 2–5 K usually quoted; 2 K would need "
               "61.5 kW/K and 5 K 32.7. "
               "Was a 7 kW/K lump (a 31 K approach) until December 2026.",
        estimated=True,
        blurb="Overall heat-exchanger conductance (UA) when clean, at the "
              "design flows on both sides.",
    ),
    "hx_film_exponent": Constant(
        value=0.65, unit="—",
        source="estimate — chevron-plate correlations have the form "
               "Nu ∝ Re^n·Pr^(1/3) with n between about 0.6 and 0.75 in "
               "turbulent flow (the family of correlations surveyed in "
               "Kakaç, Liu and Pramuanjaroenkij, 'Heat Exchangers: "
               "Selection, Rating, and Thermal Design'); tests sweep "
               "0.5–0.8", estimated=True,
        blurb="How each side's film coefficient grows with its flow: "
              "h ∝ flow^0.65, so that side's resistance ∝ flow^−0.65.",
    ),
    "hx_split_secondary": Constant(
        value=0.55, unit="fraction",
        source="estimate — PG25 is more viscous and less conductive than "
               "water, so its film is the larger resistance",
        estimated=True,
        blurb="Share of the clean design resistance in the coolant-side "
              "film.",
    ),
    "hx_split_primary": Constant(
        value=0.40, unit="fraction",
        source="estimate — the water-side film", estimated=True,
        blurb="Share of the clean design resistance in the facility-water "
              "film.",
    ),
    "hx_split_wall": Constant(
        value=0.05, unit="fraction",
        source="estimate — thin stainless plates conduct well; the wall "
               "is a small share", estimated=True,
        blurb="Share of the clean design resistance in the plate metal.",
    ),
    # --- Secondary (rack) loop ----------------------------------------------
    "flow_nominal_lpm": Constant(
        value=340, unit="L/min", source="estimate — sized for ~220 kW at "
        "a ~10 K loop rise in PG25", estimated=True,
        blurb="Design secondary flow: the flow the exchanger's UA₀ and the "
              "cold-plate resistance are quoted at.",
    ),
    "pump_single_flow_lpm": Constant(
        value=210, unit="L/min", source="estimate", estimated=True,
        blurb="Flow one pump alone can push through this loop at 100% "
              "speed (pump curve ∩ system curve).",
    ),
    "pump_parallel_exponent": Constant(
        value=0.65, unit="—",
        source="estimate — parallel pumps on a shared system curve add "
               "flow sublinearly", estimated=True,
        blurb="Q_max(k pumps) = Q_single × k^0.65. Two pumps give ~1.6×, "
              "not 2× — the system curve steals the difference.",
    ),
    "pump_max_kw": Constant(
        value=3.0, unit="kW", source="estimate", estimated=True,
        blurb="Electrical power of one pump at 100% speed.",
    ),
    "cp_pg25": Constant(
        value=3.8, unit="kJ/(kg·K)",
        source="typical PG25 (25% propylene glycol) property — estimate",
        estimated=True,
        blurb="Specific heat of the treated rack coolant.",
    ),
    "rho_pg25": Constant(
        value=1.04, unit="kg/L",
        source="typical PG25 property — estimate", estimated=True,
        blurb="Density of the treated rack coolant.",
    ),
    "loop_volume_l": Constant(
        value=200, unit="L",
        source="estimate — coolant held in a rack's manifolds, hoses, "
               "cold plates and the CDU's own reservoir", estimated=True,
        blurb="Coolant inventory of the rack loop. It is what has to warm "
              "before the supply temperature can.",
    ),
    "hx_metal_kg": Constant(
        value=40, unit="kg",
        source="estimate — plate pack of a brazed exchanger of this duty",
        estimated=True,
        blurb="Metal in the exchanger that warms and cools with the "
              "coolant.",
    ),
    "c_steel": Constant(
        value=0.5, unit="kJ/(kg·K)",
        source="specific heat of stainless steel (AISI 316, about 0.50 "
               "kJ/(kg·K) at room temperature) — physical constant",
        estimated=False,
        blurb="Specific heat of the exchanger's plates.",
    ),
    "tau_loop_s": Constant(
        value=47, unit="s",
        source="estimate, derived and not read by the engine: loop heat capacity "
               "(200 L × 1.04 kg/L × 3.8 + 40 kg × 0.5 = 810 kJ/K) ÷ the "
               "exchanger's transfer rate ε·C_min at the design point "
               "(17.2 kW/K). The engine integrates the stored heat "
               "directly, so the lag is longer when the facility branch "
               "is starved (about 110 s at 20% flow); "
               "tests/test_engine.py checks this figure against the "
               "trace", estimated=True,
        blurb="How long the coolant supply takes to follow a change when "
              "the facility valve is wide open, at the design point.",
    ),
    # --- Primary (facility) loop ---------------------------------------------
    "cp_water": Constant(
        value=4.186, unit="kJ/(kg·K)",
        source="specific heat of water — physical constant", estimated=False,
        blurb="Specific heat of the facility water.",
    ),
    "rho_water": Constant(
        value=0.998, unit="kg/L",
        source="density of water — physical constant", estimated=False,
        blurb="Density of the facility water.",
    ),
    "fac_design_dt_c": Constant(
        value=6.0, unit="K", source="estimate — common TCS design point",
        estimated=True,
        blurb="Facility-side design temperature rise. It sizes the "
              "branch: wide open, the valve passes the flow that carries "
              "the rated heat at this rise (36.7 kW/K).",
    ),
    # --- Rack payload --------------------------------------------------------
    "group_kw": Constant(
        value=40, unit="kW", source="estimate — one bank ≈ three Vera "
        "Rubin NVL72-class compute trays at ~13 kW each (18 trays per "
        "rack; rack draw reported at roughly 190–230 kW)", estimated=True,
        blurb="Liquid-cooled heat of one tray bank at 100% utilization "
              "and no cap.",
    ),
    "group_idle_fraction": Constant(
        value=0.08, unit="fraction", source="estimate", estimated=True,
        blurb="A tray bank's heat at 0% utilization, as a fraction of "
              "its full load.",
    ),
    "r_chip_k_per_kw": Constant(
        value=0.5, unit="K/kW",
        source="estimate inside a published range — 20 K at a full 40 kW "
               "bank, which is a ~1 kW-class GPU package on a cold plate "
               "at ~0.020 K/W; the lumping (hottest package ≈ 1/40 of its "
               "bank's heat) is this model's assumption. Published "
               "single-phase cold-plate figures for packages of this "
               "class span 0.009–0.031 K/W, i.e. 9–31 K per kW of chip: "
               "MSI bench curves for a GB300 GPU plate, reported by "
               "StorageReview, give 0.031 / 0.017 / 0.012 °C/W at 0.3 / "
               "1.5 / 3 L/min, and the same review measured a ~995 W die "
               "at 60 °C on coolant entering at 37 °C and leaving at "
               "47 °C, about 18 K above mean coolant "
               "(https://www.storagereview.com/review/msi-xpertstation-ws300-thermals-why-a-1300w-gb300-does-not-throttle-on-a-desk, "
               "sponsored by MSI); CoolIT's 4 kW cold-plate brief claims "
               "under 0.009 °C/W case-to-inlet including TIM, and an "
               "Uptime Institute note cites about 0.02 °C/W as typical "
               "(both read from search excerpts, pages not opened). "
               "Was 0.18 (7.2 K per bank) until November 2026, below "
               "every published figure.",
        estimated=True,
        blurb="Hottest-silicon rise above local coolant per kW of bank "
              "heat, at the nominal flow.",
    ),
    "r_chip_conduction_fraction": Constant(
        value=0.6, unit="fraction",
        source="estimate — the share of the package's resistance in the "
               "die, thermal interface and plate base, which coolant flow "
               "cannot change. The MSI plate curve cited under "
               "r_chip_k_per_kw (0.017 → 0.012 °C/W from 1.5 to 3 L/min) "
               "fits a fixed share of 0.31–0.44 for the plate alone at a "
               "0.8 exponent; die and interface add to the fixed part. "
               "Tests sweep 0.3–0.8", estimated=True,
        blurb="Share of the cold-plate resistance that does not depend on "
              "flow.",
    ),
    "r_chip_flow_exponent": Constant(
        value=0.8, unit="—",
        source="estimate — turbulent channel convection, h ∝ flow^0.8 "
               "(Dittus–Boelter)", estimated=True,
        blurb="How the convective share of the cold-plate resistance "
              "falls as flow rises.",
    ),
    "tau_chip_s": Constant(
        value=15, unit="s", source="estimate — silicon + cold plate mass",
        estimated=True,
        blurb="First-order time constant of the hottest-chip temperature.",
    ),
    # --- IRC policy ------------------------------------------------------------
    "chip_target_c": Constant(
        value=85, unit="°C", source="estimate — IRC holds silicon 2 K "
        "under the tray firmware's own trip (see chip_trip_c for the "
        "range that trip is chosen from)",
        estimated=True,
        blurb="The coordinated policy's silicon temperature target.",
    ),
    "chip_trip_c": Constant(
        value=87, unit="°C",
        source="estimate inside a published range — NVIDIA publishes no "
               "junction limit for Blackwell- or Rubin-class GPUs. "
               "Secondary figures span 83–95 °C: DatacenterDynamics, "
               "reporting an Accelsius test, gives 'Nvidia's thermal "
               "throttle limit (~87 °C)' "
               "(https://datacenterdynamics.com/en/news/accelsius-tests-ability-to-cool-4500-watt-chips, "
               "read from a search excerpt, page not opened); secondary "
               "guides list 83–90 °C for the H100 SXM (max operating 85, "
               "slowdown 87, shutdown 90 in one nvidia-smi-based table); "
               "Frore Systems assumes 95 °C for Rubin in its own "
               "analysis; StorageReview says clocks hold until the die "
               "is 'well into the 80s'. 87 °C is the one figure "
               "attributed to NVIDIA's throttle point. The model treats "
               "it as a hard trip; real parts throttle before they shut "
               "down. Was 65 °C until November 2026, below every "
               "published figure.",
        estimated=True,
        blurb="Tray firmware's self-protection trip temperature.",
    ),
    "trip_sustain_base_s": Constant(
        value=10, unit="s", source="estimate", estimated=True,
        blurb="Seconds over the trip line before the first bank powers "
              "itself off.",
    ),
    "trip_sustain_step_s": Constant(
        value=5, unit="s", source="estimate — trays reach their limits "
        "at slightly different moments; modeled as a deterministic "
        "stagger", estimated=True,
        blurb="Additional sustain seconds per successive bank.",
    ),
    "cap_kp": Constant(
        value=0.004, unit="cap fraction per K per s", source="estimate",
        estimated=True,
        blurb="Gain of the IRC's coordinated shedding controller.",
    ),
    "cap_recover_per_s": Constant(
        value=0.004, unit="cap fraction per s", source="estimate",
        estimated=True,
        blurb="How fast caps float back up once margin returns.",
    ),
    "cap_floor": Constant(
        value=0.15, unit="fraction", source="estimate", estimated=True,
        blurb="The deepest the IRC will cap a bank before conceding "
              "the rack must idle.",
    ),
    # --- Condensation guard ------------------------------------------------------
    "dew_margin_c": Constant(
        value=2.0, unit="K",
        source="industry practice — CDUs hold supply above dew point "
               "plus margin (ASHRAE liquid-cooling guidance)",
        estimated=False,
        blurb="Minimum margin the CDU keeps between coolant supply "
              "and room dew point, via its mixing valve.",
    ),
    # --- ASHRAE water classes (annotation) -----------------------------------------
    "ashrae_w32_c": Constant(
        value=32, unit="°C",
        source="ASHRAE TC 9.9 facility-water classes (W17, W27, W32, "
               "W40, W45, W+) — W32 upper bound",
        estimated=False,
        blurb="Upper bound of the W32 facility supply envelope "
              "(annotated on the slider).",
    ),
    "c7000_max_facility_c": Constant(
        value=40, unit="°C",
        source="Dell PowerRack blog, May 2026 (vendor claim): the C7000 "
               "supports 'warmer facility water inlet temperatures up to "
               "40 degrees Celsius' — "
               "https://www.dell.com/en-us/blog/dell-powerrack-transforms-ai-infrastructure-with-scalable-compute-networking-storage/",
        estimated=False,
        blurb="Warmest facility water Dell states the C7000 supports "
              "(the top of ASHRAE's W40 class).",
    ),
    "ashrae_w45_c": Constant(
        value=45, unit="°C",
        source="ASHRAE TC 9.9 facility-water classes — W45 upper bound",
        estimated=False,
        blurb="Upper bound of the W45 facility supply envelope.",
    ),
}


def value(name: str) -> float:
    """Shorthand the engine uses; keeps call sites terse."""
    return CONSTANTS[name].value
