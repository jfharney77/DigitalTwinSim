"""The room and battery arithmetic of the SL525 twin (``app/room.py``,
``app/battery.py``, ``app/rooms.py``).

The pinned table is the one in the catalog spec (DCI-327). Its figures are
typed out here a second time; the tests recompute each from the formulas
and compare. Where the spec's own column disagrees with the engine's
consistent definition (the critical distance), both are pinned."""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient
from hypothesis import assume, given
from hypothesis import strategies as st

from app import battery, room
from app.main import app as api
from app.rooms import ROOMS_RESPONSE
from app.usecases import USE_CASES
from twinkit.testing import assert_engine_is_pure

# DCI-327's table: room, T60, critical distance (0.057 sqrt(V / T60)), DRR at
# 2.5 m, residual echo after a 128 ms and a 256 ms tail.
SPEC_TABLE = {
    "huddle": (0.5, 0.43, -14.6, -15.4, -30.7),
    "meeting-untreated": (0.7, 0.55, -12.6, -11.0, -21.9),
    "meeting-treated": (0.4, 0.73, -9.5, -19.2, -38.4),
}
#: The distance at which the engine's own DRR is zero: sqrt(R / 16 pi).
CRITICAL_M = {"huddle": 0.466, "meeting-untreated": 0.589, "meeting-treated": 0.835}

rooms = st.builds(
    room.Room,
    st.just("r"), st.just("r"),
    st.floats(2.5, 12), st.floats(2.5, 10), st.floats(2.3, 4), st.floats(0.25, 1.2),
).filter(lambda r: r.mean_alpha < 0.9)
distances = st.floats(0.1, 8)


def test_room_and_battery_modules_are_pure():
    import app.rooms as rooms_module

    for module in (room, battery, rooms_module):
        assert_engine_is_pure(module, also_ban=("random",))


@pytest.mark.parametrize("rid", sorted(SPEC_TABLE))
def test_the_specs_three_room_table_regenerates_within_a_tenth_of_a_decibel(rid):
    r = room.BY_ID[rid]
    t60, dc_sabine, drr, res, res_long = SPEC_TABLE[rid]
    assert r.t60 == t60
    assert room.critical_distance_sabine(r) == pytest.approx(dc_sabine, abs=0.005)
    assert room.drr(r, 2.5) == pytest.approx(drr, abs=0.1)
    assert room.aec_residual_db(r, 0.128) == pytest.approx(res, abs=0.1)
    assert room.aec_residual_db(r, 0.256) == pytest.approx(res_long, abs=0.1)


@pytest.mark.parametrize("rid", sorted(CRITICAL_M))
def test_the_critical_distance_is_where_the_engines_own_ratio_is_zero(rid):
    """Deviation from the spec, pinned beside it: the spec's 0.43 / 0.55 /
    0.73 m come from the 0.057 sqrt(V / T60) shortcut, at which the spec's
    own DRR formula reads +0.6 to +1.2 dB, not 0. The twin's critical
    distance is sqrt(R / 16 pi), 0.47 / 0.59 / 0.83 m."""
    r = room.BY_ID[rid]
    dc = room.critical_distance(r)
    assert dc == pytest.approx(CRITICAL_M[rid], abs=0.0006)
    assert room.drr(r, dc) == pytest.approx(0, abs=1e-9)
    shortcut = room.critical_distance_sabine(r)
    assert 0.6 < room.drr(r, shortcut) < 1.3
    assert 0.86 < shortcut / dc < 0.94


def test_the_room_constant_is_built_from_sabine_as_the_spec_says():
    r = room.UNTREATED
    volume, surface = 6 * 4 * 2.7, 2 * (6 * 4 + 6 * 2.7 + 4 * 2.7)
    a = 0.161 * volume / 0.7
    assert (r.volume, r.surface) == (pytest.approx(volume), pytest.approx(surface))
    assert r.absorption == pytest.approx(a)
    assert r.room_constant == pytest.approx(a / (1 - a / surface))


def test_speech_at_one_metre_in_the_open_is_about_sixty_decibels():
    assert room.direct_level(room.SPEECH_LW_DB, 1.0) == pytest.approx(60, abs=0.05)


