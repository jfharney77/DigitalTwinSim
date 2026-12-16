"""Geometry/data invariants for the P2726DEB desk map. The drawing carries the
twin's argument, so the argument is pinned here."""

import json
import pathlib
from typing import get_args

from app.room import SOURCE_URLS
from app.anatomy import ANATOMY, GUIDE_URL, STORE_URL
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}
CABLE_KINDS = {"cable", "videolink", "usblink"}
DEVICE_KINDS = {"camera", "capture", "driver", "nic", "ports"}
TWIN = pathlib.Path(__file__).resolve().parents[2]


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _neighbours(rid: str) -> set[str]:
    out = set()
    for w in ANATOMY.wires:
        if w.a == rid:
            out.add(w.b)
        if w.b == rid:
            out.add(w.a)
    return out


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


def test_counts_match_the_port_list():
    """Two computers and two USB upstream ports, one each; one of everything
    behind the hub."""
    assert len(_of("host")) == 2
    assert len(_of("usbup")) == 2 == len(_of("host"))
    assert len(_of("videoin")) == 1
    for kind in ("scaler", "panel", "kvm", "hub", "camera", "capture", "driver", "nic", "ports", "pd", "power"):
        assert len(_of(kind)) == 1, kind


def test_wires_join_real_regions():
    for w in ANATOMY.wires:
        assert w.a in BY_ID and w.b in BY_ID, (w.a, w.b)
        assert w.path in {"all", "video", "usb", "power"}


# --- the lesson, in space ---------------------------------------------------


def test_one_cable_for_the_laptop_and_two_for_the_desktop():
    cables = {s.id: sorted(BY_ID[n].kind for n in _neighbours(s.id)) for s in _of("host")}
    assert cables == {"laptop": ["cable"], "desktop": ["usblink", "videolink"]}
    for cable in [r for r in ANATOMY.regions if r.kind in CABLE_KINDS]:
        near = [BY_ID[n] for n in _neighbours(cable.id)]
        assert sorted(n.zone for n in near) == ["desk", "monitor"], cable.id


def test_every_conferencing_device_hangs_from_the_hub_and_nothing_else():
    """The camera, the microphones, the speakers, the network port and the
    downstream ports each have exactly one neighbour, the hub."""
    for kind in DEVICE_KINDS:
        (region,) = _of(kind)
        assert _neighbours(region.id) == {"usb-hub"}, region.id


def test_the_hub_has_one_way_back_to_a_computer():
    """Its only neighbour that is not one of its own devices is the switch,
    and the switch is the only thing joined to both upstream ports."""
    upstream = {n for n in _neighbours("usb-hub") if BY_ID[n].kind not in DEVICE_KINDS}
    assert upstream == {"kvm"}
    assert {n for n in _neighbours("kvm") if BY_ID[n].kind == "usbup"} == {"usbc-up", "usbb-up"}
    both = [r.id for r in ANATOMY.regions if {"usbc-up", "usbb-up"} <= _neighbours(r.id)]
    assert both == ["kvm"]


def test_a_device_reaches_either_computer_only_through_the_switch():
    """Remove the switch and nothing behind the hub can reach a computer."""
    def reach(start: str, without: str) -> set[str]:
        seen, frontier = {start}, [start]
        while frontier:
            for n in _neighbours(frontier.pop()):
                if n not in seen and n != without:
                    seen.add(n)
                    frontier.append(n)
        return seen

    for rid in ("camera", "mics", "speakers", "ethernet"):
        assert {"laptop", "desktop"} <= reach(rid, without="")
        assert not {"laptop", "desktop"} & reach(rid, without="kvm"), rid


def test_power_delivery_is_wired_outside_the_switch():
    assert _neighbours("pd") == {"usbc-up", "psu"}
    assert all(w.path == "power" for w in ANATOMY.wires if "pd" in (w.a, w.b))
    assert "usbb-up" not in _neighbours("pd")


