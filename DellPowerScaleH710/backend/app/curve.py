"""Read curves behind the file pool policy's two thresholds (DCI-235).

The trace gives the file's reads per day at a few steps only. Two smooth
curves pass through its first two figures (400 a day on day 0, 12 on day 30)
and disagree about everything after:

    exponential  r(t) = r0 * exp(-t / tau)
    long tail    r(t) = r0 / (1 + t / t0)

From a curve and the pools' read ceilings (``engine.pools``) this module
computes what a move costs: the reads still to come, times the extra seconds
a whole-file read takes on the slower pool. Both curves are illustrations
fitted to an illustrative timeline, not measurements, and neither one
predicts the trace's later steps. A read at the pool's ceiling is a lower
bound on time. Pure, like the engine: nothing here changes ``target_pool``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Literal

from .engine import _TIMELINE, COLD_DAYS, FILE_SIZE_GB, YOUNG_DAYS, pools
from .models import CurvePoint, MoveRow, PolicyBet, ReadCurve, ReadPoint

CurveKind = Literal["exponential", "longtail"]
KINDS: tuple[CurveKind, ...] = ("exponential", "longtail")

HORIZON_DAYS = 3 * 365  # the long tail's total diverges, so it needs an end
PLOT_DAYS = 450
FILE_SIZE_MB = FILE_SIZE_GB * 1000

#: (day, reads per day) at the trace's first two steps: what both curves fit.
FIT_POINTS: tuple[tuple[float, float], ...] = tuple(
    (float(day), float(reads)) for _, day, _, reads, _, _ in _TIMELINE[:2]
)
#: The last day the trace has the file read before its quiet stretch.
LAST_READ_DAY = next(day - since for _, day, since, _, _, _ in _TIMELINE if since)

_NAMES = {"exponential": "Exponential", "longtail": "Long tail"}


@dataclass(frozen=True)
class Curve:
    kind: CurveKind
    r0: float     # reads per day on day 0
    scale: float  # days: tau, or t0

    def rate(self, day: float) -> float:
        if self.kind == "exponential":
            return self.r0 * math.exp(-day / self.scale)
        return self.r0 / (1 + day / self.scale)


def _line(points: Iterable[tuple[float, float]]) -> tuple[float, float]:
    """Least-squares intercept and slope; exact through two points."""
    pts = list(points)
    if len({x for x, _ in pts}) < 2:
        raise ValueError("a fit needs points on at least two different days")
    mx = sum(x for x, _ in pts) / len(pts)
    my = sum(y for _, y in pts) / len(pts)
    slope = sum((x - mx) * (y - my) for x, y in pts) / sum((x - mx) ** 2 for x, _ in pts)
    return my - slope * mx, slope


def _check(intercept_ok: bool, slope_ok: bool) -> None:
    if not (intercept_ok and slope_ok):
        raise ValueError("these points do not describe a falling read rate")


def fit_exponential(points: Iterable[tuple[float, float]]) -> Curve:
    """Straight line through ln r. More than two points: least squares there."""
    a, b = _line((t, math.log(r)) for t, r in points)
    _check(True, b < 0)
    return Curve("exponential", math.exp(a), -1 / b)


def fit_hyperbolic(points: Iterable[tuple[float, float]]) -> Curve:
    """Straight line through 1/r. More than two points: least squares there."""
    a, b = _line((t, 1 / r) for t, r in points)
    _check(a > 0, b > 0)
    return Curve("longtail", 1 / a, a / b)


def fit(kind: CurveKind) -> Curve:
    return (fit_exponential if kind == "exponential" else fit_hyperbolic)(FIT_POINTS)


def reads_between(curve: Curve, a: float, b: float) -> float:
    """Reads from day ``a`` to day ``b``: the integral of the rate."""
    if b <= a:
        return 0.0
    if curve.kind == "exponential":
        return curve.scale * (curve.rate(a) - curve.rate(b))
    return curve.r0 * curve.scale * math.log((curve.scale + b) / (curve.scale + a))


def read_seconds(pool_id: str) -> float:
    """One whole-file read at the pool's ceiling."""
    return FILE_SIZE_MB / next(p for p in pools() if p.id == pool_id).read_mbps


