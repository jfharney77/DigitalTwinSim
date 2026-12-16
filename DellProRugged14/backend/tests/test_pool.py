"""The spare pool (TI-023): the claims the page makes, checked on the model."""

from __future__ import annotations

import random

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from twinkit.testing import assert_engine_is_pure

import app.pool as module
from app.engine import HANDOVER_WH, PACK_WH_FULL, simulate
from app.main import app
from app.models import PoolRequest
from app.pool import (
    default_watts,
    first_shortage,
    pool,
    seconds_to_soc,
    shift_stretches,
    soc_after,
    trace_pulls,
)

client = TestClient(app)


def _request(**kw) -> PoolRequest:
    return PoolRequest(**kw)


def _drawn_crews(n: int) -> list[PoolRequest]:
    """Crews nobody wrote, the same ones on every run."""
    rng = random.Random(23)
    out = []
    for _ in range(n):
        laptops = rng.randint(1, 4)
        out.append(PoolRequest(
            laptops=laptops,
            shifts=rng.randint(1, 3),
            bays=rng.randint(1, 4),
            packs=rng.randint(2 * laptops, 2 * laptops + 10),
            charge_h=rng.choice([1.0, 2.0, 2.5, 4.0, 6.0]),
            outdoor_w=rng.choice([8.0, 17.0, 30.0]),
            cab_w=rng.choice([5.0, 8.5, 20.0]),
        ))
    return out


CREWS = _drawn_crews(60)


def _when(r: PoolRequest) -> float:
    t = first_shortage(r)
    return float("inf") if t is None else t


def test_the_pool_is_pure():
    assert_engine_is_pure(module)


def test_the_charge_curve_takes_the_stated_time_and_inverts():
    assert seconds_to_soc(0.0, 2.0) == 0.0
    assert seconds_to_soc(1.0, 2.0) == pytest.approx(7200.0)
    for soc in (0.05, 0.5, 0.8, 0.9, 0.99, 1.0):
        assert soc_after(seconds_to_soc(soc, 2.0), 2.0) == pytest.approx(soc)
    # The taper: the last fifth takes longer than any fifth before it.
    assert (seconds_to_soc(1.0, 2.0) - seconds_to_soc(0.8, 2.0)
            > seconds_to_soc(0.8, 2.0) - seconds_to_soc(0.6, 2.0))


def test_the_default_shift_is_the_traces():
    shift = shift_stretches(*default_watts(), 1)
    trace = simulate()
    assert [(d, w) for d, w in shift] == [(s.duration_seconds, s.system_watts) for s in trace]
    assert sum(d * w for d, w in shift) / 3600 == pytest.approx(trace[-1].delivered_wh_total, abs=1e-3)


def test_three_shifts_fit_in_a_day():
    shift = shift_stretches(*default_watts(), 3)
    assert sum(d for d, _ in shift) == pytest.approx(8 * 3600)


def test_the_traces_two_pulls_are_handed_to_the_pool():
    pulls = trace_pulls()
    assert [p.pack for p in pulls] == ["A", "B"]
    # The pool hands over at exactly the threshold; the trace, checking at the
    # end of a stretch, pulls a little below it.
    for p in pulls:
        assert 0 < p.wh_left <= HANDOVER_WH
        assert HANDOVER_WH - p.wh_left < 0.5


def test_one_shift_two_spares_one_bay_never_runs_short():
    p = pool(_request(laptops=1, shifts=1, bays=1, packs=4))
    assert p.outcome == "steady"
    assert p.first_no_full_seconds is None and p.first_dark_seconds is None
    assert p.unserved_wh == 0


def test_too_few_bays_runs_out_and_says_when():
    p = pool(_request())          # three laptops, three shifts, one bay, ten packs
    assert p.outcome == "short"
    assert p.bay_bound > p.inputs.bays
    assert p.first_no_full_seconds == pytest.approx(13 * 3600, abs=120)
    # A machine goes dark on day two.
    assert 86_400 < p.first_dark_seconds < 2 * 86_400
    assert p.min_packs is None and p.min_bays == 2


