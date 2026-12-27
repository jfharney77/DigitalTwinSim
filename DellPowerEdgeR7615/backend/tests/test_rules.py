"""Dell's rules as data: every rule cites its page, and the GPU verdict
follows the kit's sentences one at a time."""

from __future__ import annotations

import pytest

from app.rules import (
    CHANNELS,
    CLOCK_DOWN_QUOTE,
    CPU_MAX_MTS,
    DW_POSITIONS,
    GPU_BY_ID,
    GPU_KIT,
    RATED_MTS,
    RULES,
    Build,
    check,
    peak_gbs,
    run_mts,
    verdict,
)

LEGAL_DW = Build(riser="rc3-2", gpu="h100", gpu_count=2, fans="hpr-gold", heatsink="l-type")


def test_every_rule_names_its_source_page():
    for r in RULES:
        assert r.source == GPU_KIT, r.id
        assert r.text.strip()


def test_the_manuals_memory_figures():
    assert CHANNELS == 12 and CPU_MAX_MTS == 4800 and RATED_MTS == 6400
    assert "6400 MT/s" in CLOCK_DOWN_QUOTE and "4800 MT/s" in CLOCK_DOWN_QUOTE


@pytest.mark.parametrize("label,run", [(4800, 4800), (5600, 4800), (6400, 4800)])
def test_every_label_runs_at_the_processor_ceiling(label, run):
    assert run_mts(label) == run


def test_peak_bandwidth_arithmetic():
    assert peak_gbs(4800) == 460.8
    assert peak_gbs(6400) == 614.4
    assert round(peak_gbs(6400) - peak_gbs(4800), 1) == 153.6


def test_no_gpu_is_always_legal():
    assert verdict(Build()).legal
    assert verdict(Build(chassis="12x35", rear=True)).legal


@pytest.mark.parametrize("change", [{"chassis": "12x35"}, {"rear": True}])
def test_no_gpu_with_12x35_or_rear_drives(change):
    v = verdict(LEGAL_DW._replace(**change))
    assert (v.legal, v.rule) == (False, "no-gpu-with-12x35-or-rear")
    v = verdict(Build(gpu="a2", gpu_count=1, fans="hpr-gold", heatsink="l-type", **change))
    assert v.rule == "no-gpu-with-12x35-or-rear"


def test_the_legal_double_width_build():
    v = verdict(LEGAL_DW)
    assert v.legal and v.rule == ""
    assert GPU_BY_ID["h100"].cable in v.reason


def test_count_limits():
    assert verdict(LEGAL_DW._replace(gpu_count=3)).rule == "max-two-double-width"
    sw = Build(gpu="a2", fans="hpr-gold", heatsink="l-type")
    assert verdict(sw._replace(gpu_count=8)).legal
    assert verdict(sw._replace(gpu_count=9)).rule == "max-eight-single-width"


@pytest.mark.parametrize("riser,most", [("rc2", 0), ("rc3-2", 2), ("rc5-2", 1), ("rc10-2", 1)])
def test_double_width_positions_per_riser(riser, most):
    assert len(DW_POSITIONS[riser]) == most
    for n in (1, 2):
        v = verdict(LEGAL_DW._replace(riser=riser, gpu_count=n))
        assert v.legal == (n <= most), (riser, n, v.rule)
        if not v.legal:
            assert v.rule == "double-width-slots"


def test_fans_then_heat_sink():
    assert verdict(LEGAL_DW._replace(fans="std")).rule == "hpr-gold-fans"
    assert verdict(LEGAL_DW._replace(fans="hpr")).rule == "hpr-gold-fans"
    assert verdict(LEGAL_DW._replace(heatsink="standard")).rule == "l-type-heat-sink"


@pytest.mark.parametrize("bad", [{"cpu": "x"}, {"dimm_mts": 5200}, {"dimm_gb": 48}, {"chassis": "x"},
                                 {"riser": "rc9"}, {"gpu": "b200", "gpu_count": 1}, {"fans": "x"},
                                 {"heatsink": "x"}, {"gpu": "a2", "gpu_count": 0}, {"gpu_count": 2}])
def test_unknown_ids_are_refused(bad):
    with pytest.raises(KeyError):
        check(Build(**bad))
