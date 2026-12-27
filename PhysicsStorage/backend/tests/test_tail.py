"""p99 from the queue (DCI-070): tail.py and its wiring into the engine.

Three kinds of check:

* the closed forms (M/M/1 exactness, the c² = 0 formula, the Pollaczek-
  Khinchine mean at c² = 1 equal to the engine's 1/(1 − ρ));
* the approximation against the truth: the exact M/D/1 waiting-time
  distribution (Erlang's alternating series, summed in 300-digit decimals),
  which is deterministic and always runs, and a seeded Lindley simulation
  of 2,000,000 requests per row, which takes about a minute and runs only
  with TAIL_SLOW=1;
* the engine: "fixed" is the default and leaves every number alone, "pk" at
  c² = 1 leaves the mean alone on every tick of every guided scenario, and
  the p99 it reports is the tail module's.

Also keeps frontend/test/fixtures/tail.json (what the TypeScript port in
frontend/src/tail.ts is tested against) equal to this module. Regenerate:
    REGEN_FIXTURES=1 backend/.venv/bin/python -m pytest -q -p no:cacheprovider \\
        PhysicsStorage/backend/tests/test_tail.py
"""

from __future__ import annotations

import functools
import json
import math
import os
import random
from decimal import Decimal, getcontext
from pathlib import Path

import pytest

from twinkit.testing import assert_engine_is_pure

from app import engine as engine_module
from app import tail
from app.constants import CONSTANTS, value as C
from app.engine import simulate
from app.models import Scenario
from app.presets import GUIDED_SCENARIOS

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "tail.json"
)

LN100 = math.log(100.0)
RHOS = (0.0, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.8, 0.9, 0.95, 0.98)
SCVS = (0.0, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0)

GUIDED = {g.id: g for g in GUIDED_SCENARIOS}


def scenarios() -> list[tuple[str, Scenario]]:
    return [("default", Scenario())] + [(g.id, g.scenario) for g in GUIDED_SCENARIOS]


def with_tail(scenario: Scenario, scv: float | None = None) -> Scenario:
    return scenario.model_copy(update={"queue_tail": "pk", "service_scv": scv})


# --- Closed forms -----------------------------------------------------------

@pytest.mark.parametrize("rho", RHOS)
def test_mm1_p99_is_ln100_times_the_mean(rho: float) -> None:
    for s in (0.05, 0.065, 1.0, 8.0):
        mean = tail.mean_response(s, rho, 1.0)
        assert tail.p99_response(s, rho, 1.0) == pytest.approx(LN100 * mean, rel=1e-6, abs=0)
        # ... and bisection on the survival function lands on the same number.
        found = tail._quantile(lambda t: tail.survival(t, s, rho, 1.0), s, tail.P99)
        assert found == pytest.approx(LN100 * mean, rel=1e-6, abs=0)
    assert tail.p99_over_mean(rho, 1.0) == pytest.approx(LN100, rel=1e-9)


@pytest.mark.parametrize("rho", RHOS)
def test_the_mean_at_scv_1_is_the_engines_formula(rho: float) -> None:
    for s in (0.05, 0.065, 1.0, 8.0):
        assert tail.mean_response(s, rho, 1.0) == pytest.approx(s / (1.0 - rho), rel=1e-12)
    assert tail.queue_factor(rho, 1.0) == pytest.approx(1.0 / (1.0 - rho), rel=1e-12)


@pytest.mark.parametrize("rho", RHOS)
def test_deterministic_service_matches_the_closed_form(rho: float) -> None:
    s = 0.065
    expected = s if rho <= 0.01 else s + (tail.mean_wait(s, rho, 0.0) / rho) * math.log(100.0 * rho)
    assert tail.p99_response(s, rho, 0.0) == pytest.approx(expected, rel=1e-12)
    # The spec's ratio form: p99 / s = 1 + ln(100 rho) / (2 (1 - rho)).
    if rho > 0.01:
        assert tail.p99_response(s, rho, 0.0) / s == pytest.approx(
            1.0 + math.log(100.0 * rho) / (2.0 * (1.0 - rho)), rel=1e-12)
    # Bisection on the survival function agrees with it.
    found = tail._quantile(lambda t: tail.survival(t, s, rho, 0.0), s, tail.P99)
    assert found == pytest.approx(expected, rel=1e-9)


