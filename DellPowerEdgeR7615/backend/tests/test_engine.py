"""Trace invariants for the R7615 assemble engine, and the domain claims:
the label is not the speed, and the GPU kit's rules fall in order."""

from __future__ import annotations

import itertools

import pytest

from app import engine
from app.anatomy import ANATOMY
from app.engine import GPU_LEGAL, PAGE_DEFAULT, UPGRADE, judge, simulate
from app.rules import CHANNELS, CHASSIS, CPU_MAX_MTS, DIMM_LABELS_MTS, RISERS, Build, verdict
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants

PHASES = ["default-build", "memory-trains", "upgrade-6400", "per-core", "gpu-chassis", "gpu-fans", "gpu-legal",
          "gpu-third"]
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)


def test_deterministic():
    assert_deterministic(simulate)


def test_engine_is_pure():
    assert_engine_is_pure(engine)


def test_one_step_per_phase_in_order():
    assert [s.phase for s in simulate()] == PHASES


def test_the_page_default_runs_at_4800_with_460_8_gbs():
    j = judge(PAGE_DEFAULT)
    assert (j.dimm_label_mts, j.dimm_run_mts) == (5600, 4800)
    assert j.peak_bandwidth_gbs == 460.8 and j.memory_gb == 768 and j.cores == 16
    assert j.per_core_gbs == 28.8


def test_the_6400_upgrade_buys_no_bandwidth():
    t = simulate()
    assert t[2].dimm_label_mts == 6400 and t[2].dimm_run_mts == t[1].dimm_run_mts == CPU_MAX_MTS
    assert t[2].peak_bandwidth_gbs == t[1].peak_bandwidth_gbs == 460.8
    assert t[2].label_bandwidth_gbs == 614.4 and t[2].bandwidth_lost_to_label_gbs == 153.6
    assert judge(UPGRADE).peak_bandwidth_gbs == judge(PAGE_DEFAULT).peak_bandwidth_gbs


@pytest.mark.parametrize("mts", DIMM_LABELS_MTS)
def test_peak_bandwidth_never_depends_on_the_label(mts):
    j = judge(Build(dimm_mts=mts))
    assert j.dimm_run_mts == CPU_MAX_MTS
    assert j.peak_bandwidth_gbs == round(CHANNELS * CPU_MAX_MTS * 8 / 1000, 1)
    assert round(j.peak_bandwidth_gbs + j.bandwidth_lost_to_label_gbs, 1) == j.label_bandwidth_gbs


def test_per_core_share_is_the_peak_over_the_cores():
    t = simulate()
    assert t[3].cores == 128 and t[3].per_core_gbs == 3.6
    assert t[3].peak_bandwidth_gbs == t[1].peak_bandwidth_gbs


def test_step_zero_reports_no_measured_memory_yet():
    s = simulate()[0]
    assert s.dimm_run_mts == 0 and s.peak_bandwidth_gbs == 0.0


def test_the_gpu_walk_meets_the_rules_in_order():
    t = simulate()
    assert [(s.legal, s.rule) for s in t[4:]] == [
        (False, "no-gpu-with-12x35-or-rear"), (False, "hpr-gold-fans"), (True, ""), (False, "max-two-double-width"),
    ]
    assert all(s.gpus == 2 for s in t[4:7]) and t[7].gpus == 3
    assert verdict(GPU_LEGAL).legal


def test_the_memory_steps_have_no_gpu():
    assert all(s.gpus == 0 and s.legal for s in simulate()[:4])


def test_every_legal_gpu_build_has_hpr_gold_and_l_type_and_no_12x35_or_rear():
    """Exhaustive over the build space the GPU rules care about."""
    for chassis, rear, riser, gpu, n, fans, hs in itertools.product(
        CHASSIS, (False, True), RISERS, ("a2", "a40", "h100"), range(1, 10), ("std", "hpr", "hpr-gold"),
        ("standard", "l-type"),
    ):
        b = Build(chassis=chassis, rear=rear, riser=riser, gpu=gpu, gpu_count=n, fans=fans, heatsink=hs)
        if verdict(b).legal:
            assert fans == "hpr-gold" and hs == "l-type" and chassis != "12x35" and not rear
            assert n <= (2 if gpu != "a2" else 8)
