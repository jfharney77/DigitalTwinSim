"""The chain's arithmetic and the choice between the two models (DCI-237)."""

from __future__ import annotations

import pytest

from app import chain
from app.catalog import FACTS
from twinkit.displaytiming import cvt_rb2, stream_bps
from twinkit.testing import assert_engine_is_pure


def test_chain_is_pure():
    assert_engine_is_pure(chain)


def test_the_stream_is_the_guides_pixel_clock():
    assert chain.CLOCK_MHZ == {120: FACTS["clock_120_mhz"].value, 100: FACTS["clock_100_mhz"].value,
                               60: FACTS["clock_60_mhz"].value}
    assert chain.stream_gbps(120, 8) == pytest.approx(15.9864)
    assert chain.stream_gbps(120, 10) == pytest.approx(19.983)
    assert chain.stream_gbps(100, 8) == pytest.approx(12.9216)
    assert chain.stream_gbps(60, 8) == pytest.approx(7.6752)


def test_the_specs_cvt_figures_sit_beside_the_real_ones():
    """DCI-237 estimated the streams by CVT reduced blanking v2 and pinned
    19.32, 15.46 and 9.38 Gb/s. Dell's guide prints the pixel clocks, which
    are a little higher: 19.98, 15.99 and 9.59."""
    def cvt(hz, bits):
        return round(stream_bps(cvt_rb2(3440, 1440, hz), bits) / 1e9, 2)

    assert (cvt(120, 10), cvt(120, 8), cvt(60, 10)) == (19.32, 15.46, 9.38)
    assert round(chain.stream_gbps(120, 10), 2) == 19.98 > 19.32
    assert round(chain.stream_gbps(120, 8), 2) == 15.99 > 15.46
    assert round(chain.stream_gbps(60, 10), 2) == 9.59 > 9.38
    # The spec's headline (two 10-bit streams are about 38.6 of 40) does not
    # survive: with Dell's clock they are 39.97, and each needs a 25.92 tunnel.
    assert round(2 * chain.stream_gbps(120, 10), 2) == 39.97
    assert not chain.two_tunnels_fit(120, 10)


def test_what_a_tunnel_reserves_is_the_kernels_formula():
    by = {(c.rate_gbps, c.lanes): c.payload_gbps for c in chain.CONNECTIONS}
    # drivers/thunderbolt/tunnel.c dp_bw[]: 8100 x 4 = 25920, 5400 x 4 = 17280,
    # 8100 x 2 = 12960, 2700 x 4 = 8640 Mb/s.
    assert by == {(8.1, 4): 25.92, (5.4, 4): 17.28, (8.1, 2): 12.96, (2.7, 4): 8.64}
    assert [c.payload_gbps for c in chain.CONNECTIONS] == sorted(by.values())
    assert chain.reserved_gbps(120, 8) == 17.28
    assert chain.reserved_gbps(120, 10) == 25.92
    assert chain.connection_for(26.0) is None


def test_two_pictures_on_one_cable():
    assert chain.two_tunnels_fit(120, 8) and 2 * 17.28 == pytest.approx(34.56)
    assert chain.left_for_data_gbps(34.56) == 5.44
    assert chain.left_for_data_gbps(17.28) == 22.72
    # Why Optimized might be needed (the twin's reading, not Dell's): if the
    # first picture took the widest connection, a second 17.28 would not fit.
    assert chain.DP14_GBPS + 17.28 > chain.LINK_GBPS


def test_the_guides_usb_c_modes_agree_with_the_arithmetic():
    """Dell's guide lists a USB-C source at 120 Hz in High Resolution mode
    (four lanes) and 100 Hz in High Data Speed mode (two lanes)."""
    assert chain.stream_gbps(120, 8) <= chain.DP14_GBPS
    assert chain.stream_gbps(120, 8) > 12.96 >= chain.stream_gbps(100, 8)


def test_dells_table_is_transcribed():
    rows = {c.id: (c.host_label, c.second_cable, c.primary, c.secondary) for c in chain.GUIDE_TABLE}
    assert rows == {
        "tbt-tbt": ("TBT4 or TBT3", "thunderbolt", chain.FULL, chain.FULL),
        "tbt-usbc": ("TBT4 or TBT3", "usb-c", chain.FULL, chain.NOT_SUPPORTED),
        "usbc-tbt": ("USB-C (MFDP)", "thunderbolt", chain.FULL, chain.NOT_SUPPORTED),
        "usbc-usbc": ("USB-C (MFDP)", "usb-c", chain.FULL, chain.NOT_SUPPORTED),
    }
    assert chain.GUIDE_BITS == FACTS["guide_bits"].value == 8


def test_exactly_one_model_reproduces_dells_table():
    assert chain.agreement("tunnel") == [True, True, True, True]
    assert chain.agreement("mst") == [False, False, False, False]
    assert chain.pick_model() == "tunnel"


def test_compression_does_not_rescue_the_single_link_model():
    got = [chain.mst_model(c.host, c.second_cable, compressed=True) == (c.primary, c.secondary)
           for c in chain.GUIDE_TABLE]
    assert got == [True, False, False, False]


def test_the_pick_fails_when_neither_model_fits(monkeypatch):
    monkeypatch.setattr(chain, "GUIDE_TABLE", (
        chain.GuideCase("x", "usb-c", "USB-C", "usb-c", chain.FULL, "3440 x 1440 at 100 Hz"),
    ))
    with pytest.raises(ValueError):
        chain.pick_model()


def test_the_hub_shares_what_is_left():
    assert chain.share_hub(22.72, 2.5, 10.0) == (2.5, 10.0)
    assert chain.share_hub(5.44, 2.5, 10.0) == (2.5, 2.94)
    assert chain.share_hub(0.0, 2.5, 10.0) == (0.0, 0.0)
    assert chain.share_hub(1.0, 2.5, 10.0) == (1.0, 0.0)
