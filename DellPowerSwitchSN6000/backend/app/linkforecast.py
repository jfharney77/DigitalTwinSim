"""The gray link, seen coming (DCI-033's prediction). Pure.

The gray-link trace starts on the day the optic is already marginal. This is
the twenty days before that, as a drain forecast would have read them: every
hour the sick link's correction histogram gives a margin estimate, a robust
line through the last week of estimates gives a slope, and the slope gives the
days left before the margin reaches the drain line. All the while the link is
up, nothing is retransmitted and nothing is dropped: every light is green.

It is served beside the trace (``GET /api/linkforecast``), not as a step in
it, so no ``#step=`` link, tour stop or course stop moves. The spec asked for
an extra step at the front of the trace; inserting one would renumber all of
them (see the DCI-033 report of 2026-12-26).

The samples are a formula, not random draws, so the answer is the same on
every machine: a steady week at the trace's healthy margin (+1.5 dB), then a
straight drift to its degrade margin (+0.5 dB) over twenty days, plus a daily
temperature swing throughout.
Each hourly sample is what ``linkphy.estimate_margin`` returns from that
hour's expected histogram on one lane (it returns the margin exactly, so the
swing is the only scatter). The drift rate, the swing, the one-week fit window
and the twenty days are chosen (illustrative); the chain from margin to counts
and the estimator are ``twinkit.linkphy``.

The lane is the trace's: 200 Gb/s PAM4, four to an 800 Gb/s port (NVIDIA's
SN6000 hardware manual), under RS(544,514) alone (``linkphy.LANE_200G``). The
manual states no FEC mode, so RS-only is an assumption. The comparison table shows why the lane class changes the counters'
units but not the cliff.
"""

from __future__ import annotations

import math
from functools import lru_cache

from twinkit import linkphy

from .leveling import L
from .models import ForecastDay, LaneClassRow, LinkForecastResponse, SourceLink
from .scenarios import (
    FRAME_BYTES,
    LANE,
    MARGIN_DEGRADE_DB,
    MARGIN_GRAY_DB,
    MARGIN_HEALTHY_DB,
    PORT_GBPS,
    PORT_LANES,
    WINDOW_FRAMES,
)

# --- The story's choices (illustrative) ---------------------------------------
DAYS = 20
START_DB = MARGIN_HEALTHY_DB
DRIFT_DB_PER_DAY = (MARGIN_DEGRADE_DB - MARGIN_HEALTHY_DB) / DAYS   # -0.05
SWING_DB = 0.03            # half the daily temperature swing
FIT_DAYS = 7               # the Theil-Sen window
SAMPLES_PER_DAY = 24
WATCH_DB = 0.5             # linkphy.lane_state's defaults, stated here
DRAIN_DB = 0.0
HORIZON_DAYS = 30.0
HOUR_S = 3600.0

SOURCES = [
    SourceLink(
        label=(
            "NVIDIA — SN6000 Switch Systems Hardware User Manual, "
            "specifications (800 Gb/s ports on four 200G PAM4 lanes; no FEC "
            "mode or bit error ratio stated)"
        ),
        url="https://networking-docs.nvidia.com/sn6000hw/specifications",
    ),
    SourceLink(
        label=(
            "IEEE P802.3dj Task Force — Key motions (RS(544,514) the only FEC "
            "for 200 Gb/s-per-lane copper and backplane; RS-only option for "
            "the 500 m and 2 km optics; 4x codeword interleave)"
        ),
        url="https://www.ieee802.org/3/dj/projdoc/KeyMotions_3dj_240516.pdf",
    ),
    SourceLink(
        label=(
            "Patra et al. — FEC baseline for 200 Gb/s per lane IM-DD optical "
            "PMDs (RS(544,514) + Hamming(128,120), 113.4375 GBd, threshold "
            "4.85E-3), adopted March 2023"
        ),
        url="https://www.ieee802.org/3/dj/public/23_03/patra_3dj_01b_2303.pdf",
    ),
    SourceLink(
        label=(
            "Bernier et al. — Mode_FECi (113.4375 GBd) and Mode_FECo "
            "(106.25 GBd) for 200GBASE-DR1 to 1.6TBASE-DR8 (proposal, "
            "October 2023)"
        ),
        url="https://www.ieee802.org/3/dj/public/adhoc/optics/1023_OPTX/bernier_3dj_optx_01b_231019.pdf",
    ),
]

