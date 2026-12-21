"""Why the audio cuts out: budget, fades, buffer and range (DCI-233)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import radio, radio_page, radio_tables
from app.engine import simulate
from app.leveling import LEVELS
from app.main import app
from app.radio import (
    BUDGET,
    BUFFERS,
    CALL_MS,
    CLEAR_VIEW,
    MOTIONS,
    MUSIC_MS,
    curve,
    distance_at_margin_m,
    doppler_hz,
    dropouts_per_min,
    exponential_tail_per_min,
    lcr_afd,
    margin_db,
    needed_margin,
    path_loss_1m_db,
    range_m,
    share_faded,
    with_values,
)
from app.radio_tables import COUNTS, CYCLES, MARGINS_DB, U_GRID
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)
FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "radio_fixture.json"
FD = {m.id: doppler_hz(m.speed_m_s) for m in MOTIONS}


@pytest.mark.parametrize("module", [radio, radio_page, radio_tables])
def test_modules_are_pure(module):
    assert_engine_is_pure(module)


def test_the_budget_is_the_specs():
    assert path_loss_1m_db() == pytest.approx(40.2, abs=0.01)
    assert margin_db(BUDGET, 1) == pytest.approx(41.8, abs=0.01)
    assert margin_db(BUDGET, 10) == pytest.approx(16.8, abs=0.01)
    assert FD["walking"] == pytest.approx(9.77, abs=0.01)
    assert FD["turning"] == pytest.approx(2.44, abs=0.01)
    assert FD["sitting"] == pytest.approx(0.41, abs=0.01)


def test_every_budget_figure_is_an_estimate_and_says_so():
    r = client.get("/api/radio").json()
    for row in [*r["budget"], *r["motions"], *r["buffers"]]:
        assert row["source"] == "estimate", row
    assert len(r["budget"]) == 4
    for row in r["budget"]:
        assert row["basis"]


@pytest.mark.parametrize("margin", [10, 15, 21])
@pytest.mark.parametrize("looks", [1, 2])
def test_the_closed_forms_agree_with_the_simulation(margin, looks):
    """Crossing rate within 2% everywhere the counts are large enough."""
    n = COUNTS[looks][0][MARGINS_DB.index(margin)]
    assert n > 1000
    lcr, afd = lcr_afd(margin, 1.0, looks)
    assert n / CYCLES[looks] == pytest.approx(lcr, rel=0.02)
    assert lcr * afd == pytest.approx(share_faded(margin, looks))


def test_mean_fade_length_agrees_with_the_simulation():
    """The mean length is the area under the share of fades that outlast u."""
    for margin in (10, 15):
        k = MARGINS_DB.index(margin)
        counts = [row[k] for row in COUNTS[1]]
        area = sum((b - a) * (p + q) / 2 for a, b, p, q in
                   zip(U_GRID, U_GRID[1:], counts, counts[1:])) / counts[0]
        assert area == pytest.approx(lcr_afd(margin, 1.0)[1], rel=0.05)


def test_the_exponential_tail_is_wrong_in_both_directions():
    """Too many dropouts at a moderate margin, too few at a strong one."""
    b = CALL_MS / 1000
    assert exponential_tail_per_min(15, FD["turning"], b) > 1.3 * dropouts_per_min(15, FD["turning"], b).per_cycle
    assert exponential_tail_per_min(20, FD["walking"], b) < 0.3 * dropouts_per_min(20, FD["walking"], b).per_cycle


def test_longer_buffers_and_stronger_signals_never_drop_more():
    for looks in CYCLES:
        for row, longer in zip(COUNTS[looks], COUNTS[looks][1:]):
            assert all(a >= b for a, b in zip(row, longer))
        for u in (0.0, 0.05, 0.3907, 1.0, 2.9):
            rates = [p.per_cycle for p in curve(u, looks)][4 - looks // 2:]
            assert rates == sorted(rates, reverse=True), (looks, u)


@pytest.mark.parametrize("looks", [1, 2, 4])
@pytest.mark.parametrize("motion", list(FD))
def test_range_grows_with_the_buffer(motion, looks):
    ranges = [range_m(BUDGET, FD[motion], b.ms / 1000, looks) for b in BUFFERS]
    assert ranges == sorted(ranges)


def test_range_shrinks_with_body_loss_and_by_the_stated_factor():
    for ms in (CALL_MS, MUSIC_MS):
        a = range_m(BUDGET, FD["walking"], ms / 1000)
        b = range_m(with_values(BUDGET, body_db=12.5), FD["walking"], ms / 1000)
        assert a / b == pytest.approx(10 ** 0.1)


@pytest.mark.parametrize("looks", [1, 4])
def test_a_call_reaches_less_far_than_music_and_turning_less_than_walking(looks):
    r = {(m, b): range_m(BUDGET, FD[m], b / 1000, looks)
         for m in FD for b in (CALL_MS, MUSIC_MS)}
    for m in FD:
        assert r[m, CALL_MS] < r[m, MUSIC_MS]
    for b in (CALL_MS, MUSIC_MS):
        assert r["sitting", b] < r["turning", b] < r["walking", b]


def test_the_ranges_on_the_page():
    def at(motion, ms, looks=1):
        return range_m(BUDGET, FD[motion], ms / 1000, looks)

    assert 8 < at("walking", CALL_MS) < 9.5
    assert at("walking", CALL_MS) == pytest.approx(8.27, abs=0.05)
    assert at("turning", CALL_MS) == pytest.approx(4.21, abs=0.05)
    assert at("walking", MUSIC_MS) == pytest.approx(25.8, abs=0.3)
    assert at("turning", MUSIC_MS) == pytest.approx(11.9, abs=0.2)
    assert at("walking", CALL_MS, 4) == pytest.approx(30.7, abs=0.5)
    assert at("turning", CALL_MS, 4) == pytest.approx(22.1, abs=0.5)


def test_the_range_is_where_the_rate_reaches_the_target():
    for motion, fd in FD.items():
        for b in BUFFERS:
            for looks in (1, 4):
                need = needed_margin(fd, b.ms / 1000, looks)
                d = range_m(BUDGET, fd, b.ms / 1000, looks)
                assert margin_db(BUDGET, d) == pytest.approx(need.margin_db)
                if not need.floor:
                    rate = dropouts_per_min(need.margin_db, fd, b.ms / 1000, looks)
                    assert rate.per_cycle == pytest.approx(radio.TARGET_PER_MIN), (motion, b.ms, looks)


def test_below_0_db_there_is_no_dropout_count():
    far = 1.01 * distance_at_margin_m(BUDGET, 0)
    assert dropouts_per_min(margin_db(BUDGET, far), FD["walking"], 0.04) is None
    now = client.get("/api/radio?distance=60").json()["now"]
    assert now["marginDb"] < 0 and now["dropoutsPerMin"] is None


def test_dells_30_m_is_consistent_with_a_clear_view():
    at_30 = margin_db(CLEAR_VIEW, 30)
    assert at_30 == pytest.approx(22.3, abs=0.1)
    assert at_30 > needed_margin(FD["walking"], CALL_MS / 1000).margin_db
    assert at_30 < needed_margin(FD["turning"], CALL_MS / 1000).margin_db


def test_multipoint_costs_under_a_tenth():
    assert 0.05 < radio_page.MULTIPOINT_RISE < 0.10


def test_every_page_case_is_counted_not_carried_on_at_the_target():
    """The quoted ranges rest on counted cells. The still wearer with a short
    buffer needs more margin than the table holds, and is flagged."""
    carried = {(m, b.ms) for m, fd in FD.items() for b in BUFFERS
               if not needed_margin(fd, b.ms / 1000).counted}
    assert carried == {("turning", 20), ("sitting", 20), ("sitting", 40)}


def test_the_endpoint_checks_its_inputs():
    for bad in ("motion=running", "buffer=10", "buffer=400", "distance=0", "body=-1", "looks=3"):
        assert client.get(f"/api/radio?{bad}").status_code == 422, bad
    r = client.get("/api/radio?motion=turning&buffer=200&distance=8&body=5&looks=4").json()
    assert (r["now"]["motion"], r["now"]["bufferMs"], r["now"]["looks"]) == ("turning", 200, 4)
    assert r["now"]["marginDb"] == pytest.approx(24.2, abs=0.1)


def test_every_level_names_the_estimate_and_no_figure_reaches_the_trace():
    for level in LEVELS:
        r = client.get(f"/api/radio?level={level}").json()
        assert "estimate" in r["estimateNote"].lower()
        assert "estimate" in (r["intro"] + r["estimateNote"] + r["hoppingNote"]).lower()
    keys = {k for s in simulate() for k in s.model_dump(by_alias=True)}
    assert not {k for k in keys if "margin" in k.lower() or "fade" in k.lower() or "dropout" in k.lower()}


def test_the_strip_has_a_fade_worth_drawing():
    r = client.get("/api/radio").json()
    n = 20 * r["stripStepsPerCycle"] + 1
    assert len(r["stripOneLook"]) == len(r["stripBestOfFour"]) == n
    assert min(r["stripOneLook"]) < -15
    assert all(b >= a for a, b in zip(r["stripOneLook"], r["stripBestOfFour"]))


def _fixture() -> dict:
    r = client.get("/api/radio").json()
    asks = [(m, b, d, body, n) for m in FD for b in (40, 200)
            for d in (2, 8.5, 20, 60) for body, n in ((10, 1), (0, 4))]
    rows = []
    for m, b, d, body, n in asks:
        rows.append(client.get(
            f"/api/radio?motion={m}&buffer={b}&distance={d}&body={body}&looks={n}").json()["now"])
    keep = ("marginAtOneMetreDb", "marginsDb", "cases", "budget", "motions", "targetPerMin")
    return {"response": {k: r[k] for k in keep}, "rows": rows}


def test_the_frontend_fixture_matches_the_module():
    """The sliders are answered in ``frontend/src/radioPlan.ts``; this fixture
    holds that file to Python."""
    assert json.loads(FIXTURE.read_text()) == _fixture(), (
        "regenerate with: python -c 'import json, tests.test_radio as t; "
        "t.FIXTURE.write_text(json.dumps(t._fixture(), separators=(chr(44), chr(58))) + chr(10))'")


def test_the_deep_fade_tail_falls_two_decades_per_ten_db():
    """The law that justifies carrying a thin row on as a straight line."""
    k = MARGINS_DB.index(24)
    i = U_GRID.index(0.0977)
    a, b = COUNTS[1][i][k], COUNTS[1][i][k + 2]
    assert math.log10(a / b) / 6 == pytest.approx(0.2, abs=0.02)
