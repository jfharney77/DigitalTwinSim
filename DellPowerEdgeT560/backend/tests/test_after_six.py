"""DCI-379: after six, how much of the evening's 28 °C is the server's."""

from __future__ import annotations

import json
import os
from math import exp, log
from pathlib import Path

import pytest

from app.engine import (
    _ACOUSTICS,
    CATEGORIES,
    EVENING_BAND_KJ,
    EVENING_CAPACITY_KJ,
    EVENING_UA,
    IDLE_DECLARED_AT_C,
    TRACE_COLUMN,
    after_six,
    idle_crossings,
    room_heat,
    simulate,
)
from app.leveling import leveled
from app.room import crossing_c, heat_for_rise, rise, time_constant_hours, time_to_rise
from twinkit.testing import assert_engine_is_pure

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "evening.json"

UA = 30.0
C = 650_000.0
IDLE, WORK = 165.0, 285.0


def test_the_central_constants_are_the_ones_the_numbers_below_were_worked_at():
    assert (EVENING_UA, EVENING_CAPACITY_KJ * 1000) == (UA, C)
    assert EVENING_BAND_KJ == (300.0, 650.0, 1200.0)
    phases = {s.phase: s for s in simulate()}
    assert (phases["warm"].wall_watts, phases["work"].wall_watts) == (IDLE, WORK)
    assert phases["warm"].elapsed_minutes - phases["work"].elapsed_minutes == 120
    assert (phases["work"].room_temp_c, phases["warm"].room_temp_c) == (23, 28)


def test_the_time_constant_is_six_hours():
    assert time_constant_hours(UA, C) == pytest.approx(6.019, abs=0.001)
    assert time_constant_hours(UA, C) == C / UA / 3600


def test_the_formulas_against_the_closed_form_written_out_here():
    tau = C / UA / 3600
    for q in (IDLE, WORK, 900.0):
        for t in (0.25, 2, 6, 14.4, 40):
            assert rise(t, q, UA, C) == pytest.approx(q / UA * (1 - exp(-t / tau)))
        for dt in (1, 2.857, 3.714, 5):
            got = time_to_rise(dt, q, UA, C)
            assert got == pytest.approx(-tau * log(1 - dt * UA / q))
            # And back again: the rise after that long is the rise asked for.
            assert rise(got, q, UA, C) == pytest.approx(dt)
    for dt, t in ((5, 2), (5, 0.5), (2, 8)):
        q = heat_for_rise(dt, t, UA, C)
        assert q == pytest.approx(UA * dt / (1 - exp(-t / tau)))
        assert rise(t, q, UA, C) == pytest.approx(dt)
        assert time_to_rise(dt, q, UA, C) == pytest.approx(t)
        assert q > UA * dt


def test_the_idle_server_reaches_28_alone_but_takes_most_of_a_night():
    assert IDLE / UA == 5.5  # settled rise, just over the trace's 5 K
    assert time_to_rise(5, IDLE, UA, C) == pytest.approx(14.43, abs=0.01)
    assert time_to_rise(5, WORK, UA, C) == pytest.approx(4.50, abs=0.01)
    assert WORK / UA == 9.5  # toward 32.5 °C, still inside Dell's 35 °C


def test_the_traces_two_hours_need_about_366_watts_from_the_building():
    needed = heat_for_rise(5, 2, UA, C)
    assert needed == pytest.approx(530.6, abs=0.1)
    assert needed - IDLE == pytest.approx(365.6, abs=0.1)
    out = after_six()
    assert out.heat_for_trace_w == pytest.approx(530.5, abs=0.1)
    assert out.building_share_w == pytest.approx(365.5, abs=0.1)
    # The model is linear, so the two shares of the 5 K add up.
    own = rise(2, IDLE, UA, C)
    theirs = rise(2, needed - IDLE, UA, C)
    assert own == pytest.approx(1.555, abs=0.001) and out.server_rise_at_trace_k == 1.56
    assert own + theirs == pytest.approx(5)


def test_time_to_rise_is_never_when_the_rise_exceeds_q_over_ua():
    assert time_to_rise(5.5, IDLE, UA, C) is None      # exactly the settled rise
    assert time_to_rise(5.6, IDLE, UA, C) is None
    assert time_to_rise(5.4, IDLE, UA, C) is not None
    assert time_to_rise(1, 0, UA, C) is None
    assert time_to_rise(0, IDLE, UA, C) == 0
    with pytest.raises(ValueError):
        heat_for_rise(5, 0, UA, C)
    with pytest.raises(ValueError):
        time_constant_hours(0, C)


