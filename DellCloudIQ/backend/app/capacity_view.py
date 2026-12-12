"""The capacity forecast as the page reads it (DCI-183): the numbers from
``capacity.py`` with their prose. Pure; ``main.py`` resolves the level."""

from __future__ import annotations

from functools import lru_cache

from . import capacity as cap
from .leveling import L
from .models import (
    CapacityDay,
    CapacityForecast,
    CapacityOneDay,
    CapacityResponse,
    CapacityRule,
)

#: Simulated arrays behind the run-out rates.
PATHS = {"capacity-forecast": 600, "growth-step": 400}

TITLES = {"capacity-forecast": "Steady growth", "growth-step": "A new workload"}

INTROS = {
    "capacity-forecast": L(
        novice=(
            "An array is filling up, a little differently each day. New disks take "
            "weeks to arrive, so the question is when to order them. A forecast "
            "gives a spread of possible dates, partly because days are uneven and "
            "partly because the growth rate itself is only estimated from the "
            "recent past. Order when the chance of filling up before delivery "
            "reaches the limit you choose."
        ),
        standard=(
            "Used capacity grows by an uneven amount each day, and new capacity "
            "takes a lead time to arrive. The forecast carries both the daily "
            "noise and the error in the estimated growth rate, and orders when "
            "the chance of filling within the lead time reaches alpha."
        ),
        expert=(
            "Drifted Brownian motion, first passage to the headroom, drift "
            "integrated over its sampling error. Order when P(T <= L) >= alpha."
        ),
    ),
    "growth-step": L(
        novice=(
            "Here a new workload arrives on day 200 and the array starts filling "
            "three times faster. An estimate made from the last 90 days is slow to "
            "notice, because most of those days are old ones. A second check "
            "watches for a run of unusually large days, and when it sees one it "
            "throws the old days away and estimates again."
        ),
        standard=(
            "Growth triples on day 200. A 90-day window dilutes the new rate with "
            "the old one; a CUSUM on the daily growth raises an alarm and restarts "
            "the window, so the order goes out sooner."
        ),
        expert=(
            "Drift steps 0.5 to 1.5 TB/day at day 200. One-sided CUSUM, k = 1/3, "
            "h = 5, restarts the estimation window on alarm."
        ),
    ),
}

ALPHA_NOTE = L(
    novice=(
        "Alpha is the risk you accept at the moment of ordering. In these "
        "simulations the share of orders that actually arrive late comes out "
        "lower than alpha, about half of it at 5% and 10%, so read it as a "
        "cautious setting and take the late share from the table."
    ),
    standard=(
        "Alpha is the predictive probability that triggers the order. It is not "
        "the run-out rate: in these simulations arrays run out less often than "
        "alpha (about half as often at 0.05 and 0.10), so read the rate from the "
        "table."
    ),
    expert=(
        "First crossing of alpha is a stopping time selected partly on high "
        "drift estimates, so realised run-out sits below alpha."
    ),
)

STEP_ALPHA_NOTE = L(
    novice=(
        "Alpha does not limit how often an order arrives late here. The forecast "
        "assumes growth stays as it was, and it did not. Until the change is "
        "noticed the chance it reports is far too low, so read the late share "
        "from the table."
    ),
    standard=(
        "Alpha gives no protection against a step in growth: the predictive law "
        "assumes a constant slope, so until the step is seen it understates the "
        "risk, and arrays run out far more often than alpha."
    ),
    expert=(
        "Model misspecified across the step; realised run-out is unrelated to alpha."
    ),
)

CUSUM_NOTE = L(
    novice=(
        "The change detector adds up how far each day's growth is above what was "
        "usual, and raises an alarm when the total gets large. It is sometimes "
        "fooled: with perfect knowledge of what is usual it would still raise a "
        "false alarm about once in 250 days, and about 7 in 10 of the steadily "
        "growing arrays here get at least one before they fill. After an alarm "
        "the forecast starts again from 19 days, so it is less sure for a while."
    ),
    standard=(
        "CUSUM with k = 1/3 and h = 5 standard deviations. It detects a step of "
        "1 TB/day in about 14 days, and false alarms arrive about once in 250 "
        "days even with a known baseline; 73% of the steady arrays see at least "
        "one before filling. An alarm restarts the window from the last 19 days."
    ),
    expert=(
        "Siegmund ARL: about 14 days at a 1 TB/day step, about 250 days between "
        "false alarms (73% of steady arrays see one). Restart length 19."
    ),
)