def test_the_ratio_the_page_quotes() -> None:
    """'At 50% busy p99 is about 3.3 x the mean; at 90% it is 4.3 x' (c² = 0)."""
    assert tail.p99_over_mean(0.5, 0.0) == pytest.approx(3.275, abs=0.001)
    assert tail.p99_over_mean(0.9, 0.0) == pytest.approx(4.273, abs=0.001)
    assert tail.p99_over_mean(0.5, 1.0) == pytest.approx(4.605, abs=0.001)


def test_p99_rises_with_load_and_with_variability() -> None:
    for scv in SCVS:
        values = [tail.p99_response(1.0, rho, scv) for rho in RHOS]
        assert all(b >= a for a, b in zip(values, values[1:])), (scv, values)
        assert values[-1] > values[0]
    for rho in RHOS:
        values = [tail.p99_response(1.0, rho, scv) for scv in SCVS]
        assert all(b >= a - 1e-9 for a, b in zip(values, values[1:])), (rho, values)
        means = [tail.mean_response(1.0, rho, scv) for scv in SCVS]
        assert all(b >= a for a, b in zip(means, means[1:]))


def test_below_scv_1_the_tail_grows_faster_than_the_mean() -> None:
    """The lesson: p99 / mean climbs toward the knee whenever c² < 1, and is
    flat only for exponential service."""
    for scv in (0.0, 0.25, 0.5, 0.75):
        ratios = [tail.p99_over_mean(rho, scv) for rho in (0.2, 0.5, 0.8, 0.9, 0.98)]
        assert all(b > a for a, b in zip(ratios, ratios[1:])), (scv, ratios)
        assert ratios[-1] < LN100
    flat = [tail.p99_over_mean(rho, 1.0) for rho in (0.2, 0.5, 0.8, 0.9, 0.98)]
    assert max(flat) - min(flat) < 1e-9


def test_survival_is_a_survival_function() -> None:
    for scv in SCVS:
        for rho in RHOS:
            last = 1.0
            assert tail.survival(-1.0, 1.0, rho, scv) == 1.0
            for i in range(0, 400):
                v = tail.survival(i * 0.25, 1.0, rho, scv)
                assert 0.0 <= v <= last + 1e-12, (scv, rho, i)
                last = v


def test_the_closed_form_convolution_matches_a_numeric_integral() -> None:
    """P(S + W > t) = P(S > t) + rho * Int_0^t f_S(x) exp(-theta (t - x)) dx,
    by the midpoint rule, against the incomplete-gamma form."""
    for scv in (0.25, 0.5, 0.9):
        k, b = 1.0 / scv, scv
        for rho in (0.1, 0.5, 0.9):
            theta = tail.wait_rate(1.0, rho, scv)
            for t in (0.5, 2.0, 7.0):
                n = 40000
                h = t / n
                acc = 0.0
                for i in range(n):
                    x = (i + 0.5) * h
                    f = math.exp((k - 1) * math.log(x) - x / b - math.lgamma(k) - k * math.log(b))
                    acc += f * math.exp(-theta * (t - x)) * h
                expected = (1.0 - tail.gamma_p(k, t / b)) + rho * acc
                assert tail.survival(t, 1.0, rho, scv) == pytest.approx(expected, abs=2e-6)


def test_gamma_p_known_values() -> None:
    assert tail.gamma_p(1.0, 2.0) == pytest.approx(1.0 - math.exp(-2.0), rel=1e-13)
    assert tail.gamma_p(2.0, 3.0) == pytest.approx(1.0 - 4.0 * math.exp(-3.0), rel=1e-13)
    assert tail.gamma_p(0.5, 0.5) == pytest.approx(math.erf(math.sqrt(0.5)), rel=1e-12)
    assert tail.gamma_p(4.0, 0.0) == 0.0
    assert tail.gamma_p(1000.0, 1000.0) == pytest.approx(0.5042052, abs=1e-6)


