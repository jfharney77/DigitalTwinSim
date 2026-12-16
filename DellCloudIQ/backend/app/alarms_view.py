"""The false-alarm page as it reads (TI-049): the numbers from ``alarms.py``
with their prose. Pure; ``main.py`` resolves the level."""

from __future__ import annotations

from functools import lru_cache

from . import alarms as al
from .leveling import L
from .models import (
    AlarmCycle,
    AlarmMarks,
    AlarmPersistRow,
    AlarmRequest,
    AlarmResponse,
    AlarmRhoRow,
    AlarmSigmaRow,
    SourceLink,
)

HEADING = "What a plain threshold would flag"

SOURCE = SourceLink(
    label=(
        "Dell EMC CloudIQ: a detailed review (H15691.4, 2019, storage systems), "
        "read from a third-party mirror"
    ),
    url="https://vepimg.b8cdn.com/uploads/vjfnew/743/content/docs/1588809544h15691-emc-cloudiq-overview.pdf",
)

INTRO = L(
    novice=(
        "A simple monitoring rule draws a band around what is normal and raises "
        "a flag when a reading falls outside it. Even a perfectly healthy "
        "machine produces a few readings far from normal, purely by chance. "
        "Watch enough machines, enough measurements and enough moments in the "
        "day, and those few become thousands. This page counts them, and shows "
        "what each way of cutting them costs in waiting time."
    ),
    standard=(
        "A plain threshold flags a sample outside mean plus or minus k standard "
        "deviations. On healthy data that happens at a fixed small rate, which "
        "a fleet multiplies into a large count. Persistence and a wider band cut "
        "the count and delay the detection of a real change."
    ),
    expert=(
        "Per-sample two-sided Gaussian exceedance, m-of-m persistence, AR(1) "
        "noise: false-alarm rate against detection delay."
    ),
)

COUNT_NOTE = L(
    novice=(
        "A flag is a reading the rule would report: it is outside the band, and "
        "so were the required number of readings before it. An alarm is counted "
        "once, on the first flag of an unbroken run. When readings drift slowly, "
        "one alarm can hold many flags."
    ),
    standard=(
        "A flag is a sample that completes a run of the required length outside "
        "the band. An alarm is a new run reaching that length, so it counts "
        "episodes, not samples."
    ),
    expert="Flags: P(run >= p) per sample. Alarms: P_p - P_(p+1).",
)

PERSIST_NOTE = L(
    novice=(
        "Asking for several readings in a row removes nearly all the chance "
        "flags, because chance rarely strikes three times running. The price is "
        "waiting. A very large jump is caught ten minutes later than before. A "
        "modest one, which falls outside the band only now and then, can wait "
        "many hours for three in a row."
    ),
    standard=(
        "Persistence multiplies small probabilities together, so the count "
        "collapses. A change far outside the band waits the extra samples and no "
        "more; a change smaller than the band waits far longer, because its "
        "samples are only sometimes outside."
    ),
    expert=(
        "Delay is the mean waiting time for p consecutive exceedances: about p "
        "samples for shifts well beyond k, near r^-p for shifts inside the band."
    ),
)

RHO_NOTE = L(
    novice=(
        "Real readings five minutes apart resemble each other: if one is high, "
        "the next is likely to be high too. The setting called rho says how "
        "strongly, from 0 (not at all) towards 1. The more they resemble each "
        "other, the less it proves to see three high readings in a row, so "
        "waiting for persistence removes fewer of the false flags."
    ),
    standard=(
        "With successive samples correlated (AR(1), coefficient rho), a chance "
        "excursion tends to last, so requiring several in a row removes much "
        "less of it. The single-sample count does not change with rho."
    ),
    expert=(
        "Marginals are unchanged, so the p = 1 flag rate is invariant in rho; "
        "run probabilities rise with it. Gauss-Legendre integration of the "
        "AR(1) kernel over the exceedance region."
    ),
)

