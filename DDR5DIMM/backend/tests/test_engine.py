"""Trace invariants, and the one idea: two subchannels double the requests in
flight and leave the peak where a 64-bit bus at the same rate would put it."""

from __future__ import annotations

import pytest

from app import engine, product
from app.anatomy import ANATOMY
from app.engine import (
    DDR4_ID,
    ONE_SIDED_ID,
    SCENARIOS,
    STORY_ID,
    burst_ns,
    bytes_per_burst,
    channel_gbs,
    evaluate,
    peak_gbs,
    simulate,
)
from app.leveling import LEVELS, leveled
from app.models import ModuleRequest
from app.product import BASIS, SPEEDS_MTS
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants

PHASES = {
    STORY_ID: ["slot-power", "pmic-rails", "spd-hub", "rcd-shared", "one-burst", "two-at-once", "same-peak"],
    DDR4_ID: ["ddr4-one-bus", "ddr4-one-line", "ddr4-peak"],
    ONE_SIDED_ID: ["all-on-a", "b-waits", "interleaved"],
}


@pytest.mark.parametrize("scenario", PHASES)
def test_trace_invariants(scenario):
    assert_trace_invariants(simulate(scenario), TraceProfile(phases=PHASES[scenario], anatomy=ANATOMY))
    assert_deterministic(lambda: simulate(scenario))


def test_every_scenario_has_a_trace():
    assert [s.id for s in SCENARIOS] == list(PHASES)
    with pytest.raises(KeyError):
        simulate("nope")


@pytest.mark.parametrize("module", [engine, product])
def test_engine_and_product_are_pure(module):
    assert_engine_is_pure(module)


def test_the_read_figures():
    """Rambus, read 2026-12-21: 2 x (32 + 8) bits, BL16 = 64 bytes; DDR4 72 bits, BL8."""
    assert (product.SUBCHANNELS, product.DATA_BITS, product.ECC_BITS, product.BURST_LENGTH) == (2, 32, 8, 16)
    assert bytes_per_burst(32, 16) == 64 == product.CACHE_LINE_BYTES == bytes_per_burst(64, 8)
    assert (product.BULK_V, product.VDD_V, product.LAUNCH_MTS) == (12.0, 1.1, 4800)


def test_the_arithmetic_by_hand():
    assert (burst_ns(5600), burst_ns(4800), burst_ns(3200, 8)) == (2.857, 3.333, 2.5)
    assert (channel_gbs(5600), peak_gbs(5600), peak_gbs(3200, 1, 64)) == (22.4, 44.8, 25.6)
    assert [peak_gbs(m) for m in SPEEDS_MTS] == [38.4, 44.8, 51.2]


@pytest.mark.parametrize("mts", SPEEDS_MTS)
def test_two_subchannels_have_exactly_the_peak_of_one_64_bit_bus(mts):
    assert peak_gbs(mts) == peak_gbs(mts, 1, 64) == 2 * channel_gbs(mts)


def test_a_ddr5_subchannel_takes_longer_per_line_than_a_64_bit_bus_at_the_same_rate():
    """Half the wires, twice the beats: per line it is slower, and two run at once."""
    for mts in SPEEDS_MTS:
        assert burst_ns(mts) == pytest.approx(2 * burst_ns(mts, 8), abs=0.001)


def test_ecc_is_a_quarter_of_the_data_on_ddr5_and_an_eighth_on_ddr4():
    assert bytes_per_burst(product.ECC_BITS, 16) / 64 == 0.25
    assert bytes_per_burst(product.DDR4_ECC_BITS, 8) / 64 == 0.125


def test_the_signature_step_is_two_lines_in_the_time_of_one():
    t = simulate()
    one, two = t[4], t[5]
    assert (one.phase, two.phase) == ("one-burst", "two-at-once")
    assert (one.lines_in_flight, two.lines_in_flight) == (1, 2)
    assert one.burst_ns == two.burst_ns == 2.857
    assert two.delivered_gbs == 2 * one.delivered_gbs == two.peak_gbs == 44.8
    assert two.data_bytes == 128 and two.ecc_bytes == 32


def test_power_is_made_on_the_module_only_after_the_slot_gives_12_v():
    t = simulate()
    assert (t[0].board_volts, t[0].dram_volts, t[0].rail_made_on) == (12.0, 0.0, "none")
    assert all((s.dram_volts, s.rail_made_on) == (1.1, "module") for s in t[1:])
    for s in simulate(DDR4_ID):
        assert s.rail_made_on == "board" and s.board_volts == s.dram_volts


def test_no_data_moves_before_the_module_is_configured():
    t = simulate()
    assert [s.lines_in_flight for s in t[:4]] == [0, 0, 0, 0] and all(s.burst_ns == 0 for s in t[:4])


def test_ddr4_has_one_line_in_flight_and_ddr5_two():
    d4, d5 = simulate(DDR4_ID), simulate()
    assert max(s.lines_in_flight for s in d4) == 1 and max(s.lines_in_flight for s in d5) == 2
    assert d4[-1].peak_gbs == 25.6 and d5[-1].peak_gbs == 44.8


def test_one_sided_is_half_and_interleaved_is_all():
    t = simulate(ONE_SIDED_ID)
    assert (t[1].delivered_gbs, t[2].delivered_gbs) == (22.4, 44.8)
    assert t[1].active_regions == ["dram-b", "ecc-b"]


@pytest.mark.parametrize("share", [0, 1, 25, 50, 51, 75, 99, 100])
@pytest.mark.parametrize("mts", SPEEDS_MTS)
def test_a_stream_finishes_with_its_busier_subchannel(mts, share):
    v = evaluate(ModuleRequest(mts=mts, lines=1000, share_on_a=share))
    a, b = v.channels
    assert a.lines + b.lines == 1000 and a.lines == round(1000 * share / 100)
    assert v.finish_ns == max(a.busy_ns, b.busy_ns)
    assert v.delivered_gbs <= v.peak_gbs and v.of_peak >= 0.5 - 1e-9
    assert (v.delivered_gbs == v.peak_gbs) == (a.lines == b.lines)
    assert a.ecc_bytes == a.lines * 16 and a.data_bytes == a.lines * 64


@pytest.mark.parametrize("body", [dict(mts=5200), dict(share_on_a=101), dict(lines=0)])
def test_requests_the_twin_does_not_offer_are_refused(body):
    with pytest.raises(KeyError):
        evaluate(ModuleRequest(**body))


def test_every_constant_has_a_basis_and_only_three_kinds_exist():
    assert set(BASIS.values()) == {"read", "arithmetic", "not read"}


@pytest.mark.parametrize("scenario", PHASES)
def test_every_step_reads_differently_at_all_five_levels(scenario):
    for s in simulate(scenario):
        assert len({leveled(s, lv).description for lv in LEVELS}) == 5, s.phase


@pytest.mark.parametrize("scenario", PHASES)
def test_once_data_moves_it_never_stops_moving(scenario):
    """A step after the first burst that showed nothing in flight would draw the module going idle."""
    t = simulate(scenario)
    first = next(i for i, s in enumerate(t) if s.lines_in_flight)
    for s in t[first:]:
        assert s.lines_in_flight > 0 and s.delivered_gbs > 0 and s.burst_ns > 0, s.phase
        assert s.delivered_gbs <= s.peak_gbs, s.phase