def test_inputs_outside_the_derivation_are_refused() -> None:
    for bad in ((1.0, 0.5), (-0.1, 0.5), (0.5, 1.5), (0.5, -0.1)):
        with pytest.raises(ValueError):
            tail.p99_response(1.0, *bad)
    with pytest.raises(ValueError):
        tail.p_response(1.0, 0.5, 1.0, hold=1.0, hold_fraction=1.5)


# --- What the engine adds: rebuild scale, write-only hold, blip --------------

def test_scale_and_shift_move_the_quantile_the_obvious_way() -> None:
    base = tail.p_response(0.065, 0.7, 0.5)
    assert tail.p_response(0.065, 0.7, 0.5, scale=1.6) == pytest.approx(1.6 * base, rel=1e-9)
    assert tail.p_response(0.065, 0.7, 0.5, shift=0.2) == pytest.approx(base + 0.2, rel=1e-12)


def test_a_hold_only_writes_pay_is_a_mixture_not_a_shift() -> None:
    s, rho, hold = 0.065, 0.4, 3.0
    queue = tail.p99_response(s, rho, 1.0)
    # Fewer than 1% of requests are writes: the 99th percentile is a read
    # and never sees the round trip.
    assert tail.p_response(s, rho, 1.0, hold=hold, hold_fraction=0.005) < hold
    # 30% writes: p99 is past the round trip. Exactly: among writes, the
    # share 0.01/0.3 is slower, and reads that slow are vanishingly rare.
    got = tail.p_response(s, rho, 1.0, hold=hold, hold_fraction=0.3)
    mean_q = s / (1.0 - rho)
    assert got == pytest.approx(hold + mean_q * math.log(0.3 / 0.01), rel=1e-6)
    assert got > hold
    assert got < hold + queue                 # less than a shift of everything
    # All writes: now it is a shift.
    assert tail.p_response(s, rho, 1.0, hold=hold, hold_fraction=1.0) == pytest.approx(hold + queue, rel=1e-9)
    # Monotone in the write share.
    values = [tail.p_response(s, rho, 0.5, hold=hold, hold_fraction=w) for w in (0, 0.005, 0.02, 0.1, 0.3, 0.7, 1)]
    assert all(b >= a for a, b in zip(values, values[1:]))


def test_the_mixture_quantile_matches_sampling_the_same_model() -> None:
    """Bisection on the mixture's survival function, against 400,000 draws
    of scale * (S + W) + B * hold + shift from a seeded generator."""
    rng = random.Random(3)
    cases = [
        (0.065, 0.4, 1.0, 1.0, 3.0, 0.3, 0.0),
        (0.065, 0.9, 0.5, 1.6, 3.0, 0.3, 0.2),
        (0.065, 0.9, 0.0, 1.0, 3.0, 0.005, 0.0),
        (0.1, 0.6, 0.25, 1.0, 0.5, 0.02, 0.0),
    ]
    n = 400_000
    for s, rho, scv, scale, hold, w, shift in cases:
        theta = tail.wait_rate(s, rho, scv)
        draws = []
        for _ in range(n):
            service = s if scv == 0 else rng.gammavariate(1.0 / scv, s * scv)
            wait = rng.expovariate(theta) if rng.random() < rho else 0.0
            draws.append(scale * (service + wait) + (hold if rng.random() < w else 0.0) + shift)
        draws.sort()
        sampled = draws[int(0.99 * n)]
        model = tail.p_response(s, rho, scv, scale=scale, hold=hold, hold_fraction=w, shift=shift)
        assert model == pytest.approx(sampled, rel=0.01), (s, rho, scv, scale, hold, w, shift)


# --- The approximation against the truth ------------------------------------

