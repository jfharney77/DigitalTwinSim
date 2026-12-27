"""When the energy pack stops covering the save (DCI-363).

The write trace has two pack states, new (800 J) and aged (70% of it), and
no clock between them. This module gives the pack a clock and the controller
one decision, the voltage it charges the cells to:

* ``usable_joules``: what a series stack of supercapacitor cells delivers to
  a constant-power save through a converter, with the loss in the cells' own
  resistance and the cut-off where the converter drops out;
* ``accel`` / ``capacitance`` / ``esr``: ageing as equivalent hours at a
  reference temperature and the rated voltage, doubling its pace every
  ``temp_doubling_c`` degrees and every ``volt_doubling_v`` volts a cell;
* ``pack_life``: a calendar of learn cycles under a fixed charge voltage or
  under "just enough" (the least voltage whose usable energy covers the arm
  line with a guard), run until write-back has to be switched off.

Pure, like the engine: no IO, no clock, no randomness.

Two things here are Dell's (PERC13 and PERC12 User's Guide, June 2025, Rev.
A00, read 2026-12-18 from the mirror at
https://cdn.accentuate.io/10191978463544/8155358527573/dell-perc13-h975i-v1758740413326.pdf):
the supercapacitor pack's learn cycle runs after every cold boot and every 24
hours, and after it the pack "will charge back up to full capacity". So the
learn period is sourced, and the policy Dell describes is the fixed full
charge; "just enough" is this twin's what-if. The guide gives no capacity,
cell count, charge voltage or save time for the H975i. The reference pack
is an estimate chosen to land on the trace's own two figures; the second
calibration is read by eye from one cell maker's lifetime chart (KYOCERA AVX
SCC series datasheet, read 2026-12-18) and disagrees with the first by a
wide margin, which is why both are served. ``spec_pack_ageing.md`` has the
derivation, the lemmas and what would falsify the model;
``tools/pack_tables.py`` recomputes the tables by a different method and
``tests/test_pack.py`` compares the two.
"""

from __future__ import annotations

from math import log, sqrt

from .engine import (
    PACK_AGED_FRACTION,
    PACK_NEW_J,
    SAVE_WATTS,
    arm_threshold_joules,
)
from .leveling import L
from .models import (
    PackAge,
    PackBestFixed,
    PackCalibration,
    PackCell,
    PackForecast,
    PackGuardRow,
    PackLifeResponse,
    PackLifeRow,
    PackTwinCheck,
    PackUsableRow,
)

HOURS_PER_YEAR = 8760.0

#: Days between learn cycles. Dell's guide: for the supercapacitor pack the
#: Transparent Learn Cycle runs after every cold boot and every 24 hours.
LEARN_DAYS = 1

#: Where the three calendar constants come from, keyed by wire name.
POLICY_BASIS = {
    "learnDays": (
        "Dell PERC13 and PERC12 User's Guide (June 2025, Rev. A00, read from "
        "a third-party mirror): for the supercapacitor Energy Pack the "
        "Transparent Learn Cycle runs after every cold boot and after every "
        "24 hours."
    ),
    "guard": (
        "Estimate. Dell's guide names a charge threshold below which virtual "
        "drives go to write-through; no value for it was found in the guide."
    ),
    "horizonYears": "A choice of this twin: where the calendar stops.",
}

#: The calendar stops here; a policy still in write-back is reported as
#: "more than" this many years.
HORIZON_YEARS = 30.0

#: Guard on the arm line for the just-enough policy. Estimate.
GUARD = 0.10

#: Lowest per-cell charge the search considers; under it the stack is at the
#: converter's cut-off before the save starts.
_V_FLOOR = 1.0

JUST_ENOUGH = "just-enough"
FIXED_VOLTS = (2.7, 2.5, 2.3)
PACK_TEMPS_C = (35.0, 40.0, 45.0, 50.0)
REFERENCE_TEMP_C = 40.0

_ESTIMATE = "Estimate. Dell's guide gives no figure for the H975i's pack."

