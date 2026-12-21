"""Geometry/data invariants for the SL525 map."""

from typing import get_args

from app import battery, room
from app.anatomy import ANATOMY
from app.engine import ECHO_LOOP
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def _zone(zone: str):
    return [r.id for r in ANATOMY.regions if r.zone == zone]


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


def test_zones_are_room_puck_desk_and_far_end():
    assert {r.zone for r in ANATOMY.regions} == {"room", "puck", "desk", "far"}
    assert _zone("room") == ["talkers", "walls"]
    assert _zone("puck") == ["mics", "speaker", "aec", "controller", "battery"]
    assert _zone("far") == ["far-end"]


def test_the_room_is_left_of_the_puck_and_the_desk_is_right_of_it():
    """The geometry lesson: the room is drawn as part of the system, on the
    side of the puck its microphones and speaker face."""
    room_right = max(BY_ID[i].x + BY_ID[i].w for i in _zone("room"))
    puck_left = min(BY_ID[i].x for i in _zone("puck"))
    puck_right = max(BY_ID[i].x + BY_ID[i].w for i in _zone("puck"))
    desk_left = min(BY_ID[i].x for i in _zone("desk") + _zone("far"))
    assert room_right < puck_left and puck_right < desk_left
    for rid in ("mics", "speaker"):
        assert BY_ID[rid].x == puck_left
    room_area = sum(BY_ID[i].w * BY_ID[i].h for i in _zone("room"))
    acoustic = sum(BY_ID[i].w * BY_ID[i].h for i in ("mics", "speaker"))
    assert room_area >= acoustic


def test_both_the_talkers_and_the_walls_feed_the_microphones():
    into_mics = sorted((l.a, l.kind) for l in ANATOMY.links if l.b == "mics")
    assert into_mics == [("talkers", "sound"), ("walls", "echo")]


def test_the_echo_loop_is_closed_on_the_map():
    """Far end to speaker to walls to microphones and back: every hop of the
    loop the trace lights is a drawn link."""
    pairs = {frozenset((l.a, l.b)) for l in ANATOMY.links}
    hops = [("far-end", "laptop"), ("laptop", "receiver"), ("receiver", "controller"), ("controller", "aec"),
            ("aec", "speaker"), ("speaker", "walls"), ("walls", "mics"), ("mics", "aec")]
    for a, b in hops:
        assert frozenset((a, b)) in pairs, (a, b)
    assert set(ECHO_LOOP) == {x for hop in hops for x in hop}


def test_links_join_real_regions_and_none_is_drawn_twice():
    seen = set()
    for l in ANATOMY.links:
        assert l.a in BY_ID and l.b in BY_ID and l.a != l.b
        key = frozenset((l.a, l.b))
        assert key not in seen
        seen.add(key)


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
    assert by_label["Microphone pickup range (Dell)"] == "98.40 in; up to 2.5 meters"
    assert by_label["Microphones (Dell)"].startswith("4, omni-directional")
    assert by_label["Speaker (Dell)"] == "60 mm dynamic, mono, 8 W RMS, 82 dB SPL, 86 dB peak"
    assert by_label["Connections (Dell)"] == "Bluetooth 5.3; 8 paired devices, 2 simultaneous"
    assert by_label["Battery (Dell)"] == '"3200", no unit; 12 hours talk mode, 9 hours music mode'
    assert by_label["Size and weight (Dell)"] == "4.92 in diameter, 1.54 in deep, 12.52 oz, IP64"
    assert by_label["Price (Dell US, 2026-12-19)"] == "$189.99"
    dc = " / ".join(f"{room.critical_distance(r):.2f}" for r in room.ROOMS) + " m"
    assert by_label["Critical distance in three rooms (the twin's estimate)"] == dc == "0.47 / 0.59 / 0.83 m"
    assert by_label["Battery energy (the twin's reading of 3200)"].startswith(f"{battery.energy_wh():.2f} Wh")


def test_unpublished_figures_are_stated_as_unpublished():
    by_label = {s.label: s.value for s in ANATOMY.stats}
    assert by_label["Echo canceller filter length"] == "Not published"
    assert by_label["Room the pickup range was measured in"] == "Not published"
    assert "no filter length" in BY_ID["aec"].description
    assert "no unit" in BY_ID["battery"].description
    assert "does not say what room" in BY_ID["walls"].description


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