def md1_wait_cdf(t: float, rho: float) -> float:
    """Exact P(W <= t) for M/D/1 with unit service (Erlang 1909):
    (1 - rho) * sum_{j=0}^{floor(t)} (-rho (t - j))^j / j! * exp(rho (t - j)).
    The series alternates with huge terms, hence 300-digit decimals."""
    getcontext().prec = 300
    lam, tt = Decimal(repr(rho)), Decimal(repr(t))
    total = Decimal(0)
    for j in range(int(t) + 1):
        x = lam * (tt - j)
        total += (Decimal(1) if j == 0 else (-x) ** j) / Decimal(math.factorial(j)) * x.exp()
    return float((1 - lam) * total)


@functools.lru_cache(maxsize=None)
def md1_p99(rho: float) -> float:
    if 1.0 - md1_wait_cdf(0.0, rho) <= 0.01:
        return 1.0
    # The model is never more than 20% low, so twice its answer brackets.
    lo, hi = 0.0, 2.0 * tail.p99_response(1.0, rho, 0.0)
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if 1.0 - md1_wait_cdf(mid, rho) <= 0.01:
            hi = mid
        else:
            lo = mid
    return 1.0 + hi


#: rho -> (exact M/D/1 p99 in service times, model error in percent).
MD1_EXACT = {
    0.02: (1.5076, -10.2),
    0.05: (1.8249, +1.2),
    0.1: (1.9531, +16.7),
    0.2: (2.4344, +18.0),
    0.3: (2.8909, +18.6),
    0.5: (4.3363, +13.3),
    0.8: (11.3559, +5.3),
    0.9: (22.8982, +2.6),
    0.95: (45.9378, +1.3),
    0.98: (115.0232, +0.5),
}


@pytest.mark.parametrize("rho", sorted(MD1_EXACT))
def test_against_the_exact_md1_queue(rho: float) -> None:
    exact, err_pct = MD1_EXACT[rho]
    truth = md1_p99(rho)
    assert truth == pytest.approx(exact, abs=5e-4)
    model = tail.p99_response(1.0, rho, 0.0)
    assert 100.0 * (model / truth - 1.0) == pytest.approx(err_pct, abs=0.1)


def test_where_the_model_errs_high_and_where_it_does_not() -> None:
    """High from 5% busy to the clamp for constant service, never by more
    than 19%, and closing on the truth toward the knee. Below 5% busy it
    reads low, which is what the page and tail.py say."""
    errs = {rho: tail.p99_response(1.0, rho, 0.0) / md1_p99(rho) - 1.0 for rho in MD1_EXACT}
    assert all(0.0 < e < 0.19 for rho, e in errs.items() if rho >= 0.05), errs
    assert errs[0.02] < 0
    knee = [errs[r] for r in (0.3, 0.5, 0.8, 0.9, 0.95, 0.98)]
    assert all(b < a for a, b in zip(knee, knee[1:]))


def lindley(rho: float, scv: float, n: int = 2_000_000, seed: int = 7) -> tuple[float, float]:
    """Mean and p99 response of a simulated single-server queue, unit mean
    service, Poisson arrivals: W' = max(0, W + S - A)."""
    rng = random.Random(seed)
    wait = 0.0
    out = []
    for _ in range(n):
        if scv == 0.0:
            service = 1.0
        elif scv == 1.0:
            service = rng.expovariate(1.0)
        else:
            service = rng.gammavariate(1.0 / scv, scv)
        out.append(wait + service)
        wait = max(0.0, wait + service - rng.expovariate(rho))
    out.sort()
    return sum(out) / n, out[int(0.99 * n)]


#: (c², rho, lowest and highest model error in percent the row may show).
#: The first six are the DCI-070 spec's table (its errors +18, +14, +6, +2, 0,
#: +1), with room for the sampling noise of a correlated queue at 90% busy;
#: the Gamma rows show the model between its two exact ends.
LINDLEY_ROWS = [
    (0.0, 0.2, 16.0, 20.0),
    (0.0, 0.5, 11.0, 16.0),
    (0.0, 0.8, 3.0, 9.0),
    (0.0, 0.9, 0.0, 7.0),
    (1.0, 0.5, -1.5, 1.5),
    (1.0, 0.9, -4.0, 5.0),
    (0.5, 0.5, 1.0, 7.0),
    (0.5, 0.9, -2.0, 7.0),
    (0.25, 0.5, 4.0, 11.0),
]


