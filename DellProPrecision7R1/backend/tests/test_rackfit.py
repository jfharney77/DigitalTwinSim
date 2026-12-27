"""TI-021: how many 1U workstations one rack carries."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import rackfit
from app.engine import simulate
from app.main import app

client = TestClient(app)


def test_pure():
    assert_engine_is_pure(rackfit)


def test_watts_are_the_engines():
    by_phase = {s.phase: s.rack_watts for s in simulate()}
    assert rackfit.watts_per_machine(1.0) == by_phase["render"] == 504
    assert rackfit.watts_per_machine(0.0) == by_phase["interact"]
    assert rackfit.watts_per_machine(0.5) == (by_phase["render"] + by_phase["interact"]) / 2


def test_at_8_kw_power_binds():
    f = rackfit.fit(budget_kw=8.0)
    assert (f.machines, f.binding, f.empty_units) == (15, "power", 27)


def test_at_25_kw_space_binds():
    f = rackfit.fit(budget_kw=25.0)
    assert (f.machines, f.binding, f.empty_units) == (42, "space", 0)


def test_at_17_kw():
    assert rackfit.fit(budget_kw=17.3).machines == 34


def test_both_limits_at_once():
    f = rackfit.fit(rack_u=15, budget_kw=8.0)
    assert f.binding == "both" and f.machines == 15


def test_more_watts_never_fit_more():
    for feeds in rackfit.FEEDS:
        for budget in (5.0, 8.0, 25.0):
            counts = [rackfit.fit(budget_kw=budget, redundancy=feeds, watts=w).machines
                      for w in range(50, 801, 5)]
            assert counts == sorted(counts, reverse=True)
    shares = [rackfit.fit(share_rendering=s).machines for s in (0.0, 0.25, 0.5, 0.75, 1.0)]
    assert shares == sorted(shares, reverse=True)


def test_two_feeds_leave_one_feeds_derated_rating():
    f = rackfit.fit(budget_kw=8.0, redundancy="ab")
    assert f.usable_kw == pytest.approx(6.4)
    assert f.machines == 12
    with pytest.raises(ValueError):
        rackfit.fit(redundancy="abc")


def test_heat_is_the_watts_in():
    for f in rackfit.rackfit_response().choices:
        assert f.heat_kw == pytest.approx(f.machines * f.watts_per_machine / 1000, abs=1e-3)
        assert f.btu_per_hour == pytest.approx(f.heat_kw * 3412.14, abs=0.06)
        assert f.heat_kw <= f.usable_kw + 1e-9
        assert f.machines == min(f.fit_by_space, f.fit_by_power)


def test_a_count_on_the_average_says_when_everyone_at_once_is_over():
    f = rackfit.fit(share_rendering=0.0)
    assert f.over_budget_if_all_render
    assert f.all_rendering_kw == pytest.approx(f.machines * 0.504)
    assert not rackfit.fit().over_budget_if_all_render


def test_overnight_and_supply_losses():
    f = rackfit.fit()
    assert f.overnight_kw == pytest.approx(15 * 0.085)
    assert f.machines_at_the_wall == 14


def test_route():
    body = client.get("/api/rackfit").json()
    assert body["chosen"] is None
    assert body["default"]["machines"] == 15
    assert body["modelWatts"] == 504
    assert len(body["choices"]) == 4 * 5 * 2 * 4
    chosen = client.get("/api/rackfit?budget=25&watts=800&redundancy=ab").json()["chosen"]
    assert chosen["machines"] == 25
    assert client.get("/api/rackfit?share=2").status_code == 422
    assert client.get("/api/rackfit?watts=0").status_code == 422
    assert client.get("/api/rackfit?redundancy=c").status_code == 422


def test_levels_change_the_words_and_no_number():
    one, three, five = (client.get(f"/api/rackfit?level={n}").json() for n in (1, 3, 5))
    for key in ("intro", "captionPower", "captionSpace", "overnight"):
        assert len({one[key], three[key], five[key]}) == 3
    assert one["choices"] == three["choices"] == five["choices"]
