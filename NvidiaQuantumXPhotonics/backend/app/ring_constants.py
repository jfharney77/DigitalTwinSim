"""Every constant the ring-lock model runs on, with its range and its source
(DCI-238). The derivation is ``spec_ring_lock.md`` beside the backend.

NVIDIA publishes none of these for its own modulator: not its Q, heater,
bias point, optical power or lock loop. So the default ring is one from the
open literature, and the package resistances, the time constants and the
loop bandwidth are estimates. ``estimated`` says which is which and
``low`` / ``high`` is the range the sweep covers. Data only; a module and
not a JSON file because the modules that read it may do no IO.
"""

from __future__ import annotations

from typing import NamedTuple


class Constant(NamedTuple):
    label: str
    value: float
    unit: str
    low: float
    high: float
    source: str
    estimated: bool = True
    url: str = ""


HPE_URL = "https://arxiv.org/pdf/2609.36690"
POLIMI_URL = "https://re.public.polimi.it/bitstream/11311/1037077/2/11311-1037077_Sampietro.pdf"
MIT_URL = "https://pmg.mit.edu/documents/2012Timurdogan-3.pdf"
PRINCETON_URL = "https://queensu.ca/physics/shastrilab/sites/shastwww/files/uploaded_files/publications/conferences/2024_Lederman_CLEO.pdf"  # noqa: E501
OXFORD_URL = "https://eng.ox.ac.uk/media/11vdkdtb/itzikk_evolution-of-switches-power-consumption.pdf"
WU_URL = "https://pmc.ncbi.nlm.nih.gov/articles/PMC12078904/"
GUC_URL = "https://semiengineering.com/thermal-co-simulation-testing-of-co-packaged-optics/"
MANUAL_COOLING_URL = "https://networking-docs.nvidia.com/xdrswitcheshw/1.6/liquid-cooling-system"

_HPE = "Hewlett Packard Labs review, arXiv 2609.36690: "

CONSTANTS: dict[str, Constant] = {
    # --- the ring ---------------------------------------------------------
    "wavelength_nm": Constant(
        "Laser wavelength", 1310, "nm", 1271, 1331,
        _HPE + "its reference wavelength for both rings", False, HPE_URL),
    "loaded_q": Constant(
        "Loaded quality factor", 2500, "", 2500, 8000,
        _HPE + "2,500 for its 256 Gb/s lateral ring, 3,700 for its 200 Gb/s "
        "Z-shaped ring", False, HPE_URL),
    "drift_pm_per_k": Constant(
        "Resonance drift", 54.6, "pm/K", 50, 100,
        _HPE + "54.6 in its wavelength balance and 80 quoted for silicon; "
        "Wu and others (2025) quote about 100", False, HPE_URL),
    "heater_pm_per_mw": Constant(
        "Heater efficiency", 160, "pm/mW", 40, 250,
        _HPE + "160 for the lateral ring, 73 for the Z-shaped ring", False, HPE_URL),
    "heater_max_mw": Constant(
        "Heater range", 8, "mW", 8, 32,
        _HPE + "typically 0 to 8 mW a lane; 0 to 32 mW on the Z-shaped ring",
        False, HPE_URL),
    "bias_x": Constant(
        "Bias point, in half linewidths", 0.80, "", 0.577, 0.80,
        _HPE + "the laser 0.80 half linewidths blue of the hot resonance; "
        "1/sqrt(3) = 0.577 is where the slope peaks", False, HPE_URL),
    "bus_mw": Constant(
        "Optical power at the ring", 11.3, "mW", 0, 11.3,
        _HPE + "its example link; the sweep goes to zero because NVIDIA's "
        "figure is not published", False, HPE_URL),
    "peak_absorbed": Constant(
        "Peak fraction of that light absorbed", 0.84, "", 0.5, 0.97,
        _HPE + "an assumption of the review's own", False, HPE_URL),
    "absorbed_pm_per_mw": Constant(
        "Drift per milliwatt of absorbed light", 160, "pm/mW", 73, 160,
        _HPE + "an assumption of the review's own, the same for both rings",
        False, HPE_URL),
    "fab_offset_pm": Constant(
        "Fabrication offset of a ring, either way", 100, "pm", 0, 200,
        _HPE + "plus or minus 100 pm in its design corners", False, HPE_URL),
    # --- the package ------------------------------------------------------
    "dynamic_share": Constant(
        "Share of an ASIC's power that follows traffic", 0.36, "", 0.15, 0.50,
        "estimate: the 'typical device' in I. Kiselevsky's 2023 workshop "
        "talk (leakage 16%, idle 47%, activity 36% of maximum); no figure "
        "for this ASIC is published", True, OXFORD_URL),
    "near_k_per_w": Constant(
        "ASIC to ring through the package", 0.010, "K/W", 0.002, 0.050,
        "estimate: the same in both builds, because it is sideways "
        "conduction the cooler does not touch"),
    "near_tau_s": Constant(
        "Time constant of that path", 0.5, "s", 0.1, 5,
        "estimate: silicon and lid beside the die"),
    "sink_k_per_w_liquid": Constant(
        "ASIC to ring through the cooler, cold plate", 0.010, "K/W", 0.002, 0.030,
        "estimate: the order of the 0.008 K/W cold-plate target in GUC and "
        "Ayar Labs' co-simulation", True, GUC_URL),
    "sink_tau_s_liquid": Constant(
        "Time constant of a cold plate", 3, "s", 1, 10, "estimate"),
    "base_swing_k_liquid": Constant(
        "Coolant supply swing while running", 2, "K", 0, 10,
        "estimate: a distribution unit holding its set point. NVIDIA's "
        "manual allows a supply anywhere from 17 to 45 °C",
        True, MANUAL_COOLING_URL),
    "sink_k_per_w_air": Constant(
        "ASIC to ring through the cooler, air heat sink", 0.050, "K/W", 0.020, 0.100,
        "estimate: a shared heat sink at about 800 W; no air-cooled build "
        "of this package exists to read"),
    "sink_tau_s_air": Constant(
        "Time constant of an air heat sink", 60, "s", 20, 180, "estimate"),
    "base_swing_k_air": Constant(
        "Inlet air swing while running", 10, "K", 2, 20,
        "estimate: a cold aisle through a day"),
    # --- the loop ---------------------------------------------------------
    "loop_hz": Constant(
        "Lock loop bandwidth", 100, "Hz", 2.7, 800,
        "estimate, between two demonstrations: 60 ms response (2.7 Hz, "
        "Politecnico di Milano) and 200 µs settling (about 800 Hz, MIT)",
        True, MIT_URL),
    "fade_db": Constant(
        "Penalty at which a lane counts as faded", 1.0, "dB", 0.5, 3,
        "estimate: the twin's threshold, not a link budget"),
}