@pytest.mark.skipif(
    not os.environ.get("TAIL_SLOW"),
    reason="about a minute: set TAIL_SLOW=1 to re-run the Lindley simulation",
)
@pytest.mark.parametrize("scv,rho,lo,hi", LINDLEY_ROWS)
def test_against_a_seeded_lindley_simulation(scv: float, rho: float, lo: float, hi: float) -> None:
    sim_mean, sim_p99 = lindley(rho, scv)
    assert sim_mean == pytest.approx(tail.mean_response(1.0, rho, scv), rel=0.02)
    err_pct = 100.0 * (tail.p99_response(1.0, rho, scv) / sim_p99 - 1.0)
    assert lo <= err_pct <= hi, (scv, rho, sim_mean, sim_p99, err_pct)


# --- The engine -------------------------------------------------------------

def test_fixed_is_the_default_and_is_three_times_the_mean() -> None:
    assert Scenario().queue_tail == "fixed" and Scenario().service_scv is None
    for label, scenario in scenarios():
        trace, _, _ = simulate(scenario)
        for s in trace:
            assert s.p99_ms == pytest.approx(s.latency_ms * C("p99_multiplier"), abs=0.0016), (label, s.t_h)


def test_every_product_carries_a_flagged_scv_of_one() -> None:
    for product in ("powerstore", "powermax", "powerscale", "objectscale", "powerflex", "exascale"):
        c = CONSTANTS[f"service_scv_{product}"]
        assert c.value == 1.0 and c.estimated and "estimate" in c.source
    assert CONSTANTS["p99_multiplier"].estimated


@pytest.mark.parametrize("label,scenario", scenarios(), ids=[s[0] for s in scenarios()])
def test_pk_at_scv_1_leaves_everything_but_p99_alone(label: str, scenario: Scenario) -> None:
    fixed, fixed_log, fixed_summary = simulate(scenario)
    pk, pk_log, pk_summary = simulate(with_tail(scenario))
    explicit, _, _ = simulate(with_tail(scenario, 1.0))
    assert pk == explicit
    assert pk_log == fixed_log and pk_summary == fixed_summary
    assert len(pk) == len(fixed)
    for a, b in zip(fixed, pk):
        assert a.model_dump(exclude={"p99_ms"}) == b.model_dump(exclude={"p99_ms"}), (label, a.t_h)


@pytest.mark.parametrize("label,scenario", scenarios(), ids=[s[0] for s in scenarios()])
def test_pk_at_scv_1_p99_is_ln100_times_the_queue_part(label: str, scenario: Scenario) -> None:
    """4.605 x the mean on every tick where nothing is added to the queue;
    with an SRDF round trip or a blip, 4.605 x the queue part is a floor."""
    trace, _, _ = simulate(with_tail(scenario))
    plain = 0
    for s in trace:
        if not s.online:
            assert s.p99_ms == 0.0
            continue
        queue_part = s.service_ms * s.queue_factor * s.rebuild_factor
        if s.added_ms == 0.0:
            plain += 1
            assert s.p99_ms == pytest.approx(LN100 * queue_part, abs=0.0006), (label, s.t_h)
            assert s.p99_ms == pytest.approx(4.605 * s.latency_ms, abs=0.0035), (label, s.t_h)
        else:
            assert s.p99_ms >= LN100 * queue_part - 0.0006, (label, s.t_h)
    # Both run sync SRDF at a distance for every hour.
    if label not in ("sync-distance", "one-thread-commit-log"):
        assert plain > 0


