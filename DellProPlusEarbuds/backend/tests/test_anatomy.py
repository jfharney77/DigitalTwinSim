"""Geometry/data invariants for the EB525 map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.engine import CONNECTION_LIMIT, HOSTS, PAIRING_LIMIT, PATH_REGIONS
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


def test_zones_are_hosts_air_earbuds_case():
    assert {r.zone for r in ANATOMY.regions} == {"hosts", "air", "earbuds", "case"}
    assert [r.id for r in _zone("case")] == ["case"]
    assert {r.id for r in _zone("air")} == {"receiver-link", "bluetooth-link"}


def test_exactly_two_radio_paths_lie_between_the_hosts_and_the_earbuds():
    """The geometry lesson: Dell's two simultaneous connections, drawn. Every
    host is left of both radio paths' right edge, the earbuds are strictly
    right of it, and the only regions in the air are the two paths."""
    radios = _of("radio")
    assert len(radios) == CONNECTION_LIMIT
    earbuds_left = min(r.x for r in _zone("earbuds"))
    for r in radios:
        assert r.x + r.w <= earbuds_left
    for host in _of("host"):
        for r in radios:
            assert host.x + host.w <= r.x, (host.id, r.id)


def test_both_paths_end_on_one_block_and_one_line_leaves_it_for_the_speakers():
    (soc,) = _of("soc")
    into = [l for l in ANATOMY.links if l.b == soc.id]
    assert {l.a for l in into} == {"receiver-link", "bluetooth-link"}
    out = [l for l in ANATOMY.links if l.a == soc.id]
    assert [(l.b, l.kind) for l in out] == [("speakers", "downlink"), ("mic-model", "uplink")]
    for radio in _of("radio"):
        assert soc.y <= radio.y and radio.y + radio.h <= soc.y + soc.h, radio.id


def test_the_laptop_is_drawn_reaching_the_earbuds_only_through_the_receiver():
    from_laptop = [l for l in ANATOMY.links if l.a == "laptop"]
    assert [(l.b, l.kind) for l in from_laptop] == [("receiver", "usb")]
    receiver, laptop = BY_ID["receiver"], BY_ID["laptop"]
    assert laptop.x + laptop.w <= receiver.x
    assert laptop.y <= receiver.y and receiver.y + receiver.h <= laptop.y + laptop.h


def test_links_join_real_regions_left_to_right():
    for l in ANATOMY.links:
        a, b = BY_ID[l.a], BY_ID[l.b]
        assert a.x + a.w <= b.x, (l.a, l.b)


def test_the_host_boxes_stand_for_the_engines_pairing_list():
    """Four boxes for five hosts: every engine host maps to a host region,
    and the list fits Dell's limit."""
    host_regions = {r.id for r in _of("host")}
    assert {region for _, _, _, region in HOSTS} == host_regions
    assert len(HOSTS) <= PAIRING_LIMIT
    for path in PATH_REGIONS.values():
        assert set(path) <= set(BY_ID)
    # The off-site hosts have no line to either radio path.
    assert not [l for l in ANATOMY.links if "elsewhere" in (l.a, l.b)]


def test_the_earbuds_blocks_are_right_of_the_controller_in_one_column():
    (soc,) = _of("soc")
    column = [BY_ID[i] for i in ("speakers", "listening-mode", "mic-model")]
    for r in column:
        assert r.x >= soc.x + soc.w
        assert (r.x, r.w, r.h) == (column[0].x, column[0].w, column[0].h)
        assert soc.y <= r.y and r.y + r.h <= soc.y + soc.h


def test_no_photographs_ship():
    """None of the product is licensed for this repo, so the map and every
    region carry no photo. (The template's photo test was deleted with its
    photographs; this is what replaces it.)"""
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_dells_figures_are_labelled_as_dells_and_the_twins_as_the_twins():
    by_label = {s.label: s.value for s in ANATOMY.stats}
    assert by_label["Paired devices, maximum (Dell)"] == str(PAIRING_LIMIT)
    assert by_label["Simultaneous connections, maximum (Dell)"] == str(CONNECTION_LIMIT)
    assert by_label["Hosts heard at once (the twin's claim)"] == "1"
    assert by_label["Which connected host is heard"].startswith("Not published")


def test_unpublished_figures_are_stated_as_unpublished():
    assert any(s.label == "Audio codecs" and s.value == "Not published" for s in ANATOMY.stats)
    assert "does not publish" in BY_ID["bluetooth-link"].description
    assert "not published" in BY_ID["multipoint"].description
    assert "models no battery" in BY_ID["case"].description


def test_every_source_is_a_dell_page():
    for s in ANATOMY.sources:
        assert s.url.startswith("https://") and " " not in s.url
        assert "dell.com" in s.url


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
