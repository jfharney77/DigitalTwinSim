"""The power-swing page's presets and the response built from them (DCI-043).

Pure. The physics is ``app/swing.py``; this file holds the constants (each
with units and where it comes from), the three load shapes, and the
arithmetic that turns the model's swings and peaks into capacitance, rated
energy and cycle life. ``NvidiaKyber800VDC/MODEL_SWING.md`` has the
derivations and the list of what the model leaves out.

Whose numbers are whose (the page prints the same split):

- NVIDIA's: the load's range, about 30% to 100% of rack power, and the three
  timescales (below about 100 ms, about 100 ms to 10 s, longer). Both are in
  NVIDIA's October 2025 white paper as this twin's ``VERIFICATION.md``
  records it (read November 25, 2026). The 1,200 J per power supply is the
  figure this twin's catalog attributes to NVIDIA's first 800 V power rack;
  it was not re-read for this page.
- The twin's: everything computed here.
- Illustrative: the time constants chosen for the band edges, the grid's
  time constant, the voltage window, the load's period and duty, and every
  cycle-life coefficient.
"""

from __future__ import annotations

import math

from .anatomy import BUS_VOLTS
from .engine import IDLE_BUSBAR_WATTS, RATED_BUSBAR_WATTS
from .leveling import L
from .models import (
    SwingHarmonic,
    SwingLayer,
    SwingPresetInfo,
    SwingProvenance,
    SwingResponse,
    SwingSample,
    SwingSegment,
    SwingTauRow,
)
from .swing import (
    Segment,
    cap_farads,
    cap_volts,
    cycles_per_year,
    display_times,
    harmonics_of,
    rainflow,
    rated_for_life_j,
    sample,
    steady_state,
    usable_fraction,
)

# --- constants: value, unit, source --------------------------------------------

#: W. The load's two levels are the engine's own: the megawatt at the rack
#: busbar and the 30% light load (NVIDIA's white paper: idle about 30%).
P_HI_W = float(RATED_BUSBAR_WATTS)
P_LO_W = float(IDLE_BUSBAR_WATTS)

#: s. Capacitor layer's time constant. Estimate: the twin's reading of
#: NVIDIA's "below about 100 ms" edge as a 10 Hz corner, 1/(2*pi*10 Hz) =
#: 15.9 ms, rounded.
TAU_CAPACITOR_S = 0.016
#: s. Supercapacitor layer's time constant. Estimate: NVIDIA's "about 10 s"
#: edge read as a 0.1 Hz corner, 1/(2*pi*0.1 Hz) = 1.59 s, rounded.
TAU_SUPERCAPACITOR_S = 1.6
#: s. The grid's time constant behind the battery layer. Estimate: nothing
#: published; chosen so a two-second training step is almost invisible to
#: the grid and an 80 s checkpoint cycle is not.
TAU_GRID_S = 30.0
TAUS = (TAU_CAPACITOR_S, TAU_SUPERCAPACITOR_S, TAU_GRID_S)

#: Fraction. Half-width of the bus voltage window the capacitors work in.
#: Estimate: no 800 V bus tolerance was found in the NVIDIA texts read; 5%
#: is a round figure for illustration.
BUS_WINDOW = 0.05
V_NOMINAL = float(BUS_VOLTS)
V_MIN = V_NOMINAL * (1.0 - BUS_WINDOW)
V_MAX = V_NOMINAL * (1.0 + BUS_WINDOW)

#: J. Storage per power supply in NVIDIA's first 800 V power rack, as this
#: twin's catalog states it (attributed to NVIDIA; not re-read here).
NVIDIA_SUPPLY_J = 1200.0

#: Years the storage should last. Estimate: a round design life.
DESIGN_YEARS = 10.0
#: Battery: full cycles to end of life at 100% depth, and the exponent of
#: N(d) = N_ref * d^(-k). Estimates for illustration only; real cells vary
#: several-fold with chemistry and temperature. The alternative exponent
#: shows how much the answer depends on it.
BATTERY_N_REF = 5_000.0
BATTERY_K = 2.0
BATTERY_K_ALT = 1.5
#: Battery: deepest swing allowed as a share of rated energy. Estimate.
BATTERY_DEPTH_LIMIT = 0.8
#: Supercapacitor: the same law with a much larger cycle count. Estimate:
#: datasheets commonly rate about a million cycles; ageing in practice also
#: depends on voltage and temperature, which this law ignores.
SUPERCAP_N_REF = 1_000_000.0
SUPERCAP_K = 2.0
SUPERCAP_K_ALT = 1.5
#: Supercapacitor: usable share of rated energy. Derived, not estimated:
#: a capacitor discharged from V to V/2 gives up 1 - (1/2)^2 = 75%.
SUPERCAP_DEPTH_LIMIT = usable_fraction(0.5, 1.0)