#: The catalog spec's pack: two 150 F cells in series. With these constants
#: a new pack at full charge delivers 787 J (the trace says 800 J) and 74%
#: of that at the end of the cell's rated life (the trace says 70%).
REFERENCE = PackCell(
    id="reference",
    label="Reference pack (estimates)",
    c0_f=150.0,
    esr0_mohm=14.0,
    v_rated=2.7,
    cells_in_series=2,
    v_min_stack=2.0,
    efficiency=0.90,
    save_watts=SAVE_WATTS,
    ref_temp_c=65.0,
    tau_eol_h=1500.0,
    temp_doubling_c=40.0 / (log(87_600.0 / 1500.0) / log(2.0)),
    volt_doubling_v=0.2,
    fade_at_eol=0.20,
    esr_growth_at_eol=1.0,
    basis={
        "c0F": _ESTIMATE + " Chosen so a new pack lands near the trace's 800 J.",
        "esr0Mohm": (
            "Estimate. For scale, KYOCERA AVX lists a maximum DC resistance "
            "of 10 and 14 mΩ at 10 ms, and 12 and 18 mΩ at 5 s, for its two "
            "100 F, 2.7 V SCC parts; the series lists no 150 F part."
        ),
        "vRated": "Estimate: the usual rating of a cylindrical EDLC cell.",
        "cellsInSeries": _ESTIMATE,
        "vMinStack": "Estimate: where the save converter is taken to drop out.",
        "efficiency": "Estimate: the save converter's efficiency.",
        "saveWatts": "The trace's own illustrative save power (engine.SAVE_WATTS).",
        "refTempC": "Estimate: the top of a 2.7 V cell's temperature range.",
        "tauEolH": (
            "Estimate: 1,500 h at 65 °C and 2.7 V to the end of rated life. "
            "KYOCERA AVX tests its SCC cells for 1,000 h at that condition."
        ),
        "tempDoublingC": (
            "Derived from two estimates: 1,500 h at 65 °C and ten years at "
            "25 °C. 40 / log2(87,600 / 1,500) = 6.82 °C."
        ),
        "voltDoublingV": (
            "Estimate, and the one the result leans on most. KYOCERA AVX's "
            "lifetime chart, read by eye, gives about 0.44 V."
        ),
        "fadeAtEol": (
            "Estimate: 20% of capacitance gone at the end of rated life. "
            "KYOCERA AVX states the industry's end of life as 30%."
        ),
        "esrGrowthAtEol": (
            "Estimate: resistance doubled at the end of rated life, the "
            "industry's end-of-life figure as KYOCERA AVX states it."
        ),
    },
)

_AVX = (
    "Read by eye from the chart 'Estimated Lifetime at Various Voltages' in "
    "KYOCERA AVX's SCC series datasheet (TDS-SC-0001 Rev 11). Fitted to "
    "three points; the fit runs 4 to 14% longer than five more points read "
    "from the same chart. A different maker's cell, not the H975i's."
)

#: The same pack with the ageing constants read from one maker's chart
#: instead of estimated: about 12 years at 40 °C and rated voltage, about
#: 0.16 year at 85 °C, and about 43 years at 40 °C and 70% of rated voltage.
CHART = REFERENCE.model_copy(
    update=dict(
        id="maker-chart",
        label="Same pack, ageing read from a cell maker's chart",
        ref_temp_c=40.0,
        tau_eol_h=12.0 * HOURS_PER_YEAR,
        temp_doubling_c=45.0 / (log(12.0 / 0.16) / log(2.0)),
        volt_doubling_v=0.81 / (log(43.0 / 12.0) / log(2.0)),
        fade_at_eol=0.30,
        basis={
            **REFERENCE.basis,
            "refTempC": _AVX,
            "tauEolH": _AVX + " 12 years at 40 °C and 2.7 V.",
            "tempDoublingC": _AVX + " 12 years at 40 °C against 0.16 year at 85 °C.",
            "voltDoublingV": _AVX + " 12 years at 2.7 V against 43 years at 1.89 V, both at 40 °C.",
            "fadeAtEol": (
                "KYOCERA AVX's datasheet: end of life is capacitance down "
                "30% and resistance at 200%. Taking the chart's lifetime "
                "to mean that point is this twin's reading."
            ),
        },
    )
)


def arm_joules() -> float:
    """The trace's own rule: 1.25 saves."""
    return arm_threshold_joules()


# --- Usable energy ---------------------------------------------------------


