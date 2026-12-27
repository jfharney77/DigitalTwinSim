"""Link health from first principles (DCI-033). Pure module: ``math`` only.

Shared by every network twin that needs it (PhysicsFabric's gray-failure
margin and drain forecast, DellPowerSwitchSN6000's gray-link counts). It
lived in ``PhysicsFabric/backend/app/linkphy.py`` until December 2026 and
moved here unchanged. The derivation and its sources are in
``PhysicsFabric/MODEL.md`` ("Link health").

The chain, one function per arrow:

    SNR margin -> PAM4 symbol error rate -> pre-FEC bit error rate
      -> RS(544,514) symbol error probability -> codeword failure
      -> frame loss ratio -> goodput under go-back-N / selective repeat

and the reverse direction an operator needs: a per-codeword correction
histogram -> estimated margin -> trend -> days until the link should be
drained.

Assumptions, all stated in ``PhysicsFabric/MODEL.md``: additive Gaussian
noise, Gray-coded PAM4, independent bit errors, every lane of the port at the
same margin, a bounded-distance decoder that never miscorrects, and a frame
that is lost when any codeword carrying it fails. Real links with
decision-feedback equalisers make errors in bursts; ``burst_check`` is the
test that says when the independent model is too kind. The confirmed case is
the 100 Gb/s PAM4 lane (106.25 Gb/s line rate) under RS(544,514), and it is
still the default everywhere.

200 Gb/s lanes (IEEE P802.3dj) are opt-in lane classes, added 2026-12-26:
``LANE_200G`` (RS(544,514) alone at 106.25 GBd, the only FEC the task force
adopted for 200 Gb/s copper and backplane lanes, and "Mode_FECo" on the
500 m and 2 km optics) and ``LANE_200G_INNER`` (RS(544,514) as the outer
code with a Hamming(128,120) inner code at 113.4375 GBd, "Mode_FECi", with a
pre-FEC threshold of 4.85e-3 in an AWGN simulation). Read on 2026-12-26 from
the task force's own pages (``P8023DJ_SOURCES``); these are task force
motions and contributions, not the published standard's text. The inner
decoder is modelled by its threshold only: a lane ``margin`` dB over the
concatenated threshold hands the RS decoder the bit error ratio of an
RS-only lane at the same margin. A soft-decision inner decoder makes the
real cliff steeper than that, so past the threshold the inner-code lane's
curve is illustrative.

Nothing here knows about fabrics, and nothing here is random.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Sequence


# --- The code and the lane --------------------------------------------------

@dataclass(frozen=True)
class FecCode:
    """Reed-Solomon RS(n, k) over GF(2^bits_per_symbol)."""

    n: int = 544
    k: int = 514
    bits_per_symbol: int = 10

    @property
    def t(self) -> int:
        """Correctable symbols per codeword: (n - k) / 2."""
        return (self.n - self.k) // 2

    @property
    def codeword_bits(self) -> int:
        return self.n * self.bits_per_symbol

    @property
    def payload_bits(self) -> int:
        return self.k * self.bits_per_symbol


@dataclass(frozen=True)
class LanePhy:
    """One PAM-M lane. ``ber_thr`` is the pre-FEC bit error ratio at the line
    the FEC is specified for; margin is measured from the SNR that produces it.

    The last three fields arrived with the 200 Gb/s lanes and their defaults
    leave a 100 Gb/s lane exactly as it was. ``fec_rate_gbps`` is the bit rate
    into the RS decoder when it differs from the line rate (an inner code and
    its padding sit between them); ``outer_ber_thr`` is the RS decoder's own
    input threshold when an inner code relaxes ``ber_thr`` at the line."""

    line_rate_gbps: float = 106.25
    ber_thr: float = 2.4e-4
    levels: int = 4
    fec_rate_gbps: float | None = None
    outer_ber_thr: float | None = None
    data_gbps: int = 100

    @property
    def rs_rate_gbps(self) -> float:
        return self.line_rate_gbps if self.fec_rate_gbps is None else self.fec_rate_gbps

    @property
    def rs_ber_thr(self) -> float:
        return self.ber_thr if self.outer_ber_thr is None else self.outer_ber_thr


KP4 = FecCode()
LANE_100G = LanePhy()

#: What the 200 Gb/s lane classes rest on, read 2026-12-26. Task force
#: motions and contributions for IEEE P802.3dj, not the published standard.
P8023DJ_SOURCES = (
    # Key motions: RS(544,514,10) the only FEC for 200 Gb/s/lane copper and
    # backplane (May 2023 #6); RS544-only "Bypass Inner FEC" option for the
    # 500 m and 2 km single-wavelength optics (July 2023 #4); 4x RS codeword
    # interleaving for 200GbE and 400GbE (July 2023 #10).
    "https://www.ieee802.org/3/dj/projdoc/KeyMotions_3dj_240516.pdf",
    # Adopted FEC baseline (March 2023 #5): RS(544,514) + Hamming(128,120),
    # 113.4375 GBd with padding, pre-FEC BER threshold 4.85E-3 (AWGN).
    "https://www.ieee802.org/3/dj/public/23_03/patra_3dj_01b_2303.pdf",
    # Mode_FECi at 113.4375 GBd and Mode_FECo at 106.25 GBd for the
    # 200GBASE-DR1 to 1.6TBASE-DR8 optics (proposal, October 2023).
    "https://www.ieee802.org/3/dj/public/adhoc/optics/1023_OPTX/bernier_3dj_optx_01b_231019.pdf",
)

#: 200 Gb/s PAM4 under RS(544,514) alone: 106.25 GBd x 2 bits = 212.5 Gb/s.
#: The 2.4e-4 threshold is the KP4 code's, the same code as on 100 Gb/s
#: lanes; the 4-way codeword interleave changes burst tolerance, which this
#: independent-error model does not see.
LANE_200G = LanePhy(line_rate_gbps=212.5, ber_thr=2.4e-4, data_gbps=200)

#: 200 Gb/s PAM4 with the Hamming(128,120) inner code: 113.4375 GBd x 2 bits
#: = 226.875 Gb/s at the line, 212.5 Gb/s into the RS decoder after the
#: inner code and its padding, threshold 4.85e-3 at the line.
LANE_200G_INNER = LanePhy(
    line_rate_gbps=226.875, ber_thr=4.85e-3, fec_rate_gbps=212.5,
    outer_ber_thr=2.4e-4, data_gbps=200,
)

LANE_CLASSES = {"100g": LANE_100G, "200g": LANE_200G, "200g-inner": LANE_200G_INNER}


def lanes_per_port(port_gbps: float, lane: LanePhy = LANE_100G) -> int:
    """Electrical lanes an Ethernet port of ``port_gbps`` runs on."""
    return max(1, math.ceil(port_gbps / lane.data_gbps))


@dataclass(frozen=True)
class LinkHealth:
    margin_db: float
    snr_db: float
    pre_fec_ber: float
    p_symbol: float
    mean_corrected_per_cw: float
    codewords_per_s: float
    hist_per_s: tuple[float, ...]      # bins 0..t, then one bin: uncorrectable
    corrected_symbols_per_s: float
    p_cw_fail: float
    codewords_per_frame: int
    flr: float
    goodput_gbn: float
    goodput_sr: float
    line_ber: float           # at the line; equals pre_fec_ber with no inner code


# --- SNR -> errors ----------------------------------------------------------

def q_function(x: float) -> float:
    """Gaussian tail probability Q(x) = P(N(0,1) > x)."""
    return 0.5 * math.erfc(x / math.sqrt(2.0))


def pam_ser(snr_linear: float, levels: int = 4) -> float:
    """Symbol error rate of M-level PAM in Gaussian noise, SNR on average
    signal power: 2(1 - 1/M) Q(sqrt(3 SNR / (M^2 - 1)))."""
    m = levels
    return 2.0 * (1.0 - 1.0 / m) * q_function(math.sqrt(3.0 * snr_linear / (m * m - 1)))


def pam_ber(snr_db: float, levels: int = 4) -> float:
    """Gray-coded PAM: a symbol error to an adjacent level flips one of the
    log2(M) bits, so BER = SER / log2(M)."""
    snr = 10.0 ** (snr_db / 10.0)
    return pam_ser(snr, levels) / math.log2(levels)


def snr_for_ber(ber: float, levels: int = 4) -> float:
    """The SNR (dB) at which ``pam_ber`` equals ``ber``. Bisection on a
    strictly decreasing function; 200 halvings of a 80 dB bracket."""
    if not 0.0 < ber < 0.5 * (1.0 - 1.0 / levels):
        raise ValueError(f"no SNR gives a PAM{levels} bit error ratio of {ber}")
    lo, hi = -20.0, 60.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if pam_ber(mid, levels) > ber:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def snr_threshold_db(lane: LanePhy = LANE_100G) -> float:
    return snr_for_ber(lane.ber_thr, lane.levels)


def symbol_error_probability(ber: float, code: FecCode = KP4) -> float:
    """An RS symbol is wrong when any of its bits is: 1 - (1 - BER)^b."""
    return -math.expm1(code.bits_per_symbol * math.log1p(-ber))


def ber_from_symbol_error_probability(p_s: float, code: FecCode = KP4) -> float:
    return -math.expm1(math.log1p(-p_s) / code.bits_per_symbol)


# --- RS(n, k): the binomial over a codeword ---------------------------------

def _log_binom_pmf(n: int, i: int, p: float) -> float:
    if p <= 0.0:
        return 0.0 if i == 0 else -math.inf
    if p >= 1.0:
        return 0.0 if i == n else -math.inf
    return (
        math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
        + i * math.log(p) + (n - i) * math.log1p(-p)
    )


def correction_pmf(p_s: float, code: FecCode = KP4) -> tuple[float, ...]:
    """P(exactly i symbols wrong) for i = 0..t, then P(more than t): the
    shape of the per-codeword correction histogram a switch reports."""
    head = [math.exp(_log_binom_pmf(code.n, i, p_s)) for i in range(code.t + 1)]
    return (*head, codeword_failure_probability(p_s, code))


def codeword_failure_probability(p_s: float, code: FecCode = KP4) -> float:
    """P(more than t of n symbols wrong). Summed term by term in log space,
    largest first, so 1e-55 is as exact as 1e-2 (never 1 - a sum near 1)."""
    if p_s <= 0.0:
        return 0.0
    if p_s >= 1.0:
        return 1.0
    logs = [_log_binom_pmf(code.n, i, p_s) for i in range(code.t + 1, code.n + 1)]
    top = max(logs)
    return min(1.0, math.exp(top) * math.fsum(math.exp(v - top) for v in logs))


def codewords_per_frame(frame_bytes: int, code: FecCode = KP4) -> int:
    """Codewords a frame touches, charged as the ceiling of its bits over a
    codeword's payload bits."""
    return max(1, math.ceil(frame_bytes * 8 / code.payload_bits))