@given(rooms, distances)
def test_the_ratio_is_zero_at_the_critical_distance_and_falls_six_db_per_doubling(r, d):
    assert room.drr(r, room.critical_distance(r)) == pytest.approx(0, abs=1e-9)
    assert room.drr(r, d) - room.drr(r, 2 * d) == pytest.approx(20 * math.log10(2), abs=1e-9)


@given(rooms, distances, st.floats(0.05, 0.2))
def test_the_ratio_rises_with_absorption(r, d, less):
    deader = room.Room("d", "d", r.l, r.w, r.h, r.t60 - less)
    assume(deader.mean_alpha < 0.9)  # past that Sabine's formula has left its range
    assert room.drr(deader, d) > room.drr(r, d)
    assert room.critical_distance(deader) > room.critical_distance(r)


@given(rooms, st.floats(0.01, 0.5), st.floats(0.001, 0.2), st.floats(0.05, 0.2))
def test_residual_echo_is_monotone_in_tail_length_and_reverberation_time(r, tail, more, less):
    assert room.aec_residual_db(r, tail + more) < room.aec_residual_db(r, tail) < 0
    deader = room.Room("d", "d", r.l, r.w, r.h, r.t60 - less)
    assert room.aec_residual_db(deader, tail) < room.aec_residual_db(r, tail)


@given(rooms, st.floats(0.01, 0.5))
def test_the_suppression_hold_ends_when_the_echo_reaches_the_target(r, tail):
    hold_s = room.suppression_hold_ms(r, tail) / 1000
    assert hold_s >= 0
    if hold_s > 0:
        assert room.decay_db(r, tail + hold_s) == pytest.approx(-room.SUPPRESSION_TARGET_DB)
    else:
        assert room.aec_residual_db(r, tail) <= -room.SUPPRESSION_TARGET_DB + 1e-9


def test_consonant_loss_stays_under_seven_percent_in_all_three_rooms():
    """The spec's remark, which the copy repeats: the words survive."""
    for r in room.ROOMS:
        for d in (0.6, 1.0, 1.5, 2.5):
            assert room.alcons(r, d) < 7, (r.id, d)
    assert room.alcons(room.UNTREATED, 2.5) == pytest.approx(9 * 0.7)
    assert room.alcons(room.UNTREATED, 1.0) == pytest.approx(200 * 0.49 / 64.8)


def test_every_layout_seats_four_talkers_at_the_same_four_distances_inside_the_room():
    for r in room.ROOMS:
        layout = room.LAYOUTS[r.id]
        got = sorted(room.distance(layout.puck_start, s) for s in layout.seats)
        assert got == pytest.approx([0.6, 1.0, 1.5, 2.5])
        for s in layout.seats:
            assert 0 < s.x < r.l and 0 < s.y < r.w
        tx, ty, tw, th = layout.table
        for px, py in (layout.puck_start, layout.puck_middle):
            assert tx <= px <= tx + tw and ty <= py <= ty + th
        assert 0 <= tx and tx + tw <= r.l and 0 <= ty and ty + th <= r.w


def test_dells_pickup_range_is_the_one_dell_figure_here():
    assert room.PICKUP_RANGE_IN == 98.40
    assert room.PICKUP_RANGE_IN * 0.0254 == pytest.approx(2.5, abs=0.001)
    assert room.in_pickup_range(2.5) and not room.in_pickup_range(2.51)


def test_every_estimate_is_in_the_one_table():
    table = {i: v for i, _, v, _ in room.ESTIMATES}
    for r in room.ROOMS:
        key = "huddle-room" if r.id == "huddle" else r.id
        assert f"{r.l:g} x {r.w:g} x {r.h:g} m" in table[key] and f"T60 {r.t60:g} s" in table[key]
    assert f"{room.SPEECH_LW_DB:g} dB" == table["speech-power"]
    assert "128 ms" in table["aec-tail"] and "256 ms" in table["aec-tail"]
    assert f"{room.SUPPRESSION_TARGET_DB:g} dB" in table["suppression-target"]
    assert table["interruptions"] == str(room.INTERRUPTIONS)


# --- the battery ---------------------------------------------------------------


