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

from twinkit import fluids

from .models import Constant

#: The rack coolant (DCI-125). Its density and specific heat are not typed
#: here: they are read from Dow's table for 30 % propylene glycol by volume in
#: ``twinkit/fluids.py``, the nearest published table to the PG25 the twin
#: names (no 25 % table has been opened). The engine reads the table every
#: tick at the coolant inventory's temperature; the two constants below are
#: the same table at the design temperature, for the hand checks, the time
#: constant and the ride-through closed forms.
COOLANT = fluids.DOWFROST_30V
#: Where the design-point figures are read: the default supply setpoint.
COOLANT_DESIGN_C = 32.0
_COOLANT_SOURCE = (
    f"{COOLANT.source} ({COOLANT.url}; {COOLANT.read}), via twinkit/fluids.py, "
    f"read at {COOLANT_DESIGN_C:g} °C, interpolated through the table's rows "
    "(10, 40, 65, 90, 120 °C). Typical properties for 30 % propylene glycol "
    "by volume, standing in for PG25, for which no table was opened. The "
    "engine reads the same table every tick at the coolant's temperature; "
    "this is the design-point value. Until December 2026 the twin typed "
    "1.04 kg/L and 3.8 kJ/(kg·K) with no source"
)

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
        value=47.4, unit="kW/K",
        source="estimate, calibrated: the clean conductance that gives a "
               "3.0 K approach at the design point (220 kW, 340 L/min of "
               "coolant at a 20 °C supply, facility branch wide open at a "
               "6 K rise) in the "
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
               "61.6 kW/K and 5 K 32.7. Recalibrated from 47.3 (47.28) to "
               "47.4 (47.38) in December 2026 when the coolant moved to "
               "Dow's table (DCI-125). "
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
    "coolant_design_c": Constant(
        value=COOLANT_DESIGN_C, unit="°C",
        source="the twin's default supply setpoint (min_supply_c = 32 °C), "
               "where the coolant table is read for the design-point "
               "figures cp_pg25 and rho_pg25",
        estimated=False,
        blurb="Coolant temperature the design-point properties are read "
              "at. The engine reads the table at the actual coolant "
              "temperature every tick.",
    ),
    "cp_pg25": Constant(
        value=fluids.cp(COOLANT, COOLANT_DESIGN_C),
        unit="kJ/(kg·K)",
        source=_COOLANT_SOURCE,
        estimated=False,
        blurb="Specific heat of the rack coolant at 32 °C (it rises "
              "about 0.1% per kelvin).",
    ),
    "rho_pg25": Constant(
        value=fluids.rho(COOLANT, COOLANT_DESIGN_C) / 1000.0,
        unit="kg/L",
        source=_COOLANT_SOURCE,
        estimated=False,
        blurb="Density of the rack coolant at 32 °C (it falls about "
              "0.05% per kelvin).",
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
               "(200 L × 3.962 kJ/(L·K), Dow's 30 % table at the 20 °C "
               "design-point supply, + 40 kg × 0.5 = 812 kJ/K) ÷ the "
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
    # --- Ride-through when the chillers stop (DCI-108) ---------------------
    "chiller_restart_s": Constant(
        value=600, unit="s",
        source="estimate, bracketed by one vendor sheet: Trane's RTAC Rapid "
               "Restart sales sheet (RTAC-SLB001-EN, 07/04/2020) charts the "
               "fourth compressor started 362 s after power returns, and "
               "says other chillers 'can take up to 15 minutes to restart "
               "– four to six minutes at best'. Ten minutes sits between "
               "the two and adds nothing for the wait before power "
               "returns. Sales literature, not a datasheet; a chiller-trip "
               "or utility-loss event can carry its own figure — "
               "https://elibrary.tranetechnologies.com/public/trane-history-b/Literature/Sales/RTAC-SLB001-EN_07042020.pdf",
        estimated=True,
        blurb="Default time from the chillers stopping to cold facility "
              "water again, used to size a flat cap.",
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


# --- The rack manifold (DCI-068) ----------------------------------------------
# Kept out of CONSTANTS so that /api/constants answers exactly as before the
# manifold existed; served by /api/manifold. The engine reads these only when
# a scenario carries a manifold. Dell publishes no C7000 or PowerRack
# manifold, branch or pump data: every figure is an estimate, each bracketed
# by what was read.

_STAUBLI_UQD = "https://www.staubli.com/content/dam/fcs/brochures/products/uqd/uqd-thermal-management-standard-staubli-en.pdf"  # noqa: E501
_OCP_OAI = "https://www.opencompute.org/documents/oai-system-liquid-cooling-guidelines-in-ocp-template-mar-3-2023-update-pdf"  # noqa: E501
_OCP_MANIFOLD = "https://www.opencompute.org/documents/ocp-blind-mate-manifold-design-reference-2d-dwg-2024-03-25-pdf/"  # noqa: E501

MANIFOLD_CONSTANTS: dict[str, Constant] = {
    "manifold_bank_design_lpm": Constant(
        value=60, unit="L/min",
        source="derived: one 40 kW bank at a 10 K coolant rise, about 4.0 "
               "kJ/(L·K) for the coolant (Dow's 30 % table): 40 ÷ 40 = 1.0 "
               "L/s. The flow at which branch_dp_kpa is stated",
        estimated=True,
        blurb="Design flow of one tray bank's branch.",
    ),
    "manifold_branch_dp_kpa": Constant(
        value=50, unit="kPa",
        source="estimate. OCP's OAI System Liquid Cooling Guidelines (Mar 2023) "
               f"({_OCP_OAI}, opened) report 7 to 10 psi (48 to 69 kPa) for "
               "whole 8-module cold-plate loops at 10 L/min of 25 % PG, and "
               "17 psi (117 kPa) QD-to-QD at 8 L/min, about half of it in the "
               "cold plates and half in hoses, manifold and quick-disconnects. "
               f"Stäubli's UQD brochure ({_STAUBLI_UQD}, opened) gives a UQD08 "
               "coupling Cv = 3.65: at about 20 L/min per tray (a bank as "
               "three trays) that is about 14 kPa per coupling, 29 kPa for "
               "the supply and return pair. 50 kPa at the bank's design flow "
               "sits inside both",
        estimated=True,
        blurb="Pressure drop of one bank's branch (quick-disconnects, hoses, "
              "cold plates) at its design flow.",
    ),
    "manifold_header_d_mm": Constant(
        value=47, unit="mm",
        source="estimate. OCP's ORv3 blind-mate manifold reference drawing "
               f"(2024-03-25, {_OCP_MANIFOLD}, opened) gives a 50.8 mm (2 in) "
               "tube width; its wall is in the 3-D model, not the drawing. 47 "
               "mm assumes a wall of about 1.9 mm",
        estimated=True,
        blurb="Inner diameter of the supply and return headers.",
    ),
    "manifold_tap_pitch_m": Constant(
        value=0.30, unit="m",
        source="estimate: six banks over the height of a rack's compute "
               "trays, the pitch the DCI-068 spec's worked table uses",
        estimated=True,
        blurb="Vertical distance between adjacent bank taps.",
    ),
    "manifold_k_tee": Constant(
        value=0.3, unit="—",
        source="estimate: a run-through tee's loss coefficient, the value "
               "the DCI-068 spec's worked tables use; momentum recovery in "
               "the supply header is not modelled",
        estimated=True,
        blurb="Loss coefficient of each tee the header flow runs through.",
    ),
    "manifold_feed_dp_kpa": Constant(
        value=60, unit="kPa",
        source="estimate: the CDU's own coolant path (exchanger coolant side, "
               "strainer, internal piping) at 340 L/min. No C7000 figure is "
               "published. Used only by the pump-curve closure",
        estimated=True,
        blurb="Pressure drop inside the CDU, in series with the manifold.",
    ),
    "manifold_pump_ratio": Constant(
        value=3.80, unit="—",
        source="derived: the ratio r = a/b of a pump's droop to the system "
               "curve at which identical pumps on a closed loop give "
               "Q(2)/Q(1) = 2^0.65, the twin's fitted parallel-pump law "
               "(manifold.ratio_matching_power_law). With it Q(3)/Q(1) is "
               "1.837 where the power law says 2.042",
        estimated=True,
        blurb="Pump droop over system resistance, chosen to reproduce the "
              "k^0.65 law at two pumps.",
    ),
}


# --- The strainer (TI-045) -------------------------------------------------------
# Served by /api/strainer, kept out of CONSTANTS so that /api/constants
# answers as before. Read only when a scenario models the strainer.

_LENOVO_RM100 = "https://pubs.lenovo.com/hdc_rackcabinet/rm100_user_guide.pdf"

STRAINER_CONSTANTS: dict[str, Constant] = {
    "strainer_clean_dp_kpa": Constant(
        value=10, unit="kPa",
        source="estimate: a clean strainer's share of manifold_feed_dp_kpa "
               "(60 kPa for the CDU's whole internal path) at 340 L/min. The "
               "rest, 50 kPa, is the exchanger's coolant side and the piping. "
               "No C7000 figure is published",
        estimated=True,
        blurb="Pressure drop across a clean strainer at the design flow.",
    ),
    "strainer_service_ratio": Constant(
        value=2.0, unit="—",
        source="estimate: service is called when the strainer's drop over "
               "flow squared has doubled from clean, which at the design "
               "flow is 20 kPa. The one published figure read is another "
               "maker's: Lenovo's Neptune DWC RM100 in-rack CDU Operating & "
               "Maintenance Guide measures a secondary filter differential "
               "between two pressure sensors and raises 'filter dirty' above "
               "0.2 bar (20 kPa) by default, settable 0.2 to 1.0 bar "
               f"({_LENOVO_RM100}; text extracted from the PDF). The RM100 is "
               "a much smaller unit (flow setpoint up to 130 L/min) and its "
               "threshold is a fixed differential, not a ratio. Dell "
               "publishes nothing for the C7000",
        estimated=True,
        blurb="Strainer drop over flow squared, against clean, that calls "
              "for service.",
    ),
}


# --- Free-cooling hours (DCI-079) -----------------------------------------------
# Served by /api/economizer/stations, kept out of CONSTANTS for the same
# reason as the manifold's. Read only when a scenario asks for the year view.

_VERTIV_DRYCOOLER = "https://www.vertiv.com/globalassets/shared/liebert-air-cooled-direct-drive-drycoolers-technical-design-manual_00.pdf"  # noqa: E501
_ROSSITER = "https://chemicalprocessing.com/articles/2020/speak-the-language-of-refrigeration"  # noqa: E501

ECONOMIZER_CONSTANTS: dict[str, Constant] = {
    "dry_cooler_approach_k": Constant(
        value=6.0, unit="K",
        source="estimate, at design load. Vertiv's Liebert drycooler design "
               f"manual ({_VERTIV_DRYCOOLER}, opened) rates capacity at a "
               "25 °F (13.9 K) initial temperature difference, entering "
               "fluid to outdoor air; the leaving-water approach is that "
               "less the fluid's range across the coil, so a 6 to 8 K range "
               "leaves 6 to 8 K. No published leaving-water approach for a "
               "data-centre dry cooler was found. 6 K is the DCI-079 spec's "
               "figure. Scaled by load fraction^0.8 as a stand-in for its "
               "ε-NTU behaviour",
        estimated=True,
        blurb="Outdoor air to leaving facility water, across the dry cooler, "
              "at design load.",
    ),
    "chiller_carnot_fraction": Constant(
        value=0.5, unit="—",
        source="estimate. Rossiter, 'Speak the language of refrigeration', "
               f"Chemical Processing, 2020 ({_ROSSITER}, opened): real "
               "refrigeration COPs are 'typically 50% or less of the ideal "
               "value'. 0.5 is the top of that, the DCI-079 spec's figure",
        estimated=True,
        blurb="Chiller COP as a fraction of the Carnot COP across its lift.",
    ),
    "chiller_lift_floor_k": Constant(
        value=3.0, unit="K",
        source="estimate: the smallest lift (condenser minus evaporator) the "
               "COP formula is allowed, so that it stays finite on mild "
               "hours. The synthetic table's chiller energy moves by under "
               "0.2 % for any floor from 0 to 3 K",
        estimated=True,
        blurb="Floor on the chiller's lift in the COP formula.",
    ),
}


# --- Coolant inventory and slow leaks (DCI-123) ---------------------------------
# Served by /api/leak/constants. Dell publishes no C7000 or IRC expansion-tank,
# pressure or sensor data: every figure here is an estimate, chosen as the
# DCI-123 spec chose it, and the lesson (the order in which the corrections
# pay off; a leak trips first on a cold restart) is what is claimed, not the
# minutes.

INVENTORY_CONSTANTS: dict[str, Constant] = {
    "tank_volume_l": Constant(
        value=12.0, unit="L", estimated=True,
        source="estimate: a diaphragm expansion tank sized for a 200 L loop; "
               "no C7000 figure is published",
        blurb="Total volume of the expansion tank (gas and liquid sides)."),
    "tank_precharge_barg": Constant(
        value=1.0, unit="bar", estimated=True,
        source="estimate: gas-side precharge, gauge, before filling",
        blurb="Gas precharge of the empty tank, gauge."),
    "tank_fill_barg": Constant(
        value=1.5, unit="bar", estimated=True,
        source="estimate: loop pressure at fill, gauge",
        blurb="Loop pressure when filled, gauge."),
    "fill_coolant_c": Constant(
        value=20.0, unit="°C", estimated=True,
        source="estimate: coolant temperature at fill",
        blurb="Coolant temperature at fill."),
    "fill_room_c": Constant(
        value=24.0, unit="°C", estimated=True,
        source="estimate: room (and tank gas) temperature at fill",
        blurb="Room temperature at fill; the tank's gas sits at room "
              "temperature."),
    "low_pressure_alarm_barg": Constant(
        value=1.2, unit="bar", estimated=True,
        source="estimate: the loop's low-pressure alarm, gauge",
        blurb="Low-pressure alarm, gauge."),
    "return_volume_fraction": Constant(
        value=0.55, unit="—", estimated=True,
        source="estimate: the share of the loop's volume that sits at the "
               "return temperature, so the mean coolant temperature is "
               "supply + 0.55 × rise. The detector does not know it; it "
               "assumes 0.5 or learns it",
        blurb="Where the loop's mean temperature sits between supply and "
              "return."),
    "sensor_sigma_bar": Constant(
        value=0.003, unit="bar", estimated=True,
        source="estimate: pressure transmitter noise, one-minute average",
        blurb="Pressure sensor noise (1 σ)."),
    "sensor_sigma_k": Constant(
        value=0.05, unit="K", estimated=True,
        source="estimate: coolant RTD noise",
        blurb="Coolant temperature sensor noise (1 σ)."),
    "tank_sigma_k": Constant(
        value=0.1, unit="K", estimated=True,
        source="estimate: tank (gas) temperature sensor noise",
        blurb="Tank temperature sensor noise (1 σ)."),
    "orifice_cd": Constant(
        value=0.6, unit="—", estimated=True,
        source="estimate: discharge coefficient of a sharp pinhole",
        blurb="Discharge coefficient of the leak's pinhole."),
    "hose_compliance_l_per_bar": Constant(
        value=0.05, unit="L/bar", estimated=True,
        source="estimate (DCI-123 spec): volume the hoses take up per bar "
               "of loop pressure",
        blurb="Hose compliance."),
    "transit_lag_s": Constant(
        value=35.0, unit="s", estimated=True,
        source="estimate (DCI-123 spec): the loop's mean temperature lags a "
               "load step by about one transit of 200 L at 340 L/min",
        blurb="Lag of the loop's mean temperature behind a load step."),
    "sensor_drift_per_year": Constant(
        value=0.001, unit="—", estimated=True,
        source="estimate (DCI-123 spec): pressure transmitter drift, "
               "fraction of reading per year",
        blurb="Pressure sensor drift."),
    "degas_l": Constant(
        value=0.15, unit="L", estimated=True,
        source="estimate: free air left in the loop at fill, vented over "
               "the first days; it leaves the inventory like a leak",
        blurb="Air trapped at fill, vented after commissioning."),
    "degas_tau_h": Constant(
        value=48.0, unit="h", estimated=True,
        source="estimate: time constant of that venting",
        blurb="Time constant of post-fill degassing."),
}


# --- Suction pressure and cavitation (DCI-318) ----------------------------------
# Served by /api/npsh, kept out of CONSTANTS for the same reason as the
# manifold's. Read only when a scenario carries ``loopPressure``. Dell
# publishes no C7000 suction, pump or expansion-tank data: every pump, tank,
# vent and membrane figure here is an estimate, and what is claimed is the
# mechanism and the order of the terms, not a property of a Dell product.

_HI_961 = "https://law.resource.org/pub/us/cfr/ibr/inc/ansi/ansi.hi.9.6.1.2017.pdf"  # noqa: E501
_FRISTAM_CURVES = "https://inspectapedia.com/water/Centrifugal-Curvebook-2014-Fristan.pdf"  # noqa: E501
_NIST_SATURATION = "https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatP&Digits=5&THigh=100&TLow=10&TInc=5&RefState=DEF&TUnit=C&PUnit=kPa&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm"  # noqa: E501

NPSH_CONSTANTS: dict[str, Constant] = {
    "npshr_design_m": Constant(
        value=2.0, unit="m", estimated=True,
        source="estimate (the DCI-318 spec's): what each pump needs with "
               "three pumps sharing 340 L/min. Fristam's 722 at 3,500 rpm, "
               "the one measured curve read, needs 0.7 m (2.4 ft) at its "
               f"lowest flow and 2.4 m (7.9 ft) at its highest ({_FRISTAM_CURVES}, "
               "page 40 of the curve book, read off the drawn curve), so "
               "2.0 m is inside what a small pump of this kind is "
               "published at. No C7000 pump curve is published",
        blurb="NPSH each pump needs (3 % head drop) at the design point: "
              "three pumps, 113 L/min each."),
    "npshr_bep_lpm": Constant(
        value=170.0, unit="L/min", estimated=True,
        source="estimate: the flow of one pump at its best-efficiency point, "
               "taken as the design flow shared by two pumps (340 ÷ 2), so "
               "that an N+1 set with one pump lost runs its survivors there",
        blurb="One pump's best-efficiency flow at full speed."),
    "npshr_floor_share": Constant(
        value=0.410, unit="—", estimated=True,
        source="fitted to a measured curve, on an estimated best-efficiency "
               "flow. Fristam 722 at 3,500 rpm, 145 mm impeller "
               f"({_FRISTAM_CURVES}, curve book page 40): the drawn NPSH "
               "REQUIRED curve read at eleven flows from 21 to 127 gpm is "
               "2.21 ft + 3.51e-4 ft/gpm² × Q² (least squares) to within "
               "0.05 ft. The curve "
               "shows no efficiency, so its best-efficiency flow is taken as "
               "95 gpm (an estimate), where the constant term is 0.410 of "
               "the whole. A pure Q² law has no such floor and is refused "
               "by the same curve: from 60 to 90 gpm the need grows 1.44 "
               "times, not 2.25",
        blurb="Share of the best-efficiency NPSH need that does not fall "
              "with flow (it scales with speed squared)."),
    "suction_pipe_dp_kpa": Constant(
        value=5.0, unit="kPa", estimated=True,
        source="estimate (the DCI-318 spec's): pipe and fittings between "
               "the strainer and the pump inlet at 340 L/min. It is part of "
               "the 50 kPa the strainer model already gives the exchanger "
               "and piping, not an addition to the loop",
        blurb="Suction pipe and fittings between strainer and pump, at the "
              "design flow."),
    "npsh_margin_ratio": Constant(
        value=1.3, unit="—", estimated=True,
        source="the twin's warning line (the DCI-318 spec's choice), not a "
               "figure for this service. ANSI/HI 9.6.1-2017, as read "
               f"({_HI_961}): 1.3 is the allowable-region ratio for cooling "
               "tower pumps and small boiler-feed pumps (Table 9.6.1.5.3). "
               "For general industrial pumps the same guideline gives 1.05 "
               "in the preferred region and 1.1 in the allowable region, "
               "with a least margin of 0.6 m and 1.0 m (Table 9.6.1.5.10); "
               "for building services it says NPSH is generally not a "
               "concern in a closed system, which is typically filled to "
               "30 to 70 kPa gauge (9.6.1.5.7)",
        blurb="NPSH available over NPSH needed, below which the twin warns."),
    "hi_margin_ratio": Constant(
        value=1.1, unit="—", estimated=False,
        source="ANSI/HI 9.6.1-2017, Rotodynamic Pumps: Guideline for NPSH "
               "Margin, Table 9.6.1.5.10 (general industrial pumping "
               "applications, all pump types): margin ratio 1.1 in the "
               f"allowable operating region ({_HI_961}; the copy published "
               "by Public.Resource.Org, text read 2026-12-19)",
        blurb="The Hydraulic Institute's margin ratio for general "
              "industrial pumps across their allowable operating region."),
    "hi_margin_min_m": Constant(
        value=1.0, unit="m", estimated=False,
        source="ANSI/HI 9.6.1-2017, Table 9.6.1.5.10: least margin 1.0 m "
               f"(3.3 ft) in the allowable operating region ({_HI_961})",
        blurb="The least NPSH margin the same table asks for."),
    "head_drop_at_npsh3": Constant(
        value=0.03, unit="fraction", estimated=False,
        source="ANSI/HI 9.6.1-2017, 9.6.1.2: the NPSH a pump is published "
               "as needing (NPSH3) is the NPSH at which its head has fallen "
               f"3 % ({_HI_961})",
        blurb="Head a pump has already lost when NPSH available equals "
              "the published need."),
    "water_mass_fraction": Constant(
        value=0.694, unit="—", estimated=True,
        source="derived from Dow's own table (the DOWFROST data sheet "
               "twinkit/fluids.py reads, page 3, 'Typical Freezing and "
               "Boiling Points'): 29.4 % propylene glycol by volume is "
               "30.0 % by weight and 34.4 % is 35.0 %, so 30 % by volume is "
               "30.6 % glycol by weight. Inhibitors are counted as glycol",
        blurb="Water's share of the coolant by mass."),
    "water_activity_gain": Constant(
        value=1.0, unit="—", estimated=True,
        source="Raoult's law (activity coefficient 1). Checked against the "
               "same Dow table: it prints 102.2 °C as the boiling point at "
               "101 kPa of the 30 % by weight solution, which with NIST's "
               "water vapour pressure is a coefficient of about 1.02; the "
               "table prints whole °F, so 1.01 to 1.03. Pure water (1 ÷ "
               "0.905 = 1.10) is the hard upper bound. The twin shows the "
               "Raoult figure and the pure-water figure side by side",
        blurb="Water's activity coefficient in the coolant."),
    "tank_fill_c": Constant(
        value=20.0, unit="°C", estimated=True,
        source="estimate: coolant temperature when the loop was filled "
               "and the tank charged (as the leak bench's fill_coolant_c)",
        blurb="Coolant temperature at fill."),
    "tank_relief_kpa_g": Constant(
        value=400.0, unit="kPa", estimated=True,
        source="estimate: a relief valve setting; the tank's pressure is "
               "not allowed past it",
        blurb="Relief valve setting, gauge."),
    "vent_area_mm2": Constant(
        value=0.8, unit="mm²", estimated=True,
        source="estimate: the seat of an automatic air vent, about 1 mm "
               "across. Range used in the tables: 0.2 to 3 mm²",
        blurb="Opening through which a high point below room pressure "
              "takes in air."),
    "vent_cd": Constant(
        value=0.6, unit="—", estimated=True,
        source="estimate: discharge coefficient of a sharp-edged opening",
        blurb="Discharge coefficient of that opening."),
    "riser_area_cm2": Constant(
        value=34.7, unit="cm²", estimated=True,
        source="derived from an estimate: two manifold headers of the "
               "manifold model's 47 mm bore, 2 × π/4 × 4.7² cm². The liquid "
               "above the tank's tee stands in them",
        blurb="Cross-section of the liquid columns above the tank's tee."),
    "gas_bind_fraction": Constant(
        value=0.08, unit="fraction", estimated=True,
        source="estimate: the gas volume fraction at a centrifugal pump's "
               "inlet at which it stops making head. Range used: 0.05 to "
               "0.15. No correlation was read",
        blurb="Gas fraction at the inlet at which a pump air-binds."),
    "precharge_loss_per_year": Constant(
        value=0.05, unit="1/year", estimated=True,
        source="estimate: fraction of a membrane tank's gas lost by "
               "permeation each year. Range used: 0.02 to 0.10. No "
               "maker's figure was read",
        blurb="Rate at which the tank's gas charge leaks away."),
    "fitting_bore_mm": Constant(
        value=25.4, unit="mm", estimated=True,
        source="estimate: bore of a bank's quick-disconnect pair, one inch",
        blurb="Bore of the fitting at a bank's branch."),
    "fitting_sigma_incipient": Constant(
        value=2.0, unit="—", estimated=True,
        source="estimate: cavitation index (local pressure above vapour "
               "pressure, over the velocity head) below which a "
               "quick-disconnect or balancing valve starts to cavitate. "
               "Range used: 1.5 to 3",
        blurb="Cavitation index at which a fitting starts to cavitate."),
}