def frame_loss_ratio(p_cw: float, codewords: int) -> float:
    """A frame is lost when any codeword carrying it fails."""
    if p_cw >= 1.0:
        return 1.0
    return -math.expm1(codewords * math.log1p(-p_cw))


# --- Loss -> goodput ---------------------------------------------------------

def goodput_go_back_n(flr: float, window_frames: float) -> float:
    """Each lost frame costs itself and the W frames sent behind it:
    (1 - FLR) / (1 + FLR W)."""
    return (1.0 - flr) / (1.0 + flr * max(window_frames, 0.0))


def goodput_selective(flr: float) -> float:
    """Only the lost frame is sent again: 1 - FLR."""
    return 1.0 - flr


# --- The whole chain ---------------------------------------------------------

def link_health(
    margin_db: float,
    lane: LanePhy = LANE_100G,
    code: FecCode = KP4,
    frame_bytes: int = 4158,
    window_frames: float = 122.0,
) -> LinkHealth:
    snr_db = snr_threshold_db(lane) + margin_db
    line_ber = pam_ber(snr_db, lane.levels)
    if lane.outer_ber_thr is None:
        ber = line_ber
    else:
        # The inner code modelled by its threshold only (module docstring).
        ber = pam_ber(snr_for_ber(lane.rs_ber_thr, lane.levels) + margin_db, lane.levels)
    p_s = symbol_error_probability(ber, code)
    pmf = correction_pmf(p_s, code)
    # The RS stream's rate: an inner code and its padding sit outside it.
    cw_s = lane.rs_rate_gbps * 1e9 / code.codeword_bits
    m = codewords_per_frame(frame_bytes, code)
    flr = frame_loss_ratio(pmf[-1], m)
    return LinkHealth(
        margin_db=margin_db,
        snr_db=snr_db,
        pre_fec_ber=ber,
        p_symbol=p_s,
        mean_corrected_per_cw=code.n * p_s,
        codewords_per_s=cw_s,
        hist_per_s=tuple(cw_s * p for p in pmf),
        corrected_symbols_per_s=cw_s * math.fsum(i * pmf[i] for i in range(code.t + 1)),
        p_cw_fail=pmf[-1],
        codewords_per_frame=m,
        flr=flr,
        goodput_gbn=goodput_go_back_n(flr, window_frames),
        goodput_sr=goodput_selective(flr),
        line_ber=line_ber,
    )


