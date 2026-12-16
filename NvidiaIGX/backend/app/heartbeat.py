"""Sizing the heartbeat window from both sides (DCI-149). Pure.

The stop ledger (``engine.STOP_LEDGER``) opens with a heartbeat window of 3
beats of 10 ms, both illustrative. A shorter window stops the machine sooner;
it also trips more often on a healthy application that is merely late. This
module prices both costs and picks the window.

* **Distance.** In the style of ISO 13855, ``S = K * T + C``: with
  ``K = 2,000 mm/s`` for a hand approaching, every millisecond of stop
  latency is 2 mm more distance between a person and the hazard. The
  standard was not read (it is sold, not published), so ``K`` is labelled an
  estimate here and in the README; applying a protective-device formula to a
  software watchdog is an analogy, and the twin teaches the trade, not a
  certified distance.
  ``T`` runs to standstill, not to torque removal: the stop ledger plus the
  machine's mechanical stage (``stopping_ms``, from ``app/motion.py``). That
  stage does not move with the window, so it shifts every distance equally
  and never changes which window the planner picks.
* **False stops**, under two models of lateness:

  - *independent misses*: each beat is late with probability ``q``. The
    window trips when ``n`` beats in a row are late:
    ``(1000 / P) * seconds_per_year * (1 - q) * q**n`` a year;
  - *pauses*: the application stalls (a garbage collection, a page-fault
    storm, a driver stall) at rate ``rho`` a second, with a duration tail
    ``P(X > W)``: ``rho * seconds_per_year * P(X > W)`` a year. The tail is an
    exponential mean or an empirical histogram of measured lateness.

* **The choice.** :func:`plan` searches periods and beat counts for the
  smallest worst-case window that keeps false stops at or below a target,
  and reports the runner-up with a longer period (fewer beats a second).

The two models give opposite advice. With independent misses, a shorter
period and one more beat shorten the window. With pauses the window is set in
time by the pause tail and the period only buys resolution. Every lateness
figure (``q``, the pause rate and mean) is an estimate; NVIDIA publishes none.

No FastAPI, no IO, no clock, no randomness.
"""

from __future__ import annotations

import math

from .engine import (
    HEARTBEAT_PERIOD_MS,
    HEARTBEATS_IN_WINDOW,
    STOP_LATENCY_MS,
    STOP_LEDGER,
)
from .leveling import L
from .models import HeartbeatEval, HeartbeatPlanRow, HeartbeatResponse, LedgerLine
from .motion import DEFAULT_MACHINE, motion

#: Seconds in a year (365 days), as the spec's formula rounds it: 3.15e7.
SECONDS_PER_YEAR = 31_536_000
#: Approach speed for a hand, mm/s, in the style of ISO 13855. Estimate: the
#: standard was not read.
K_MM_PER_S = 2_000
#: Periods the planner searches, ms.
PERIODS_MS = (2, 5, 10, 20)
#: The most beats the planner will put in a window.
MAX_BEATS = 64
#: Default target: one false stop a year.
TARGET_PER_YEAR = 1.0

INDEPENDENT = "independent"
PAUSES = "pauses"
EMPIRICAL = "empirical"
MODELS = (INDEPENDENT, PAUSES, EMPIRICAL)

#: Defaults for the panel. Estimates.
DEFAULT_Q = 1e-3
DEFAULT_PAUSE_RATE = 1.0
DEFAULT_PAUSE_MEAN_MS = 2.0
#: The default machine's time from torque removal to standstill. Estimate.
DEFAULT_STOPPING_MS = motion(DEFAULT_MACHINE, STOP_LATENCY_MS).stopping_ms


def window_ms(period_ms: float, beats: int) -> float:
    return period_ms * beats


def detect_ms(period_ms: float, beats: int) -> tuple[float, float]:
    """Time from the hang to the trip, ``(best, worst)``: a hang just before
    a beat was due waits one period less than a hang just after one."""
    return (beats - 1) * period_ms, beats * period_ms


