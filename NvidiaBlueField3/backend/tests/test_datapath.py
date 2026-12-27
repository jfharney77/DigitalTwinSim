"""The data path priced in host cores (DCI-400): a what-if beside the mode
table. Every pinned number here was recomputed from the formula, and the
places where the catalogue item's own table differs are marked."""

from __future__ import annotations

import itertools

import pytest
from fastapi.testclient import TestClient

from app import datapath, engine, slowpath
from app.main import app
from twinkit.testing import assert_engine_is_pure

LARGE, IMIX, SMALL = (datapath.MIXES[m] for m in ("large", "imix", "small"))
EST = datapath.SW_PPS_PER_CORE


def test_wire_bits_count_the_preamble_and_the_gap():
    assert datapath.wire_bits(1518) == 8 * 1538 == 12_304
    assert datapath.wire_bits(64) == 672
    # the same wire sizes the slow-path panel uses
    assert datapath.wire_bits(1518) / 8 == dict((f, w) for f, _, w in slowpath.FRAMES)["mtu1500"]
    assert datapath.wire_bits(64) / 8 == dict((f, w) for f, _, w in slowpath.FRAMES)["min"]
    with pytest.raises(ValueError):
        datapath.wire_bits(0)


def test_the_imix_mean():
    assert datapath.mean_frame_bytes(IMIX) == pytest.approx(4342 / 12)
    assert round(datapath.mean_frame_bytes(IMIX), 1) == 361.8
    with pytest.raises(ValueError):
        datapath.mean_frame_bytes(())
    with pytest.raises(ValueError):
        datapath.mean_frame_bytes(((64, 0),))


def test_packets_per_second_at_400_gbps():
    assert datapath.LINK_GBPS * 1e9 == slowpath.LINE_RATE_BPS
    assert datapath.pps(400, LARGE) == pytest.approx(400e9 / 12_304)
    assert datapath.pps(400, SMALL) == pytest.approx(400e9 / 672)
    assert [round(datapath.pps(400, m) / 1e6, 1) for m in (LARGE, IMIX, SMALL)] == [
        32.5, 130.9, 595.2,
    ]
    assert round(datapath.pps(200, IMIX) / 1e6, 1) == 65.5
    # half the load on 400 Gb/s is the 200 Gb/s row
    assert datapath.pps(400, IMIX, 0.5) == pytest.approx(datapath.pps(200, IMIX))
    with pytest.raises(ValueError):
        datapath.pps(400, IMIX, 1.5)


def test_switching_cores_at_the_estimated_rate():
    got = [
        round(datapath.software_cores(400, m, 1, EST, 40.0).switching, 1)
        for m in (LARGE, IMIX, SMALL)
    ]
    assert got == [10.8, 43.6, 198.4]


def test_encryption_cores_from_intels_measured_rates():
    """Frame bits over the measured Gb/s per core. The catalogue item's 10.0
    at every size came from a flat 5 GB/s applied to the wire rate."""
    got = [round(datapath.cores_at(m, 100).encryption, 1) for m in ("large", "imix", "small")]
    assert got == [5.4, 9.7, 22.3]
    large = datapath.cores_at("large", 100)
    assert large.encryption == pytest.approx(400e9 * 1518 / 1538 / 73.26e9)


def test_the_flat_estimate_counts_frame_bytes_not_the_gap():
    """With the catalogue item's flat 5 GB/s the encryption cores are 9.9,
    9.5 and 7.6, not 10.0 three times: preamble and gap are never encrypted."""
    flat = datapath.AES_GBYTES_PER_CORE_ESTIMATE * 8
    cores = [datapath.software_cores(400, m, 1, EST, flat) for m in (LARGE, IMIX, SMALL)]
    assert [round(c.encryption, 1) for c in cores] == [9.9, 9.5, 7.6]
    # the item's "about 21" and "about 54" hold on that basis
    assert [round(c.data_path) for c in cores[:2]] == [21, 53]
    assert round(cores[0].data_path, 1) == 20.7
    assert round(cores[1].data_path, 1) == 53.1


def test_the_served_totals():
    big, mixed, tiny = (datapath.cores_at(m, 100) for m in ("large", "imix", "small"))
    assert [round(c.data_path, 1) for c in (big, mixed, tiny)] == [16.2, 53.4, 220.7]
    assert [round(c.needed, 1) for c in (big, mixed, tiny)] == [21.2, 58.4, 225.7]
    assert big.shortfall == 0 and mixed.shortfall == 0
    assert round(mixed.tenant, 1) == 5.6