CYCLE_NOTE = L(
    novice=(
        "Many systems are busy in the afternoon and quiet at night. A band drawn "
        "flat across the day, and as narrow as the moment-to-moment wobble, then "
        "flags the busy hours and the quiet ones every single day. Widening that "
        "flat band to fit the whole swing stops those flags, but then a real "
        "problem can hide inside it. A band that follows the daily pattern "
        "avoids both."
    ),
    standard=(
        "On a load with a daily swing, a flat band as narrow as the noise flags "
        "the 15:00 peak and the 03:00 trough every day. Fitting its width to the "
        "whole day hides those flags and widens the band a real change must "
        "leave. A baseline that follows the cycle returns the noise-only count."
    ),
    expert=(
        "Sinusoidal mean, flat centre. Band from noise sigma: cyclic "
        "exceedance. Band from total sigma sqrt(1 + A^2/2): loss of power."
    ),
)

DELAY_NOTE = L(
    novice=(
        "The waiting times are averages, counted from the first reading after "
        "the change, and they assume the daily pattern is already allowed for. "
        "A single odd reading that goes away again is a different thing: a rule "
        "that wants several in a row will almost always miss it."
    ),
    standard=(
        "Delays are mean times from the first changed sample, for a change that "
        "stays, measured from a baseline that already follows any daily cycle. "
        "A spike lasting one sample is nearly always missed once persistence is "
        "above 1."
    ),
    expert=(
        "Mean first passage from a stationary start with no run in progress; "
        "one-sample capture computed for independent samples only."
    ),
)

HONESTY = L(
    novice=(
        "This is a textbook rule, worked on made-up readings that follow a tidy "
        "bell curve. Dell does not publish how its own detector decides, and "
        "nothing here says Dell AIOps raises this many alarms. Real measurements "
        "produce extreme values more often than a bell curve does, so a plain "
        "threshold on real data would do worse than this."
    ),
    standard=(
        "A textbook detector on Gaussian data, which is the optimistic case: "
        "real metrics are heavy-tailed, which raises the count. Dell does not "
        "publish its detector, and these numbers do not describe it. Fleet size, "
        "rho and the change sizes are your estimates."
    ),
    expert=(
        "Gaussian marginals, so a lower bound in spirit for heavy-tailed "
        "metrics. Not Dell AIOps' algorithm; fleet and rho are reader estimates."
    ),
)

DELL_NOTE = L(
    novice=(
        "What Dell has written, in a 2019 paper about storage systems: CloudIQ "
        "\"compares current performance metrics with historical values\" and "
        "flags them when they leave their historical ranges, and its charts "
        "carry \"an overlay of historic seasonality\", meaning the usual pattern "
        "for the time of day. That paper does not say how wide the range is or "
        "whether a reading must stay outside it."
    ),
    standard=(
        "Dell's 2019 CloudIQ paper for storage says it \"compares current "
        "performance metrics with historical values to determine when the "
        "current metrics deviate outside of historical ranges\", and that charts "
        "carry \"an overlay of historic seasonality\". It gives no band width "
        "and no persistence rule."
    ),
    expert=(
        "H15691.4 (2019): deviation from historical ranges, with \"historic "
        "seasonality\" overlaid. No width or persistence stated."
    ),
)

PERSIST_ROWS = (1, 2, 3, 6, 12)
SIGMA_ROWS = (2.0, 2.5, 3.0, 3.5, 4.0)
RHO_ROWS = (0.0, 0.4, 0.8)


def _sig(value: float) -> float:
    """Six significant figures: the counts run from millions to 1e-25."""
    return float(f"{value:.6g}")


