"""Every model constant in one place, each with units and a source — the
suite's editable data file, moved to backend data so the tests can
validate the table itself and the frontend receives it over the wire.

``source`` is honest per the repo's no-invented-specs rule: values with a
public citation carry it; everything else says ``estimate`` and the UI
badges readouts that derive from estimates. Dell's current rack-power
accessories are resold APC NetShelter PDUs (dell.com listings, checked
2026-08: 208 V single-phase and 400/415 V three-phase switched/metered
models), which anchors the phase/voltage classes modeled here; the exact
electrical constants below remain estimates.
"""

from __future__ import annotations

from .models import Constant

CONSTANTS: dict[str, Constant] = {
    # --- Distribution ------------------------------------------------------
    "phase_voltage_v": Constant(
        value=230, unit="V line-to-neutral",
        source="230 V L-N branch of a 400 V three-phase feed — the class "
               "Dell's resold APC NetShelter 400/415 V PDUs distribute "
               "(dell.com listing); 208 V North American variants exist",
        estimated=False,
        blurb="Voltage each phase feed delivers to its outlets.",
    ),
    "power_factor": Constant(
        value=0.98, unit="—",
        source="estimate — modern server PSUs with active PFC run 0.95–0.99",
        estimated=True,
        blurb="Load power factor: amps = watts ÷ (volts × PF).",
    ),
    "breaker_continuous_fraction": Constant(
        value=0.80, unit="fraction of rating",
        source="NEC 80% continuous-load rule (210.19/210.20) — a breaker "
               "carries at most 80% of its rating for 3+ hours",
        estimated=False,
        blurb="The planning limit: above this the validation panel warns.",
    ),
    "breaker_i2t_threshold": Constant(
        value=60, unit="(overload²−1)·s",
        source="estimate — simplified thermal-magnetic I²t curve; real "
               "curves are published per breaker family", estimated=True,
        blurb="Accumulated thermal overload that trips the breaker: at 110% "
              "load it takes minutes, at 200% seconds.",
    ),
    "breaker_magnetic_multiple": Constant(
        value=5, unit="× rating",
        source="estimate — C-curve breakers trip magnetically at 5–10× "
               "rated current", estimated=True,
        blurb="Instantaneous trip threshold — no thermal delay above this.",
    ),
    # --- Restart after an outage (DCI-300) ---------------------------------
    "inrush_peak_a": Constant(
        value=25, unit="A per power supply",
        source="Dell PowerEdge T710 information update (dl.dell.com, 2012-06, "
               "read 2026-12-19): 'the inrush current may reach 25 A per power "
               "supply for 10 ms or less'. A 2012 tower's supply standing in "
               "for a current server's: the current manuals were not readable",
        estimated=False,
        blurb="The most one power supply draws while its input capacitors "
              "charge. Older Dell manuals are reported to print 55 A; that "
              "figure was not re-read.",
    ),
    "inrush_ms": Constant(
        value=10, unit="ms",
        source="Dell PowerEdge T710 information update (dl.dell.com, 2012-06, "
               "read 2026-12-19): '10 ms or less'",
        estimated=False,
        blurb="How long the inrush lasts: half a mains cycle, far too short "
              "for a breaker's thermal release to notice.",
    ),
    "restart_margin": Constant(
        value=1.25, unit="×",
        source="estimate — a C-curve breaker may trip anywhere from 5 to 10 "
               "times its rating and the twin checks at 5; the margin keeps "
               "a planned group a quarter below that", estimated=True,
        blurb="Planning margin on the instant trip when grouping outlets.",
    ),
    "restart_gap_s": Constant(
        value=1, unit="s",
        source="estimate — APC's switched rack PDU sets a Power On Delay per "
               "outlet (Installation and Quick-Start Manual, read 2026-12-19); "
               "the smallest step it accepts was not read", estimated=True,
        blurb="Seconds between one group of outlets switching on and the next.",
    ),
    "boot_multiplier": Constant(
        value=1.3, unit="× steady draw",
        source="estimate — fans at full speed and no power management "
               "during power-on self-test", estimated=True,
        blurb="A booting server's draw against its steady draw.",
    ),
    "boot_s": Constant(
        value=90, unit="s",
        source="estimate — length of a server's power-on self-test",
        estimated=True,
        blurb="How long the boot draw lasts before the server settles.",
    ),
    # --- UPS conversion -----------------------------------------------------
    "inverter_efficiency": Constant(
        value=0.93, unit="fraction",
        source="estimate — spec file 10 §6 names ~0.93 for the inverter "
               "path", estimated=True,
        blurb="Battery-to-load conversion efficiency while on battery.",
    ),
    "ups_pass_efficiency": Constant(
        value=0.98, unit="fraction",
        source="estimate — line-interactive pass-through loses ~2%",
        estimated=True,
        blurb="Utility-to-load efficiency while mains is present.",
    ),
    "charge_power_w": Constant(
        value=200, unit="W",
        source="estimate — rack UPS chargers recharge in hours, not "
               "minutes", estimated=True,
        blurb="Wall power drawn to recharge the battery after a discharge.",
    ),
    "charge_efficiency": Constant(
        value=0.90, unit="fraction",
        source="estimate — charge conversion plus battery acceptance loss",
        estimated=True,
        blurb="Fraction of charger watts that lands in the battery as Wh.",
    ),
    # --- Battery aging ------------------------------------------------------
    "vrla_fade_per_year": Constant(
        value=0.06, unit="capacity fraction / equivalent year",
        source="estimate — APC states most of its VRLA UPS batteries last "
               "3–5 years (se.com FAQ FA158934); 80% of nameplate is the "
               "IEEE 1188 replacement line; the linear 6%/yr is ours", estimated=True,
        blurb="Capacity a VRLA battery loses per year at 25 °C.",
    ),
    "lithium_fade_per_year": Constant(
        value=0.02, unit="capacity fraction / equivalent year",
        source="estimate — APC quotes an 8–10 year expected life for its "
               "Smart-UPS Li-ion batteries (vendor claim, apc.com FAQ "
               "FA343797; the warranty itself is 5 years)", estimated=True,
        blurb="Capacity a lithium battery loses per year at 25 °C.",
    ),
    "vrla_temp_doubling_c": Constant(
        value=10, unit="°C per doubling of aging rate",
        source="VRLA aging roughly doubles per +10 °C above 25 °C — "
               "battery-vendor rule of thumb; vendors quote 8–10 °C per "
               "halving of life (APC FAQ FA158934 says 8 °C). Labeled "
               "estimate: applied here as an exact doubling per 10 °C", estimated=True,
        blurb="Every +10 °C of room temperature ages a VRLA battery "
              "twice as fast.",
    ),
    "lithium_temp_doubling_c": Constant(
        value=20, unit="°C per doubling of aging rate",
        source="estimate — lithium chemistries are markedly less "
               "temperature-sensitive than VRLA", estimated=True,
        blurb="Temperature sensitivity of lithium aging (much gentler).",
    ),
    "battery_capacity_floor": Constant(
        value=0.10, unit="fraction of nameplate",
        source="estimate — model floor; a battery this far gone would "
               "fail its self-test outright", estimated=True,
        blurb="The fade model never goes below this fraction.",
    ),
    "reference_temp_c": Constant(
        value=25, unit="°C",
        source="battery ratings are quoted at 25 °C — industry standard",
        estimated=False,
        blurb="Room temperature at which battery aging runs at 1×.",
    ),
    # --- Two-body breaker (DCI-113), used when breaker_model = "thermal" ---
    "iec_conventional_non_trip": Constant(
        value=1.13, unit="× rating",
        source="IEC 60898-1 conventional non-tripping current, 1.13 In for "
               "the conventional time; Schneider Electric FAQ FA369327 "
               "(https://www.se.com/au/en/faqs/FA369327/), read 2026-12-10",
        estimated=False,
        blurb="A breaker must carry this multiple of its rating for an hour "
              "without tripping.",
    ),
    "iec_conventional_trip": Constant(
        value=1.45, unit="× rating",
        source="IEC 60898-1 conventional tripping current, 1.45 In within the "
               "conventional time; Schneider Electric FAQ FA369327, read "
               "2026-12-10", estimated=False,
        blurb="A breaker must trip at this multiple of its rating within an "
              "hour.",
    ),
    "iec_conventional_time_s": Constant(
        value=3600, unit="s",
        source="IEC 60898-1 conventional time, 1 h for In up to 63 A; "
               "Schneider Electric FAQ FA369327, read 2026-12-10",
        estimated=False,
        blurb="The hour both conventional currents are tested over.",
    ),
    "breaker_fast_share": Constant(
        value=0.4, unit="fraction",
        source="estimate — chosen with the three below so the curve sits "
               "inside IEC 60898-1's bands (no trip at 1.13 In, trip within "
               "1 h at 1.45 In from cold and from hot); no maker's curve read",
        estimated=True,
        blurb="Share of the steady heating carried by the fast body (the "
              "bimetal).",
    ),
    "breaker_tau_fast_s": Constant(
        value=40, unit="s",
        source="estimate — inside IEC 60898-1's bands with the other three "
               "breaker constants; no maker's curve read", estimated=True,
        blurb="Time constant of the bimetal.",
    ),
    "breaker_tau_slow_s": Constant(
        value=1200, unit="s",
        source="estimate — inside IEC 60898-1's bands with the other three "
               "breaker constants; gives the breaker its memory of preload",
        estimated=True,
        blurb="Time constant of the housing and terminals.",
    ),
    "breaker_ultimate_multiple": Constant(
        value=1.3, unit="× rating",
        source="estimate — any value between 1.13 and 1.45 satisfies the "
               "IEC 60898-1 conventional currents in steady state; 1.3 is "
               "near the middle", estimated=True,
        blurb="The steady current, as a multiple of rating, at which the "
              "thermal release finally trips.",
    ),
    # --- Kinetic battery (DCI-093), used when battery_model = "kibam" -------
    "cells_per_string": Constant(
        value=24, unit="cells",
        source="estimate — a 48 V nominal string of 2 V lead-acid cells for "
               "every UPS tier; the real string voltage per model was not read",
        estimated=True,
        blurb="Cells in series in the UPS battery.",
    ),
    "cell_nominal_v": Constant(
        value=2.0, unit="V per cell",
        source="the nominal voltage of a lead-acid cell (a 12 V block is six "
               "cells); converts nameplate Wh to Ah", estimated=False,
        blurb="Nominal cell voltage: Ah = Wh / (cells x 2 V).",
    ),
    "kibam_c": Constant(
        value=0.43, unit="fraction",
        source="estimate fitted to CSB HR1234W constant-current table to 1.70 V/cell "
               "(CSB datasheet 2008, 10 to 90 min), RMS error 3.5%; see "
               "spec_battery.md; datasheet mirror: "
               "https://www.meditronik.com.pl/doc/plusik/hr1234w.pdf", estimated=True,
        blurb="Width of the available well: the charge a fast discharge "
              "can reach at once.",
    ),
    "kibam_k_per_h": Constant(
        value=0.62, unit="per hour",
        source="estimate fitted with kibam_c to the same CSB HR1234W table",
        estimated=True,
        blurb="Rate at which bound charge flows into the available well.",
    ),
    "ocv_full_v": Constant(
        value=2.15, unit="V per cell",
        source="estimate — typical rested open-circuit voltage of a full "
               "VRLA cell; not read from a datasheet", estimated=True,
        blurb="Open-circuit cell voltage with the available well full.",
    ),
    "ocv_empty_v": Constant(
        value=1.95, unit="V per cell",
        source="estimate — open-circuit cell voltage with the available "
               "well empty; not read from a datasheet", estimated=True,
        blurb="Open-circuit cell voltage with the available well empty.",
    ),
    "end_voltage_v": Constant(
        value=1.70, unit="V per cell",
        source="estimate — one of the end voltages CSB HR1234W's constant-current table "
               "is published at; real UPSs choose their own, often by load",
        estimated=True,
        blurb="The UPS stops discharging below this terminal voltage.",
    ),
    "r_spec_ohm_ah": Constant(
        value=0.0269, unit="Ω·Ah per cell",
        source="CSB HR1234W: about 19 mΩ per 12 V block (six cells) at "
               "8.5 Ah (20 h rate), so 3.17 mΩ x 8.5 Ah per cell; datasheet "
               "read 2026-12-10", estimated=False,
        blurb="Cell resistance times capacity: a cell twice as big has half "
              "the resistance.",
    ),
    "r_aging_slope": Constant(
        value=2.5, unit="—",
        source="estimate — resistance rises by this times the capacity lost "
               "(a pack at 80% capacity reads 1.5x new); no ohmic-trend "
               "source read", estimated=True,
        blurb="How fast internal resistance climbs as the pack fades.",
    ),
    # --- Self-test ----------------------------------------------------------
    "self_test_seconds": Constant(
        value=10, unit="s",
        source="estimate — periodic UPS self-tests briefly transfer to "
               "battery", estimated=True,
        blurb="Length of the brief battery transfer a self-test performs.",
    ),
}


def value(name: str) -> float:
    """Shorthand the engine uses; keeps call sites terse."""
    return CONSTANTS[name].value
