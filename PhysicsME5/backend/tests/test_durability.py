"""PhysicsME5's durability read-out (DCI-008), wired to ``twinkit.durability``.

The chain solver and its closed-form, rational, Monte Carlo and property
checks moved with the module to ``twinkit/tests/test_durability.py`` on
2026-12-10. What stays here needs this app's engine: the worked examples in
MODEL.md, the lesson the spec asks for, and the wiring into ``Summary``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.constants import value as C
from app.engine import durability_of, simulate
from app.models import ArrayConfig, Scenario
from app.presets import ALL_FLASH, ENTRY, R10_PERF, R6_CAPACITY
from twinkit import durability as D

# --- Closed forms on the builds this app ships ---------------------------------

def test_the_shortcut_holds_for_every_build_this_app_ships():
    for cfg in (ArrayConfig(), ENTRY, R6_CAPACITY, ALL_FLASH):
        d = durability_of(cfg)
        lam = D.failure_rate_per_hour(d.afr_pct / 100)
        mu = 1 / d.repair_hours
        short = {"5": D.raid5_mttdl_approx, "6": D.raid6_mttdl_approx}[cfg.raid_level]
        assert d.mttdl_years_no_ure * D.HOURS_PER_YEAR == pytest.approx(
            short(d.members, lam, mu), rel=0.01), cfg.raid_level


# --- Hand calculations (MODEL.md, "Worked examples") --------------------------

def test_raid5_of_eleven_20tb_drives_by_hand():
    """lam = 1.8064e-6 /h, mu = 1/111.11 h = 9.0e-3 /h, n = 11.
    No URE: ((2n-1) lam + mu) / (n (n-1) lam^2)
          = (3.793e-5 + 9.0e-3) / (110 * 3.2631e-12) = 2.518e7 h = 2,874 years.
    With p = 0.798: (b0 + b1 + mu) / (b0 (b1 + mu p))
          = (1.987e-5 + 1.806e-5 + 9.0e-3) / (1.987e-5 * (1.806e-5 + 7.182e-3))
          = 9.0379e-3 / 1.4307e-7 = 6.317e4 h = 7.21 years."""
    d = durability_of(R6_CAPACITY.model_copy(update={"raid_level": "5"}))
    assert d.members == 11 and d.repair_hours == pytest.approx(111.11, abs=0.01)
    assert d.mttdl_years_no_ure == pytest.approx(2874, rel=2e-3)
    assert d.p_ure_per_rebuild == pytest.approx(0.798, abs=5e-4)
    assert d.mttdl_years == pytest.approx(7.21, rel=2e-3)
    assert d.dominant == "ure" and d.ure_share > 0.99
    # 1 - exp(-1/7.21) = 0.1295: about one such array in eight loses data in a year.
    assert d.p_loss_1y == pytest.approx(0.1295, abs=5e-4)


# --- The lesson the spec asks for ---------------------------------------------------

def test_raid5_with_large_drives_is_dominated_by_the_ure_term():
    big = durability_of(R6_CAPACITY.model_copy(update={"raid_level": "5"}))
    assert big.dominant == "ure"
    assert big.mttdl_years_no_ure / big.mttdl_years > 100
    # Drive size is what does it: the chance grows with the bits read.
    small = durability_of(R6_CAPACITY.model_copy(update={"raid_level": "5", "drive_tb": 2}))
    assert small.p_ure_per_rebuild < 0.2 < 0.7 < big.p_ure_per_rebuild


def test_raid6_beats_raid5_beats_nothing_on_the_same_drives():
    d = durability_of(R6_CAPACITY)
    by = {o.raid_level: o for o in d.alternatives}
    assert by["6"].mttdl_years > 100 * by["5"].mttdl_years
    assert by["6"].usable_tb < by["5"].usable_tb
    assert by["6"].mttdl_years == d.mttdl_years


def test_no_hot_spare_costs_durability():
    with_spare = durability_of(ArrayConfig(raid_level="6", drive_count=24, spares=1))
    without = durability_of(ArrayConfig(raid_level="6", drive_count=23, spares=0))
    assert with_spare.members == without.members == 23
    assert without.waits_for_drive and not with_spare.waits_for_drive
    assert without.repair_hours == pytest.approx(
        with_spare.repair_hours + C("replacement_delay_h"))
    assert without.mttdl_years_no_ure < with_spare.mttdl_years_no_ure


# --- Wiring ---------------------------------------------------------------------------

def test_summary_carries_durability_and_it_is_a_property_of_the_build():
    a = simulate(Scenario(duration_min=30))[2].durability
    b = simulate(Scenario(duration_min=600, tick_minutes=5))[2].durability
    assert a is not None and a == b == durability_of(ArrayConfig())
    assert a.p_loss_1y == pytest.approx(D.loss_probability(1, a.mttdl_years))
    assert a.p_loss_5y_no_ure == pytest.approx(D.loss_probability(5, a.mttdl_years_no_ure))
    assert a.mttdl_years <= a.mttdl_years_no_ure
    assert a.mttdl_years_correlated <= a.mttdl_years
    assert a.dominant_text and "—" not in a.dominant_text


def test_every_preset_and_every_odd_build_gets_an_answer_or_none():
    for cfg in (ENTRY, R10_PERF, R6_CAPACITY, ALL_FLASH):
        d = durability_of(cfg)
        assert d is not None and 0 < d.mttdl_years <= d.mttdl_years_no_ure
        assert {o.raid_level for o in d.alternatives} >= {cfg.raid_level}
    # An odd mirror count or a group too small for its level: no figure.
    assert durability_of(ArrayConfig(model="ME5012", raid_level="10", drive_count=3, spares=0)) is None
    assert durability_of(ArrayConfig(model="ME5012", raid_level="6", drive_count=3, spares=0)) is None


def test_ssd_uses_its_own_constants():
    d = durability_of(ALL_FLASH)
    assert d.afr_pct == C("ssd_afr_pct") and d.bits_per_error == C("ssd_ure_bits")


def test_the_engine_uses_the_shared_model():
    """DCI-008 lifted the arithmetic into twinkit; no private copy may drift."""
    import app
    import app.engine as engine
    assert engine.group_durability is D.group_durability
    assert not (Path(app.__file__).parent / "durability.py").exists()