# --- the three load shapes ------------------------------------------------------

#: s and fraction. A training step and the share of it spent computing.
#: Estimates: real steps run from well under a second to many seconds.
STEP_PERIOD_S = 2.0
STEP_DUTY = 0.75
#: s. A stretch of training, then a checkpoint pause. Estimates.
TRAIN_S = 60.0
CHECKPOINT_S = 20.0


def _step_segments() -> tuple[Segment, ...]:
    return (
        Segment(STEP_DUTY * STEP_PERIOD_S, P_HI_W),
        Segment((1.0 - STEP_DUTY) * STEP_PERIOD_S, P_LO_W),
    )


def _checkpoint_segments() -> tuple[Segment, ...]:
    return (Segment(TRAIN_S, P_HI_W), Segment(CHECKPOINT_S, P_LO_W))


def _nested_segments() -> tuple[Segment, ...]:
    steps = round(TRAIN_S / STEP_PERIOD_S)
    return _step_segments() * steps + (Segment(CHECKPOINT_S, P_LO_W),)


DEFAULT_PRESET = "training-step"

_PRESETS: dict[str, tuple[SwingPresetInfo, tuple[Segment, ...], int, int]] = {
    "training-step": (
        SwingPresetInfo(
            id="training-step",
            name="A two-second training step",
            summary=L(
                standard=(
                    "Every GPU computes for 1.5 s, then waits 0.5 s for the "
                    "gradient exchange. The rack swings between 1 MW and "
                    "300 kW every two seconds."
                ),
                novice=(
                    "In training, every graphics processor works at the same "
                    "moment and then waits at the same moment while results "
                    "are shared. Here they work for one and a half seconds "
                    "and wait for half a second, over and over. So the rack "
                    "jumps between its full power of 1 MW and about a third "
                    "of that, 300 kW, every two seconds."
                ),
                expert="Rectangular load, T = 2 s, D = 0.75, 0.3 to 1 MW.",
            ),
        ),
        _step_segments(), 2, 200,
    ),
    "checkpoint": (
        SwingPresetInfo(
            id="checkpoint",
            name="Sixty seconds of training, then a checkpoint",
            summary=L(
                standard=(
                    "The rack holds 1 MW for 60 s, then drops to 300 kW for "
                    "20 s while a checkpoint is written. The steps inside "
                    "the training minute are left out to show the slow swing "
                    "alone."
                ),
                novice=(
                    "Every so often a training job stops to save its work, "
                    "which is called a checkpoint. Here the rack runs at "
                    "its full 1 MW for a minute and then falls to 300 kW "
                    "for twenty seconds while it saves. The quick "
                    "two-second jumps are left out of this one, so that you "
                    "can see what the slow swing does by itself."
                ),
                expert="Rectangular load, T = 80 s, D = 0.75, 0.3 to 1 MW.",
            ),
        ),
        _checkpoint_segments(), 1, 240,
    ),
    "step-and-checkpoint": (
        SwingPresetInfo(
            id="step-and-checkpoint",
            name="Training steps with a checkpoint pause",
            summary=L(
                standard=(
                    "Thirty two-second steps, then a 20 s checkpoint at "
                    "300 kW: the fast swing and the slow one together, as a "
                    "job really runs."
                ),
                novice=(
                    "This is the two shapes together, the way a real job "
                    "runs. The rack makes thirty quick two-second jumps, "
                    "which takes a minute, and then sits at 300 kW for "
                    "twenty seconds while it saves a checkpoint. Then it "
                    "starts again."
                ),
                expert="Thirty steps (T = 2 s, D = 0.75), then 20 s at 0.3 MW; period 80 s.",
            ),
        ),
        _nested_segments(), 1, 400,
    ),
}

PRESET_IDS = tuple(_PRESETS)
PRESETS = [entry[0] for entry in _PRESETS.values()]

INTRO_TITLE = L(
    standard="A training job's power swing, and what keeps it off the grid",
    novice="Why a training job's power jumps, and what hides the jumps from the grid",
    expert="Load swing on the 800 V bus and the storage that filters it",
)