HONESTY = L(
    novice=(
        "Every number here (the growth rate, how uneven it is, the size of the "
        "array and the delivery time) is made up to illustrate the idea. This is "
        "the twin's model of the problem. Dell does not publish how Dell AIOps "
        "computes its capacity forecast, and this is not a description of it."
    ),
    standard=(
        "Mu, sigma, C and L are illustrative. This is the twin's model of the "
        "trade, not a description of how Dell AIOps computes its forecast."
    ),
    expert=(
        "Illustrative mu, sigma, C, L; i.i.d. daily increments. Not Dell AIOps' "
        "algorithm."
    ),
)


def _r(value: float | None, places: int = 1) -> float | None:
    return None if value is None else round(value, places)


def _rules(alpha: float) -> list[tuple[str, str, cap.Rule]]:
    pct = f"{alpha * 100:g}%"
    return [
        ("predictive-restart", f"Order at {pct} risk, with the change detector",
         cap.Rule("predictive", alpha, restart_on_alarm=True)),
        ("predictive", f"Order at {pct} risk", cap.Rule("predictive", alpha)),
        ("plain", "Order when days to full reaches the lead time", cap.Rule("plain")),
        ("plain-double", "Order when days to full reaches twice the lead time",
         cap.Rule("plain", multiple=2)),
    ]


@lru_cache(maxsize=32)
def _simulated(rule: cap.Rule, lead: int, series: str) -> cap.PolicyResult:
    return cap.simulate_policy(rule, lead, paths=PATHS[series], step=series == "growth-step")


@lru_cache(maxsize=16)
def capacity_response(
    series: str = "capacity-forecast",
    lead_days: int = cap.LEAD_DAYS,
    alpha: float = cap.ALPHA,
) -> CapacityResponse:
    step = series == "growth-step"
    days, alarm = cap.example_days(step)
    path = cap.example_path(step)
    rules = [
        (rid, label, rule, cap.order_day(path, rule, lead_days))
        for rid, label, rule in _rules(alpha)
    ]
    ordered = rules[0][3]  # the twin's own rule: predictive with the detector
    at = ordered if ordered is not None else len(days) - 1
    observed = cap.example_series(step, at)
    f = cap.forecast(observed, lead_days, alpha)
    headroom = observed.capacity_tb - observed.used_tb[-1]
    return CapacityResponse(
        series=series,
        title=TITLES[series],
        intro=INTROS[series],
        lead_days=lead_days,
        alpha=alpha,
        capacity_tb=cap.CAPACITY_TB,
        mu=cap.MU,
        sigma=cap.SIGMA,
        mu_after=cap.MU_AFTER if step else None,
        step_day=cap.STEP_DAY if step else None,
        history_days=path.history,
        fill_day=path.fill_day,
        alarm_day=alarm,
        order_day=ordered,
        days=[
            CapacityDay(day=d.day, used_tb=round(d.used_tb, 2), p10=_r(d.p10), p50=_r(d.p50), p90=_r(d.p90))
            for d in days
        ],
        forecast=CapacityForecast(
            day=at,
            headroom_tb=round(headroom, 1),
            mu_hat=round(f.mu_hat, 3),
            sigma_hat=round(f.sigma_hat, 3),
            window_days=f.window_days,
            days_to_full_median=_r(f.days_to_full_median),
            days_to_full_p10=_r(f.days_to_full_p10),
            days_to_full_p90=_r(f.days_to_full_p90),
            plain_days_to_full=_r(headroom / f.mu_hat) if f.mu_hat > 0 else None,
            p_full_within_lead=round(f.p_full_within_lead, 4),
            order_now=f.order_now,
            # The series starts with the history, so shift back to page days.
            regime_change_day=(
                None if f.regime_change_day is None else f.regime_change_day - path.history
            ),
        ),
        rules=[
            CapacityRule(
                id=rid,
                label=label,
                order_day=day,
                run_out=round(result.run_out, 4),
                median_spare_days=result.median_spare_days,
                median_order_day=result.median_order_day,
            )
            for rid, label, rule, day in rules
            for result in [_simulated(rule, lead_days, series)]
        ],
        paths=PATHS[series],
        one_day=[
            CapacityOneDay(headroom_tb=d, plain_days=row[0], known=round(row[1], 4),
                           n365=round(row[2], 4), n90=round(row[3], 4), n30=round(row[4], 4))
            for d in (20.0, 35.0, 50.0, 75.0)
            for row in [cap.one_day_row(d, lead_days)]
        ],
        alpha_note=STEP_ALPHA_NOTE if step else ALPHA_NOTE,
        cusum_note=CUSUM_NOTE,
        honesty=HONESTY,
    )