def stop_latency_ms(window: float, ledger: list[LedgerLine] = STOP_LEDGER) -> float:
    """The stop ledger with its window line replaced by ``window``."""
    return window + sum(line.ms for line in ledger if line.id != "window")


def safety_distance_mm(stop_ms: float, k_mm_s: float = K_MM_PER_S, c_mm: float = 0.0) -> float:
    """``S = K * T + C``, with T in milliseconds."""
    return k_mm_s * stop_ms / 1000 + c_mm


def false_stops_indep(period_ms: float, beats: int, q: float) -> float:
    """False stops a year when each beat is late with probability ``q``."""
    return (1000 / period_ms) * SECONDS_PER_YEAR * (1 - q) * q**beats


def exp_tail(mean_ms: float):
    return lambda w: math.exp(-w / mean_ms)


def empirical_tail(histogram: list[tuple[float, int]]):
    """``P(X > w)`` from ``(ms_late, count)`` bins: the share of observed
    pauses longer than ``w``."""
    total = sum(c for _, c in histogram)
    if total <= 0:
        raise ValueError("the histogram has no observations")
    return lambda w: sum(c for ms, c in histogram if ms > w) / total


def false_stops_pauses(window: float, rate_per_s: float, tail) -> float:
    """False stops a year when pauses arrive at ``rate_per_s`` with tail
    ``tail(w) = P(X > w)``."""
    return rate_per_s * SECONDS_PER_YEAR * tail(window)


def false_stops(model: str, period_ms: float, beats: int, *, q: float, rate: float, tail) -> float:
    if model == INDEPENDENT:
        return false_stops_indep(period_ms, beats, q)
    return false_stops_pauses(window_ms(period_ms, beats), rate, tail)


def pause_window_needed(rate_per_s: float, mean_ms: float, target: float = TARGET_PER_YEAR) -> float:
    """The window an exponential pause tail needs: ``mean * ln(rate * year / target)``."""
    return mean_ms * math.log(rate_per_s * SECONDS_PER_YEAR / target)


def evaluate(
    model: str, period_ms: float, beats: int, *, q: float, rate: float, tail,
    label: str = "", stopping_ms: float = DEFAULT_STOPPING_MS,
) -> HeartbeatEval:
    w = window_ms(period_ms, beats)
    stop = stop_latency_ms(w)
    best, worst = detect_ms(period_ms, beats)
    return HeartbeatEval(
        label=label,
        model=model,
        period_ms=period_ms,
        beats=beats,
        window_ms=w,
        detect_best_ms=best,
        detect_worst_ms=worst,
        stop_latency_ms=stop,
        standstill_ms=stop + stopping_ms,
        distance_mm=safety_distance_mm(stop + stopping_ms),
        false_stops_per_year=false_stops(model, period_ms, beats, q=q, rate=rate, tail=tail),
        beats_per_second=1000 / period_ms,
    )


def smallest_beats(model: str, period_ms: float, target: float, *, q: float, rate: float, tail) -> int | None:
    """The fewest beats at this period that meet ``target``, or None."""
    for n in range(1, MAX_BEATS + 1):
        if false_stops(model, period_ms, n, q=q, rate=rate, tail=tail) <= target:
            return n
    return None


def plan(
    model: str,
    target: float = TARGET_PER_YEAR,
    periods: tuple[float, ...] = PERIODS_MS,
    *,
    q: float = DEFAULT_Q,
    rate: float = DEFAULT_PAUSE_RATE,
    tail=None,
    stopping_ms: float = DEFAULT_STOPPING_MS,
) -> list[HeartbeatEval]:
    """Every period's smallest passing setting, best (smallest worst-case
    window, then longer period) first."""
    tail = tail or exp_tail(DEFAULT_PAUSE_MEAN_MS)
    found = []
    for p in periods:
        n = smallest_beats(model, p, target, q=q, rate=rate, tail=tail)
        if n is not None:
            found.append(evaluate(
                model, p, n, q=q, rate=rate, tail=tail, stopping_ms=stopping_ms,
            ))
    return sorted(found, key=lambda e: (e.window_ms, -e.period_ms))