def margin_for_flr(
    target_flr: float,
    lane: LanePhy = LANE_100G,
    code: FecCode = KP4,
    frame_bytes: int = 4158,
) -> float:
    """The margin (dB) at which the frame loss ratio equals ``target_flr``.
    FLR falls as margin rises, so bisection."""
    lo, hi = -6.0, 6.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if link_health(mid, lane, code, frame_bytes).flr > target_flr:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# --- Histogram -> margin (the operator's direction) -------------------------

def estimate_symbol_error_probability(
    hist_counts: Sequence[float], code: FecCode = KP4
) -> float:
    """Maximum-likelihood p_s from a correction histogram: bins 0..t hold the
    number of codewords with that many corrected symbols.

    Under the binomial model every corrected symbol is one success in n
    trials, so p_s = sum(k n_k) / (n sum(n_k)). A trailing bin for
    uncorrectable codewords is ignored: the decoder does not say how many
    symbols were wrong in those, and they are a vanishing share of any link
    worth estimating."""
    bins = list(hist_counts[: code.t + 1])
    total = math.fsum(bins)
    if total <= 0:
        raise ValueError("an empty histogram has no estimate")
    return math.fsum(k * c for k, c in enumerate(bins)) / (code.n * total)


def margin_from_symbol_error_probability(
    p_s: float, lane: LanePhy = LANE_100G, code: FecCode = KP4
) -> float:
    """The margin an RS decoder's symbol error probability implies. On a lane
    with an inner code the RS decoder sees the inner decoder's output, so the
    margin is read against the RS decoder's own threshold."""
    ber = ber_from_symbol_error_probability(p_s, code)
    return snr_for_ber(ber, lane.levels) - snr_for_ber(lane.rs_ber_thr, lane.levels)


