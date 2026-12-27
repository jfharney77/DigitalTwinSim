"""The day, the claims and the ledger."""

from __future__ import annotations

from fractions import Fraction

import pytest

import app.engine
import app.power
from app.anatomy import ANATOMY
from app.compare import compare
from app.engine import CONFIGS, DEFAULT_CONFIG, parse_config, simulate
from app.power import (
    area_alone_needed_w, claim_watts, panel_area_m2, panel_watts, remainder_watts,
)
from app.profiles import BATTERY_WH, CLAIMS, SOURCES, TESTED
from twinkit.testing import assert_deterministic, assert_engine_is_pure

PINNED = {
    ("ds14260", "productivity"): 2.92, ("ds14260", "streaming"): 3.89,
    ("ds14260", "video"): 1.79, ("ds16260", "productivity"): 5.00,
    ("ds16260", "streaming"): 2.69, ("ds16260", "video"): 2.41,
}


def test_the_six_claim_watts():
    assert len(CLAIMS) == 6
    for c in CLAIMS:
        assert round(claim_watts(c["hours"]), 2) == PINNED[c["machine"], c["workload"]]


def test_claim_watts_times_hours_is_seventy_exactly():
    for c in CLAIMS:
        assert Fraction(70, c["hours"]) * c["hours"] == 70
        assert claim_watts(c["hours"]) * c["hours"] == 70.0
    for config in CONFIGS:
        for s in simulate(config):
            if s.claim_hours is not None:
                assert s.claim_watts * s.claim_hours == BATTERY_WH


@pytest.mark.parametrize("claim", CLAIMS, ids=lambda c: f"{c['machine']}-{c['workload']}")
def test_every_claim_is_reproduced_at_its_configuration(claim):
    """By construction: the platform term is the claim minus the estimated
    panel. The test that could fail is the shared model, below."""
    config = f"{claim['machine']}-{claim['processor']}-lcd-150"
    step = next(s for s in simulate(config) if s.phase == claim["workload"])
    assert step.basis == "dell-claim"
    assert step.system_watts == pytest.approx(claim_watts(claim["hours"]), rel=0.02)
    assert remainder_watts(claim) > 0


def test_a_model_shared_between_the_machines_does_not_fit():
    """The honest result: one platform figure per workload and processor
    misses both film claims by far more than 2 percent."""
    by = {(c.machine, c.workload): c for c in compare().claims}
    for key in [(m, w) for m in ("ds14260", "ds16260") for w in ("streaming", "video")]:
        assert abs(by[key].residual_percent) > 2, key
    assert by["ds14260", "streaming"].residual_percent < 0 < by["ds16260", "streaming"].residual_percent
    for m in ("ds14260", "ds16260"):
        assert by[m, "productivity"].residual_percent is None


def test_the_two_ratios_and_their_split():
    c = compare()
    assert [r.ratio for r in c.ratios] == [0.75, 1.86]
    assert c.streaming_factor == 1.44 and c.productivity_factor == 1.71
    assert c.ratio_of_ratios == pytest.approx((26 / 14) / (18 / 24), abs=0.01)
    by = {(x.machine, x.workload): x for x in c.claims}
    assert by["ds14260", "streaming"].processor == by["ds16260", "streaming"].processor
    assert by["ds14260", "productivity"].processor != by["ds16260", "productivity"].processor


def test_panel_area_alone_cannot_explain_the_video_gap():
    assert panel_area_m2(14) == pytest.approx(0.0568, abs=1e-4)
    assert panel_area_m2(16) == pytest.approx(0.0742, abs=1e-4)
    assert area_alone_needed_w() > claim_watts(39)


def test_oled_follows_the_picture_and_lcd_does_not():
    for m in ("ds14260", "ds16260"):
        assert panel_watts(m, "lcd", 150, "productivity") == panel_watts(m, "lcd", 150, "video")
        assert panel_watts(m, "oled", 150, "productivity") > panel_watts(m, "oled", 150, "video")
        assert panel_watts(m, "lcd", 300, "video") == pytest.approx(
            2 * panel_watts(m, "lcd", 150, "video"))


@pytest.mark.parametrize("config", CONFIGS)
def test_the_ledger_closes_on_every_step(config):
    elapsed = 0
    drawn = 0.0
    for i, s in enumerate(simulate(config)):
        assert s.step == i and s.elapsed_seconds == elapsed
        elapsed += s.duration_seconds
        drawn += s.system_watts * s.duration_seconds / 3600
        assert s.drawn_wh + s.battery_wh_remaining == pytest.approx(70, abs=1e-9)
        assert s.drawn_wh == pytest.approx(drawn, abs=2e-3)
        assert s.system_watts == pytest.approx(s.platform_watts + s.panel_watts, abs=2e-4)
        assert s.hours_left == pytest.approx(s.battery_wh_remaining / s.system_watts, abs=0.02)
        assert s.battery_wh_remaining > 0, "the day fits on one charge"
        assert set(s.active_regions) <= {r.id for r in ANATOMY.regions}


def test_two_processors_on_each_machine_and_basis_is_honest():
    for m, processors in TESTED.items():
        assert len(processors) == 2
        for p in processors:
            for s in simulate(f"{m}-{p}-lcd-150"):
                if s.phase in ("boot", "call", "sleep"):
                    assert s.basis == "estimate" and s.claim_watts is None
                else:
                    tested = any(
                        c["machine"] == m and c["workload"] == s.phase and c["processor"] == p
                        for c in CLAIMS)
                    assert s.basis == ("dell-claim" if tested else "borrowed")


def test_unknown_configuration():
    with pytest.raises(KeyError):
        simulate("ds14260-322-lcd-150")
    assert parse_config(DEFAULT_CONFIG) == ("ds14260", "355", "lcd", 150)


def test_deterministic_and_pure():
    assert_deterministic(simulate)
    assert_engine_is_pure(app.engine)
    assert_engine_is_pure(app.power)


def test_every_claim_source_is_listed():
    assert all(url.startswith("https://www.dell.com/") for _, url in SOURCES.values())