def test_only_the_usb_c_port_carries_video_usb_and_power():
    paths = lambda rid: {w.path for w in ANATOMY.wires if rid in (w.a, w.b)}  # noqa: E731
    assert paths("usbc-up") == {"all", "video", "usb", "power"}
    assert paths("usbb-up") == {"usb"}
    assert paths("hdmi-in") == {"video"}


def test_cables_are_the_thinnest_things_drawn():
    cables = [r for r in ANATOMY.regions if r.kind in CABLE_KINDS]
    thinnest = min(r.h for r in ANATOMY.regions if r.kind not in CABLE_KINDS)
    assert all(c.h < thinnest for c in cables)


def test_columns_run_computers_cables_sockets_then_the_monitors_insides():
    def right(kinds):
        return max(r.x + r.w for r in ANATOMY.regions if r.kind in kinds)

    def left(kinds):
        return min(r.x for r in ANATOMY.regions if r.kind in kinds)

    sockets = {"usbup", "videoin"}
    inside = EXPECTED_KINDS - {"host"} - CABLE_KINDS - sockets
    assert right({"host"}) <= left(CABLE_KINDS)
    assert right(CABLE_KINDS) <= left(sockets)
    assert right(sockets) <= left(inside)
    assert right({"kvm"}) <= left({"hub"}) and right({"hub"}) <= left(DEVICE_KINDS)


def test_the_panel_is_drawn_in_its_true_proportion_and_is_the_biggest_thing():
    panel = BY_ID["panel"]
    assert abs(panel.w / panel.h - 2560 / 1440) < 1e-9
    assert max(ANATOMY.regions, key=lambda r: r.w * r.h).id == "panel"


def test_video_goes_up_and_usb_goes_down():
    bottom = BY_ID["panel"].y + BY_ID["panel"].h
    assert BY_ID["scaler"].y + BY_ID["scaler"].h <= BY_ID["kvm"].y
    for rid in ("kvm", "usb-hub", "camera", "mics", "speakers", "ethernet", "ports"):
        assert BY_ID[rid].y >= bottom, rid


def test_only_the_monitors_parts_are_in_the_monitor_zone():
    for r in ANATOMY.regions:
        want = "desk" if r.kind == "host" else "cable" if r.kind in CABLE_KINDS else "monitor"
        assert r.zone == want, r.id


# --- sources ----------------------------------------------------------------


def test_no_photos_ship_and_both_documents_are_cited():
    """No photograph is licensed for this twin, so none is referenced."""
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)
    assert [s.url for s in ANATOMY.sources] == [STORE_URL, GUIDE_URL]
    assert "dell.com" in STORE_URL


def test_sources_json_records_how_each_document_was_read():
    entries = json.loads((TWIN / "sources.json").read_text())
    by_url = {e["url"]: e for e in entries}
    assert set(by_url) == {s.url for s in ANATOMY.sources} | set(SOURCE_URLS)
    for e in entries:
        assert e["howRead"] in {"opened", "summarised", "mirror"}, e["url"]
        assert e["dateAccessed"] and e["supports"], e["url"]
    assert by_url[STORE_URL]["howRead"] == "summarised"
    assert by_url[GUIDE_URL]["howRead"] == "mirror"


def test_dell_figures_in_the_stats_say_whose_they_are():
    for stat in ANATOMY.stats:
        if any(ch.isdigit() for ch in stat.value):
            assert "Dell" in stat.label, stat.label


def test_the_twins_own_reading_is_labelled_wherever_it_is_used():
    """Devices following the USB upstream is implied by the guide, not
    stated; each device's description says so at the standard level."""
    for rid in ("camera", "mics", "speakers", "ethernet"):
        assert "twin's reading" in BY_ID[rid].description, rid
    assert any(s.value == "The twin's reading of Dell's guide" for s in ANATOMY.stats)
