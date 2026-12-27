"""The arithmetic the S5232F-ON twin stands on (app/fabric.py)."""

from __future__ import annotations

import pytest

from app import fabric
from app.fabric import (
    DESIGN_SPINES,
    FORWARDING_FIGURES,
    design,
    frame_bytes_at,
    incast_ms,
    leaf_down_gbps,
    leaf_up_gbps,
    line_rate_bpps,
    links_per_leaf_per_spine,
    max_leaves,
    paths_per_server,
    port_sum_gbps,
    ratio,
    ratio_after_loss,
    share_lost,
)
from twinkit.testing import assert_engine_is_pure


def test_module_is_pure():
    assert_engine_is_pure(fabric)


def test_dells_figures_as_read():
    assert (fabric.SPINE_PORTS, fabric.PORT_GBPS, fabric.SFP_PORTS) == (32, 100, 2)
    assert (fabric.CAPACITY_GBPS, fabric.BUFFER_MB, fabric.LATENCY_NS) == (3200, 32, 877)
    assert [f.printed for f in FORWARDING_FIGURES] == ["4.8 Bpps", "2.4 Bpps", "1.5 Bpps"]
    assert all("read 2026-12-19" in f.source for f in FORWARDING_FIGURES)


def test_quoted_power_figures():
    assert (fabric.TYPICAL_WATTS, fabric.MAX_WATTS) == (360, 635)


def test_the_spec_table():
    """DCI-232's rule: max_leaves = spine ports / links per leaf per spine."""
    assert max_leaves(2, 4, 32) == 16
    assert max_leaves(4, 4, 32) == 32
    assert max_leaves(1, 4, 32) == 8
    assert [links_per_leaf_per_spine(n) for n in DESIGN_SPINES] == [4, 2, 1]


def test_uneven_spreads_are_refused():
    with pytest.raises(AssertionError):
        links_per_leaf_per_spine(3)


def test_a_leaf_is_three_to_one_and_what_one_spine_costs():
    assert leaf_down_gbps() == 1200
    assert leaf_up_gbps(2) == leaf_up_gbps(4) == 400
    assert ratio(1200, leaf_up_gbps(2)) == ratio(1200, leaf_up_gbps(4)) == 3.0
    assert ratio(1200, 0) == 0.0
    assert ratio_after_loss(2) == 6.0 and ratio_after_loss(4) == 4.0
    assert share_lost(2) == 0.5 and share_lost(4) == 0.25
    assert leaf_up_gbps(2, spines_up=1) == 200 and leaf_up_gbps(4, spines_up=3) == 300


def test_design_rows():
    one, two, four = (design(n) for n in DESIGN_SPINES)
    assert (two.leaves, two.pairs, two.server_ports, two.typical_watts) == (16, 8, 768, 720)
    assert (four.leaves, four.pairs, four.server_ports, four.typical_watts) == (32, 16, 1536, 1440)
    assert (one.leaves, one.share_lost_pct) == (8, 100.0)
    assert (two.share_lost_pct, four.share_lost_pct) == (50.0, 25.0)
    for d in (one, two, four):
        assert d.leaves * d.links == fabric.SPINE_PORTS


def test_paths_per_server():
    """(spines up, links per leaf per spine): two leaves per server."""
    assert paths_per_server(2, 2) == 8 and paths_per_server(1, 2) == 4
    assert paths_per_server(4, 1) == 8 and paths_per_server(3, 1) == 6


def test_port_sum_is_twenty_more_than_dells_capacity():
    assert port_sum_gbps() == 3220
    assert port_sum_gbps() - fabric.CAPACITY_GBPS == 20


def test_three_packet_rates_against_line_rate():
    assert round(line_rate_bpps(), 3) == 4.762
    assert round(frame_bytes_at(4.8), 1) == 63.3
    assert round(frame_bytes_at(2.4), 1) == 146.7
    assert round(frame_bytes_at(1.5), 1) == 246.7
    by = {f.printed: f for f in FORWARDING_FIGURES}
    assert by["2.4 Bpps"].bpps == 2.4


def test_incast_arithmetic():
    """Four 100 GbE senders into one 100 GbE port: 300 Gb/s of excess."""
    assert round(incast_ms(), 3) == 0.427
    assert round(incast_ms(share=1.0), 3) == 0.853
    with pytest.raises(AssertionError):
        incast_ms(senders=1)
    assert fabric.BUFFER_SHARE_ESTIMATE == 0.5