def test_the_default_position_is_about_32_of_64():
    d = datapath.cores_at(datapath.DEFAULT_MIX, datapath.DEFAULT_LOAD)
    assert round(d.switching, 1) == 21.8
    assert round(d.encryption, 1) == 4.9
    assert round(d.data_path, 1) == 26.7
    assert round(d.needed, 1) == 31.7
    assert round(d.needed) == 32
    assert d.needed + d.tenant == pytest.approx(engine.HOST_CORES)


def test_the_shortfall_at_64_byte_packets():
    tiny = datapath.cores_at("small", 100)
    assert tiny.needed > engine.HOST_CORES
    assert round(tiny.shortfall, 1) == 161.7
    assert tiny.shortfall == pytest.approx(tiny.needed - engine.HOST_CORES)
    assert tiny.tenant == 0
    # every core the control plane does not hold runs the data path
    assert tiny.carried_share == pytest.approx(
        (engine.HOST_CORES - datapath.control_cores()) / tiny.data_path
    )
    assert round(tiny.carried_share, 3) == 0.267


def test_the_measured_conntrack_rate_runs_short_at_full_rate_imix():
    c = datapath.cores_at("imix", 100, "measured-conntrack")
    assert round(c.data_path, 1) == 82.5
    assert round(c.shortfall, 1) == 23.5


def test_the_engines_rows_are_read_not_retyped(monkeypatch):
    assert datapath.control_cores() == 5
    assert datapath.pipeline_cores() == 0
    body = datapath.response()
    assert body.dpu_mode_host_cores == 0
    assert body.nic_mode_host_cores == 5
    assert body.host_cores == engine.HOST_CORES == 64
    before = datapath.cores_at("imix", 50).needed
    monkeypatch.setattr(
        engine, "_TASK_SPECS",
        engine._TASK_SPECS + (("extra", "Another agent", 3, False),),
    )
    assert datapath.control_cores() == 8
    assert datapath.cores_at("imix", 50).needed == pytest.approx(before + 3)


def test_the_pipeline_costs_no_cores_at_any_load():
    """In DPU mode the same row is 0 whatever the traffic."""
    for mode in ("zero-trust", "dpu", "nic"):
        tasks = engine.tasks_under(mode)
        assert sum(t.cores for t in tasks if t.region_id == "hw-pipeline") == 0
    assert all(s.host_cores_spent_on_infrastructure == 0 for s in engine.simulate())


def test_the_trace_and_the_mode_table_do_not_read_this_module():
    rows = dict((r.id, r.host_cores_spent_on_infrastructure) for r in engine.mode_rows())
    assert rows == {"zero-trust": 0, "dpu": 0, "nic": 5}
    assert len(engine.mode_rows()) == 3
    source = open(engine.__file__, encoding="utf-8").read()
    assert "datapath" not in source


GRID_LOADS = (0.0, 0.1, 0.37, 0.5, 0.99, 1.0)
GRID_RATES = (0.5e6, 1.8e6, 3e6, 4.2e6, 20e6)
GRID_CRYPTO = (8.0, 13.65, 40.0, 73.26)


def test_cores_rise_with_link_rate_and_with_load():
    for mix, rate, crypto in itertools.product((LARGE, IMIX, SMALL), GRID_RATES, GRID_CRYPTO):
        by_link = [
            datapath.software_cores(g, mix, 1, rate, crypto).data_path
            for g in (0, 10, 25, 100, 200, 400, 800)
        ]
        by_load = [
            datapath.software_cores(400, mix, u, rate, crypto).data_path for u in GRID_LOADS
        ]
        for series in (by_link, by_load):
            assert all(a <= b for a, b in zip(series, series[1:]))
        assert by_link[0] == 0


def test_cores_rise_with_packet_rate_at_a_fixed_bit_rate():
    """Smaller frames mean more packets in the same bits, so more switching."""
    sizes = (9000, 1518, 594, 256, 64)
    for rate in GRID_RATES:
        switching = [
            datapath.software_cores(400, ((s, 1),), 1, rate, 40.0).switching for s in sizes
        ]
        assert all(a < b for a, b in zip(switching, switching[1:]))