def usable_joules(c_f: float, esr_ohm: float, v_cell: float, cell: PackCell = REFERENCE) -> float:
    """Energy the save receives before the converter drops out.

    With U the voltage at the converter's input, the stack current is
    P_in / U and the open-circuit voltage is U + P_in R / U, so

        dt = -C (U / P_in - R / U) dU

    and the run time from U0 down to the cut-off is closed-form. The cut-off
    is the converter's minimum input or the maximum-power point
    U = sqrt(P_in R), whichever comes first."""
    n = cell.cells_in_series
    c_s = c_f / n
    r_s = esr_ohm * n
    p_in = cell.save_watts / cell.efficiency
    v0 = v_cell * n
    disc = v0 * v0 - 4.0 * r_s * p_in
    if c_s <= 0.0 or disc < 0.0:
        return 0.0
    u0 = 0.5 * (v0 + sqrt(disc))
    u_end = max(cell.v_min_stack, sqrt(r_s * p_in))
    if u0 <= u_end:
        return 0.0
    seconds = c_s * ((u0 * u0 - u_end * u_end) / (2.0 * p_in) - r_s * log(u0 / u_end))
    return cell.save_watts * seconds


def ideal_joules(c_f: float, v_cell: float, cell: PackCell = REFERENCE) -> float:
    """The same with no resistance: efficiency x half C (V^2 - Vmin^2)."""
    n = cell.cells_in_series
    v0 = v_cell * n
    return max(0.0, cell.efficiency * 0.5 * (c_f / n) * (v0 * v0 - cell.v_min_stack**2))


# --- Ageing ----------------------------------------------------------------


def accel(temp_c: float, v_cell: float, cell: PackCell = REFERENCE) -> float:
    """Equivalent reference hours aged per hour at this temperature and
    per-cell voltage."""
    return 2.0 ** ((temp_c - cell.ref_temp_c) / cell.temp_doubling_c) * 2.0 ** (
        (v_cell - cell.v_rated) / cell.volt_doubling_v
    )


def _coefficients(cell: PackCell) -> tuple[float, float]:
    """(capacitance fade per root equivalent hour, resistance growth per
    equivalent hour)."""
    return cell.fade_at_eol / sqrt(cell.tau_eol_h), cell.esr_growth_at_eol / cell.tau_eol_h


def _c_at(tau_h: float, fade: float, cell: PackCell) -> float:
    return cell.c0_f * max(0.0, 1.0 - fade * sqrt(tau_h))


def _r_at(tau_h: float, growth: float, cell: PackCell) -> float:
    return cell.esr0_mohm / 1000.0 * (1.0 + growth * tau_h)


def capacitance(fade_fraction: float, cell: PackCell = REFERENCE) -> float:
    """Farads per cell after ``fade_fraction`` of the rated life."""
    return cell.c0_f * max(0.0, 1.0 - cell.fade_at_eol * sqrt(fade_fraction))


def esr(fade_fraction: float, cell: PackCell = REFERENCE) -> float:
    """Ohms per cell after ``fade_fraction`` of the rated life."""
    return cell.esr0_mohm / 1000.0 * (1.0 + cell.esr_growth_at_eol * fade_fraction)


def usable_at(fade_fraction: float, v_cell: float, cell: PackCell = REFERENCE) -> float:
    return usable_joules(capacitance(fade_fraction, cell), esr(fade_fraction, cell), v_cell, cell)


# --- The decision ----------------------------------------------------------


def least_voltage(c_f: float, esr_ohm: float, target_j: float, cell: PackCell = REFERENCE) -> float | None:
    """Least per-cell charge whose usable energy reaches ``target_j``, by
    bisection; None when the rated voltage falls short."""
    if usable_joules(c_f, esr_ohm, cell.v_rated, cell) < target_j:
        return None
    lo, hi = _V_FLOOR, cell.v_rated
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if usable_joules(c_f, esr_ohm, mid, cell) >= target_j:
            hi = mid
        else:
            lo = mid
    return hi


def age(fade_fraction: float, v_cell: float, cell: PackCell = REFERENCE, years: float = 0.0) -> PackAge:
    """The pack after ``fade_fraction`` of its rated life, charged to
    ``v_cell``."""
    c, r = capacitance(fade_fraction, cell), esr(fade_fraction, cell)
    e = usable_joules(c, r, v_cell, cell)
    return PackAge(
        years=round(years, 3),
        fade_fraction=round(fade_fraction, 4),
        capacitance_f=round(c, 2),
        esr_mohm=round(r * 1000.0, 2),
        charge_v_per_cell=round(v_cell, 3),
        usable_j=round(e, 1),
        arm_j=round(arm_joules(), 1),
        write_back=e >= arm_joules(),
    )


def _fixed_volts(policy: str) -> float | None:
    if policy == JUST_ENOUGH:
        return None
    if not policy.startswith("fixed-"):
        raise ValueError(f"unknown policy {policy!r}")
    return float(policy[len("fixed-"):])


