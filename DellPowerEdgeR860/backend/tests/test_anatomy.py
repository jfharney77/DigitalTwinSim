"""Geometry/data invariants for the R860 map. The drawing carries the twin's
idea: four sockets with sixteen slots each, exactly two supplies, and beside
each supply the feed whose voltage decides what it can give."""

import json
import pathlib
import re
from typing import get_args

from app.anatomy import ANATOMY, FAN_COUNT, PCIE_SLOTS, PSU_BAYS, SOCKET_COUNT
from app.catalog import CATALOG
from app.engine import CHANNELS_PER_SOCKET, DIMM_SLOTS, SOCKETS
from app.models import RegionKind
from app.supplies import SUPPLY_BAYS

TWIN = pathlib.Path(__file__).resolve().parents[2]
EXPECTED_KINDS = set(get_args(RegionKind))


def _by_kind(kind):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _one(rid):
    return next(r for r in ANATOMY.regions if r.id == rid)


def test_region_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_every_kind_is_drawn():
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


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


def test_four_sockets_with_sixteen_slots_each_and_memory_nowhere_else():
    cpus = sorted(_by_kind("cpu"), key=lambda r: r.socket)
    assert [r.socket for r in cpus] == [1, 2, 3, 4]
    assert len(cpus) == SOCKET_COUNT == SOCKETS and len({(r.w, r.h) for r in cpus}) == 1
    banks = _by_kind("memory")
    assert sum(b.slots for b in banks) == DIMM_SLOTS == 64
    for socket in range(1, SOCKETS + 1):
        cpu, a, b = _one(f"cpu-{socket}"), _one(f"dimm-{socket}a"), _one(f"dimm-{socket}b")
        assert a.slots + b.slots == 16 and a.channels + b.channels == CHANNELS_PER_SOCKET == 8
        assert a.x + a.w <= cpu.x and cpu.x + cpu.w <= b.x
        assert a.y == cpu.y == b.y
    assert all(r.slots == 0 for r in ANATOMY.regions if r.kind != "memory")


def test_the_two_boards_are_two_rows():
    """Two processors on the system board, two on the PEM board above it
    (Dell's Technical Guide, Figures 9 and 10)."""
    y = {i: _one(f"cpu-{i}").y for i in range(1, 5)}
    assert y[1] == y[2] and y[3] == y[4] and y[3] < y[1]
    assert all("system board" in _one(f"cpu-{i}").label for i in (1, 2))
    assert all("PEM board" in _one(f"cpu-{i}").label for i in (3, 4))


def test_two_supplies_and_one_feed_beside_each():
    assert len(_by_kind("power")) == len(_by_kind("outlet")) == PSU_BAYS == SUPPLY_BAYS == 2
    for i in (1, 2):
        psu, feed = _one(f"psu-{i}"), _one(f"feed-{i}")
        assert psu.x + psu.w <= feed.x and (psu.y, psu.h) == (feed.y, feed.h)


def test_counts_dell_lists():
    assert len(_by_kind("cooling")) == FAN_COUNT == 6
    slots = [r for r in _by_kind("pcie") if r.id.startswith("pcie-")]
    assert len(slots) == PCIE_SLOTS == 8


def test_air_meets_drives_fans_processors_and_the_rear_in_that_order():
    bay = _one("drive-bay")
    fans, sockets = _by_kind("cooling"), [r for r in ANATOMY.regions if r.socket]
    rear = [*_by_kind("pcie"), *_by_kind("power"), _one("idrac")]
    assert bay.x + bay.w <= min(f.x for f in fans)
    assert max(f.x + f.w for f in fans) <= min(s.x for s in sockets)
    assert max(s.x + s.w for s in sockets) <= min(r.x for r in rear)


# --- Sourcing --------------------------------------------------------------


def test_every_cited_url_is_in_sources_json_with_how_it_was_read():
    listed = {e["url"]: e for e in json.loads((TWIN / "sources.json").read_text())}
    for source in ANATOMY.sources:
        assert source.url in listed, source.url
        entry = listed[source.url]
        assert entry["howRead"] in {"opened", "summarised", "not-opened"}
        assert entry["dateAccessed"], source.url
        if entry["howRead"] == "opened":
            assert entry["supports"], f"{source.url}: opened, but supports nothing"
    opened = [e for e in listed.values() if e["howRead"] == "opened"]
    assert any("dell.com" in e["url"] for e in opened)


def test_a_source_that_was_not_opened_says_so_in_its_label():
    listed = {e["url"]: e for e in json.loads((TWIN / "sources.json").read_text())}
    for source in ANATOMY.sources:
        if listed[source.url]["howRead"] != "opened":
            assert "not opened" in source.label, source.label


def test_the_one_page_that_was_not_opened_carries_nothing():
    listed = {e["url"]: e for e in json.loads((TWIN / "sources.json").read_text())}
    unread = [u for u, e in listed.items() if e["howRead"] == "not-opened"]
    assert unread == ["https://www.dell.com/support/manuals/en-us/poweredge-r860/per860_ism_pub/psu-specifications"]
    assert listed[unread[0]]["supports"] == []


def test_estimates_are_marked_and_no_price_is_stated():
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert stats["Other part watts"].startswith("Estimates")
    assert "no duration given; not used" in stats["Peak output"]
    assert "no price" in stats["Availability"]
    text = json.dumps([ANATOMY.model_dump(), *[c.model_dump() for c in CATALOG]])
    assert not re.search(r"[$€£]\s?\d", text)