def test_more_packs_only_postpone_a_shortage_of_bays():
    p = pool(_request(packs=40))
    assert p.outcome == "on_stock" and p.first_no_full_seconds is None
    assert p.min_packs is None
    # A week later the stock is gone anyway.
    run = module._Run(_request(packs=40), record=False)
    run.run(days=28)
    assert run.first_no_full is not None


def test_two_laptops_one_bay_three_shifts():
    """At Dell's two hours one bay can carry two laptops, so the shortage there
    is a shortage of packs; at 2.5 h the bay itself falls behind."""
    two_hours = pool(_request(laptops=2, packs=6))
    assert two_hours.first_no_full_seconds is not None
    assert two_hours.bay_bound < 1 and two_hours.min_packs == 7
    slower = pool(_request(laptops=2, packs=6, charge_h=2.5))
    assert slower.bay_bound > 1 and slower.min_packs is None
    assert slower.first_no_full_seconds is not None


@pytest.mark.parametrize("r", CREWS)
def test_energy_is_conserved(r):
    p = pool(r)
    assert p.charged_wh == pytest.approx(p.drawn_wh + p.stored_end_wh - p.stored_start_wh, abs=0.01)
    demand = p.daily_wh * p.days
    assert p.drawn_wh + p.unserved_wh == pytest.approx(demand, abs=0.2)
    for f in p.frames:
        assert [k.id for k in f.packs] == list(range(1, r.packs + 1))
        assert sum(k.where == "laptop" for k in f.packs) == 2 * r.laptops
        assert sum(k.where == "bay" for k in f.packs) <= r.bays
        assert all(0 <= k.percent <= 100 for k in f.packs)


@pytest.mark.parametrize("r", CREWS)
def test_another_bay_or_pack_never_brings_the_shortage_forward(r):
    before = _when(r)
    assert _when(r.model_copy(update={"bays": r.bays + 1})) >= before - 1e-6
    assert _when(r.model_copy(update={"packs": r.packs + 1})) >= before - 1e-6


@pytest.mark.parametrize("laptops,shifts", [(1, 3), (3, 3), (4, 2)])
def test_with_enough_bays_packs_stop_mattering(laptops, shifts):
    plenty = _request(laptops=laptops, shifts=shifts, bays=8, packs=60)
    p = pool(plenty)
    enough = 2 * laptops + p.peak_packs_charging_or_waiting
    for packs in (enough, enough + 1, enough + 5):
        q = pool(plenty.model_copy(update={"packs": packs}))
        assert q.first_no_full_seconds is None and q.swaps == p.swaps
    assert p.min_packs <= enough


def test_the_smallest_numbers_are_the_smallest():
    r = _request(bays=2)
    p = pool(r)
    assert p.min_packs is not None
    assert first_shortage(r.model_copy(update={"packs": p.min_packs})) is None
    assert first_shortage(r.model_copy(update={"packs": p.min_packs - 1})) is not None


def test_fewer_packs_than_bays_in_laptops_is_refused():
    with pytest.raises(ValidationError):
        _request(laptops=4, packs=6)
    assert client.get("/api/pool", params={"laptops": 4, "packs": 6}).status_code == 422
    assert client.get("/api/pool", params={"bays": 0}).status_code == 422


def test_get_and_post_agree_and_the_level_changes_only_words():
    body = _request().model_dump(by_alias=True)
    a = client.get("/api/pool").json()
    assert client.post("/api/pool", json=body).json() == a
    b = client.get("/api/pool", params={"level": 1}).json()
    assert b["intro"] != a["intro"] and b["verdict"] != a["verdict"]
    words = {"intro", "verdict", "assumptions"}
    assert {k: v for k, v in a.items() if k not in words} == {k: v for k, v in b.items() if k not in words}