def test_large_packets_never_need_more_cores_than_the_mix():
    for load, rate, crypto in itertools.product(GRID_LOADS, GRID_RATES, GRID_CRYPTO):
        big = datapath.software_cores(400, LARGE, load, rate, crypto)
        mixed = datapath.software_cores(400, IMIX, load, rate, crypto)
        tiny = datapath.software_cores(400, SMALL, load, rate, crypto)
        assert big.data_path <= mixed.data_path <= tiny.data_path
    for load, rate_id in itertools.product(datapath.LOADS, [r[0] for r in datapath.SWITCH_RATES]):
        served = [datapath.cores_at(m, load, rate_id).data_path for m in ("large", "imix", "small")]
        assert served == sorted(served)


def test_properties_on_inputs_nobody_wrote():
    hypothesis = pytest.importorskip("hypothesis")
    st = hypothesis.strategies

    @hypothesis.settings(max_examples=200, derandomize=True, database=None, deadline=None)
    @hypothesis.given(
        link=st.floats(1, 1600),
        more=st.floats(0, 1600),
        load=st.floats(0.01, 1),
        rate=st.floats(0.2e6, 20e6),
        crypto=st.floats(8, 200),
        share=st.floats(0, 1),
    )
    def check(link, more, load, rate, crypto, share):
        for mix in (LARGE, IMIX, SMALL):
            a = datapath.software_cores(link, mix, load, rate, crypto, share)
            b = datapath.software_cores(link + more, mix, load, rate, crypto, share)
            assert b.data_path >= a.data_path
            assert a.needed == pytest.approx(datapath.control_cores() + a.switching + a.encryption)
            assert a.tenant == 0 or a.shortfall == 0
            assert 0 < a.carried_share <= 1
        big = datapath.software_cores(link, LARGE, load, rate, crypto, share)
        mixed = datapath.software_cores(link, IMIX, load, rate, crypto, share)
        assert big.data_path <= mixed.data_path
        assert big.packets_per_s < mixed.packets_per_s

    check()


def test_the_default_rate_is_the_estimate_and_says_so():
    kinds = dict((rid, kind) for rid, _, kind, _, _ in datapath.SWITCH_RATES)
    assert kinds[datapath.DEFAULT_SWITCH_RATE] == "estimate"
    assert sorted(kinds.values()) == ["estimate", "measured", "measured"]
    body = datapath.response()
    default = next(r for r in body.switch_rates if r.id == body.default_switch_rate_id)
    assert "estimate" in default.label and "estimate" in default.basis
    assert "estimate" in body.explain
    # NVIDIA's own figure is quoted and attributed, and is not an input
    assert "300 CPU cores" in body.vendor_claim and "NVIDIA" in body.vendor_claim
    assert body.vendor_claim_cores == 300
    assert "not what NIC mode means" in body.third_case_note


def test_the_module_is_pure():
    assert_engine_is_pure(datapath, also_ban=("random",))


def test_the_route_serves_every_position_at_every_level():
    client = TestClient(app)
    texts = set()
    for level in (1, 2, 3, 4, 5):
        body = client.get(f"/api/datapath?level={level}").json()
        texts.add(body["explain"])
        assert [m["id"] for m in body["mixes"]] == ["large", "imix", "small"]
        for mix in body["mixes"]:
            assert [c["switchRateId"] for c in mix["cases"]] == [
                r[0] for r in datapath.SWITCH_RATES
            ]
            for case in mix["cases"]:
                assert [p["loadPct"] for p in case["points"]] == list(datapath.LOADS)
    assert len(texts) == 5
    default = client.get("/api/datapath").json()
    imix = next(m for m in default["mixes"] if m["id"] == default["defaultMixId"])
    case = next(c for c in imix["cases"] if c["switchRateId"] == default["defaultSwitchRateId"])
    at = next(p for p in case["points"] if p["loadPct"] == default["defaultLoadPct"])
    assert round(at["hostCoresNeeded"], 1) == 31.7


def test_the_tenant_route_is_untouched():
    """The what-if is its own route; the trace's answer has no new field."""
    body = TestClient(app).get("/api/tenant").json()
    assert [m["id"] for m in body["modes"]] == ["zero-trust", "dpu", "nic"]
    assert [m["hostCoresSpentOnInfrastructure"] for m in body["modes"]] == [0, 0, 5]
    assert body["trace"][-1]["hostCoresSpentOnInfrastructure"] == 0