INTRO = L(
    standard=(
        "Synchronous training makes a rack's power a square wave. NVIDIA "
        "says the swing is from about 30% to 100% of rack power, and that "
        "storage on the DC bus absorbs it in three layers by timescale. "
        "This page computes what NVIDIA's papers leave as prose. The grid "
        "follows the load through a filter with a time constant; each layer "
        "of storage supplies the difference between two such filters. One "
        "result does most of the work: the energy a store must swing is its "
        "time constant multiplied by the ripple it leaves behind. The layer "
        "split, the time constants, the voltage window and the cycle-life "
        "figures are this twin's and are illustrative. They are not "
        "NVIDIA's design."
    ),
    novice=(
        "When a large model is trained, thousands of graphics processors "
        "work at the same instant and then pause at the same instant. The "
        "power the rack draws jumps up and down with them, like a light "
        "being switched between dim and bright. NVIDIA says the jump is "
        "from about 30% to 100% of the rack's power. A power grid does not "
        "like a load that does this, so stored energy is connected to the "
        "DC power line to fill in the dips and soak up the peaks. NVIDIA "
        "describes three kinds of storage, each for a different speed of "
        "change: capacitors for the fastest, something in between for a "
        "few seconds, and batteries for the slowest. NVIDIA's papers say "
        "this in words. This page does the sums. The main result is simple. "
        "The longer you want the storage to smooth for, the more energy it "
        "must hold, in direct proportion. How the work is divided between "
        "the three kinds here, and every figure about how long they last, "
        "is this twin's own example. It is not NVIDIA's design."
    ),
    expert=(
        "Rectangular load, 0.3 to 1 MW (NVIDIA's range). Grid = first-order "
        "low-pass of the load; layers are differences of three such "
        "filters. Storage swing = tau x residual ripple, exactly. Band "
        "split, time constants, voltage window and life coefficients are "
        "the twin's, illustrative; not NVIDIA's design."
    ),
)

_BAND_CAP = "below about 100 ms"
_BAND_SUPERCAP = "about 100 ms to 10 s"
_BAND_BATTERY = "longer than about 10 s"


def _round(x: float, digits: int = 1) -> float:
    return round(x, digits)


def _cycle_layer(kind, label, band, layer, period_s, n_ref, k, k_alt, depth_limit, note):
    cycles = rainflow(layer.turning_j)
    per_year = cycles_per_year(period_s) * math.fsum(n for _, n in cycles)
    for_energy = layer.swing_j / depth_limit
    for_life = rated_for_life_j(cycles, period_s, n_ref, k, DESIGN_YEARS)
    for_life_alt = rated_for_life_j(cycles, period_s, n_ref, k_alt, DESIGN_YEARS)
    rated = max(for_energy, for_life)
    return SwingLayer(
        kind=kind,
        label=label,
        band=band,
        tau_seconds=layer.tau_s,
        swing_joules=_round(layer.swing_j),
        peak_watts=_round(layer.peak_w),
        cycles_per_year=_round(per_year),
        depth_limit=round(depth_limit, 4),
        rated_for_energy_joules=_round(for_energy),
        life_n_ref=n_ref,
        life_k=k,
        life_k_alt=k_alt,
        rated_for_life_joules=_round(for_life),
        rated_for_life_alt_joules=_round(for_life_alt),
        rated_joules=_round(rated),
        binding="cycle life" if for_life > for_energy else "energy",
        implied_c_rate=round(layer.peak_w / (rated / 3600.0), 2),
        note=note,
    )


_NOTE_CAP = L(
    standard=(
        "A capacitor on the bus stores energy by letting the bus voltage "
        "move. The capacitance is what holds this layer's swing inside the "
        "illustrative voltage window. The supply counts divide the swing by "
        "1,200 J: the first assumes all 1,200 J is usable inside the window, "
        "the second that 1,200 J is what a supply stores at the top of it. "
        "They are counts needed, not a count NVIDIA has stated."
    ),
    novice=(
        "A capacitor connected straight to the power line stores energy by "
        "letting the line's voltage rise and fall a little. The figure in "
        "farads is how much capacitor it takes to keep the voltage inside "
        "the window this page allows, which is an example and not a "
        "published limit. The two counts of power supplies divide the "
        "energy needed by 1,200 joules. The first count assumes a supply "
        "can use all of its 1,200 joules inside that window. The second "
        "assumes 1,200 joules is everything the supply holds when full, so "
        "only part of it can be used. These are how many would be needed. "
        "NVIDIA has not said how many there are."
    ),
    expert=(
        "C from E = C(Vmax² - Vmin²)/2 over the illustrative window. Supply "
        "counts: swing / 1,200 J, taken as usable or as stored at Vmax. "
        "Counts needed, not claimed."
    ),
)