def planned_ledger(window: float) -> list[LedgerLine]:
    """The stop ledger with the planner's window. Lines keep their ids."""
    return [
        line.model_copy(update={"ms": round(window)}) if line.id == "window" else line
        for line in STOP_LEDGER
    ]


def cumulative_stop_ms(ledger: list[LedgerLine]) -> list[float]:
    """``stopLatencyMs`` at the trace's three stop steps: the window run out,
    the output asserted, torque removed (the engine's cumulative meaning)."""
    ms = {line.id: line.ms for line in ledger}
    detect = ms["window"]
    output = detect + ms["decide"] + ms["output"]
    return [detect, output, output + ms["actuate"]]


def table(stopping_ms: float = DEFAULT_STOPPING_MS) -> list[HeartbeatPlanRow]:
    """The spec's comparison, recomputed. Each row is the planner's pick
    under the row's inputs; ``periods`` says what it was allowed to search."""
    rows: list[HeartbeatPlanRow] = []

    def row(label: str, model: str, periods: tuple[float, ...], **kw) -> None:
        picks = plan(model, periods=periods, stopping_ms=stopping_ms, **kw)
        rows.append(HeartbeatPlanRow(label=label, periods_ms=list(periods), pick=picks[0]))

    today = evaluate(
        INDEPENDENT, HEARTBEAT_PERIOD_MS, HEARTBEATS_IN_WINDOW,
        q=DEFAULT_Q, rate=DEFAULT_PAUSE_RATE, tail=exp_tail(DEFAULT_PAUSE_MEAN_MS),
        label="Today's ledger (10 ms x 3), independent misses at q = 0.001",
        stopping_ms=stopping_ms,
    )
    rows.append(HeartbeatPlanRow(label=today.label, periods_ms=[HEARTBEAT_PERIOD_MS], pick=today))
    row("Independent, q = 0.001", INDEPENDENT, PERIODS_MS, q=1e-3)
    row("Independent, q = 0.001, periods of 5 ms and up", INDEPENDENT, (5, 10, 20), q=1e-3)
    row("Independent, q = 0.001, period kept at 10 ms", INDEPENDENT, (10,), q=1e-3)
    row("Independent, q = 0.0001", INDEPENDENT, PERIODS_MS, q=1e-4)
    row("Independent, q = 0.0001, periods of 5 ms and up", INDEPENDENT, (5, 10, 20), q=1e-4)
    row("Pauses once a second, mean 2 ms", PAUSES, PERIODS_MS, rate=1.0, tail=exp_tail(2.0))
    row("Pauses once a second, mean 3 ms", PAUSES, PERIODS_MS, rate=1.0, tail=exp_tail(3.0))
    return rows


# --- The panel's answer ---------------------------------------------------------

#: An example of measured lateness, for the empirical model: milliseconds a
#: heartbeat was late and how often, over one hour. Illustrative; replace it
#: with a histogram measured on the real application.
EXAMPLE_HISTOGRAM: list[tuple[float, int]] = [
    (1, 2_400), (2, 800), (5, 300), (10, 60), (20, 8), (40, 1),
]
EXAMPLE_HOURS = 1.0
WINDOW_MODES = ("fixed", "planned")


def parse_histogram(text: str) -> list[tuple[float, int]]:
    """``"1:2400,2:800"`` to ``[(1.0, 2400), (2.0, 800)]``."""
    out = []
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            ms, count = part.split(":")
            out.append((float(ms), int(count)))
        except ValueError:
            raise ValueError(f"histogram bin {part!r} is not ms:count") from None
    if not out or any(ms < 0 or c < 0 for ms, c in out):
        raise ValueError("histogram bins are ms:count with both non-negative")
    return out