@pytest.mark.parametrize("scv", [0.0, 0.25, 0.5])
def test_pk_below_scv_1_follows_the_tail_module(scv: float) -> None:
    for label, scenario in scenarios():
        trace, _, _ = simulate(with_tail(scenario, scv))
        base, _, _ = simulate(scenario)
        for s, b in zip(trace, base):
            if not s.online or s.added_ms != 0.0:
                continue
            rho = min(s.iops_demand_k / s.iops_capacity_k, C("rho_clamp"))
            # iops fields are rounded to 0.1k; allow for it.
            assert s.queue_factor == pytest.approx(tail.queue_factor(rho, scv), rel=2e-2), (label, s.t_h)
            assert s.latency_ms <= b.latency_ms + 1e-9      # less variable service, shorter queue
            # The engine's own identity still holds (test_knee.py's).
            assert s.latency_ms == pytest.approx(s.service_ms * s.queue_factor * s.rebuild_factor, abs=0.002)
    # One hour by hand: find-the-knee at 600k of 800k, service 0.06 ms.
    knee, _, _ = simulate(with_tail(GUIDED["find-the-knee"].scenario, scv))
    h = knee[47]
    assert (h.iops_demand_k, h.iops_capacity_k, h.service_ms) == (600.0, 800.0, 0.06)
    assert h.latency_ms == pytest.approx(tail.mean_response(0.06, 0.75, scv), abs=0.0006)
    assert h.p99_ms == pytest.approx(tail.p99_response(0.06, 0.75, scv), abs=0.0006)
    if scv == 0.0:
        closed = 0.06 * (1.0 + math.log(75.0) / (2.0 * 0.25))
        assert h.p99_ms == pytest.approx(closed, abs=0.0006)


def test_the_tail_grows_faster_than_the_mean_up_the_knee() -> None:
    """find-the-knee steps demand up a fixed ceiling. With c² = 0 the ratio
    p99 / mean rises with each step; with the fixed model it cannot."""
    scenario = GUIDED["find-the-knee"].scenario
    trace, _, _ = simulate(with_tail(scenario, 0.0))
    seen: dict[float, float] = {}
    for s in trace:
        if s.online and not s.saturated and s.added_ms == 0.0:
            seen[s.utilization_pct] = s.p99_ms / s.latency_ms
    loads = sorted(seen)
    assert len(loads) >= 3
    ratios = [seen[u] for u in loads]
    assert all(b > a for a, b in zip(ratios, ratios[1:])), list(zip(loads, ratios))
    fixed, _, _ = simulate(scenario)
    assert {round(s.p99_ms / s.latency_ms, 1) for s in fixed if s.online} == {3.0}


def test_sync_replication_puts_p99_past_the_round_trip() -> None:
    """300 km is a 3 ms round trip that 30% of requests wait for. The mean
    gains 0.9 ms; the 99th percentile is a write, so it is past 3 ms."""
    scenario = GUIDED["sync-distance"].scenario
    fixed, _, _ = simulate(scenario)
    pk, _, _ = simulate(with_tail(scenario))
    checked = 0
    for a, b in zip(fixed, pk):
        if not b.online or b.srdf_latency_ms == 0.0:
            continue
        write_frac = 1.0 - scenario.workload.read_pct / 100.0
        hold = scenario.config.distance_km * C("srdf_ms_per_km") * 2.0
        if abs(b.srdf_latency_ms - hold * write_frac) > 1e-3:
            continue                       # a set-workload event changed the mix
        checked += 1
        assert b.latency_ms == a.latency_ms
        assert b.p99_ms > hold
        blip = b.added_ms - b.srdf_latency_ms
        expected = tail.p_response(
            b.service_ms, 1.0 - 1.0 / b.queue_factor, 1.0,
            scale=b.rebuild_factor, hold=hold, hold_fraction=write_frac, shift=blip,
        )
        assert b.p99_ms == pytest.approx(expected, abs=0.002)
    assert checked > 0