@lru_cache(maxsize=32)
def _response(
    systems: int,
    metrics: int,
    k: float,
    persist: int,
    rho: float,
    cycle: float,
    shift: float,
    spike: float,
) -> AlarmResponse:
    per_day = systems * metrics * al.SAMPLES_PER_DAY
    chosen = al.rates(k, persist, rho)

    persist_rows = []
    for p in sorted({*PERSIST_ROWS, persist}):
        r = al.rates(k, p, rho)
        persist_rows.append(
            AlarmPersistRow(
                persist=p,
                flags_per_day=_sig(r.flagged * per_day),
                alarms_per_day=_sig(r.opened * per_day),
                shift_delay_minutes=_sig(al.delay_minutes(shift, k, p, rho)),
                spike_delay_minutes=_sig(al.delay_minutes(spike, k, p, rho)),
                one_sample_spike_caught=(
                    _sig(al.one_sample_catch(spike, k, p)) if rho == 0.0 else None
                ),
            )
        )
    sigma_rows = [
        AlarmSigmaRow(
            sigma=s,
            flags_per_day=_sig(al.rates(s, persist, rho).flagged * per_day),
            shift_delay_minutes=_sig(al.delay_minutes(shift, s, persist, rho)),
        )
        for s in sorted({*SIGMA_ROWS, k})
    ]
    rho_rows = [
        AlarmRhoRow(
            rho=r,
            flags_per_day_single=_sig(al.rates(k, 1, r).flagged * per_day),
            flags_per_day=_sig(al.rates(k, persist, r).flagged * per_day),
        )
        for r in sorted({*RHO_ROWS, rho})
    ]

    cycle_case = None
    if cycle > 0.0:
        # A flat band fitted on the whole day has the swing inside its sigma.
        fitted = k * (1.0 + cycle * cycle / 2.0) ** 0.5
        cycle_case = AlarmCycle(
            flat_flags_per_day=_sig(al.flat_baseline_flag_rate(k, persist, rho, cycle) * per_day),
            seasonal_flags_per_day=_sig(chosen.flagged * per_day),
            fitted_half_width=_sig(fitted),
            fitted_flat_flags_per_day=_sig(
                al.flat_baseline_flag_rate(fitted, persist, rho, cycle) * per_day
            ),
        )

    series = al.drawn_series(rho, cycle, shift, spike)
    flat = al.marks([s.value for s in series], k, persist)
    seasonal = al.marks([s.value - s.load for s in series], k, persist)
    return AlarmResponse(
        systems=systems,
        metrics=metrics,
        sigma=k,
        persist=persist,
        rho=rho,
        cycle=cycle,
        shift=shift,
        spike=spike,
        interval_seconds=al.INTERVAL_SECONDS,
        samples_per_day=per_day,
        tail_probability=_sig(al.outside_probability(k)),
        flags_per_day=_sig(chosen.flagged * per_day),
        alarms_per_day=_sig(chosen.opened * per_day),
        persist_rows=persist_rows,
        sigma_rows=sigma_rows,
        rho_rows=rho_rows,
        cycle_case=cycle_case,
        series=[round(s.value, 3) for s in series],
        load=[round(s.load, 3) for s in series],
        spike_slot=al.SPIKE_SLOT,
        shift_slot=al.SHIFT_SLOT,
        flat_marks=AlarmMarks(outside=flat[0], flagged=flat[1]),
        seasonal_marks=AlarmMarks(outside=seasonal[0], flagged=seasonal[1]),
        heading=HEADING,
        intro=INTRO,
        count_note=COUNT_NOTE,
        persist_note=PERSIST_NOTE,
        rho_note=RHO_NOTE,
        cycle_note=CYCLE_NOTE,
        delay_note=DELAY_NOTE,
        honesty=HONESTY,
        dell_note=DELL_NOTE,
        source=SOURCE,
    )


def alarm_response(request: AlarmRequest) -> AlarmResponse:
    """The page for one fleet and rule. Inputs are rounded to the steps the
    controls offer, so near-equal requests share one computation."""
    return _response(
        request.systems,
        request.metrics,
        round(request.sigma, 1),
        request.persist,
        round(request.rho, 2),
        round(request.cycle, 1),
        round(request.shift, 1),
        round(request.spike, 1),
    )