INTRO = L(
    novice=(
        "Before this link went bad, it got a little worse every day for "
        "weeks. The switch fixes small errors on its own and shows a green "
        "light, but it also counts how much fixing it does. Reading that "
        "count every hour shows the safety room shrinking, and a straight "
        "line through it says on which day to take the link out of service, "
        "well before anyone's job slows down."
    ),
    plain=(
        "The twenty days before the gray-link story starts. Each hour the "
        "link's error-correction counts give an estimate of how much safety "
        "margin it has left. A line drawn through the last week of estimates "
        "shows the margin falling, and says how many days remain before it "
        "should be drained. The link stays up and loses nothing the whole "
        "time."
    ),
    standard=(
        "The sick link's margin over the 20 days before the trace, estimated "
        "hourly from its FEC correction histogram and fitted over the last "
        "week with a Theil–Sen line. The forecast is the days left before "
        "the fitted margin reaches the 0 dB drain line. The link is up, "
        "retransmits nothing and drops nothing throughout: the counters an "
        "alarm watches stay green while the forecast moves the lane to "
        "watch."
    ),
    technical=(
        "Hourly maximum-likelihood margin from the per-codeword correction "
        "histogram (RS(544,514), one 200 Gb/s lane), Theil–Sen slope over a "
        "7-day window, days to the 0 dB drain line and to the trace's "
        "−1.25 dB gray margin. Uncorrectable codewords and retransmits stay "
        "at zero to the end; the three-state policy goes to watch on the "
        "30-day horizon long before the margin reaches +0.5 dB."
    ),
    expert=(
        "Hourly ML margin from the RS(544,514) histogram, 7-day Theil–Sen, "
        "days to μ_drain = 0 dB and to −1.25 dB. Zero uncorrectables; watch "
        "on the 30-day horizon."
    ),
)

NOTE = L(
    novice=(
        "The day-by-day numbers are made up to show the idea: how fast the "
        "link wears and how much the temperature moves it are guesses. The "
        "way the counts follow from the safety margin is worked out, not "
        "guessed. Real links can also fail suddenly, which no trend line "
        "can warn about."
    ),
    plain=(
        "The drift rate (0.05 dB a day), the temperature swing and the "
        "one-week window are chosen to show the method. The counts follow "
        "from the margin through the twin's error model. A sudden failure, "
        "like a bumped cable, gives no warning; the trace's own jump from "
        "+0.5 dB to −1.25 dB is one."
    ),
    standard=(
        "Illustrative: the 0.05 dB/day drift, the ±0.03 dB daily swing, the "
        "7-day window and the 20 days. Modelled: counts from margin "
        "(independent errors, no equaliser bursts). The trace's step from "
        "+0.5 to −1.25 dB is faster than any trend; a forecast reports such "
        "a step, it cannot predict it."
    ),
    technical=(
        "Drift, swing, window and duration are illustrative. Counts from "
        "twinkit.linkphy (AWGN, independent errors). 200 Gb/s lane classes "
        "from IEEE P802.3dj task force documents read 2026-12-26, not the "
        "published standard. The inner-code class is modelled by its "
        "threshold only."
    ),
    expert=(
        "Illustrative drift, swing, window. AWGN, independent errors. "
        "802.3dj task-force figures, not the standard; inner code by "
        "threshold only."
    ),
)


def _sig(x: float, digits: int = 3) -> float:
    return float(f"{x:.{digits}g}")


def _hour_margin(h: int) -> float:
    """The margin the hour's histogram reports: the true margin, estimated."""
    t = h / SAMPLES_PER_DAY
    drift = DRIFT_DB_PER_DAY * max(t, 0.0)
    true = START_DB + drift + SWING_DB * math.sin(2.0 * math.pi * t)
    hist = [c * HOUR_S for c in linkphy.link_health(true, LANE).hist_per_s]
    est, _ = linkphy.estimate_margin(hist, LANE)
    return est


def _samples() -> list[tuple[float, float]]:
    """Hourly, from a steady week before the drift starts (day -7) to the
    trace's first step (day 20)."""
    first = -FIT_DAYS * SAMPLES_PER_DAY
    return [
        (h / SAMPLES_PER_DAY, _hour_margin(h))
        for h in range(first, DAYS * SAMPLES_PER_DAY + 1)
    ]


def _tail_bin(margin_db: float) -> int:
    """The highest correction bin that sees at least one codeword an hour on
    the port: how far toward bin 15 the histogram's tail reaches."""
    hist = linkphy.link_health(margin_db, LANE).hist_per_s
    reach = 0
    for k, per_s in enumerate(hist[:-1]):
        if PORT_LANES * per_s * HOUR_S >= 1.0:
            reach = k
    return reach


def _round_days(d: float | None) -> float | None:
    return None if d is None else round(d, 1)


