"""The link-health reference the UI draws (DCI-033): the cliff as a table,
the margins at which the frame loss ratio crosses round numbers, and one
worked drain forecast. Pure: built from ``linkphy`` and the constants, with
no randomness (the forecast's samples are a formula, stated below)."""

from __future__ import annotations

import math

from twinkit import linkphy

from .constants import value as C
from .engine import MARGIN_MAX_DB, MARGIN_MIN_DB, fec_code, lane_phy
from .models import (
    CliffPoint,
    DrainForecast,
    FlrCrossing,
    LinkHealthReport,
)

REFERENCE_UPLINK_GBPS = 800


def _sig(x: float, digits: int = 3) -> float:
    return float(f"{x:.{digits}g}")


def _window(uplink_gbps: float) -> float:
    return uplink_gbps * 1e9 * C("gbn_window_rtt_us") * 1e-6 / 8.0 / C("roce_payload_bytes")


def _frame_bytes() -> int:
    return int(C("roce_payload_bytes") + C("roce_header_bytes"))


def cliff() -> list[CliffPoint]:
    """Margin from -2 to +2 dB in steps of 0.05 dB."""
    out: list[CliffPoint] = []
    w = _window(REFERENCE_UPLINK_GBPS)
    for i in range(-40, 41):
        m = i / 20.0
        h = linkphy.link_health(m, lane_phy(), fec_code(), _frame_bytes(), w)
        out.append(CliffPoint(
            margin_db=m,
            pre_fec_ber=_sig(h.pre_fec_ber),
            corrected_symbols_per_s=_sig(h.corrected_symbols_per_s),
            frame_loss_ratio=_sig(h.flr),
            goodput_go_back_n=round(h.goodput_gbn, 4),
            goodput_selective=round(h.goodput_sr, 4),
        ))
    return out


def crossings() -> list[FlrCrossing]:
    return [
        FlrCrossing(
            frame_loss_ratio=flr,
            margin_db=round(linkphy.margin_for_flr(flr, lane_phy(), fec_code(), _frame_bytes()), 2),
        )
        for flr in (1e-12, 1e-9, 1e-6, 1e-3)
    ]


def forecast_example() -> DrainForecast:
    """A connector contaminating at 0.05 dB per day from +1.5 dB, sampled
    hourly for ten days with a 0.03 dB daily temperature swing. Each sample is
    what ``estimate_margin`` would return from that hour's histogram; here it
    is the formula itself, so the example is deterministic."""
    start, rate, swing, days = 1.5, -0.05, 0.03, 10
    samples = [
        (h / 24.0, start + rate * h / 24.0 + swing * math.sin(2.0 * math.pi * h / 24.0))
        for h in range(days * 24)
    ]
    ts = [t for t, _ in samples]
    ys = [y for _, y in samples]
    slope = linkphy.theil_sen(ts, ys)
    now = linkphy.fitted_now(ts, ys, slope)
    to_drain = linkphy.days_to_drain(samples, C("margin_drain_db"))
    gray = linkphy.margin_for_flr(1e-3, lane_phy(), fec_code(), _frame_bytes())
    to_gray = linkphy.days_to_drain(samples, gray)
    return DrainForecast(
        start_margin_db=start,
        observed_days=days,
        samples=len(samples),
        slope_db_per_day=round(slope, 3),
        margin_now_db=round(now, 2),
        days_to_drain=round(to_drain, 1) if to_drain is not None else None,
        days_to_gray=round(to_gray, 1) if to_gray is not None else None,
        state=linkphy.lane_state(
            now, days=to_drain, mu_watch=C("margin_watch_db"), mu_drain=C("margin_drain_db"),
        ),
        step_detected=linkphy.detect_step(samples) is not None,
    )


def build() -> LinkHealthReport:
    points = cliff()
    cross = crossings()
    return LinkHealthReport(
        default_margin_db=C("gray_margin_db"),
        margin_min_db=MARGIN_MIN_DB,
        margin_max_db=MARGIN_MAX_DB,
        watch_db=C("margin_watch_db"),
        drain_db=C("margin_drain_db"),
        snr_threshold_db=round(linkphy.snr_threshold_db(lane_phy()), 2),
        ber_threshold=C("ber_threshold"),
        reference_uplink_gbps=REFERENCE_UPLINK_GBPS,
        window_frames=round(_window(REFERENCE_UPLINK_GBPS), 1),
        cliff=points,
        crossings=cross,
        cliff_width_db=round(cross[0].margin_db - cross[-1].margin_db, 2),
        forecast=forecast_example(),
        assumptions=[
            "Gaussian noise and independent bit errors; real links make errors in bursts.",
            "Every port is modelled as 100 Gb/s PAM4 lanes on RS(544,514), all lanes at the same margin.",
            "The round trip that sets the go-back-N window is an estimate.",
        ],
    )


REPORT = build()
