"""The timing arithmetic (DCI-337's table) and the trace's claims."""

from __future__ import annotations

import pytest

from app import catalog, engine
from app.anatomy import ANATOMY
from app.catalog import FACTS, PAGE_URL, READ_ON
from app.engine import MAX_W, limits, mode_table, simulate
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASES = ["standby", "hdmi_plug", "hdmi_ask_320", "hdmi_standard_blank", "hdmi_255",
          "dp_plug", "dp_320", "dp_ten_bit"]
TRACE = simulate()
BY = {s.phase: s for s in TRACE}


def test_trace_invariants():
    assert_trace_invariants(TRACE, TraceProfile(phases=PHASES, anatomy=ANATOMY))
    assert_deterministic(simulate)
    for module in (engine, catalog):
        assert_engine_is_pure(module)


# DCI-337's worked table: v total, pixel clock MHz, link use %, line us, top half ms.
@pytest.mark.parametrize("mid, v_total, clock, use, line, mid_ms, fits", [
    ("hdmi-240", 1215, 583.2, 97.2, 3.429, 1.852, True),
    ("hdmi-255-rb", 1224, 624.24, 104.04, 3.204, 1.730, False),
    ("hdmi-255", 1176, 599.76, 99.96, 3.335, 1.801, True),
    ("dp-320-8", 1267, 810.88, 75.08, 2.466, 1.332, True),
    ("dp-320-10", 1267, 810.88, 93.85, 2.466, 1.332, True),
])
def test_the_five_rows(mid, v_total, clock, use, line, mid_ms, fits):
    row = {r.id: r for r in mode_table()}[mid]
    assert (row.v_total, row.pixel_clock_mhz, row.fits) == (v_total, clock, fits)
    assert row.link_use_pct == pytest.approx(use, abs=0.005)
    assert row.line_time_us == pytest.approx(line, abs=0.0006)
    assert row.mid_screen_ms == pytest.approx(mid_ms, abs=0.0006)


def test_the_stated_limits_are_exact():
    lim = limits()
    assert lim.hdmi_ceiling_mhz == 600.0 and lim.dp_payload_gbps == 25.92
    assert lim.hdmi_max_hz_reduced_blanking == 246
    assert (lim.dp_max_hz_8bit, lim.dp_max_hz_10bit) == (406, 337)
    assert (lim.hdmi_255_max_blank_lines, lim.hdmi_255_max_blank_ms) == (96, 0.320)
    assert (lim.hdmi_255_saves_ms, lim.dp_320_saves_ms) == (0.051, 0.52)


def test_nothing_on_the_cable_exceeds_its_port():
    """The spec's two invariants, on every state."""
    for s in TRACE:
        assert s.pixel_clock_mhz <= s.port_ceiling_mhz or s.input == "none"
        assert s.link_use_pct <= 100
        if s.link_gbps:
            assert s.stream_gbps <= s.link_gbps
        if s.requested_use_pct > 100:
            assert s.refresh_hz_delivered == 0 and s.pixel_clock_mhz == 0


def test_hdmi_shows_255_and_displayport_320_as_dell_lists():
    assert BY["hdmi_255"].refresh_hz_delivered == FACTS["hdmi_hz"].value == 255
    assert BY["dp_320"].refresh_hz_delivered == FACTS["dp_hz"].value == 320
    assert max(s.refresh_hz_delivered for s in TRACE if s.input == "hdmi") == 255


def test_the_two_refusals_on_hdmi():
    assert BY["hdmi_ask_320"].requested_clock_mhz == 810.88
    assert BY["hdmi_ask_320"].requested_use_pct == pytest.approx(135.15, abs=0.01)
    assert BY["hdmi_standard_blank"].requested_clock_mhz == 624.24
    assert BY["hdmi_standard_blank"].requested_use_pct == pytest.approx(104.04, abs=0.01)


def test_the_gauge_is_at_the_ceiling_on_hdmi():
    s = BY["hdmi_255"]
    assert (s.pixel_clock_mhz, s.port_ceiling_mhz, s.link_use_pct) == (599.76, 600.0, 99.96)
    assert (s.v_total, s.v_blank_lines, s.v_blank_ms) == (1176, 96, 0.32)
    assert s.timing_basis == "tightest fit"
    assert s.mid_screen_ms == 1.801 and s.line_time_us == 3.335


def test_displayport_at_8_and_10_bits():
    eight, ten = BY["dp_320"], BY["dp_ten_bit"]
    assert (eight.stream_gbps, eight.link_use_pct, eight.port_ceiling_mhz) == (19.46, 75.081, 1080.0)
    assert (ten.stream_gbps, ten.link_use_pct, ten.port_ceiling_mhz) == (24.33, 93.852, 864.0)
    assert eight.pixel_clock_mhz == ten.pixel_clock_mhz == 810.88
    assert eight.mid_screen_ms == ten.mid_screen_ms == 1.332
    assert eight.link_gbps == 25.92


def test_the_scan_is_half_the_active_scan_and_shorter_than_the_frame():
    for s in TRACE:
        if s.refresh_hz_delivered:
            assert s.mid_screen_ms == pytest.approx(s.active_scan_ms / 2, abs=0.001)
            assert s.active_scan_ms + s.v_blank_ms == pytest.approx(1000 / s.refresh_hz_delivered, abs=0.002)
            assert s.line_time_us * s.v_total == pytest.approx(1e6 / s.refresh_hz_delivered, rel=1e-3)


def test_the_numbers_in_the_prose_are_the_engines():
    from app.leveling import leveled

    for level in (1, 2, 3, 4, 5):
        text = {s.phase: leveled(s, level).description for s in TRACE}
        assert "600" in text["hdmi_plug"]
        assert "96" in text["hdmi_255"] and "599.76" in text["hdmi_255"] or level == 5
        assert "1.332" in text["dp_320"]
        assert "93.9" in text["dp_ten_bit"]
    assert "1.801" in BY["dp_320"].description and "246" in BY["hdmi_standard_blank"].description


def test_the_power_ledger_stays_inside_the_maximum():
    assert all(s.wall_watts <= MAX_W for s in TRACE)
    assert TRACE[0].wall_watts == FACTS["standby_watts"].value == 0.5
    assert max(s.wall_watts for s in TRACE) == FACTS["operating_watts"].value == 18.10


def test_every_product_figure_carries_dells_words_and_a_read_date():
    for key, f in FACTS.items():
        assert f.says and f.source and f.read == READ_ON == "2026-12-19", key
        assert f.url == PAGE_URL and PAGE_URL.startswith("https://www.dell.com/"), key


def test_the_price_dell_showed():
    assert FACTS["price_usd"].value == 249.99