def forecast_days() -> list[ForecastDay]:
    samples = _samples()
    offset = FIT_DAYS * SAMPLES_PER_DAY          # index of day 0
    out: list[ForecastDay] = []
    for day in range(0, DAYS + 1):
        end = offset + day * SAMPLES_PER_DAY
        window = samples[end - FIT_DAYS * SAMPLES_PER_DAY: end + 1]
        ts = [t for t, _ in window]
        ys = [y for _, y in window]
        slope = linkphy.theil_sen(ts, ys)
        now = linkphy.fitted_now(ts, ys, slope)
        to_drain = linkphy.days_to_drain(window, DRAIN_DB)
        to_gray = linkphy.days_to_drain(window, MARGIN_GRAY_DB)
        h = linkphy.link_health(now, LANE, frame_bytes=FRAME_BYTES, window_frames=WINDOW_FRAMES)
        out.append(ForecastDay(
            day=day,
            margin_db=round(now, 3),
            slope_db_per_day=round(slope, 4),
            days_to_drain=_round_days(to_drain),
            days_to_gray=_round_days(to_gray),
            state=linkphy.lane_state(
                now, days=to_drain, mu_watch=WATCH_DB, mu_drain=DRAIN_DB,
                horizon_days=HORIZON_DAYS,
            ),
            corrected_per_sec=_sig(PORT_LANES * h.corrected_symbols_per_s),
            tail_bin=_tail_bin(now),
            uncorrectable_per_sec=round(PORT_LANES * h.hist_per_s[-1]),
            # At full line rate, the worst case: still zero to the last day.
            retransmits_per_sec=round(h.flr * PORT_GBPS * 1e9 / (FRAME_BYTES * 8)),
        ))
    return out


LANE_LABELS = {
    "100g": "100 Gb/s PAM4, RS(544,514)",
    "200g": "200 Gb/s PAM4, RS(544,514) alone",
    "200g-inner": "200 Gb/s PAM4, RS(544,514) + Hamming(128,120)",
}

LANE_NOTES = {
    "100g": "The error model's default lane. Eight of them make an 800 Gb/s port.",
    "200g": (
        "Spectrum-6's lane rate. The task force made RS-only the one FEC for "
        "200 Gb/s copper and backplane lanes, and an option on the 500 m and "
        "2 km optics. NVIDIA's manual names no FEC mode, so using it here is "
        "an assumption."
    ),
    "200g-inner": (
        "The inner code relaxes the line threshold to 4.85e-3 (AWGN "
        "simulation, task force baseline). Modelled by its threshold only, "
        "so its cliff here is wider than a soft-decision decoder's."
    ),
}


def lane_classes() -> list[LaneClassRow]:
    rows: list[LaneClassRow] = []
    for key, lane in linkphy.LANE_CLASSES.items():
        lanes = linkphy.lanes_per_port(PORT_GBPS, lane)
        h = linkphy.link_health(MARGIN_HEALTHY_DB, lane)
        gray = linkphy.link_health(MARGIN_GRAY_DB, lane)
        rows.append(LaneClassRow(
            id=key,
            label=LANE_LABELS[key],
            lanes=lanes,
            line_rate_gbps=lane.line_rate_gbps,
            symbol_rate_gbd=lane.line_rate_gbps / math.log2(lane.levels),
            threshold_ber=lane.ber_thr,
            snr_threshold_db=round(linkphy.snr_threshold_db(lane), 2),
            corrected_per_sec=_sig(lanes * h.corrected_symbols_per_s),
            cliff_top_db=round(linkphy.margin_for_flr(1e-12, lane, frame_bytes=FRAME_BYTES), 2),
            cliff_bottom_db=round(linkphy.margin_for_flr(1e-3, lane, frame_bytes=FRAME_BYTES), 2),
            gray_line_ber=_sig(gray.line_ber),
            in_use=lane is LANE,
            note=LANE_NOTES[key],
        ))
    return rows


@lru_cache(maxsize=1)
def link_forecast() -> LinkForecastResponse:
    return LinkForecastResponse(
        lane="200g",
        lanes=PORT_LANES,
        start_margin_db=START_DB,
        drift_db_per_day=round(DRIFT_DB_PER_DAY, 4),
        swing_db=SWING_DB,
        fit_days=FIT_DAYS,
        watch_db=WATCH_DB,
        drain_db=DRAIN_DB,
        gray_db=MARGIN_GRAY_DB,
        horizon_days=HORIZON_DAYS,
        intro=INTRO,
        note=NOTE,
        days=forecast_days(),
        lane_classes=lane_classes(),
        sources=SOURCES,
    )