_NOTE_SUPERCAP = L(
    standard=(
        "Rated energy is the larger of two requirements: the swing over the "
        "usable 75% (a discharge to half voltage), and the size at which "
        "the counted cycles last the design life under an illustrative "
        "cycle-life law. Real supercapacitor ageing also depends on voltage "
        "and temperature, which this law ignores."
    ),
    novice=(
        "A supercapacitor can give up three quarters of its energy before "
        "its voltage has fallen to half, so it must be rated for at least "
        "the swing divided by 0.75. It must also survive being charged and "
        "discharged millions of times a year. The second figure is how big "
        "it would have to be to last the design life, using an example "
        "rule for wear that is not from any datasheet. The larger of the "
        "two is the rating. Real supercapacitors also age with heat and "
        "voltage, which this rule leaves out."
    ),
    expert=(
        "Rated = max(swing / 0.75, Miner sizing under N = N_ref d^-k). "
        "Coefficients illustrative; voltage and temperature ageing ignored."
    ),
)

_NOTE_BATTERY = L(
    standard=(
        "Rated energy is the larger of the swing over an illustrative depth "
        "limit and the size at which the counted cycles last the design "
        "life. The exponent of the cycle-life law moves the answer more "
        "than the headline cycle count does, which is why both exponents "
        "are shown and neither is a datasheet value. The implied C-rate is "
        "peak power over rated energy: a figure far above what cells "
        "tolerate means power, not energy, would set the real size."
    ),
    novice=(
        "A battery wears out a little with every charge and discharge, and "
        "shallow cycles wear it much less than deep ones. So a battery "
        "that is cycled all day has to be far bigger than the energy it "
        "actually moves. The page works the size out twice with two "
        "example rules for wear, to show how much the answer depends on "
        "the rule. Neither rule comes from a datasheet. The last figure, "
        "the C-rate, says how hard the battery is being pushed: 1C means "
        "emptying it in an hour. If that number is much larger than a "
        "battery can stand, then the battery would have to be bigger "
        "still, for power and not for energy."
    ),
    expert=(
        "Rated = max(swing / DoD limit, Miner sizing); k = 2 against 1.5 "
        "shown, both illustrative. Check the implied C-rate: power may "
        "bind before energy or life."
    ),
)

PROVENANCE = [
    SwingProvenance(
        basis="nvidia",
        title="NVIDIA's",
        text=(
            "The load's range, about 30% idle to 100%, and the three "
            "timescales of storage (below about 100 ms, about 100 ms to "
            "10 s, and longer), from NVIDIA's October 2025 white paper as "
            "this twin's verification pass read it. NVIDIA's October 13, "
            "2025 post calls the storage a low-pass filter between the GPUs "
            "and the grid. The 1,200 J per power supply is the figure this "
            "twin's catalog gives for NVIDIA's first 800 V power rack; it "
            "was not re-read for this page."
        ),
    ),
    SwingProvenance(
        basis="twin",
        title="The twin's, computed",
        text=(
            "Every watt, joule, farad and volt on this page: the grid's "
            "ripple, each layer's energy swing and peak power, the "
            "capacitance, the bus voltage and the harmonics. They follow "
            "from the load and the time constants by the equations in "
            "MODEL_SWING.md, and the tests check them against an "
            "independent simulation."
        ),
    ),
    SwingProvenance(
        basis="illustrative",
        title="Illustrative",
        text=(
            "The step length and compute fraction; the three time constants "
            "(16 ms and 1.6 s are the twin's reading of NVIDIA's band edges "
            "as filter corners, 30 s for the grid is a choice); the bus "
            "voltage window of plus or minus 5%; the ten-year life; and "
            "every cycle-life coefficient. The split into three layers is "
            "the twin's reading of NVIDIA's timescales, not NVIDIA's design."
        ),
    ),
]

LIMITS = [
    "Real training power is not a clean rectangle: it has ramps, skew between GPUs and power capping.",
    "The filters are ideal. A real layer has a converter with losses, a power limit and a control loop of its own; no loss is counted here.",
    "The bus voltage shown is the capacitor layer's alone, as if every other layer were a perfect current source.",
    "Storage that must also ride through a fault or a rectifier trip is sized for that, not for the swing. The failure scenario on the power path page is that case.",
    "Cycle life follows one power law of depth. Temperature, calendar ageing and state of charge are left out.",
]

#: The single-storage table's time constants, s. Illustrative.
TAU_TABLE_S = (0.1, 1.0, 5.0, 30.0)
HARMONICS_SHOWN = 4