def test_no_lab_outcome_depends_on_the_tail_model() -> None:
    """Every lab's reference solution passes, and the SRDF lab's start
    (sync across 300 km) fails its p99 criterion, under "fixed" and under
    "pk" at c² of 1, 0.5 and 0. Recorded for the decision on the default."""
    from app.labs import REFERENCE_SOLUTIONS, _PIPE_START, grade_scenario

    def p99_passed(result) -> bool:
        return next(c.passed for c in result.criteria if c.id == "p99")

    variants = [{"queue_tail": "fixed", "service_scv": None}] + [
        {"queue_tail": "pk", "service_scv": scv} for scv in (None, 1.0, 0.5, 0.0)
    ]
    for update in variants:
        for lab_id, scenario in REFERENCE_SOLUTIONS.items():
            assert grade_scenario(lab_id, scenario.model_copy(update=update)).passed, (lab_id, update)
        start = grade_scenario("burst-fits-the-pipe", _PIPE_START.model_copy(update=update))
        assert not start.passed and not p99_passed(start), update
    # The numbers behind that, at the lab's start: 300 km of sync SRDF.
    fixed, _, _ = simulate(_PIPE_START)
    pk, _, _ = simulate(with_tail(_PIPE_START))
    assert max(s.p99_ms for s in fixed) == 2.959
    assert max(s.p99_ms for s in pk) == 3.294
    ref = REFERENCE_SOLUTIONS["burst-fits-the-pipe"]
    assert max(s.p99_ms for s in simulate(ref)[0]) == 0.231
    assert max(s.p99_ms for s in simulate(with_tail(ref))[0]) == 0.354


def test_tail_module_is_pure_and_the_engine_stays_pure() -> None:
    assert_engine_is_pure(tail)
    assert_engine_is_pure(engine_module)


def test_the_scv_dial_is_bounded_to_where_the_derivation_holds() -> None:
    from pydantic import ValidationError

    for bad in (-0.01, 1.01, 4):
        with pytest.raises(ValidationError):
            Scenario(queue_tail="pk", service_scv=bad)
    with pytest.raises(ValidationError):
        Scenario(queue_tail="exact")


# --- The frames the TypeScript port is tested against ------------------------

def build() -> dict:
    grid = []
    for scv in (0.0, 0.1, 0.25, 0.5, 0.9, 1.0):
        for rho in (0.0, 0.005, 0.02, 0.1, 0.3, 0.5, 0.75, 0.9, 0.98):
            grid.append({
                "scv": scv, "rho": rho,
                "queueFactor": round(tail.queue_factor(rho, scv), 9),
                "p99": round(tail.p99_response(1.0, rho, scv), 9),
                "ratio": round(tail.p99_over_mean(rho, scv), 9),
                "survivalAt3": round(tail.survival(3.0, 1.0, rho, scv), 12),
            })
    ticks = []
    for label, scv, hours in (
        ("find-the-knee", 0.0, (10, 47, 50, 60)),
        ("find-the-knee", 0.5, (47, 50)),
        ("controller-failover", 1.0, (23, 30)),
        ("scale-out-rebuild", 0.25, (2, 6, 20)),
    ):
        trace, _, _ = simulate(with_tail(GUIDED[label].scenario, scv))
        for h in hours:
            s = trace[h]
            ticks.append({
                "scenario": label, "scv": scv, "tH": s.t_h, "online": s.online,
                "iopsCapacityK": s.iops_capacity_k, "iopsDemandK": s.iops_demand_k,
                "latencyMs": s.latency_ms, "p99Ms": s.p99_ms,
                "serviceMs": s.service_ms, "queueFactor": s.queue_factor,
                "rebuildFactor": s.rebuild_factor, "addedMs": s.added_ms,
                "rhoClamp": s.rho_clamp, "saturated": s.saturated,
                "rebuilding": s.rebuilding,
            })
    return {"fixedMultiplier": C("p99_multiplier"), "grid": grid, "ticks": ticks}


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_tail_frames_are_what_the_module_gives() -> None:
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.exists(), "frontend/test/fixtures/tail.json is missing; see this file's docstring"
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/tail.json is stale; see this file's docstring"
    )
    assert FIXTURE.stat().st_size < 30_000
