"""Checks every PowerEdge chassis twin runs on itself.

A twin's ``tests/`` call these with its own data and then add what only that
machine can get wrong. ``twinkit/tests/test_poweredge.py`` breaks each rule on
purpose, so a check that stopped checking would be noticed.
"""

from __future__ import annotations

from typing import Any, Iterable
from urllib.parse import urlparse

from .poweredge import LIVE_PICTURE_HOSTS, POWERON_PHASES, Chassis, ChassisAnatomy, PowerOnState, poweron_seconds


def assert_map(anatomy: ChassisAnatomy) -> None:
    """Every block is inside the outline, has a size, a description, and room of its own."""
    ids = [r.id for r in anatomy.regions]
    assert len(ids) == len(set(ids)), "region ids repeat"
    for r in anatomy.regions:
        assert r.w > 0 and r.h > 0, f"{r.id} has no area"
        assert r.x >= 0 and r.y >= 0 and r.x + r.w <= anatomy.width and r.y + r.h <= anatomy.height, f"{r.id} is off the map"
        assert r.description.strip() and r.label.strip(), r.id
    for i, a in enumerate(anatomy.regions):
        for b in anatomy.regions[i + 1:]:
            apart = a.x + a.w <= b.x or b.x + b.w <= a.x or a.y + a.h <= b.y or b.y + b.h <= a.y
            assert apart, f"{a.id} overlaps {b.id}"
    assert anatomy.stats and anatomy.sources and anatomy.overview.strip()


def assert_live_pictures(anatomy: ChassisAnatomy, *, at_least: int = 8) -> None:
    """A live picture is the vendor's, on the vendor's server, credited and linked;
    its outlines are real parts, once each, inside the picture."""
    known = {r.id for r in anatomy.regions}
    assert anatomy.live_pictures, "no live picture to compare the drawing with"
    for p in anatomy.live_pictures:
        url = urlparse(p.image_url)
        assert url.scheme == "https" and url.hostname in LIVE_PICTURE_HOSTS, f"{p.image_url}: not an allowed host"
        assert urlparse(p.page_url).scheme == "https" and p.page_label.strip(), f"{p.id}: no page to link"
        assert "Dell" in p.credit, f"{p.id}: the picture is Dell's and the credit must say so"
        assert p.width > 0 and p.height > 0
        seen: set[str] = set()
        for s in p.hotspots:
            assert s.region_id in known, f"{p.id}: no part {s.region_id!r} on the map"
            assert s.region_id not in seen, f"{p.id}: {s.region_id!r} is outlined twice"
            seen.add(s.region_id)
            assert len(s.points) >= 3, s.region_id
            assert all(0 <= x <= 1 and 0 <= y <= 1 for x, y in s.points), f"{s.region_id} runs off the picture"
        assert len(seen) >= min(at_least, len(known)), f"{p.id}: only {len(seen)} parts are compared"


def assert_poweron_then_act(trace: list[PowerOnState], c: Chassis, act_phase: str) -> None:
    """The seven shared phases, then the act; memory training the longest step of the
    power-on; the host dark until it is told to start."""
    phases = [s.phase for s in trace]
    order = [*POWERON_PHASES, act_phase]
    seen = [p for i, p in enumerate(phases) if i == 0 or p != phases[i - 1]]
    assert seen == order, seen
    durations = [s.elapsed_seconds - (trace[i - 1].elapsed_seconds if i else 0) for i, s in enumerate(trace)]
    shared = [i for i, s in enumerate(trace) if s.phase in POWERON_PHASES]
    longest = max(shared, key=durations.__getitem__)
    assert trace[longest].label == f"{c.memory} memory training", trace[longest].label
    assert durations.count(durations[longest]) == 1 or max(durations[i] for i in shared if i != longest) < durations[longest]
    assert trace[0].power_watts == 0
    assert sum(durations[i] for i in shared if trace[i].phase in ("poweron", "post", "boot", "os")) == poweron_seconds(c)


def assert_ledgers_close(trace: Iterable[PowerOnState]) -> list[Any]:
    """Every ledger's rows add to its total, and the act keeps one."""
    books = [s.ledger for s in trace if s.ledger is not None]
    assert books, "the act keeps no ledger"
    for b in books:
        assert abs(sum(r.value for r in b.rows) - b.total) < 1e-6, f"{b.title}: rows do not add to the total"
        assert all(r.value >= 0 for r in b.rows), f"{b.title}: a negative row"
        assert b.unit.strip() and b.basis in ("arithmetic", "illustrative")
    return books


def assert_catalog(catalog: Iterable[Any], usecases: Iterable[Any], anatomy: ChassisAnatomy) -> None:
    regions = {r.id for r in anatomy.regions}
    options: dict[str, set[str]] = {}
    names: list[str] = []
    for cat in catalog:
        assert cat.id not in options, f"category {cat.id} repeats"
        assert cat.blurb.strip() and cat.limits.strip() and cat.options, cat.id
        assert set(cat.region_ids) <= regions, f"{cat.id}: {set(cat.region_ids) - regions} not on the map"
        options[cat.id] = {o.id for o in cat.options}
        names += [o.id for o in cat.options]
        assert all(o.summary.strip() and o.details.strip() for o in cat.options), cat.id
    assert len(names) == len(set(names)), "option ids repeat"
    cases = list(usecases)
    assert len({u.id for u in cases}) == len(cases) >= 2
    for u in cases:
        assert len(u.narrative) >= 2 and u.config and u.outcomes, u.id
        for item in u.config:
            assert item.option_id in options.get(item.category_id, set()), f"{u.id}: {item.category_id}/{item.option_id}"
            assert item.qty >= 1 and item.rationale.strip()