BURST_BINS = (8, 15)


def burst_check(
    hist_counts: Sequence[float], code: FecCode = KP4
) -> tuple[float, bool]:
    """(ratio, flagged): observed codewords in the tail bins 8..t against the
    count the binomial fitted to the whole histogram predicts.

    Bursts (decision-feedback error propagation) move codewords into the tail
    without moving the mean much, so the mean-based margin is optimistic
    exactly when this ratio is large. ``flagged`` is a one-sided test: the
    excess must be more than five standard deviations of a Poisson count and
    at least five codewords, so an empty tail on a healthy link never flags."""
    p_s = estimate_symbol_error_probability(hist_counts, code)
    total = math.fsum(hist_counts[: code.t + 1])
    lo, hi = BURST_BINS[0], min(BURST_BINS[1], code.t)
    expected = total * math.fsum(
        math.exp(_log_binom_pmf(code.n, i, p_s)) for i in range(lo, hi + 1)
    )
    observed = math.fsum(hist_counts[lo: hi + 1])
    if expected > 0:
        ratio = observed / expected
    else:
        ratio = math.inf if observed > 0 else 1.0
    flagged = observed >= 5 and observed > expected + 5.0 * math.sqrt(expected)
    return ratio, flagged


def estimate_margin(
    hist_counts: Sequence[float], lane: LanePhy = LANE_100G, code: FecCode = KP4
) -> tuple[float, float]:
    """(margin estimate in dB, burst ratio). A histogram with no corrected
    symbol at all bounds the margin from below only; it is reported as
    ``inf``."""
    p_s = estimate_symbol_error_probability(hist_counts, code)
    ratio, _ = burst_check(hist_counts, code)
    if p_s <= 0.0:
        return math.inf, ratio
    return margin_from_symbol_error_probability(p_s, lane, code), ratio


