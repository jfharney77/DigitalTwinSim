"""The write-burst lab (DCI-135): a fluid model of the NVRAM write cache.

No server needed for the model checks: the closed forms are compared with a
fixed-step integrator, the spec's table is pinned, and the lab is shown to
leave the power-on and failover traces exactly as they were.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.writeburst as wb
from app.engine import simulate
from app.failover import simulate_node_loss
from app.leveling import leveled
from app.main import app as api
from app.models import FailoverResponse, PowerOnResponse
from app.failover import SCENARIO
from app.viz import VIZ
from twinkit.testing import assert_deterministic, assert_engine_is_pure

C = wb.CACHE_GB
H = wb.high_water()

# (burst GB/s, destage GB/s, burst seconds): fills and throttles, ends below
# the mark, ends inside the throttle, balanced, and destage faster.
GRID = [
    (6, 3, 20), (10, 3, 10), (6, 4, 20), (8, 6, 15), (4, 3, 30),
    (6, 3, 3), (7, 3, 2.5), (6, 3, 4.7), (6, 6, 5), (6, 8, 5),
]


def case(response, data_id, nodes=2):
    return next(c for c in response.cases if c.data_id == data_id and c.nodes == nodes)


# --- the module --------------------------------------------------------------


def test_the_lab_module_is_pure_and_deterministic():
    assert_engine_is_pure(wb)
    assert_deterministic(wb.simulate_burst)


def test_the_constants_are_the_specs():
    assert (C, H) == (16.0, 12.0)
    assert wb.TIER_WRITE_GB_S == 3.0
    assert wb.REDUCTION_GB_S_PER_NODE * wb.NODES == 8.0
    assert (wb.DEFAULT_RATE_GB_S, wb.DEFAULT_LENGTH_S) == (6, 60)


def test_destage_is_the_drives_times_reduction_capped_by_the_nodes():
    assert wb.destage_rate(1.0) == 3.0
    assert wb.destage_rate(2.0) == 6.0
    assert wb.destage_rate(5.0) == 8.0
    assert wb.limited_by(1.0) == wb.limited_by(2.0) == "drives"
    assert wb.limited_by(5.0) == "reduction"


# --- closed form against the integrator --------------------------------------


@pytest.mark.parametrize("lam,mu,length", GRID)
def test_closed_form_matches_the_integrator(lam, mu, length):
    """Level and acknowledged data, at the end of the burst, partway through
    the drain, and (where it throttles) inside the throttle."""
    marks = [length, length + 1.0, length + 30.0]
    t_h = wb.time_to_high_water(lam, mu)
    if t_h is not None and t_h + 0.5 < length:
        marks.append(t_h + 0.5)
    # The integrator's clock is whole steps, so compare on its grid.
    for t_end in (round(m, 3) for m in marks):
        burst = min(length, t_end)
        x, acked = wb.integrate(lam, mu, burst, t_end, dt=1e-3)
        assert x == pytest.approx(wb.level(t_end, lam, mu, burst), abs=1e-6)
        assert acked == pytest.approx(wb.acknowledged(lam, mu, burst), abs=1e-6)


def test_the_integrator_is_not_the_closed_form_in_disguise():
    """It must disagree with a wrong answer: a hard wall and the throttle
    differ inside the throttle."""
    x, acked = wb.integrate(6, 3, 4.7, 4.7)
    assert abs(acked - wb.acknowledged_hard_wall(6, 3, 4.7)) > 0.1
    assert x < C


# --- the throttle ------------------------------------------------------------


@pytest.mark.parametrize("lam,mu", [(6, 3), (10, 3), (6, 4), (20, 1)])
def test_the_cache_never_exceeds_its_capacity(lam, mu):
    for i in range(0, 6001):
        t = i * 0.05
        x = wb.level_during_burst(t, lam, mu)
        assert 0.0 <= x <= C
    x, _ = wb.integrate(lam, mu, 60, 60, dt=1e-3)
    assert x <= C


@pytest.mark.parametrize("lam,mu", [(6, 3), (10, 3), (6, 4)])
def test_the_host_rate_is_continuous_at_the_high_water_mark(lam, mu):
    t_h = wb.time_to_high_water(lam, mu)
    assert wb.admitted_rate(H, lam, mu) == lam
    for eps in (1e-3, 1e-6, 1e-9):
        before = wb.host_rate(t_h - eps, lam, mu, 60)
        after = wb.host_rate(t_h + eps, lam, mu, 60)
        assert before == lam
        # The slope just past the mark is (lam - mu) / tau.
        assert lam - after <= 1.01 * eps * (lam - mu) / wb.time_constant(lam, mu) + 1e-12
    assert wb.admitted_rate(C, lam, mu) == mu


def test_the_host_rate_only_falls_and_ends_at_the_destage_rate():
    rates = [wb.host_rate(i * 0.01, 6, 3, 60) for i in range(6001)]
    assert all(a >= b for a, b in zip(rates, rates[1:]))
    assert rates[0] == 6 and rates[-1] == pytest.approx(3.0, abs=1e-9)


@pytest.mark.parametrize("lam,mu", [(6, 3), (10, 3), (6, 4)])
def test_excess_admitted_after_the_mark_is_c_minus_h(lam, mu):
    """Finite burst: exactly x(T) - H. Long burst: C - H."""
    t_h = wb.time_to_high_water(lam, mu)
    tau = wb.time_constant(lam, mu)
    assert wb.excess_after_high_water(lam, mu, t_h + 40 * tau) == pytest.approx(C - H, abs=1e-9)
    # Independently: integrate (a - mu) from t_H to T.
    length = round(t_h + 2 * tau, 3)  # on the integrator's grid
    whole = wb.integrate(lam, mu, length, length, dt=1e-3)[1]
    to_mark = lam * t_h
    assert whole - to_mark - mu * (length - t_h) == pytest.approx(
        wb.excess_after_high_water(lam, mu, length), abs=1e-6
    )
    assert wb.excess_after_high_water(lam, mu, length) == pytest.approx(
        (C - H) * (1 - math.exp(-(length - t_h) / tau)), abs=1e-9
    )


@pytest.mark.parametrize("lam,mu", [(6, 6), (6, 8), (2, 3), (3, 3)])
def test_a_burst_no_faster_than_destage_never_reaches_the_mark(lam, mu):
    assert wb.time_to_high_water(lam, mu) is None
    assert wb.free_burst(lam, mu) is None
    assert all(wb.level_during_burst(t, lam, mu) == 0.0 for t in (0, 1, 60, 3600))
    x, acked = wb.integrate(lam, mu, 30, 30)
    assert x == 0.0 and acked == pytest.approx(lam * 30, abs=1e-6)


# --- the spec's table and its worked example ---------------------------------


def test_the_table_is_pinned():
    r = wb.simulate_burst(6, 60)
    one = case(r, "precompressed")
    assert (one.drr, one.destage_rate) == (1.0, 3.0)
    assert one.time_to_high_water_s == 4.0
    assert one.tau_s == pytest.approx(4 / 3, abs=1e-4)
    assert one.free_burst_s == pytest.approx(16 / 3, abs=1e-4)
    assert one.host_rate_after == 3.0
    assert one.drain_from_full_s == pytest.approx(16 / 3, abs=1e-4)
    assert one.fills and one.limited_by == "drives"

    two = case(r, "mixed")
    assert (two.drr, two.destage_rate, two.host_rate_after) == (2.0, 6.0, 6.0)
    five = case(r, "database")
    assert (five.drr, five.destage_rate, five.host_rate_after) == (5.0, 8.0, 6.0)
    assert five.limited_by == "reduction"
    for never in (two, five):
        assert not never.fills
        assert never.time_to_high_water_s is None and never.tau_s is None
        assert never.free_burst_s is None and never.drain_from_full_s is None
        assert never.peak_cache_gb == 0.0 and never.shortfall_percent == 0.0
        assert never.acknowledged_gb == never.offered_gb == 360.0


def test_the_sixty_second_example_is_196_of_360():
    # No throttle: 16/3 s at 6 GB/s, then the rest at 3 GB/s.
    free = 16 / 3
    assert 6 * free + 3 * (60 - free) == pytest.approx(196.0)
    assert wb.acknowledged_hard_wall(6, 3, 60) == pytest.approx(196.0)
    # The throttle admits the same total by the end of a long burst.
    assert wb.acknowledged(6, 3, 60) == pytest.approx(196.0, abs=1e-9)
    one = case(wb.simulate_burst(6, 60), "precompressed")
    assert one.offered_gb == 360.0
    assert one.acknowledged_gb == one.acknowledged_hard_wall_gb == 196.0
    assert round(one.average_rate, 2) == 3.27
    assert round(one.shortfall_percent) == 46
    assert "196 GB of the 360 GB" in one.verdict


def test_one_node_out_fills_the_five_to_one_burst_in_eight_seconds():
    """Half the reduction throughput: 4 GB/s against 6. The acknowledgement
    path is not in the model at all, so it cannot have changed."""
    assert wb.destage_rate(5.0, nodes=1) == 4.0
    assert wb.free_burst(6, wb.destage_rate(5.0, nodes=1)) == 8.0
    r = wb.simulate_burst(6, 60)
    healthy, degraded = case(r, "database"), case(r, "database", nodes=1)
    assert not healthy.fills and degraded.fills
    assert degraded.free_burst_s == 8.0 and degraded.host_rate_after == 4.0
    assert degraded.limited_by == "reduction"
    assert "same NVRAM drives" in degraded.verdict
    # Data that does not reduce was never limited by reduction: no change.
    a, b = case(r, "precompressed"), case(r, "precompressed", nodes=1)
    assert a.destage_rate == b.destage_rate == 3.0


# --- the answer the page draws -----------------------------------------------


@pytest.mark.parametrize("rate", wb.RATES_GB_S)
@pytest.mark.parametrize("length", wb.LENGTHS_S)
def test_every_dial_position_gives_a_drawable_answer(rate, length):
    r = wb.simulate_burst(rate, length)
    assert len(r.cases) == 2 * len(wb.DATA_TYPES)
    for c in r.cases:
        s = c.series
        assert len(s.times_s) == len(s.cache_gb) == len(s.host_rate) <= 32
        assert s.times_s == sorted(s.times_s) and s.times_s[0] == 0.0
        assert s.times_s[-1] <= r.horizon_s
        assert max(s.cache_gb) <= C and min(s.cache_gb) >= 0.0
        assert s.cache_gb[-1] == 0.0 and s.host_rate[-1] == 0.0
        assert max(s.host_rate) == rate
        assert c.acknowledged_gb <= c.offered_gb
        # The series is the model, not a drawing of its own (times and
        # levels are rounded to four places on the wire).
        for t, x in zip(s.times_s, s.cache_gb):
            assert x == pytest.approx(wb.level(t, rate, c.destage_rate, length), abs=1e-3)
        # Conservation: acknowledged = destaged during the burst + still cached.
        if c.fills:
            assert c.acknowledged_gb == pytest.approx(
                c.destage_rate * length + c.peak_cache_gb, abs=1e-3
            )


def test_every_constant_is_badged_an_estimate_with_a_unit_and_a_reason():
    r = wb.simulate_burst()
    assert {k.id for k in r.constants} == {"cache", "high-water", "tier-write", "reduction"}
    for k in r.constants:
        assert k.basis == "estimate", k.id  # nothing here was read from Dell
        assert k.unit and len(k.reasoning) > 40
    assert "estimate" in r.caveat and "holds for these rates only" in r.caveat


def test_the_static_site_has_every_dial_position():
    static = json.loads(
        (Path(__file__).resolve().parents[2] / "frontend" / "static.json").read_text()
    )
    assert static["params"]["rate"] == [str(v) for v in wb.RATES_GB_S]
    assert static["params"]["length"] == [str(v) for v in wb.LENGTHS_S]
    assert wb.DEFAULT_RATE_GB_S in wb.RATES_GB_S
    assert wb.DEFAULT_LENGTH_S in wb.LENGTHS_S


# --- the route ---------------------------------------------------------------


def test_the_route_serves_the_lab_and_levels_its_prose():
    client = TestClient(api)
    r = client.get("/api/writeburst")
    assert r.status_code == 200
    body = r.json()
    assert body == wb.simulate_burst().model_dump(by_alias=True, mode="json")
    assert body["rate"] == 6 and body["lengthS"] == 60
    assert client.get("/api/writeburst?rate=6&length=60&level=3").json() == body
    novice = client.get("/api/writeburst?level=1").json()
    expert = client.get("/api/writeburst?level=5").json()
    assert novice["explain"] != body["explain"] != expert["explain"]
    assert len("".join(novice["explain"])) > len("".join(expert["explain"]))
    # Only the prose moves with the level.
    assert novice["cases"] == body["cases"] == expert["cases"]
    assert client.get("/api/writeburst?rate=10&length=10").json()["rate"] == 10
    assert client.get("/api/writeburst?rate=0").status_code == 422
    assert client.get("/api/writeburst?length=601").status_code == 422


def test_the_lab_leaves_both_traces_as_they_were():
    """The lab is a third answer, not a change to the other two."""
    client = TestClient(api)
    before_on = client.get("/api/poweron").json()
    before_fail = client.get("/api/poweron?scenario=node-loss-failover").json()
    for rate in wb.RATES_GB_S:
        client.get(f"/api/writeburst?rate={rate}")
    assert client.get("/api/poweron").json() == before_on
    assert before_on == leveled(
        PowerOnResponse(trace=simulate(), viz=VIZ), 3
    ).model_dump(by_alias=True, mode="json")
    assert client.get("/api/poweron?scenario=node-loss-failover").json() == before_fail
    assert before_fail == leveled(
        FailoverResponse(scenario=SCENARIO, trace=simulate_node_loss()), 3
    ).model_dump(by_alias=True, mode="json")