NOTE = L(
    novice=(
        "The safety island waits for a few missed signals before it stops "
        "the machine. Waiting longer means the machine runs on for longer "
        "after the computer hangs, so people must stand further away: 2 "
        "millimetres more for every millisecond. The distance also counts "
        "the time the machine takes to come to rest after the motor lets "
        "go. Waiting less means the "
        "machine sometimes stops when nothing was wrong, only late. How "
        "short the wait can be depends on how the program is late: one "
        "signal at a time, or long pauses. Measure that before choosing. "
        "Every lateness figure here is an estimate, and the distance rule "
        "is borrowed from machine guarding as a comparison, not a "
        "certified distance."
    ),
    standard=(
        "Each millisecond of window is 2 mm of K·T (K = 2,000 mm/s, the hand "
        "approach speed quoted from ISO 13855; the standard was not read, so "
        "K is an estimate, and a software watchdog is not the protective "
        "device the formula was written for). T runs to standstill, so the "
        "machine's braking time is added to the ledger. A shorter window means more "
        "false stops. With independent late beats, a shorter period and one "
        "more beat shorten the window; with pauses, the window is set in "
        "time by the pause tail and the period only buys resolution. "
        "Measure a histogram of how late the heartbeat arrives. Every "
        "lateness figure here is an estimate; NVIDIA publishes none."
    ),
    expert=(
        "K·T at 2 mm/ms, T to standstill (ISO 13855-style, unread: estimate). Independent "
        "misses favour short period + more beats; pauses fix W by the tail. "
        "Lateness inputs are estimates."
    ),
)


def heartbeat_response(
    window_mode: str = "fixed",
    model: str = INDEPENDENT,
    period_ms: int = HEARTBEAT_PERIOD_MS,
    beats: int = HEARTBEATS_IN_WINDOW,
    q: float = DEFAULT_Q,
    pause_rate_per_s: float = DEFAULT_PAUSE_RATE,
    pause_mean_ms: float = DEFAULT_PAUSE_MEAN_MS,
    target_per_year: float = TARGET_PER_YEAR,
    histogram: list[tuple[float, int]] | None = None,
    histogram_hours: float = EXAMPLE_HOURS,
    stopping_ms: float = DEFAULT_STOPPING_MS,
) -> HeartbeatResponse:
    if window_mode not in WINDOW_MODES:
        raise ValueError(f"window_mode is one of {', '.join(WINDOW_MODES)}")
    if model not in MODELS:
        raise ValueError(f"model is one of {', '.join(MODELS)}")
    hist = histogram if histogram is not None else EXAMPLE_HISTOGRAM
    if model == EMPIRICAL:
        rate = sum(c for _, c in hist) / (histogram_hours * 3600)
        tail = empirical_tail(hist)
    else:
        rate = pause_rate_per_s
        tail = exp_tail(pause_mean_ms)
    kw = dict(q=q, rate=rate, tail=tail)
    chosen = evaluate(
        model, period_ms, beats, label="Your setting", stopping_ms=stopping_ms, **kw
    )
    today = evaluate(
        model, HEARTBEAT_PERIOD_MS, HEARTBEATS_IN_WINDOW, label="Today's ledger",
        stopping_ms=stopping_ms, **kw
    )
    picks = plan(model, target_per_year, stopping_ms=stopping_ms, **kw)
    ledger = planned_ledger(picks[0].window_ms) if window_mode == "planned" and picks else STOP_LEDGER
    return HeartbeatResponse(
        window_mode=window_mode,
        model=model,
        target_per_year=target_per_year,
        q=q,
        pause_rate_per_s=rate,
        pause_mean_ms=pause_mean_ms,
        histogram=[[ms, c] for ms, c in hist],
        histogram_hours=histogram_hours,
        k_mm_per_s=K_MM_PER_S,
        stopping_ms=stopping_ms,
        chosen=chosen,
        today=today,
        plan=picks,
        stop_ledger=ledger,
        stop_ms_by_step=cumulative_stop_ms(ledger),
        table=table(stopping_ms),
        note=NOTE,
    )