# --- Trend -> days to drain --------------------------------------------------

def _median(values: Sequence[float]) -> float:
    s = sorted(values)
    n = len(s)
    if n == 0:
        raise ValueError("median of nothing")
    mid = n // 2
    return s[mid] if n % 2 else 0.5 * (s[mid - 1] + s[mid])


def theil_sen(ts: Sequence[float], ys: Sequence[float]) -> float:
    """Median of the slopes of every pair of points: a line fit that up to
    29% of wild samples cannot move."""
    if len(ts) != len(ys):
        raise ValueError("ts and ys differ in length")
    slopes = [
        (ys[j] - ys[i]) / (ts[j] - ts[i])
        for i in range(len(ts)) for j in range(i + 1, len(ts))
        if ts[j] != ts[i]
    ]
    if not slopes:
        raise ValueError("a slope needs two samples at different times")
    return _median(slopes)


def fitted_now(ts: Sequence[float], ys: Sequence[float], slope: float) -> float:
    """The Theil-Sen line's value at the last sample time (median intercept),
    so one bad final reading does not set the forecast's starting point."""
    return _median([y - slope * t for t, y in zip(ts, ys)]) + slope * ts[-1]


def days_to_drain(
    samples: Sequence[tuple[float, float]], mu_drain: float = 0.0
) -> float | None:
    """Days until the fitted margin reaches ``mu_drain``; ``samples`` are
    (day, margin dB). None when the margin is not falling. Zero when it is
    already at or below the drain line."""
    ts = [t for t, _ in samples]
    ys = [y for _, y in samples]
    slope = theil_sen(ts, ys)
    now = fitted_now(ts, ys, slope)
    if now <= mu_drain:
        return 0.0
    if slope >= 0.0:
        return None
    return (now - mu_drain) / (-slope)


def detect_step(
    samples: Sequence[tuple[float, float]], min_step_db: float = 0.2
) -> tuple[int, float] | None:
    """(index, size in dB) of a level change no trend explains, or None.

    A step is a change in level that stays: the median of the samples after
    index i differs from the median before it by at least ``min_step_db`` and
    by more than eight times the median absolute sample-to-sample change. A
    single wild sample moves neither median. The slow drift a line explains
    is removed first (Theil-Sen over the longer side), so a ramp is not read
    as a step."""
    ys = [y for _, y in samples]
    ts = [t for t, _ in samples]
    n = len(ys)
    if n < 6:
        return None
    diffs = [abs(ys[i + 1] - ys[i]) for i in range(n - 1)]
    noise = _median(diffs)
    best: tuple[int, float] | None = None
    for i in range(3, n - 2):
        before_t, before_y = ts[:i], ys[:i]
        slope = theil_sen(before_t, before_y) if len(before_t) >= 2 else 0.0
        base = fitted_now(before_t, before_y, slope)
        resid = [y - (base + slope * (t - before_t[-1])) for t, y in zip(ts[i:], ys[i:])]
        size = _median(resid)
        jump = ys[i] - ys[i - 1]
        if abs(size) >= min_step_db and abs(size) > 8.0 * noise and abs(jump) >= 0.5 * abs(size):
            if best is None or abs(size) > abs(best[1]):
                best = (i, size)
    return best