def _walk(
    policy: str,
    temp_c: float,
    guard: float,
    cell: PackCell,
    learn_days: int,
    horizon_years: float,
    fade: float | None = None,
    growth: float | None = None,
    start_tau_h: float = 0.0,
) -> list[dict]:
    """One record per learn cycle until write-back is off or the horizon.

    At each cycle the controller measures C and R (exactly, here), decides
    the charge voltage, and the pack then ages one period at that voltage.
    ``fade`` and ``growth`` replace the cell's own ageing coefficients (the
    forecast uses fitted ones)."""
    own_fade, own_growth = _coefficients(cell)
    fade = own_fade if fade is None else fade
    growth = own_growth if growth is None else growth
    fixed = _fixed_volts(policy)
    arm = arm_joules()
    step_h = learn_days * 24.0
    cycles = int(horizon_years * HOURS_PER_YEAR / step_h)
    tau = start_tau_h
    out: list[dict] = []
    for k in range(cycles + 1):
        c, r = _c_at(tau, fade, cell), _r_at(tau, growth, cell)
        if fixed is None:
            v = least_voltage(c, r, arm * (1.0 + guard), cell)
            on = v is not None
            v = cell.v_rated if v is None else v
        else:
            v = fixed
            on = usable_joules(c, r, v, cell) >= arm * (1.0 + guard)
        out.append(
            dict(
                years=k * step_h / HOURS_PER_YEAR,
                tau_h=tau,
                c_f=c,
                esr_ohm=r,
                v=v,
                usable_j=usable_joules(c, r, v, cell),
                write_back=on,
            )
        )
        if not on:
            break
        tau += accel(temp_c, v, cell) * step_h
    return out


def _label(policy: str) -> str:
    v = _fixed_volts(policy)
    return "Just enough" if v is None else f"Fixed {v:g} V"


def pack_life(
    policy: str,
    temp_c: float,
    guard: float | None = None,
    cell: PackCell = REFERENCE,
    learn_days: int = LEARN_DAYS,
    horizon_years: float = HORIZON_YEARS,
) -> PackLifeRow:
    """Years until the learn cycle that switches write-back off.

    ``guard`` defaults to ``GUARD`` for the just-enough policy and to none
    for a fixed voltage (a fixed charge has write-back while it covers the
    arm line itself, the trace's rule)."""
    if guard is None:
        guard = GUARD if policy == JUST_ENOUGH else 0.0
    walk = _walk(policy, temp_c, guard, cell, learn_days, horizon_years)
    last = walk[-1]
    held = [w for w in walk if w["write_back"]]
    return PackLifeRow(
        policy=policy,
        policy_label=_label(policy),
        pack_c=temp_c,
        guard=guard,
        years_of_write_back=round(last["years"], 2),
        final_charge_v=round(held[-1]["v"] if held else last["v"], 3),
        beyond_horizon=last["write_back"],
    )


def pack_trajectory(
    policy: str,
    temp_c: float,
    guard: float | None = None,
    cell: PackCell = REFERENCE,
    learn_days: int = LEARN_DAYS,
    horizon_years: float = HORIZON_YEARS,
) -> list[PackAge]:
    """The first learn cycle of each year, and the one that ends it."""
    if guard is None:
        guard = GUARD if policy == JUST_ENOUGH else 0.0
    walk = _walk(policy, temp_c, guard, cell, learn_days, horizon_years)
    arm = arm_joules()
    picked: list[dict] = []
    year = 0
    for w in walk:
        if w["years"] >= year:
            picked.append(w)
            year += 1
    if picked[-1] is not walk[-1]:
        picked.append(walk[-1])
    return [
        PackAge(
            years=round(w["years"], 2),
            fade_fraction=round(w["tau_h"] / cell.tau_eol_h, 4),
            capacitance_f=round(w["c_f"], 2),
            esr_mohm=round(w["esr_ohm"] * 1000.0, 2),
            charge_v_per_cell=round(w["v"], 3),
            usable_j=round(w["usable_j"], 1),
            arm_j=round(arm, 1),
            write_back=w["write_back"],
        )
        for w in picked
    ]


def fade_limit(v_cell: float, target_j: float, cell: PackCell = REFERENCE) -> float:
    """The fraction of rated life at which a pack charged to ``v_cell`` is
    down to ``target_j``."""
    if usable_at(0.0, v_cell, cell) < target_j:
        return 0.0
    lo, hi = 0.0, 1.0 / cell.fade_at_eol**2
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if usable_at(mid, v_cell, cell) >= target_j:
            lo = mid
        else:
            hi = mid
    return lo