def test_the_battery_figures_follow_from_dells_hours_and_the_assumed_cell():
    assert battery.energy_wh() == pytest.approx(3.2 * 3.7) == pytest.approx(11.84)
    assert battery.talk_w() == pytest.approx(11.84 / 12)
    assert battery.music_w() == pytest.approx(11.84 / 9)
    assert battery.recharge_avg_w() == pytest.approx(11.84 / 2.5)
    assert battery.CHARGE_W_MIN < battery.recharge_avg_w() < battery.CHARGE_W_MAX
    # The spec's rounded figures.
    assert (round(battery.talk_w(), 2), round(battery.music_w(), 2), round(battery.recharge_avg_w(), 2)) == (0.99, 1.32, 4.74)


@given(st.floats(0, 12))
def test_the_share_left_needs_no_assumption_about_the_cell(hours):
    assert battery.remaining_pct(hours) == pytest.approx(100 * (1 - hours / 12))
    assert battery.used_wh(hours) / battery.energy_wh() == pytest.approx(hours / 12)


def test_meetings_per_charge():
    assert battery.days_per_charge(6) == 2
    assert battery.meetings_per_charge(1) == 12
    with pytest.raises(ValueError):
        battery.days_per_charge(0)


# --- the served table ----------------------------------------------------------


def test_the_rooms_endpoint_serves_the_table_the_formulas_give():
    body = TestClient(api).get("/api/rooms").json()
    assert [r["id"] for r in body["rooms"]] == ["huddle", "meeting-untreated", "meeting-treated"]
    assert body["defaultRoom"] == "meeting-untreated"
    assert (body["pickupRangeM"], body["pickupRangeIn"]) == (2.5, 98.4)
    assert (body["aecTailMs"], body["aecTailLongMs"]) == (128, 256)
    for row in body["rooms"]:
        r = room.BY_ID[row["id"]]
        assert row["criticalDistanceM"] == round(room.critical_distance(r), 4)
        assert f'{row["criticalDistanceSabineM"]:.2f}' == f"{SPEC_TABLE[row['id']][1]:.2f}"
        assert row["drrAtPickupRangeDb"] == round(room.drr(r, 2.5), 2)
        assert row["residualEchoDb"] == round(-60 * 0.128 / r.t60, 2)
        assert row["seatsInsidePickupRange"] == 4
        assert row["seatsInsideCriticalDistance"] == sum(
            1 for s in row["seats"] if s["distanceM"] < row["criticalDistanceM"]
        )
        assert sorted(s["distanceM"] for s in row["seats"]) == [0.6, 1.0, 1.5, 2.5]
    counts = {r["id"]: r["seatsInsideCriticalDistance"] for r in body["rooms"]}
    assert counts == {"huddle": 0, "meeting-untreated": 0, "meeting-treated": 1}
    assert [e["id"] for e in body["estimates"]] == [e[0] for e in room.ESTIMATES]
    assert "diffuse" in body["note"]


def test_rooms_response_is_levelled():
    client = TestClient(api)
    one, five = client.get("/api/rooms?level=1").json(), client.get("/api/rooms?level=5").json()
    assert one["rooms"] == five["rooms"]
    assert one["intro"] != five["intro"] and len(one["intro"]) > len(five["intro"])
    assert client.get("/api/rooms").json()["intro"] == ROOMS_RESPONSE.intro


def test_use_case_outcomes_are_the_figures_the_modules_give():
    by_id = {u.id: {s.label: s.value for s in u.outcomes} for u in USE_CASES}
    untreated, huddle = room.UNTREATED, room.HUDDLE
    assert by_id["untreated-meeting-room"]["Echo outside a 128 ms filter (estimate)"] == f"{room.aec_residual_db(untreated, 0.128):.1f} dB"
    assert by_id["huddle-room"]["Critical distance (estimate)"] == f"{room.critical_distance(huddle):.2f} m"
    assert by_id["huddle-room"]["Direct-to-reverberant ratio at 1 m (estimate)"] == f"{room.drr(huddle, 1.0):.1f} dB"
    assert by_id["huddle-room"]["Echo outside a 128 ms filter (estimate)"] == f"{room.aec_residual_db(huddle, 0.128):.1f} dB"
    desk = by_id["travelling-desk"]
    assert desk["Days per charge at 3 hours of calls a day (Dell's 12 hours)"] == f"{battery.days_per_charge(3):g}"
    assert desk["Direct-to-reverberant ratio at 0.6 m (estimate)"] == f"{room.drr(untreated, 0.6):.1f} dB"
