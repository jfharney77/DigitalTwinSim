"""Geometry/data invariants for the WL7024 map."""

from typing import get_args

from app import battery
from app.anatomy import ANATOMY
from app.engine import LOADS_ALL
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _zone(zone: str):
    return [r for r in ANATOMY.regions if r.zone == zone]


def test_region_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_regions_within_bounds():
    for r in ANATOMY.regions:
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_regions_positive_size():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            disjoint = (
                a.x + a.w <= b.x
                or b.x + b.w <= a.x
                or a.y + a.h <= b.y
                or b.y + b.h <= a.y
            )
            assert disjoint, f"{a.id} overlaps {b.id}"


def test_every_region_described():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id


def test_kinds_are_expected_set():
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_zones_are_outside_bay_and_headset():
    assert {r.zone for r in ANATOMY.regions} == {"outside", "bay", "headset"}
    assert [r.id for r in _zone("bay")] == ["pack"]
    assert [r.id for r in _zone("headset")] == LOADS_ALL


def test_the_pack_stands_alone_between_charge_and_load():
    """The geometry lesson: everything that fills the pack is left of it,
    everything that draws from it is right of it, and nothing shares its
    column."""
    p = BY_ID["pack"]
    for r in ANATOMY.regions:
        if r.id == "pack":
            continue
        assert r.x + r.w <= p.x or p.x + p.w <= r.x, r.id
    for rid in ("dock", "usb-c"):
        assert BY_ID[rid].x + BY_ID[rid].w < p.x
    for rid in LOADS_ALL:
        assert BY_ID[rid].x > p.x + p.w


def test_one_pack_is_drawn_and_no_spare():
    """Dell's page for the WL7024 lists no replacement battery, so the map
    has one pack and no swap link."""
    assert [r.id for r in _of("battery")] == ["pack"]
    assert {l.kind for l in ANATOMY.links} == {"charge", "supply", "radio"}
    assert "does not list the battery as replaceable" in BY_ID["pack"].description


def test_every_load_is_fed_by_the_pack_and_by_nothing_else():
    supply = [(l.a, l.b) for l in ANATOMY.links if l.kind == "supply"]
    assert supply == [("pack", rid) for rid in LOADS_ALL]
    for rid in LOADS_ALL:
        assert [l.a for l in ANATOMY.links if l.b == rid] == ["pack"]


def test_charge_reaches_the_pack_from_the_dock_and_the_cable():
    assert [(l.a, l.b) for l in ANATOMY.links if l.kind == "charge"] == [("dock", "pack"), ("usb-c", "pack")]


def test_links_join_real_regions_left_to_right():
    for l in ANATOMY.links:
        a, b = BY_ID[l.a], BY_ID[l.b]
        assert a.x + a.w <= b.x, (l.a, l.b)


def test_the_loads_are_one_column():
    column = [BY_ID[i] for i in LOADS_ALL]
    for r in column:
        assert (r.x, r.w, r.h) == (column[0].x, column[0].w, column[0].h)
    assert [r.y for r in column] == sorted(r.y for r in column)


def test_no_photographs_ship():
    """None of the product is licensed for this repo, so the map and every
    region carry no photo."""
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_dells_figures_are_labelled_as_dells_and_the_twins_as_the_twins():
    by_label = {s.label: s.value for s in ANATOMY.stats}
    p = battery.PUBLISHED
    assert by_label["Battery capacity (Dell)"].startswith(f"{p.capacity_mah:g} mAh")
    assert by_label["Listening time (Dell)"].startswith(
        f"Up to {p.listen_anc_off_h:g} h ANC off, {p.listen_anc_on_h:g} h ANC on")
    assert by_label["Talk time (Dell)"].startswith(
        f"Up to {p.talk_anc_off_h:g} h ANC off, {p.talk_anc_on_h:g} h ANC on")
    c = battery.currents()
    assert by_label["Average current (Dell's figures divided)"] == (
        f"{min(c.values()):.1f} to {max(c.values()):.1f} mA by mode")
    q = battery.quick_charge()
    assert by_label["Charge that puts back (Dell's figures multiplied)"] == f"{q.mah:g} mAh, at {q.charge_ma:g} mA"
    days = by_label["Days per charge, 8 h day with 4 h of calls (the twin's estimate)"]
    assert days == f"About {battery.day(4).days_per_charge:.1f}"
    assert by_label["Price (Dell US, 2026-12-19)"] == p.price
    assert by_label["Microphones (Dell)"].startswith("7,")


def test_unpublished_figures_are_stated_as_unpublished():
    by_label = {s.label: s.value for s in ANATOMY.stats}
    assert by_label["Cell voltage"].startswith("Not published")
    assert by_label["Full charge time, standby draw, codecs"].startswith("Not published")
    assert "not published" in BY_ID["pack"].description
    assert "twin's assumption" in BY_ID["hosts"].description
    assert "publishes no figure with it on" in BY_ID["busy-light"].description
    assert "a count, not positions" in BY_ID["mics"].description


def test_the_anc_block_gives_the_two_differences_dells_hours_imply():
    f = battery.feature_costs()
    text = BY_ID["anc"].description
    assert f"about {f.anc_listening:.1f} mA" in text and f"about {f.anc_talk:.1f}" in text
    assert "consistent within rounding" in text and "does not claim" in text


def test_every_source_is_a_dell_page():
    for s in ANATOMY.sources:
        assert s.url.startswith("https://") and " " not in s.url
        assert "dell.com" in s.url or "delltechnologies.com" in s.url


def test_sources_json_records_how_each_cited_page_was_read():
    import json
    import pathlib

    path = pathlib.Path(__file__).resolve().parents[2] / "sources.json"
    entries = {e["url"]: e for e in json.loads(path.read_text())}
    for s in ANATOMY.sources:
        e = entries[s.url]
        assert e["howRead"] not in ("", "unrecorded") and e["dateAccessed"]
        assert e["supports"], s.url


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "zone" in data["regions"][0]
    assert {"a", "b", "kind"} == set(data["links"][0])