def test_every_crossing_time_falls_with_watts_and_grows_with_capacity():
    watts = (120, 165, 220, 285, 400, 900, 1739)
    caps = (65_500, 195_600, 300_000, 650_000, 1_200_000)
    for ua in (20, 30, 50):
        for dt in (2.0, 2.857, 3.714, 5.0):
            for cap in caps:
                times = [time_to_rise(dt, q, ua, cap) for q in watts]
                finite = [t for t in times if t is not None]
                # Once a load is enough, every larger one is, and is quicker.
                assert times[len(times) - len(finite):] == finite
                assert all(a > b for a, b in zip(finite, finite[1:]))
            for q in watts:
                times = [time_to_rise(dt, q, ua, cap) for cap in caps]
                if times[0] is None:
                    assert all(t is None for t in times)
                else:
                    assert all(a < b for a, b in zip(times, times[1:]))
                    # Capacity scales the time and nothing else.
                    assert times[-1] / times[0] == pytest.approx(caps[-1] / caps[0])


def test_dells_two_idle_points_and_the_twins_line_between_them():
    idle, _, _, _, warm, _ = _ACOUSTICS[TRACE_COLUMN]
    limit = CATEGORIES[0].idle_max_bels
    assert (idle, warm, limit) == (4.3, 5.0, 4.7)
    # Dell's table heads the idle row "@ 25 °C Ambient".
    assert IDLE_DECLARED_AT_C == 25
    assert crossing_c(25, idle, 28, warm, limit) == pytest.approx(25 + 3 * 0.4 / 0.7)
    assert idle_crossings()[1] == pytest.approx(26.714, abs=0.001)
    # DCI-379's own figure put the cold point at the trace's 23 °C room.
    assert idle_crossings(cold_c=23)[1] == pytest.approx(25.857, abs=0.001)
    out = after_six()
    assert (out.crossing_c, out.crossing_from_start_c) == (26.71, 25.86)
    assert (out.cold_point_c, out.cold_bels, out.warm_bels, out.category_limit_bels) == (25, 4.3, 5.0, 4.7)


def test_the_line_is_never_extended_past_dells_points():
    # 5.0 B at 28 °C is under category 2's 5.1: no crossing is claimed.
    assert idle_crossings()[2] is None
    assert crossing_c(25, 4.3, 28, 5.0, 5.1) is None
    # Already over the limit at the cold point.
    assert idle_crossings("Mainstream")[1] is None
    assert crossing_c(25, 4.8, 28, 5.1, 4.7) is None
    # Exactly on the limit at the warm point: that is where it is met.
    assert idle_crossings("Mainstream")[2] == pytest.approx(28)
    assert crossing_c(25, 4.7, 28, 4.7, 4.7) is None  # flat on the limit
    assert all(v is None for v in idle_crossings("Hilltop").values())
    with pytest.raises(ValueError):
        crossing_c(28, 4.3, 25, 5.0, 4.7)


def test_the_times_to_leave_category_1():
    # On Dell's 25 °C cold point: 3.71 K above the 23 °C room.
    assert time_to_rise(26.714 - 23, IDLE, UA, C) == pytest.approx(6.77, abs=0.01)
    assert time_to_rise(26.714 - 23, WORK, UA, C) == pytest.approx(2.98, abs=0.01)
    by_id = {c.id: c for c in after_six().cases}
    assert (by_id["idle"].hours_to_crossing, by_id["idle"].hours_to_warm) == (6.77, 14.43)
    assert (by_id["working"].hours_to_crossing, by_id["working"].hours_to_warm) == (2.98, 4.5)
    # The spec's 4.4 h and 2.2 h follow from its 25.86 °C.
    assert time_to_rise(25.857 - 23, IDLE, UA, C) == pytest.approx(4.41, abs=0.01)
    assert time_to_rise(25.857 - 23, WORK, UA, C) == pytest.approx(2.15, abs=0.01)


