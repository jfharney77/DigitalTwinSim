"""DCI-369: what the supplies lose below 20% load. The fitted curve is the
twin's; the trace keeps the held figure and must not move."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import engine, losscurve
from app.engine import LOSS_FITS, PSU_SPECS, efficiency, simulate, wall_watts_for, year_kwh
from app.leveling import LEVELS
from app.main import app
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)
ROWS = {r.id: r for r in losscurve.loss_rows()}


def test_module_is_pure():
    assert_engine_is_pure(losscurve)


def test_hold_is_the_default_and_is_what_the_engine_always_did():
    for psu, spec in PSU_SPECS.items():
        for dc in range(0, spec.rated_watts + 1):
            assert efficiency(psu, dc) == efficiency(psu, dc, "hold")
            assert wall_watts_for(psu, dc) == wall_watts_for(psu, dc, "hold")
        assert year_kwh(psu) == year_kwh(psu, loss_model="hold")
    assert efficiency("500W", 60) == (90.0, False)
    with pytest.raises(ValueError):
        efficiency("500W", 60, "measured")


def test_fitted_changes_nothing_from_twenty_percent_up():
    for psu, spec in PSU_SPECS.items():
        first = spec.rated_watts // 5
        for dc in range(first, spec.rated_watts + 1):
            assert efficiency(psu, dc, "fitted") == efficiency(psu, dc, "hold")
        for dc in range(1, first):
            eff, published = efficiency(psu, dc, "fitted")
            assert published is False
            assert eff < spec.targets[0] + 0.25


@pytest.mark.parametrize("psu", list(PSU_SPECS))
def test_fitted_efficiency_rises_with_load_below_twenty_percent(psu):
    first = PSU_SPECS[psu].rated_watts // 5
    effs = [efficiency(psu, dc, "fitted")[0] for dc in range(1, first)]
    assert all(b > a for a, b in zip(effs, effs[1:]))


def test_the_coefficients():
    b, p = ROWS["300W"], ROWS["500W"]
    assert (b.fixed_watts, b.proportional_percent, b.square_per_kilowatt) == (8.61, 4.73, 0.478)
    assert b.exact and b.held_at_zero == []
    assert (p.fixed_watts, p.proportional_percent, p.square_per_kilowatt) == (8.78, 0.0, 0.212)
    assert not p.exact and p.held_at_zero == ["b"]
    for fit in LOSS_FITS.values():
        assert min(fit.a, fit.b, fit.c) >= 0.0


def test_residuals_at_dells_three_targets():
    assert [r.gap_points for r in ROWS["300W"].residuals] == [0.0, 0.0, 0.0]
    assert [r.gap_points for r in ROWS["500W"].residuals] == [0.18, -0.09, 0.01]
    assert [r.published_percent for r in ROWS["500W"].residuals] == [90.0, 92.0, 89.0]
    assert losscurve.loss_response().worst_gap_points == 0.18 < 0.25


def test_the_loads_table():
    def row(psu, load):
        r = next(x for x in ROWS[psu].loads if x.id == load)
        return (r.load_percent, r.published, r.hold_efficiency_percent, r.hold_wall_watts,
                r.fitted_efficiency_percent, r.fitted_wall_watts)

    assert row("300W", "standby") == (2.0, False, 82.0, 7.3, 40.2, 14.9)
    assert row("300W", "idle") == (20.0, True, 82.0, 73.2, 82.0, 73.2)
    assert row("300W", "work") == (33.3, True, 83.3, 120.0, 83.3, 120.0)
    assert row("500W", "standby") == (1.2, False, 90.0, 6.7, 40.6, 14.8)
    assert row("500W", "idle") == (12.0, False, 90.0, 66.7, 86.3, 69.5)
    # Office hours on the 500 W unit is exactly 20%: the published point.
    assert row("500W", "work") == (20.0, True, 90.0, 111.1, 90.0, 111.1)


def test_the_year_and_the_saving():
    """Whole watts, as the builds table counts: 2,080 h at work, 6,680 idle."""
    assert year_kwh("300W", loss_model="fitted") == round((2080 * 120 + 6680 * 73) / 1000) == 737
    assert wall_watts_for("500W", 60, "fitted") == 70
    assert year_kwh("500W", loss_model="fitted") == round((2080 * 111 + 6680 * 70) / 1000) == 698
    r = losscurve.loss_response()
    assert (r.saving_kwh_hold, r.saving_kwh_fitted) == (59, 39)
    assert (ROWS["300W"].year_kwh_hold_unrounded, ROWS["300W"].year_kwh_fitted_unrounded) == (738.4, 738.4)
    assert (ROWS["500W"].year_kwh_hold_unrounded, ROWS["500W"].year_kwh_fitted_unrounded) == (676.4, 695.6)
    assert (r.saving_kwh_hold_unrounded, r.saving_kwh_fitted_unrounded) == (61.9, 42.8)
    # The engine's own tables are the held ones.
    assert [s.year_kwh for s in engine.psu_rows()] == [737, 678]


def test_the_trace_still_holds_the_twenty_percent_figure():
    standby = next(s for s in simulate() if s.phase == "standby")
    assert (standby.efficiency_percent, standby.wall_watts, standby.efficiency_published) == (82.0, 7, False)


def test_every_number_the_intro_quotes():
    text = " ".join(
        client.get("/api/losscurve", params={"level": lv}).json()["intro"] for lv in LEVELS
    )
    for quoted in ("59", "39", "86.3%", "0.18 point", "8.61 W", "4.73%", "0.478", "8.78 W",
                   "0.212", "737 and 698", "70 W at the wall instead of 67", "69.5 W", "15 W"):
        assert quoted in text, quoted


def test_endpoint_levels_and_flags():
    answers = [client.get("/api/losscurve", params={"level": lv}).json() for lv in LEVELS]
    assert len({a["intro"] for a in answers}) == 5
    for a in answers:
        assert a["supplies"] == answers[2]["supplies"]
    plain = client.get("/api/losscurve").json()
    assert plain == answers[2]
    assert plain["savingKwhFitted"] == 39
    flags = {c["name"]: c["estimated"] for c in plain["constants"]}
    assert flags["Shape of the loss curve"] is True
    assert sum(1 for v in flags.values() if not v) == 2
