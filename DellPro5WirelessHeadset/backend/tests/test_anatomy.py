"""Geometry/data invariants for the WL527 map."""

from typing import get_args

from app import pack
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
    for rid in ("usb-c", "stand", "spare-pack"):
        assert BY_ID[rid].x + BY_ID[rid].w < p.x
    for rid in LOADS_ALL:
        assert BY_ID[rid].x > p.x + p.w


def test_two_packs_are_drawn_and_only_one_is_in_the_headset():
    packs = _of("battery")
    assert {r.id for r in packs} == {"pack", "spare-pack"}
    assert BY_ID["spare-pack"].zone == "outside"
    assert [(l.a, l.b) for l in ANATOMY.links if l.kind == "swap"] == [("spare-pack", "pack")]


def test_every_load_is_fed_by_the_pack_and_by_nothing_else():
    supply = [(l.a, l.b) for l in ANATOMY.links if l.kind == "supply"]
    assert supply == [("pack", rid) for rid in LOADS_ALL]
    for rid in LOADS_ALL:
        assert [l.a for l in ANATOMY.links if l.b == rid] == ["pack"]


def test_charge_reaches_the_pack_from_the_port_and_the_stand():
    assert [(l.a, l.b) for l in ANATOMY.links if l.kind == "charge"] == [("usb-c", "pack"), ("stand", "pack")]


def test_links_join_real_regions_left_to_right():
    for l in ANATOMY.links:
        a, b = BY_ID[l.a], BY_ID[l.b]
        assert a.x + a.w <= b.x, (l.a, l.b)


def test_the_loads_are_one_column():
    column = [BY_ID[i] for i in LOADS_ALL]
    for r in column:
        assert (r.x, r.w, r.h) == (column[0].x, column[0].w, column[0].h)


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
    h = pack.BY_ID["wl527"]
    assert by_label["Battery capacity (Dell)"].startswith(f"{h.capacity_mah:g} mAh")
    assert by_label["Battery replaceable (Dell)"].startswith("Yes")
    assert by_label["Listening time (Dell)"] == f"Up to {h.listen_anc_off_h:g} h ANC off, {h.listen_anc_on_h:g} h ANC on"
    assert by_label["Talk time (Dell)"] == f"{h.talk_anc_off_h:g} h ANC off, {h.talk_anc_on_h:g} h ANC on"
    assert by_label["Average current (Dell's figures divided)"] == "7.9 to 21.4 mA by mode"
    years = by_label["Years to 80 % on the default week (the twin's estimate)"]
    assert years == f"About {pack.plan().years_to_end:.1f}"
    assert by_label["Price (Dell US, 2026-12-18)"].startswith(h.price)


def test_unpublished_figures_are_stated_as_unpublished():
    by_label = {s.label: s.value for s in ANATOMY.stats}
    assert by_label["Cycle life and fade"] == "Not published"
    assert by_label["Replacement pack price"].startswith("Not published")
    assert "not published" in BY_ID["pack"].description
    assert "no price and no procedure" in BY_ID["spare-pack"].description
    assert "twin's assumption" in BY_ID["hosts"].description


def test_the_anc_block_gives_the_two_differences_dells_hours_imply():
    h = pack.BY_ID["wl527"]
    listen = pack.current_ma(750, h.listen_anc_on_h) - pack.current_ma(750, h.listen_anc_off_h)
    talk = pack.current_ma(750, h.talk_anc_on_h) - pack.current_ma(750, h.talk_anc_off_h)
    text = BY_ID["anc"].description
    assert f"about {listen:.1f} mA" in text and f"about {talk:.1f} mA" in text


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
