"""DCI-189: the SyncIQ schedule table, the floor, and the burst."""

from __future__ import annotations


import pytest
from fastapi.testclient import TestClient

import app.schedule as sch
from app.catalog import CATALOG
from app.engine import INCREMENTAL_MINUTES, simulate
from app.main import app
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)


def test_the_module_is_pure():
    assert_engine_is_pure(sch)


def test_the_table_is_computed_from_the_engines_constants():
    got = [(r.interval_minutes, r.job_minutes, r.worst_loss_minutes) for r in sch.rows()]
    assert got == [
        (5.5, 5.3, 10.8),
        (15.0, 5.7, 20.7),
        (60.0, 7.9, 67.9),
        (240.0, 16.5, 256.5),
        (1440.0, 41.0, 1481.0),
    ]


def test_the_nightly_job_is_the_engines_incremental_plus_the_fixed_cost():
    assert sch.job_minutes(sch.DAY_MIN) == pytest.approx(INCREMENTAL_MINUTES + sch.FIXED_MINUTES)


def test_the_fixed_cost_sets_the_floor():
    floor = sch.min_interval_minutes()
    rho = sch.ChangeProfile().peak_tb_per_min / sch.link_tb_per_min()
    assert rho == pytest.approx(0.048)
    assert floor == pytest.approx(5.252, abs=0.001)
    assert floor == pytest.approx(sch.FIXED_MINUTES / (1 - rho))
    assert sch.job_minutes(floor) == pytest.approx(floor)
    for t in sch.CHIP_INTERVALS:
        assert sch.job_minutes(t) <= t


def test_an_interval_below_the_floor_is_refused():
    with pytest.raises(ValueError, match="5.25"):
        sch.row(5.0)
    assert client.get("/api/schedule/row", params={"interval_minutes": 5}).status_code == 422
    assert client.get("/api/schedule/row", params={"interval_minutes": 6}).status_code == 200


def test_even_and_uneven_arrival_both_add_up_to_a_day():
    for share in (0.2, 10 / 24, 0.8, 1.0):
        p = sch.ChangeProfile(business_share=share)
        assert p.changed_tb(sch.DAY_MIN) == pytest.approx(p.daily_tb)
        assert p.changed_tb(3 * sch.DAY_MIN) == pytest.approx(3 * p.daily_tb)


def test_the_burst_on_a_fifteen_minute_schedule():
    b = sch.burst(15)
    assert b.link_minutes == pytest.approx(16.67, abs=0.01)
    assert b.overruns and b.starts_missed == 1
    # The fluid figure: link time spare enough to work the drop off.
    assert b.drain_minutes == pytest.approx(17.5, abs=0.01)
    # T + s + burst/L is 36.67; the job also carries the interval's ordinary
    # change (0.72 min), so the worst loss is 37.4.
    change = sch.ChangeProfile().changed_tb(15) / sch.link_tb_per_min()
    assert 15 + sch.FIXED_MINUTES + b.link_minutes == pytest.approx(36.67, abs=0.01)
    assert b.worst_loss_minutes == pytest.approx(36.67 + change, abs=0.01)
    # Waiting for the next scheduled time does not change the worst case.
    assert b.worst_loss_if_skipped_minutes == pytest.approx(b.worst_loss_minutes)


def test_the_same_burst_on_an_hourly_schedule_does_not_overrun():
    b = sch.burst(60)
    assert not b.overruns and b.starts_missed == 0
    assert b.job_minutes == pytest.approx(24.5, abs=0.1)
    assert b.worst_loss_minutes == pytest.approx(84.5, abs=0.1)
    assert b.worst_loss_minutes > sch.worst_loss_minutes(60)


def test_every_offered_chip_keeps_up_and_the_answer_carries_it():
    body = client.get("/api/schedule").json()
    assert [c["intervalMinutes"] for c in body["chips"]] == [1440, 240, 60, 15]
    assert [b["intervalMinutes"] for b in body["bursts"]] == [1440, 240, 60, 15]
    assert all(c["jobMinutes"] <= c["intervalMinutes"] for c in body["chips"])
    assert body["minIntervalMinutes"] == 5.25
    assert "estimates" in body["note"]


def test_a_longer_fixed_cost_drops_the_rows_that_cannot_keep_up():
    body = client.get("/api/schedule", params={"fixed_minutes": 20}).json()
    assert [r["intervalMinutes"] for r in body["rows"]] == [60, 240, 1440]


def test_the_extend_answer_carries_the_table():
    rows = client.get("/api/extend").json()["arithmetic"]["scheduleRows"]
    assert [r["worstLossMinutes"] for r in rows] == [10.8, 20.7, 67.9, 256.5, 1481.0]


def test_the_copy_no_longer_equates_the_recovery_point_with_the_interval():
    texts = [s.description for s in simulate()]
    texts += [o.details for c in CATALOG for o in c.options]
    for level in range(1, 6):
        for path in ("/api/extend", "/api/catalog", "/api/tour", "/api/usecases"):
            texts.append(client.get(path, params={"level": level}).text)
    for text in texts:
        for wrong in (
            "RPO = schedule interval.",
            "point equals the schedule interval",
            "RPO equals the schedule interval",
            "one interval, which is the RPO",
            "the interval is the recovery point",
            "up to one schedule interval.",
        ):
            assert wrong not in text
