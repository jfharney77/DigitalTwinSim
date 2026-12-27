"""Geometry/data invariants for the R960 map. The drawing carries the twin's
idea: four identical sockets, each with its own sixteen slots, and one block
of links between them that claims no topology."""

import json
import pathlib
import re
from typing import get_args

from app.anatomy import (
    ANATOMY,
    FAN_SETS,
    PCIE_SLOTS,
    PSU_BAYS,
    SOCKET_COUNT,
)
from app.catalog import CATALOG
from app.engine import (
    CHANNELS_PER_SOCKET,
    DIMM_SLOTS,
    SOCKETS,
    dimms_per_channel,
    dimms_per_socket,
)
from app.models import RegionKind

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


def test_four_identical_sockets():
    cpus = sorted(_by_kind("cpu"), key=lambda r: r.socket)
    assert len(cpus) == SOCKET_COUNT == SOCKETS == 4
    assert [r.id for r in cpus] == [f"cpu-{i}" for i in range(1, 5)]
    assert [r.socket for r in cpus] == [1, 2, 3, 4]
    assert len({(r.w, r.h) for r in cpus}) == 1


def test_every_socket_has_sixteen_slots_in_two_banks_and_nothing_else_has_memory():
    """64 slots = 4 sockets x 8 channels x 2 per channel, and the map draws
    that sum: two banks of eight slots on four channels beside each socket."""
    banks = _by_kind("memory")
    assert sum(b.slots for b in banks) == DIMM_SLOTS == 64
    for socket in range(1, SOCKETS + 1):
        mine = [b for b in banks if b.socket == socket]
        assert [b.id for b in sorted(mine, key=lambda b: b.id)] == [
            f"dimm-{socket}a", f"dimm-{socket}b",
        ]
        assert sum(b.slots for b in mine) == dimms_per_socket() == 16
        assert sum(b.channels for b in mine) == CHANNELS_PER_SOCKET == 8
        for b in mine:
            assert b.slots == b.channels * dimms_per_channel()
    for r in ANATOMY.regions:
        if r.kind != "memory":
            assert r.slots == 0 and r.channels == 0, r.id


def test_a_sockets_memory_is_beside_it_on_both_sides():
    for socket in range(1, SOCKETS + 1):
        cpu, a, b = _one(f"cpu-{socket}"), _one(f"dimm-{socket}a"), _one(f"dimm-{socket}b")
        assert a.x + a.w <= cpu.x and cpu.x + cpu.w <= b.x
        assert a.y == cpu.y == b.y and a.h == cpu.h == b.h


def test_the_two_boards_are_two_rows():
    """Processors 1 and 2 are on the system board and 3 and 4 on the
    expansion module (Dell's service manual); the map gives each board a row."""
    y = {i: _one(f"cpu-{i}").y for i in range(1, 5)}
    assert y[1] == y[2] and y[3] == y[4] and y[3] < y[1]
    for i in (1, 2):
        assert "system board" in _one(f"cpu-{i}").label
    for i in (3, 4):
        assert "expansion module" in _one(f"cpu-{i}").label


def test_the_links_are_one_block_that_claims_no_topology():
    (links,) = _by_kind("interconnect")
    assert "to confirm" in links.label
    assert "illustrative" in links.description
    assert links.socket == 0
    # It lies strictly between the two rows of sockets and touches neither.
    top = max(r.y + r.h for r in ANATOMY.regions if r.socket in (3, 4))
    bottom = min(r.y for r in ANATOMY.regions if r.socket in (1, 2))
    assert top < links.y and links.y + links.h < bottom


def test_counts_dell_lists():
    assert len(_by_kind("cooling")) == FAN_SETS == 6
    assert len(_by_kind("power")) == PSU_BAYS == 4
    slots = [r for r in _by_kind("pcie") if r.id.startswith("pcie-")]
    assert len(slots) == PCIE_SLOTS == 12
    assert len({(r.x, r.w, r.h) for r in slots}) == 1


def test_air_meets_drives_fans_processors_and_the_rear_in_that_order():
    bay = _one("drive-bay")
    fans, sockets = _by_kind("cooling"), [r for r in ANATOMY.regions if r.socket]
    rear = [*_by_kind("pcie"), *_by_kind("power"), _one("idrac")]
    assert bay.x + bay.w <= min(f.x for f in fans)
    assert max(f.x + f.w for f in fans) <= min(s.x for s in sockets)
    assert max(s.x + s.w for s in sockets) <= min(r.x for r in rear)


# --- Sourcing --------------------------------------------------------------


def _served_text() -> str:
    payload = [ANATOMY.model_dump(), *[c.model_dump() for c in CATALOG]]
    return json.dumps(payload)


def test_every_cited_url_is_in_sources_json_with_how_it_was_read():
    listed = {e["url"]: e for e in json.loads((TWIN / "sources.json").read_text())}
    for source in ANATOMY.sources:
        assert source.url in listed, source.url
        entry = listed[source.url]
        assert entry["howRead"] in {"opened", "search-excerpt", "not-opened"}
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


def test_no_accelerator_model_is_named():
    """Dell's page gives a count and a wattage and no model."""
    text = _served_text()
    for name in ("NVIDIA", "Nvidia", "Radeon", "Tesla", "L40", "A40", "H100", "Gaudi", "Flex 1"):
        assert name not in text, name


def test_unsourced_figures_are_marked():
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "to confirm" in stats["Socket links"]
    assert "not published" in stats["Power"]
    assert "illustrative" in stats["The twin's model"]
    assert "no price" in stats["Availability"]
    assert not re.search(r"[$€£]\s?\d", _served_text())
    by_id = {c.id: c for c in CATALOG}
    assert "illustrative" in by_id["placement"].limits.lower()
    links = next(o for o in by_id["processors"].options if o.id == "socket-links")
    assert "confirm" in links.summary and "illustrative" in links.details