def test_the_band_moves_the_times_and_not_the_settled_temperature():
    out = after_six()
    assert [b.capacity_kj_k for b in out.band] == [300, 650, 1200]
    assert [b.central for b in out.band] == [False, True, False]
    assert [b.time_constant_hours for b in out.band] == [2.78, 6.02, 11.11]
    assert [b.idle_hours_to_warm for b in out.band] == [6.66, 14.43, 26.64]
    assert [b.idle_hours_to_crossing for b in out.band] == [3.12, 6.77, 12.5]
    assert [b.working_hours_to_crossing for b in out.band] == [1.38, 2.98, 5.51]
    assert [b.working_hours_to_warm for b in out.band] == [2.08, 4.5, 8.3]
    assert [b.heat_for_trace_w for b in out.band] == [292.3, 530.5, 910.6]
    assert [b.building_share_w for b in out.band] == [127.3, 365.5, 745.6]
    for b in out.band:
        assert b.idle_temps_c[0] == 23 and b.idle_temps_c == sorted(b.idle_temps_c)
        assert max(b.idle_temps_c) < 28.5
    # A capacity that is none of the three joins the band as the central row.
    odd = after_six(c=195.6)
    assert [b.capacity_kj_k for b in odd.band] == [195.6, 300, 650, 1200]
    assert [b.central for b in odd.band] == [True, False, False, False]


def test_the_cases_are_the_traces_watts_and_stay_inside_dells_limit():
    out = after_six()
    assert [(c.id, c.watts, c.steady_c) for c in out.cases] == [
        ("idle", 165, 28.5), ("working", 285, 32.5),
    ]
    assert not any(c.over_limit for c in out.cases)
    assert [c.temp_at_trace_c for c in out.cases] == [24.56, 25.69]
    for c in out.cases:
        assert len(c.temps_c) == len(out.hours) == 49
        assert c.temps_c[0] == 23 and c.temps_c == sorted(c.temps_c)
    custom = after_six(watts=900)
    assert [c.id for c in custom.cases] == ["idle", "working", "custom"]
    assert custom.cases[-1].over_limit and custom.cases[-1].steady_c == 53
    assert [c.id for c in after_six(watts=285).cases] == ["idle", "working"]


def test_a_leakier_room_never_lets_the_idle_server_leave_category_1():
    out = after_six(ua=50)
    idle = out.cases[0]
    assert idle.steady_rise_k == 3.3 and idle.hours_to_crossing is None and idle.hours_to_warm is None
    assert out.building_share_w == pytest.approx(422.9, abs=0.1)


def test_the_room_is_the_one_the_heat_sink_card_uses():
    out, card = after_six(), room_heat()
    assert out.air_volume_m3 == card.air_volume_m3 == 54
    assert out.air_capacity_kj_k == card.air_capacity_kj_k
    assert out.start_c == card.start_c and out.warm_c == card.warm_c == 28
    assert out.hours == card.hours
    # The card's idle curve is this model's at the card's capacity.
    same = after_six(ua=card.ua, c=card.capacity_kj_k)
    assert same.cases[0].temps_c == card.builds[0].temps_c


def test_it_reads_differently_at_every_level():
    out = after_six()
    texts = [leveled(out, n) for n in (1, 2, 3, 4, 5)]
    for a, b in zip(texts, texts[1:]):
        assert a.intro != b.intro
        assert all(x != y for x, y in zip(a.notes, b.notes))
        assert all(x.basis != y.basis for x, y in zip(a.cases, b.cases))
    assert len(texts[0].intro) > len(texts[4].intro)
    assert texts[2].intro == out.intro


def test_the_office_day_is_untouched():
    assert max(s.room_temp_c for s in simulate()) == 28
    warm = next(s for s in simulate() if s.phase == "warm")
    assert leveled(warm, 3).description.startswith("The building's air conditioning stops")
    assert "After six" in leveled(warm, 4).description


def test_the_module_is_pure():
    import app.room

    assert_engine_is_pure(app.room)


def test_the_route_answers_and_refuses():
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    body = client.get("/api/evening").json()
    assert body["crossingC"] == 26.71 and body["buildingShareW"] == 365.5
    assert client.get("/api/evening?ua=50&level=1").json()["ua"] == 50
    assert client.get("/api/evening?c=300").json()["timeConstantHours"] == 2.78
    assert client.get("/api/evening?watts=900").json()["cases"][-1]["id"] == "custom"
    for bad in ("ua=0", "c=10", "watts=-1", "level=9"):
        assert client.get(f"/api/evening?{bad}").status_code == 422
    # The older route is as it was.
    assert client.get("/api/room").json()["tracedUa"] == 33.0


def test_the_chart_fixture_is_the_engines_answer():
    want = json.loads(after_six().model_dump_json(by_alias=True))
    if os.environ.get("WRITE_FIXTURES"):
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == want