def fixed_life_years(v_cell: float, temp_c: float, guard: float = 0.0, cell: PackCell = REFERENCE) -> float:
    """A fixed voltage's life with no calendar: the fade at which it crosses
    the line, over the pace it ages at. ``pack_life`` rounds this up to the
    next learn cycle."""
    f = fade_limit(v_cell, arm_joules() * (1.0 + guard), cell)
    return f * cell.tau_eol_h / accel(temp_c, v_cell, cell) / HOURS_PER_YEAR


def best_fixed_voltage(temp_c: float, guard: float = 0.0, cell: PackCell = REFERENCE) -> PackBestFixed:
    """The fixed voltage with the longest life, on a 0.01 V grid."""
    grid = [round(2.0 + 0.01 * k, 2) for k in range(int(round((cell.v_rated - 2.0) * 100)) + 1)]
    best = max(grid, key=lambda v: fixed_life_years(v, temp_c, guard, cell))
    return PackBestFixed(
        pack_c=temp_c,
        guard=guard,
        charge_v_per_cell=best,
        years=round(fixed_life_years(best, temp_c, guard, cell), 2),
    )


def break_even_guard(temp_c: float = REFERENCE_TEMP_C, cell: PackCell = REFERENCE) -> float:
    """The guard at which just-enough only ties the best fixed voltage that
    carries no guard. Above it the fixed voltage lasts longer."""
    target = best_fixed_voltage(temp_c, 0.0, cell).years
    lo, hi = 0.0, 0.6
    for _ in range(20):
        mid = 0.5 * (lo + hi)
        if pack_life(JUST_ENOUGH, temp_c, mid, cell).years_of_write_back >= target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# --- The replacement forecast ----------------------------------------------


def fit_ageing(history: list[dict], cell: PackCell = REFERENCE) -> tuple[float, float]:
    """Least-squares fade and growth coefficients from learn-cycle
    measurements: 1 - C/C0 against the root of equivalent hours, and
    R/R0 - 1 against equivalent hours, both through the origin. The
    equivalent hours are the controller's own log of temperature and charge
    voltage run through ``accel``."""
    sxx = sxy = txx = txy = 0.0
    r0 = cell.esr0_mohm / 1000.0
    for h in history:
        x = sqrt(h["tau_h"])
        sxx += x * x
        sxy += x * (1.0 - h["c_f"] / cell.c0_f)
        txx += h["tau_h"] ** 2
        txy += h["tau_h"] * (h["esr_ohm"] / r0 - 1.0)
    if sxx <= 0.0 or txx <= 0.0:
        return _coefficients(cell)
    return sxy / sxx, txy / txx


def forecast_replacement(
    true_cell: PackCell,
    temp_c: float,
    measured_years: float,
    guard: float = GUARD,
    assumed: PackCell = REFERENCE,
    learn_days: int = LEARN_DAYS,
) -> tuple[float, float, float]:
    """(nameplate, fitted, actual) years of write-back under just-enough.

    The pack really ages as ``true_cell``; the controller starts from
    ``assumed``. Nameplate is what ``assumed`` predicts with no measurement;
    fitted is the calendar re-run from the last measurement with the
    coefficients fitted to the first ``measured_years`` of learn cycles."""
    actual_walk = _walk(JUST_ENOUGH, temp_c, guard, true_cell, learn_days, HORIZON_YEARS)
    actual = actual_walk[-1]["years"]
    nameplate = _walk(JUST_ENOUGH, temp_c, guard, assumed, learn_days, HORIZON_YEARS)[-1]["years"]
    history = [w for w in actual_walk if w["years"] <= measured_years and w["write_back"]]
    fade, growth = fit_ageing(history, assumed)
    last = history[-1]
    rest = _walk(
        JUST_ENOUGH,
        temp_c,
        guard,
        assumed,
        learn_days,
        HORIZON_YEARS,
        fade=fade,
        growth=growth,
        start_tau_h=last["tau_h"],
    )
    return nameplate, last["years"] + rest[-1]["years"], actual


#: A pack that reaches the end of its rated life in two thirds of the time.
FAST_FADING = REFERENCE.model_copy(update=dict(id="fast-fading", tau_eol_h=1000.0))


# --- The served table ------------------------------------------------------


def _rows(cell: PackCell) -> list[PackLifeRow]:
    policies = [f"fixed-{v:.1f}" for v in FIXED_VOLTS] + [JUST_ENOUGH]
    return [pack_life(p, t, cell=cell) for t in PACK_TEMPS_C for p in policies]


