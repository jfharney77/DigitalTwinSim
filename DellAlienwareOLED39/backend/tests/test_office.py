"""The office day (DCI-259): reproduced from the engine's own ``drive()``."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from twinkit.testing import assert_engine_is_pure

from app import office
from app.engine import ELECTRONICS_ON_W, PEAK_NITS, drive
from app.main import app


def test_office_is_pure():
    assert_engine_is_pure(office)


@pytest.mark.parametrize("theme,nits,ceiling,average,watts,nit_hours", [
    ("light", 200, 465, 173.0, 110.5, 1384),
    ("dark", 200, 1300, 34.25, 41.1, 274),
    ("light", 120, 697, 103.8, 75.9, 830),
    ("dark", 120, 1300, 20.55, 34.3, 164),
    ("light", 400, 321, 278.9, 163.5, 2231),
])
def test_the_table(theme, nits, ceiling, average, watts, nit_hours):
    d = office.office_day(theme, nits)
    assert d.limiter_ceiling_nits == pytest.approx(ceiling, abs=0.6)
    assert d.average_nits == pytest.approx(average, abs=0.06)
    assert d.panel_watts == pytest.approx(watts, abs=0.06)
    assert d.nit_hours_per_day == pytest.approx(nit_hours, abs=0.6)


@pytest.mark.parametrize("page", [60, 70, 85, 95])
@pytest.mark.parametrize("nits", [50, 120, 200, 300, 400, 1300])
def test_dark_costs_less_and_the_sums_close(nits, page):
    light, dark = (office.office_day(t, nits, page_percent=page) for t in office.THEMES)
    assert dark.panel_watts < light.panel_watts
    assert dark.years_to_budget > light.years_to_budget
    for d in (light, dark):
        assert sum(p.fraction for p in d.patches) == pytest.approx(1)
        assert d.panel_watts == pytest.approx(d.emission_watts + ELECTRONICS_ON_W)
        assert d.average_nits == drive(office.office_picture(d.theme, nits, page))["average_nits"]


def test_limiter_holds_the_light_page_and_not_dark_text():
    light, dark = (office.office_day(t, 400) for t in office.THEMES)
    # By hand: the curve's last stretch is c = 600 - a, and a = 0.85 c + 6.
    assert light.peak_nits == pytest.approx(594 / 1.85)
    assert light.limiter_active and light.peak_nits < 400
    assert not dark.limiter_active and dark.peak_nits == 400
    # Dark text at 400 nits still lowers the ceiling available to a highlight.
    assert dark.limiter_ceiling_nits < PEAK_NITS


def test_years_fall_as_nit_hours_rise():
    years = [office.years_to_budget(x) for x in (100, 274, 1384, 2218)]
    assert years == sorted(years, reverse=True)


def test_aging_law_widens_the_gap_a_little():
    r = office.office_response()
    assert r.wear_ratio == pytest.approx(5.05, abs=0.01)
    assert r.wear_ratio < r.aging_ratio < 6


def test_endpoint():
    c = TestClient(app)
    assert c.get("/api/office").json() == c.get("/api/office?nits=200&page=85").json()
    assert c.get("/api/office?nits=10").status_code == 422
    assert c.get("/api/office?page=100").status_code == 422