def swing_response(preset_id: str = DEFAULT_PRESET) -> SwingResponse:
    info, segments, periods, grid = _PRESETS[preset_id]
    ss = steady_state(segments, TAUS)
    cap, supercap, battery = ss.layers
    farads = cap_farads(cap.swing_j, V_MIN, V_MAX)

    layers = [
        SwingLayer(
            kind="capacitor",
            label="Capacitors on the bus",
            band=_BAND_CAP,
            tau_seconds=cap.tau_s,
            swing_joules=_round(cap.swing_j),
            peak_watts=_round(cap.peak_w),
            farads=round(farads, 4),
            stored_at_v_max_joules=_round(0.5 * farads * V_MAX * V_MAX),
            supplies_if_usable=math.ceil(round(cap.swing_j / NVIDIA_SUPPLY_J, 6)),
            supplies_if_total=math.ceil(round(
                cap.swing_j / (NVIDIA_SUPPLY_J * usable_fraction(V_MIN, V_MAX)), 6)),
            note=_NOTE_CAP,
        ),
        _cycle_layer(
            "supercapacitor", "Supercapacitors", _BAND_SUPERCAP, supercap, ss.period_s,
            SUPERCAP_N_REF, SUPERCAP_K, SUPERCAP_K_ALT, SUPERCAP_DEPTH_LIMIT, _NOTE_SUPERCAP,
        ),
        _cycle_layer(
            "battery", "Batteries", _BAND_BATTERY, battery, ss.period_s,
            BATTERY_N_REF, BATTERY_K, BATTERY_K_ALT, BATTERY_DEPTH_LIMIT, _NOTE_BATTERY,
        ),
    ]

    tau_table = []
    for tau in TAU_TABLE_S:
        one = steady_state(segments, (tau,))
        tau_table.append(SwingTauRow(
            tau_seconds=tau,
            grid_pp_watts=_round(one.grid_pp_w),
            storage_swing_joules=_round(one.total_swing_j),
        ))

    harmonics = [
        SwingHarmonic(
            n=n,
            hertz=round(f, 6),
            load_watts=_round(a),
            # A first-order filter passes 1 / sqrt(1 + (2 pi f tau)^2).
            grid_watts=_round(a / math.hypot(1.0, 2.0 * math.pi * f * TAU_GRID_S)),
        )
        for n, (f, a) in enumerate(harmonics_of(segments, HARMONICS_SHOWN), start=1)
    ]

    times = display_times(segments, TAUS, periods=periods, grid=grid)
    samples = [
        SwingSample(
            t=round(s.t, 6),
            load_watts=_round(s.load_w),
            grid_watts=_round(s.grid_w),
            capacitor_watts=_round(s.layer_w[0]),
            supercapacitor_watts=_round(s.layer_w[1]),
            battery_watts=_round(s.layer_w[2]),
            capacitor_joules=_round(s.layer_j[0]),
            supercapacitor_joules=_round(s.layer_j[1]),
            battery_joules=_round(s.layer_j[2]),
            bus_volts=round(cap_volts(min(s.layer_j[0], cap.swing_j), farads, V_MIN), 2),
        )
        for s in sample(segments, TAUS, times)
    ]

    return SwingResponse(
        preset=info,
        presets=PRESETS,
        intro_title=INTRO_TITLE,
        intro=INTRO,
        segments=[SwingSegment(seconds=s.seconds, watts=s.watts) for s in segments],
        period_seconds=ss.period_s,
        periods_shown=periods,
        p_hi_watts=P_HI_W,
        p_lo_watts=P_LO_W,
        mean_watts=_round(ss.mean_w),
        load_pp_watts=_round(ss.load_pp_w),
        grid_tau_seconds=TAU_GRID_S,
        grid_pp_watts=_round(ss.grid_pp_w),
        grid_min_watts=_round(ss.grid_min_w),
        grid_max_watts=_round(ss.grid_max_w),
        total_swing_joules=_round(ss.total_swing_j),
        full_swing_joules=_round(_full_swing(segments)),
        v_nominal=V_NOMINAL,
        v_min=V_MIN,
        v_max=V_MAX,
        design_years=DESIGN_YEARS,
        layers=layers,
        tau_table=tau_table,
        harmonics=harmonics,
        samples=samples,
        provenance=PROVENANCE,
        limits=LIMITS,
    )


def _full_swing(segments) -> float:
    """Storage swing if the grid draws exactly the mean: the range of the
    running integral of (load - mean) over one period. Piecewise linear, so
    its extremes are at segment boundaries."""
    mean = math.fsum(s.seconds * s.watts for s in segments) / math.fsum(s.seconds for s in segments)
    e, lo, hi = 0.0, 0.0, 0.0
    for s in segments:
        e += (s.watts - mean) * s.seconds
        lo, hi = min(lo, e), max(hi, e)
    return hi - lo