def years_to_trace_aged(temp_c: float = REFERENCE_TEMP_C, cell: PackCell = REFERENCE) -> float:
    """When a pack held at full charge is down to the trace's aged figure."""
    f = fade_limit(cell.v_rated, PACK_NEW_J * PACK_AGED_FRACTION, cell)
    return f * cell.tau_eol_h / accel(temp_c, cell.v_rated, cell) / HOURS_PER_YEAR


def _forecasts() -> list[PackForecast]:
    out = []
    for fid, label, true_cell in (
        ("as-modelled", "A pack that ages as the model says", REFERENCE),
        ("fast-fading", "A pack that ages half again as fast", FAST_FADING),
    ):
        nameplate, fitted, actual = forecast_replacement(true_cell, REFERENCE_TEMP_C, 2.0)
        out.append(
            PackForecast(
                id=fid,
                label=label,
                pack_c=REFERENCE_TEMP_C,
                measured_years=2.0,
                nameplate_years=round(nameplate, 2),
                fitted_years=round(fitted, 2),
                actual_years=round(actual, 2),
            )
        )
    return out


def pack_life_response() -> PackLifeResponse:
    arm = arm_joules()
    rows = _rows(REFERENCE)
    at40 = {r.policy: r for r in rows if r.pack_c == REFERENCE_TEMP_C}
    full, enough = at40["fixed-2.7"], at40[JUST_ENOUGH]
    best = best_fixed_voltage(REFERENCE_TEMP_C)
    best_guarded = best_fixed_voltage(REFERENCE_TEMP_C, GUARD)
    new_full = usable_at(0.0, REFERENCE.v_rated)
    eol_fraction = usable_at(1.0, REFERENCE.v_rated) / new_full
    least_new = least_voltage(REFERENCE.c0_f, REFERENCE.esr0_mohm / 1000.0, arm * (1.0 + GUARD))
    guards = []
    for g in (0.0, 0.1, 0.2, 0.3):
        life = pack_life(JUST_ENOUGH, REFERENCE_TEMP_C, g)
        guards.append(
            PackGuardRow(
                guard=g,
                least_charge_new_v=round(
                    least_voltage(REFERENCE.c0_f, REFERENCE.esr0_mohm / 1000.0, arm * (1.0 + g)), 3
                ),
                years_of_write_back=life.years_of_write_back,
                beats_best_fixed=life.years_of_write_back >= best.years,
            )
        )
    tie = break_even_guard()
    aged_years = years_to_trace_aged()
    alt_rows = _rows(CHART)
    alt40 = {r.policy: r for r in alt_rows if r.pack_c == REFERENCE_TEMP_C}
    alt50 = {r.policy: r for r in alt_rows if r.pack_c == 50.0}

    def yrs(row: PackLifeRow) -> str:
        # The served two-decimal figure, never rounded a second time.
        return f"more than {row.years_of_write_back:.0f}" if row.beyond_horizon else f"{row.years_of_write_back:.2f}"

    standard = (
        f"The write trace has a new pack and an aged one and nothing between "
        f"them. This table puts a calendar there. A pack's usable energy "
        f"falls as its cells lose capacitance and gain resistance, and both "
        f"happen faster the hotter the pack sits and the higher the voltage "
        f"its cells are held at. Dell's guide says the pack is measured by a "
        f"learn cycle every 24 hours and then charged back to full. Taking "
        f"full as {REFERENCE.v_rated:.1f} V a cell, the reference pack at "
        f"{REFERENCE_TEMP_C:.0f} °C covers the save, with the trace's "
        f"margin, for {yrs(full)} years. As a what-if, a controller that "
        f"charged only as high as the save needs plus a {GUARD:.0%} guard "
        f"after each learn cycle would last {yrs(enough)} years. The learn "
        f"period is Dell's; every other constant behind those figures is an "
        f"estimate."
    )
    intro = L(
        standard=standard,
        novice=(
            f"The controller has a small energy store, a pack of two "
            f"supercapacitors, which are parts that hold electrical charge a "
            f"little like a battery does. If the power fails, the pack keeps "
            f"the controller running for the half minute it needs to copy "
            f"unsaved data to a flash chip. The pack wears out slowly. It "
            f"wears faster when it is hot, and faster when it is kept "
            f"charged to a high voltage. So the controller has a choice. It "
            f"can keep the pack full, {REFERENCE.v_rated:.1f} volts on each "
            f"part, which gives the most spare energy today and wears the "
            f"pack fastest. Or it could charge the pack only as far as the "
            f"copy needs, plus {GUARD:.0%} spare. Dell's guide says the "
            f"controller tests the pack once a day and then fills it back "
            f"up, which is the first choice. The second is a what-if this "
            f"page tries. In this model, with the pack at "
            f"{REFERENCE_TEMP_C:.0f} °C, the first choice keeps the fast "
            f"write mode for {yrs(full)} years and the second would keep it "
            f"for {yrs(enough)} years. The once-a-day test is from Dell's "
            f"guide. The other numbers are estimates made for this page: "
            f"the guide does not give the pack's size or its voltage."
        ),
        plain=(
            f"The write trace shows the energy pack new and aged, with no "
            f"dates. Here the pack gets a calendar. Its cells slowly lose "
            f"capacity and their internal resistance rises, so the energy "
            f"they can hand to a save shrinks. Heat speeds this up, and so "
            f"does holding the cells at a high voltage. Dell's guide says "
            f"the controller measures the pack every 24 hours and charges it "
            f"back to full. Kept at a full {REFERENCE.v_rated:.1f} V a "
            f"cell, the reference pack at {REFERENCE_TEMP_C:.0f} °C can "
            f"cover a save, with the trace's margin, for {yrs(full)} years. "
            f"If it were instead charged just high enough for the save plus "
            f"{GUARD:.0%} after each measurement, write-back would stay on "
            f"for {yrs(enough)} years. That second policy is a what-if. The "
            f"daily measurement is Dell's and the other inputs are estimates."
        ),
        technical=(
            f"Usable energy is integrated for a constant-power save through "
            f"a converter, with I²R loss in the stack and a cut-off at the "
            f"converter's minimum input. Ageing is equivalent hours at a "
            f"reference condition, doubling every "
            f"{REFERENCE.temp_doubling_c:.2f} °C and every "
            f"{REFERENCE.volt_doubling_v:.1f} V a cell, with capacitance "
            f"fading on the root of age and resistance rising linearly. At "
            f"{REFERENCE_TEMP_C:.0f} °C a fixed {REFERENCE.v_rated:.1f} V "
            f"holds the arm line for {yrs(full)} years; the least voltage "
            f"that covers the line plus {GUARD:.0%}, recomputed at each "
            f"24-hour learn cycle, would hold it for {yrs(enough)} years. "
            f"Dell's guide gives the 24-hour cycle and a recharge to full "
            f"capacity, so the second policy is a what-if; all other "
            f"constants are estimates."
        ),
        expert=(
            f"Constant-power discharge through a {REFERENCE.efficiency:.0%} "
            f"converter to a {REFERENCE.v_min_stack:.0f} V cut-off; AF "
            f"doubles per {REFERENCE.temp_doubling_c:.2f} °C and per "
            f"{REFERENCE.volt_doubling_v:.1f} V a cell; C fades as √τ, ESR "
            f"grows as τ. At {REFERENCE_TEMP_C:.0f} °C: fixed "
            f"{REFERENCE.v_rated:.1f} V, {yrs(full)} years; least-voltage "
            f"with {GUARD:.0%} guard and 24 h learn (Dell's period), "
            f"{yrs(enough)} years as a what-if; Dell's guide describes "
            f"recharge to full. Other constants estimated."
        ),
    )
    notes = [
        (
            "What Dell's guide says about the pack: the learn cycle runs "
            "after every cold boot and every 24 hours, typically takes 5 to "
            "10 minutes, discharges the pack to gauge it and then charges it "
            "back up to full capacity, and write-back stays on throughout. "
            "A learn cycle that finds the pack under its threshold puts "
            "virtual drives in write-through, and the stated action is to "
            "replace the pack. The guide gives no capacity, cell count, "
            "charge voltage or save time. So the fixed full-charge row is "
            "the nearest to what Dell describes, on the assumption that "
            f"full means the cell's rated {REFERENCE.v_rated:.1f} V, and "
            "the just-enough column is a what-if."
        ),
        (
            f"Checked against the trace: the model's new pack at full charge "
            f"delivers {new_full:.0f} J where the trace says "
            f"{PACK_NEW_J:.0f} J, and {eol_fraction:.0%} of that at the end "
            f"of the cell's rated life where the trace's aged pack is "
            f"{PACK_AGED_FRACTION:.0%}. A pack held at full charge at "
            f"{REFERENCE_TEMP_C:.0f} °C is down to the trace's aged "
            f"{PACK_NEW_J * PACK_AGED_FRACTION:.0f} J after about "
            f"{round(aged_years, 2):.2f} years."
        ),
        (
            f"The best fixed voltage at {REFERENCE_TEMP_C:.0f} °C is "
            f"{best.charge_v_per_cell:.2f} V a cell, {best.years:.2f} years: "
            f"lower starts too close to the line and higher ages too fast. "
            f"That comparison lets the fixed voltage run down to the arm "
            f"line itself. Held to the same {GUARD:.0%} guard as the "
            f"just-enough policy, the best fixed voltage is "
            f"{best_guarded.charge_v_per_cell:.2f} V and lasts "
            f"{best_guarded.years:.2f} years."
        ),
        (
            f"The gain depends on the guard. With a guard above about "
            f"{tie:.0%} the just-enough policy lasts no longer than the best "
            f"fixed voltage with none, so a learn cycle that measures "
            f"capacitance and resistance poorly gives the gain back."
        ),
        (
            f"The gain depends even more on how strongly voltage ages the "
            f"cell, which is an estimate here (double the pace per "
            f"{REFERENCE.volt_doubling_v:.1f} V). On the ageing figures read "
            f"from one cell maker's chart (double per "
            f"{CHART.volt_doubling_v:.2f} V, and a much longer life at "
            f"rated voltage) the same pack at {REFERENCE_TEMP_C:.0f} °C "
            f"lasts {yrs(alt40['fixed-2.7'])} years at full charge and "
            f"{yrs(alt40[JUST_ENOUGH])} years on just enough, and at 50 °C "
            f"{yrs(alt50['fixed-2.7'])} against {yrs(alt50[JUST_ENOUGH])}. "
            f"On that chart the pack is not what limits the server at "
            f"{REFERENCE_TEMP_C:.0f} °C under either policy."
        ),
        (
            "Not modelled: a save in a cold server (resistance is higher "
            "when cold), error in the learn cycle's measurement, the "
            "discharge the daily learn cycle itself makes while write-back "
            "stays on, and cells in one stack ageing unequally. The guard "
            "stands in for all four."
        ),
    ]
    return PackLifeResponse(
        title="When the pack stops covering the save",
        intro=intro,
        basis=(
            "Illustrative. Dell's guide gives the learn cycle's 24-hour "
            "period and no capacity, cell count, charge voltage or save "
            "time for the H975i's energy pack. The reference pack is an "
            "estimate fitted to the "
            "write trace's own figures; the alternative ageing figures are "
            "read by eye from a KYOCERA AVX datasheet chart for a different "
            "cell. Read the table as the shape of the trade, not as a "
            "service interval."
        ),
        arm_j=round(arm, 1),
        guard=GUARD,
        learn_days=LEARN_DAYS,
        horizon_years=HORIZON_YEARS,
        policy_basis=POLICY_BASIS,
        cell=REFERENCE,
        usable_new=[
            PackUsableRow(
                charge_v_per_cell=v,
                usable_j=round(usable_at(0.0, v), 1),
                ideal_j=round(ideal_joules(REFERENCE.c0_f, v), 1),
                write_back=usable_at(0.0, v) >= arm,
            )
            for v in (2.7, 2.5, 2.3, 2.1)
        ],
        least_charge_new_v=round(least_new, 3),
        rows=rows,
        best_fixed=best,
        best_fixed_same_guard=best_guarded,
        guard_rows=guards,
        break_even_guard=round(tie, 3),
        trajectory=pack_trajectory(JUST_ENOUGH, REFERENCE_TEMP_C),
        twin_check=PackTwinCheck(
            trace_new_j=PACK_NEW_J,
            model_new_j=round(new_full, 1),
            trace_aged_fraction=PACK_AGED_FRACTION,
            model_eol_fraction=round(eol_fraction, 3),
            trace_aged_j=round(PACK_NEW_J * PACK_AGED_FRACTION, 1),
            pack_c=REFERENCE_TEMP_C,
            years_to_trace_aged=round(aged_years, 2),
        ),
        forecasts=_forecasts(),
        alternative=PackCalibration(
            cell=CHART,
            rows=alt_rows,
            note=(
                "The same two-cell pack with its ageing constants read by "
                "eye from KYOCERA AVX's SCC series lifetime chart instead "
                "of estimated. It is a different maker's cell, and the "
                "chart's lifetime is taken here to mean capacitance down "
                "30% and resistance doubled."
            ),
        ),
        notes=notes,
    )


PACK_LIFE = pack_life_response()