# --- Drain or keep (DCI-109) -------------------------------------------------
#
# S live uplinks on a leaf at load rho each, one of them gray with goodput
# factor g. Costs are completion-time factors (1 = an idle, healthy link).
# Retransmitted frames ride the same wire, so the gray link's load is rho / g.

def queue_mm1(rho: float) -> float:
    """The smooth queue factor 1/(1 - rho); infinite at or past rho = 1."""
    return math.inf if rho >= 1.0 else 1.0 / (1.0 - rho)


def survivor_load(rho: float, spines: int) -> float:
    """Load on each surviving uplink once the gray one is drained and the
    leaf's traffic is spread evenly over the rest: S rho / (S - 1)."""
    if spines < 2:
        return math.inf
    return spines * rho / (spines - 1)


def keep_cost_slowest(
    rho: float, g: float, queue: Callable[[float], float] = queue_mm1
) -> float:
    """Keep the link, judged by the flows on it (collectives wait for their
    slowest flow): Q(rho / g) / g."""
    if g <= 0.0:
        return math.inf
    return queue(rho / g) / g


def keep_cost_mean(
    rho: float, spines: int, g: float, queue: Callable[[float], float] = queue_mm1
) -> float:
    """Keep the link, judged by the average flow on the leaf:
    (S - 1)/S Q(rho) + 1/S Q(rho / g) / g."""
    s = max(1, spines)
    return (s - 1) / s * queue(rho) + keep_cost_slowest(rho, g, queue) / s


def drain_cost(
    rho: float, spines: int, queue: Callable[[float], float] = queue_mm1
) -> float:
    """Drain the link: every flow on the leaf queues behind S - 1 uplinks,
    Q(S rho / (S - 1))."""
    load = survivor_load(rho, spines)
    return math.inf if load == math.inf else queue(load)


DRAIN_RULES = ("mean-flow", "slowest-flow")


def drain_margin(
    rho: float,
    spines: int,
    rule: str,
    goodput: Callable[[float], float],
    queue: Callable[[float], float] = queue_mm1,
    lo: float = -3.0,
    hi: float = 3.0,
    iterations: int = 40,
) -> float | None:
    """The drain line: the margin (dB) at which keeping the gray link costs
    what draining it does. Below it, drain. ``goodput`` maps a margin to the
    link's goodput factor, which must not fall as the margin rises; the keep
    cost then falls as the margin rises, so bisection.

    None when no margin in [lo, hi] is the line: the survivors cannot carry
    the leaf (the drain cost is infinite), or keeping stays cheaper all the
    way down to ``lo``, or draining is cheaper even at ``hi``."""
    if rule not in DRAIN_RULES:
        raise ValueError(f"unknown drain rule {rule!r}")
    cost = drain_cost(rho, spines, queue)
    if cost == math.inf:
        return None

    def keep(mu: float) -> float:
        g = goodput(mu)
        if rule == "slowest-flow":
            return keep_cost_slowest(rho, g, queue)
        return keep_cost_mean(rho, spines, g, queue)

    if keep(lo) <= cost or keep(hi) > cost:
        return None
    for _ in range(iterations):
        mid = 0.5 * (lo + hi)
        if keep(mid) > cost:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def lane_state(
    margin_db: float,
    days: float | None = None,
    bursty: bool = False,
    mu_watch: float = 0.5,
    mu_drain: float = 0.0,
    horizon_days: float = 30.0,
) -> str:
    """The three-state policy: ``drain`` at or below the drain line or when
    the burst check fails; ``watch`` inside the watch band or when the trend
    reaches the drain line within the horizon; otherwise ``healthy``."""
    if margin_db <= mu_drain or bursty:
        return "drain"
    if margin_db <= mu_watch or (days is not None and days < horizon_days):
        return "watch"
    return "healthy"
