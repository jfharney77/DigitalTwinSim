"""DCI-239: one fronthaul port against one radio's traffic."""

import pytest

from app import fronthaul as fh
from app.engine import (
    SITE,
    SLED,
    fronthaul_ports_needed,
    ports_needed,
    servers_needed,
    simulate,
    site_arithmetic,
)
from app.usecases import USE_CASES
from twinkit.testing import assert_engine_is_pure


def test_fronthaul_is_pure():
    assert_engine_is_pure(fh)


def test_numerology():
    assert fh.MAX_RB[100, 30] == 273
    assert len(fh.MAX_RB) == 10 + 15 + 14
    assert fh.symbols_per_second(30) == 28_000


@pytest.mark.parametrize("bits, octets", [(9, 28), (8, 25), (7, 22)])
def test_a_block_is_whole_octets_and_sets_the_raw_rate(bits, octets):
    raw = fh.stream_gbps(bfp_bits=bits, overhead=0)
    assert raw == pytest.approx(octets * 8 * 273 * 28_000 / 1e9)


@pytest.mark.parametrize("bits, raw", [(9, 1.682), (8, 1.498), (7, 1.315)])
def test_the_specs_four_bit_exponent_is_still_available(bits, raw):
    assert fh.stream_gbps(bfp_bits=bits, param_bits=4, overhead=0) == pytest.approx(
        raw, abs=5e-4
    )


def test_the_table():
    got = {r.streams: [(c.gbps, c.ports) for c in r.cells] for r in fh.rows(100)}
    assert got == {
        4: [(7.15, 1), (6.38, 1), (5.62, 1)],
        8: [(14.3, 1), (12.77, 1), (11.24, 1)],
        16: [(28.6, 2), (25.54, 2), (22.47, 1)],
    }


def test_no_port_is_filled_past_the_ceiling():
    for streams in range(1, 65):
        g = fh.radio_gbps(streams)
        n = fh.ports_for(g)
        assert g / n <= 25 * 0.9 + 1e-6
        assert n == 1 or g / (n - 1) > 25 * 0.9


def test_bad_inputs_are_refused():
    for call in (
        lambda: fh.stream_gbps(bw_mhz=100, scs_khz=15),
        lambda: fh.stream_gbps(bfp_bits=0),
        lambda: fh.radio_gbps(0),
        lambda: fh.ports_for(0),
        lambda: fh.ports_for(1, max_util=1.1),
    ):
        with pytest.raises(ValueError):
            call()


def test_the_site_still_needs_one_port_a_radio_and_one_sled():
    assert fronthaul_ports_needed(SITE) == 18
    assert servers_needed(SITE, SLED) == 1
    a = site_arithmetic()
    assert a.radio_peak_gbps == 7.15
    assert a.busiest_port_percent == pytest.approx(28.6)


def test_sixteen_stream_radios_change_the_sled_count():
    wide = {**SITE, "streams_per_radio": 16}
    three = {**wide, "radios_per_sector": 3}
    assert ports_needed(three) == 20
    assert ports_needed({**three, "bfp_bits": 7}) == 11
    assert servers_needed(three, SLED) == 1
    # All six radios a sector: the width decides between two sleds and one.
    assert (ports_needed(wide), servers_needed(wide, SLED)) == (38, 2)
    assert servers_needed({**wide, "bfp_bits": 7}, SLED) == 1


def test_the_trace_carries_the_peak_only_while_links_are_up():
    for s in simulate():
        wire = s.model_dump(by_alias=True)
        if s.fronthaul_links_up:
            assert wire["fronthaulPeakGbps"] == 128.7
        else:
            assert "fronthaulPeakGbps" not in wire


def test_the_use_case_is_served():
    uc = next(u for u in USE_CASES if u.id == "massive-mimo-sector")
    assert "estimate" in " ".join(uc.narrative)