def value(key: str) -> float:
    return CONSTANTS[key].value


#: What was opened on 2026-12-19, and what each settles.
SOURCES = [
    (
        "Huang and others, Hewlett Packard Labs and Texas A&M, arXiv "
        "2609.36690 (Sept 29, 2026): co-design of silicon microring "
        "modulators beyond 200 Gb/s per lane",
        HPE_URL,
        "The default ring, the blue-side bias, self-heating and its "
        "stability, and the typical 0 to 8 mW heater range.",
    ),
    (
        "Politecnico di Milano (Sampietro group): wavelength locking of "
        "silicon microrings",
        POLIMI_URL,
        "A lock that answers in under 60 ms and follows about 10 °C/s; "
        "steps are the worst case and slow drift is limited only by the "
        "heater's range.",
    ),
    (
        "Timurdogan and others, MIT, CLEO 2012: automated wavelength "
        "recovery for microring resonators",
        MIT_URL,
        "A digital lock that settles in 200 µs.",
    ),
    (
        "Lederman and others, Princeton, CLEO 2024: micro-ring "
        "stabilisation with nonlinear self-heating",
        PRINCETON_URL,
        "Measured: blue-side self-heating nearly halves a ring's "
        "sensitivity to heat, with a time constant of hundreds of "
        "nanoseconds.",
    ),
    (
        "Kiselevsky, Evolution of switches power consumption, Carbon Aware "
        "Networks Workshop 2023 (hosted by the University of Oxford)",
        OXFORD_URL,
        "One example split of a switch chip's maximum power: 16% leakage, "
        "47% idle with its SerDes, 36% activity. The device is not named.",
    ),
    (
        "Wu and others, Frontiers of Optoelectronics (2025): cold-plate "
        "cooling of a 51.2 Tb/s co-packaged switch",
        WU_URL,
        "About 0.1 nm of drift per °C, and separate coolers for chip and "
        "optics so one does not warm the other.",
    ),
    (
        "GUC and Ayar Labs, Semiconductor Engineering: thermal "
        "co-simulation of co-packaged optics",
        GUC_URL,
        "An air heat sink missed the specification at 3 kW and a cold "
        "plate met it; the runs were at constant power.",
    ),
    (
        "NVIDIA XDR switch user manual v1.6, Liquid-Cooling System",
        MANUAL_COOLING_URL,
        "The Q3450-LD accepts coolant from 17 to 45 °C.",
    ),
]
