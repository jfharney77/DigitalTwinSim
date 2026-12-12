"""Sub-NUMA clustering (DCI-219): the table of crossings and latencies, the
break-even, and what the setting must not change."""

from __future__ import annotations

from fractions import Fraction

import pytest
from fastapi.testclient import TestClient

from app.engine import (
    MEMORY_GB,
    SNC_MODES,
    WORKLOAD_GB,
    break_even_percent,
    capacity_warning,
    domain_cross_share,
    domain_latency,
    simulate,
    snc,
    snc_off_latency,
)
from app.main import app
from twinkit.testing import assert_deterministic

MODES = {m.id: m for m in snc().modes}


def _at(mode: str, phase: str):
    (state,) = [s for s in MODES[mode].trace if s.phase == phase]
    return state


@pytest.mark.parametrize(
    "mode, phase, cross, percent, latency, off",
    [
        ("snc2", "run", 2240, 35.0, 1.0525, 1.075),
        ("snc2", "steady", 2624, 41.0, 1.0615, 1.075),
        ("snc4", "run", 3360, 52.5, 1.07875, 1.1125),
        ("snc4", "steady", 3744, 58.5, 1.08775, 1.1125),
    ],
)
def test_the_table(mode, phase, cross, percent, latency, off):
    s = _at(mode, phase)
    assert (s.cross_domain_accesses_m, s.cross_domain_percent) == (cross, percent)
    assert (s.mean_latency_multiple, s.snc_off_latency_multiple) == (latency, off)


@pytest.mark.parametrize("domains, ratio, percent", [(4, 110, 2.1), (4, 115, 3.0), (4, 125, 4.7)])
def test_the_size_of_the_win_grows_with_the_ratio(domains, ratio, percent):
    on = domain_latency(domain_cross_share(domains, Fraction(0)), ratio)
    off = snc_off_latency(domains, ratio)
    assert round(100 * (off - on) / off, 1) == percent


def test_snc_off_has_no_domain_counter():
    mode = MODES["off"]
    assert mode.domains == 1 and mode.what_if is None and mode.break_even_percent is None
    for s in mode.trace:
        assert s.cross_domain_accesses_m is None and s.mean_latency_multiple is None


def test_the_socket_counter_is_zero_in_every_mode():
    for mode in MODES.values():
        assert [s.cross_socket_accesses_m for s in mode.trace] == [0] * len(simulate())


def test_the_default_trace_knows_nothing_of_the_setting():
    for state in simulate():
        assert not any("domain" in name for name in type(state).model_fields)
        assert state.numa_nodes in (0, 1)


@pytest.mark.parametrize("mode, even", [("snc2", 50.0), ("snc4", 75.0)])
def test_snc_wins_until_the_migrated_share_reaches_k_minus_one_over_k(mode, even):
    w = MODES[mode].what_if
    assert MODES[mode].break_even_percent == break_even_percent(SNC_MODES[mode]) == even
    for r, ratio in enumerate(w.far_ratio_percents):
        for m, migrated in enumerate(w.migrated_percents):
            on, off = w.mean_latency[r][m], w.snc_off_latency[r]
            if migrated < even:
                assert on < off, (ratio, migrated)
            elif migrated == even:
                assert on == off, ratio
            else:
                assert on > off, (ratio, migrated)


def test_the_slider_grid_agrees_with_the_trace():
    for mode in ("snc2", "snc4"):
        w = MODES[mode].what_if
        r = w.far_ratio_percents.index(115)
        assert (w.far_ratio_percents[0], w.far_ratio_percents[-1]) == (105, 130)
        for phase, migrated in (("run", 0), ("steady", 20)):
            m = w.migrated_percents.index(migrated)
            assert w.mean_latency[r][m] == _at(mode, phase).mean_latency_multiple


def test_bandwidth_does_not_move():
    assert {m.total_bandwidth_gbs for m in MODES.values()} == {1638.4}
    four = MODES["snc4"]
    assert (four.bandwidth_per_domain_gbs, four.threads_per_domain) == (409.6, 40)
    assert (four.channels_per_domain, four.cores_per_domain) == (4, 48)


def test_each_domain_holds_its_share_and_a_larger_workload_warns():
    four = MODES["snc4"]
    assert _at("snc4", "run").domain_used_gb == [192] * 4
    assert four.memory_per_domain_gb == 256 and four.capacity_warning == ""
    assert WORKLOAD_GB <= MEMORY_GB
    assert "300 GB in each of 4 domains" in capacity_warning(1200, 4)


def test_endpoint():
    client = TestClient(app)
    body = client.get("/api/snc").json()
    assert [m["id"] for m in body["modes"]] == ["off", "snc2", "snc4"]
    assert (body["farRatioPercent"], body["migratedPercent"]) == (115, 20)
    notes = {client.get(f"/api/snc?level={n}").json()["note"] for n in (1, 3, 5)}
    assert len(notes) == 3
    assert_deterministic(snc)
