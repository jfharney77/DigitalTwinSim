"""DCI-087: the PowerStore 3200Q (QLC NVMe) — the acceptance list as tests."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.constants import CONSTANTS
from app.constants import value as C
from app.engine import default_pe_cycles, simulate
from app.flash import endurance
from app.flash_view import flash_readout
from app.models import Scenario, StorageConfig
from app.presets import (
    CONFIG_PRESETS,
    GUIDED_SCENARIOS,
    POWERSTORE_3200Q_25X30,
    POWERSTORE_3200Q_50X15,
    WORKLOAD_PRESETS,
)
from app.validation import validate

GUIDED = {g.id: g.scenario for g in GUIDED_SCENARIOS}


def _levels(cfg: StorageConfig) -> dict[str, str]:
    return {v.rule_id: v.level for v in validate(Scenario(config=cfg))}


def _with(config: StorageConfig) -> Scenario:
    return GUIDED["fewer-bigger-drives"].model_copy(update={"config": config})


def test_the_two_presets_hold_the_same_raw_capacity():
    a = simulate(Scenario(config=POWERSTORE_3200Q_25X30, duration_h=6))[0][-1]
    b = simulate(Scenario(config=POWERSTORE_3200Q_50X15, duration_h=6))[0][-1]
    assert a.raw_tb == b.raw_tb == 768.0
    assert POWERSTORE_3200Q_50X15.drives_per_unit == 2 * POWERSTORE_3200Q_25X30.drives_per_unit


@pytest.mark.parametrize("preset", [p for p in CONFIG_PRESETS if p.config.drive_class == "qlc"],
                         ids=lambda p: p.id)
def test_qlc_presets_run_end_to_end_with_every_workload(preset):
    for wp in WORKLOAD_PRESETS:
        scn = Scenario(config=preset.config, workload=wp.workload, duration_h=24)
        trace, _, summary = simulate(scn)
        assert len(trace) == 25 and summary.data_survived
    errors = [v for v in validate(Scenario(config=preset.config)) if v.level == "error"]
    assert not errors


def test_rebuild_window_doubles_with_drive_size():
    rate = C("rebuild_gbps_controller")
    big = simulate(_with(POWERSTORE_3200Q_25X30))[0][-1].last_rebuild_h
    small = simulate(_with(POWERSTORE_3200Q_50X15))[0][-1].last_rebuild_h
    exact_big = 30.72 * 1000 / rate / 3600
    exact_small = 15.36 * 1000 / rate / 3600
    assert exact_big / exact_small == 2.0
    # The trace rounds to 0.01 h, so the emitted ratio is 2 within rounding.
    assert big == round(exact_big, 2) and small == round(exact_small, 2)
    assert abs(big - 2 * small) <= 0.01


def test_the_narration_quotes_what_the_traces_emit():
    big_log = [e.message for e in simulate(_with(POWERSTORE_3200Q_25X30))[1]]
    small_log = [e.message for e in simulate(_with(POWERSTORE_3200Q_50X15))[1]]
    assert any("after 7.1 h" in m for m in big_log)
    assert any("after 3.6 h" in m for m in small_log)


def test_reduction_five_leaves_a_fifth_of_the_flash_writes():
    kw = dict(protection_multiplier=1.5, wa=1.7, physical_flash_tb=800.0, pe_cycles=1710)
    five = endurance(100.0, reduction_ratio=5.0, **kw)
    one = endurance(100.0, reduction_ratio=1.0, **kw)
    assert five.flash_tb_day / one.flash_tb_day == pytest.approx(0.2, rel=1e-12)
    # And in the engine, on the guided scenario (the array stays near empty,
    # so write amplification is the same at both ratios).
    base = GUIDED["fewer-bigger-drives"]
    at1 = base.model_copy(update={"workload": base.workload.model_copy(
        update={"reduction_ratio": 1.0})})
    e5 = simulate(base)[0][-1]
    e1 = simulate(at1)[0][-1]
    assert e5.write_amplification == e1.write_amplification
    assert e5.flash_tb_day / e1.flash_tb_day == pytest.approx(0.2, rel=1e-3)
    assert e5.years_to_rated_wear / e1.years_to_rated_wear == pytest.approx(5.0, rel=1e-3)


def test_steady_latency_is_the_same_as_tlc():
    qlc = simulate(Scenario(config=POWERSTORE_3200Q_25X30, duration_h=6))[0][-1]
    tlc = simulate(Scenario(config=POWERSTORE_3200Q_25X30.model_copy(
        update={"drive_class": "nvme"}), duration_h=6))[0][-1]
    assert qlc.latency_ms == tlc.latency_ms
    assert qlc.iops_capacity_k == tlc.iops_capacity_k


def test_the_drive_limits():
    with pytest.raises(ValidationError):
        StorageConfig(product="powerstore", drive_class="qlc", drives_per_unit=94,
                      drive_tb=30.72)
    assert _levels(POWERSTORE_3200Q_25X30.model_copy(update={"drives_per_unit": 93})).get(
        "drives") is None
    assert _levels(POWERSTORE_3200Q_25X30.model_copy(update={
        "drives_per_unit": 93, "drive_class": "nvme"}))["drives"] == "error"
    assert _levels(POWERSTORE_3200Q_25X30.model_copy(update={
        "drives_per_unit": 40, "product": "powermax"}))["drives"] == "error"
    assert _levels(POWERSTORE_3200Q_25X30.model_copy(update={"drive_tb": 7.68}))[
        "qlc-drive"] == "error"


def test_qlc_wear_uses_its_own_estimated_cycles():
    c = CONSTANTS["flash_pe_cycles_qlc"]
    assert c.estimated and "Solidigm D5-P5430" in c.source and "2026-12-10" in c.source
    assert c.value == pytest.approx(CONSTANTS["flash_pe_cycles"].value * 0.57)
    assert default_pe_cycles("qlc") == c.value
    assert default_pe_cycles("nvme") == C("flash_pe_cycles")
    readout = flash_readout(GUIDED["fewer-bigger-drives"])
    assert readout.pe_cycles == readout.default_pe_cycles == 1710
    assert _levels(POWERSTORE_3200Q_25X30)["qlc-endurance"] == "warning"


def test_nothing_unpublished_appears_as_a_fact():
    """DWPD, rebuild rates and IOPS are not published for the 3200Q: every
    constant the QLC path reads beyond the drive sizes is an estimate."""
    for name in ("flash_pe_cycles_qlc", "rebuild_gbps_controller",
                 "iops_per_unit_powerstore_k", "flash_overprovision"):
        assert CONSTANTS[name].estimated, name
