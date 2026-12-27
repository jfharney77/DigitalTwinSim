"""The trace's claims: one cable, two pictures, and what is left (DCI-237)."""

from __future__ import annotations

from app import catalog, chain, engine
from app.anatomy import ANATOMY
from app.catalog import FACTS, GUIDE_URL, PAGE_URL, READ_ON
from app.engine import guide_table, model_pick, power_ledger, simulate, stream_table
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASES = ["standby", "one", "hub", "chain", "squeeze", "split", "charge", "usbc_host"]
TRACE = simulate()
BY = {s.phase: s for s in TRACE}


def test_trace_invariants():
    assert_trace_invariants(TRACE, TraceProfile(phases=PHASES, anatomy=ANATOMY))
    assert_deterministic(simulate)
    for module in (engine, catalog):
        assert_engine_is_pure(module)


def test_one_cable_on_the_laptop_on_every_step():
    assert [s.cables_to_laptop for s in TRACE] == [1] * len(TRACE)
    assert engine.cables_to_laptop() == 1


def test_the_cable_is_never_overspent():
    for s in TRACE:
        assert s.reserved_gbps == round(s.reserved_a_gbps + s.reserved_b_gbps, 2)
        assert abs(s.streams_gbps - (s.panel_a_gbps + s.panel_b_gbps)) < 0.011
        assert s.streams_gbps <= s.reserved_gbps
        assert s.panel_a_gbps <= s.reserved_a_gbps and s.panel_b_gbps <= s.reserved_b_gbps
        assert s.reserved_gbps + s.left_for_data_gbps == s.link_gbps
        assert s.hub_delivered_gbps <= s.left_for_data_gbps
        assert s.hub_delivered_gbps <= s.hub_asked_gbps
        assert s.hub_delivered_gbps == round(s.ethernet_gbps + s.usb_copy_gbps, 2)


def test_the_headline_numbers():
    assert (BY["one"].panel_a_gbps, BY["one"].reserved_gbps, BY["one"].left_for_data_gbps) == (15.99, 17.28, 22.72)
    assert (BY["hub"].hub_asked_gbps, BY["hub"].hub_delivered_gbps) == (12.5, 12.5)
    assert (BY["chain"].streams_gbps, BY["chain"].reserved_gbps, BY["chain"].left_for_data_gbps) == (31.97, 34.56, 5.44)
    sq = BY["squeeze"]
    assert (sq.hub_asked_gbps, sq.hub_delivered_gbps, sq.ethernet_gbps, sq.usb_copy_gbps) == (12.5, 5.44, 2.5, 2.94)


def test_the_hub_gives_way_and_no_panel_does():
    before, after = BY["chain"], BY["squeeze"]
    assert (after.panel_a_hz, after.panel_b_hz) == (before.panel_a_hz, before.panel_b_hz) == (120, 120)
    assert after.reserved_gbps == before.reserved_gbps
    assert after.hub_delivered_gbps < after.hub_asked_gbps
    # With one monitor the same load was delivered in full.
    assert BY["hub"].hub_delivered_gbps == BY["hub"].hub_asked_gbps == after.hub_asked_gbps


def test_refresh_rates_are_the_guides():
    by_id = {c.id: c for c in chain.GUIDE_TABLE}
    for s in TRACE:
        if s.secondary_supported == "n/a":
            assert s.panel_b_hz == 0
            continue
        row = by_id["tbt-tbt" if s.host == "thunderbolt" else "usbc-tbt"]
        assert (s.secondary_supported == "yes") == (row.secondary != chain.NOT_SUPPORTED)
        assert s.panel_a_hz == 120
        assert s.panel_b_hz == (120 if row.secondary == chain.FULL else 0)
    assert BY["usbc_host"].secondary_supported == "no" and BY["usbc_host"].link_gbps == 25.92
    assert BY["usbc_host"].left_for_data_gbps == 0


def test_the_split_adds_a_display_and_no_cable():
    assert [s.displays_seen for s in TRACE] == [0, 1, 1, 2, 2, 3, 3, 1]
    assert BY["split"].reserved_gbps == BY["chain"].reserved_gbps


def test_power_stays_under_dells_maximum():
    for s in TRACE:
        assert s.wall_at_least_w == s.monitor_w + s.power_delivery_w <= FACTS["max_watts"].value
    assert BY["standby"].monitor_w == 0.5 and BY["one"].monitor_w == 31.5
    assert BY["charge"].power_delivery_w == 90 and BY["charge"].wall_at_least_w == 121.5
    p = power_ledger()
    assert p.listed_w == p.monitor_w + p.laptop_w + p.thunderbolt_down_w + p.usb_c_down_w == 166.5
    assert p.listed_w + p.unlisted_w == p.max_w == 250


def test_the_tables():
    g = guide_table()
    assert [r.id for r in g] == ["tbt-tbt", "tbt-usbc", "usbc-tbt", "usbc-usbc"]
    assert all(r.tunnel_agrees for r in g) and not any(r.mst_agrees for r in g)
    m = model_pick()
    assert (m.chosen, m.tunnel_rows_agree, m.mst_rows_agree, m.rows) == ("tunnel", 4, 0, 4)
    s = {r.id: r for r in stream_table()}
    assert (s["120-8"].stream_gbps, s["120-8"].reserved_gbps, s["120-8"].two_reserved_gbps, s["120-8"].two_fit) == (15.99, 17.28, 34.56, True)
    assert (s["120-10"].stream_gbps, s["120-10"].two_reserved_gbps, s["120-10"].two_fit) == (19.98, 51.84, False)
    assert s["120-10"].guide_says == "" and s["120-8"].guide_says


def test_the_usb_a_count_is_settled_at_five():
    """DCI-237 read 5, 4 and 3 on Dell's page as a conflict. The page's three
    listings are 5, 4 + 1 and 3 + 1 + 1, and the guide says 4 rear + 1 bottom."""
    assert FACTS["usb_a"].value == FACTS["guide_usb_a"].value == 5
    assert "add to 5" in FACTS["usb_a"].says


def test_every_fact_names_its_source_and_date():
    for key, fact in FACTS.items():
        assert fact.says and fact.read == READ_ON == "2026-12-19", key
        assert fact.url in (PAGE_URL, GUIDE_URL), key


def test_prose_quotes_the_trace():
    assert "15.99" in BY["one"].description and "17.28" in BY["one"].description and "22.72" in BY["one"].description
    assert "34.56" in BY["chain"].description and "Optimized" in BY["chain"].description
    assert "2.94" in BY["squeeze"].description and "5.44" in BY["squeeze"].description
    assert "121.5" in BY["charge"].description
    assert "not supported" in BY["usbc_host"].description