def extra_wait_hours(
    curve: Curve, move_day: float, from_pool: str, to_pool: str,
    horizon_days: float = HORIZON_DAYS,
) -> float:
    """Hours of extra waiting if the file leaves ``from_pool`` on ``move_day``."""
    extra = read_seconds(to_pool) - read_seconds(from_pool)
    return reads_between(curve, move_day, horizon_days) * extra / 3600


def p_no_read(curve: Curve, start_day: float, gap_days: float) -> float:
    """Chance of no read for ``gap_days``, if reads arrive independently."""
    return math.exp(-reads_between(curve, start_day, start_day + gap_days))


def cold_day(curve: Curve, threshold_per_day: float) -> float:
    """The day the rate falls to ``threshold_per_day``."""
    ratio = curve.r0 / threshold_per_day
    if ratio <= 1:
        return 0.0
    return curve.scale * (math.log(ratio) if curve.kind == "exponential" else ratio - 1)


def archive_day(curve: Curve, young: int, cold: int) -> float | None:
    """About when the archive rule fires: the end of the first ``cold``-day
    window that is as likely as not to hold no read. ``None`` if that falls
    past the horizon."""
    if curve.kind == "exponential":
        total = curve.r0 * curve.scale * -math.expm1(-cold / curve.scale)
        start = curve.scale * math.log(total / math.log(2)) if total > math.log(2) else 0.0
    else:
        start = cold / math.expm1(math.log(2) / (curve.r0 * curve.scale)) - curve.scale
    day = max(float(young), max(0.0, start) + cold)
    return day if day <= HORIZON_DAYS else None


def _read_curve(kind: CurveKind, young: int, cold: int) -> ReadCurve:
    c = fit(kind)
    fires = archive_day(c, young, cold)
    end = HORIZON_DAYS if fires is None else fires
    on_h710 = extra_wait_hours(c, young, "flash", "h710", end)
    on_a310 = 0.0 if fires is None else extra_wait_hours(c, fires, "flash", "a310")
    days = sorted({young, 45, cold, LAST_READ_DAY + cold})
    return ReadCurve(
        kind=kind,
        name=_NAMES[kind],
        scale_days=round(c.scale, 3),
        daily_until=round(cold_day(c, 1), 1),
        monthly_until=round(cold_day(c, 1 / 30), 1),
        archive_day=None if fires is None else round(fires),
        wait_hours=round(on_h710 + on_a310, 2),
        quiet_probability=p_no_read(c, LAST_READ_DAY, cold),
        moves=[
            MoveRow(
                day=d,
                reads_per_day=round(c.rate(d), 4),
                reads_left=round(reads_between(c, d, HORIZON_DAYS), 1),
                wait_h710_hours=round(extra_wait_hours(c, d, "flash", "h710"), 2),
                wait_a310_hours=round(extra_wait_hours(c, d, "flash", "a310"), 2),
            )
            for d in days
        ],
        # Closer together early, where both curves bend.
        points=[
            CurvePoint(day=d, reads_per_day=float(f"{c.rate(d):.4g}"))
            for d in [*range(0, 30), *range(30, PLOT_DAYS + 1, 5)]
        ],
    )


def policy_bet(
    young: int = YOUNG_DAYS, cold: int = COLD_DAYS, curve: CurveKind | None = None,
) -> PolicyBet:
    """What one pair of thresholds costs under each curve (or just one)."""
    return PolicyBet(
        young_days=young,
        cold_days=cold,
        horizon_days=HORIZON_DAYS,
        last_read_day=LAST_READ_DAY,
        read_seconds={p.id: round(read_seconds(p.id), 1) for p in pools()},
        trace_points=[
            ReadPoint(day=day, reads_per_day=reads, fitted=i < len(FIT_POINTS))
            for i, (_, day, _, reads, _, _) in enumerate(_TIMELINE)
        ],
        curves=[_read_curve(k, young, cold) for k in ([curve] if curve else KINDS)],
    )
