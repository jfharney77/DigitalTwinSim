"""Checks every one-idea twin runs on itself (``twinkit/oneidea.py``).

A twin's ``tests/`` call these with its own data and then add, in
``test_idea.py``, what only that product can get wrong.
``twinkit/tests/test_oneidea.py`` breaks each rule on purpose, so a check that
stopped checking would be noticed.
"""

from __future__ import annotations

import re
from typing import Any, Iterable, Sequence
from urllib.parse import urlparse

from .oneidea import ColourKey, SETUP, IdeaAnatomy, IdeaRegion, IdeaState, WhatIf
from .poweredge import LIVE_PICTURE_HOSTS

# --- how text fits a block --------------------------------------------------
# The same arithmetic as packages/twin-ui/src/components/ideatwin/layout.ts. The
# two are compared in packages/twin-ui/test/ideatwin.test.ts through the numbers
# in twinkit/tests/idea_text_fit.json.

GLYPH = 0.56          #: advance of one character, in units of the font size
LINE = 1.18           #: line height, in units of the font size
MAX_LABEL, MIN_LABEL = 1.9, 1.25
MAX_READING, MIN_READING = 2.6, 1.3


def wrap(text: str, lines: int) -> list[str]:
    """``text`` broken at spaces into at most ``lines`` lines, the longest as short as can be."""
    words = text.split(" ")
    if lines <= 1 or len(words) == 1:
        return [text]
    best: list[str] = [text]
    for cut in range(1, len(words)):
        rest = wrap(" ".join(words[cut:]), lines - 1)
        made = [" ".join(words[:cut]), *rest]
        if max(map(len, made)) < max(map(len, best)):
            best = made
    return best


def fit(text: str, w: float, h: float, biggest: float, smallest: float, max_lines: int = 3) -> tuple[float, list[str]] | None:
    """The largest font size at which ``text`` fits in ``w`` by ``h``, and its lines; None if none does."""
    best: tuple[float, list[str]] | None = None
    for n in range(1, max_lines + 1):
        rows = wrap(text, n)
        size = min(biggest, w / (max(map(len, rows)) * GLYPH), h / (len(rows) * LINE))
        if size >= smallest and (best is None or size > best[0] + 0.05):
            best = (size, rows)
    return best


STRIP = 2.6           #: height of the label strip over a grid or over inner blocks
GRID_READING = 2.8    #: height of the reading strip under a grid


def label_box(r: IdeaRegion, has_children: bool, has_reading: bool) -> tuple[float, float]:
    """The room a block's own label has: a strip on top when something is under it."""
    w = r.w - 1.2
    if has_children or r.grid:
        return w, STRIP
    return (w, (r.h - 1.0) * 0.46) if has_reading else (w, r.h - 1.0)


def reading_box(r: IdeaRegion) -> tuple[float, float]:
    return r.w - 1.2, GRID_READING if r.grid else (r.h - 1.0) * 0.5


def bar_rooms(r: IdeaRegion) -> tuple[float, float, float]:
    """A bar block: the width of the bar, the room beside it for the names of its limits, and its height."""
    w = r.w - 1.6
    return w * 0.6, w * 0.4 - 0.5, r.h - STRIP - 1.7


def cell_size(r: IdeaRegion, has_reading: bool) -> tuple[float, float]:
    """Width and height of one cell of a block's grid."""
    cols, rows = r.grid
    return (r.w - 1.2) / cols, (r.h - 0.9 - STRIP - (GRID_READING if has_reading else 0)) / rows


# --- the map ----------------------------------------------------------------

def _inside(a: Any, b: Any, eps: float = 1e-6) -> bool:
    return a.x >= b.x - eps and a.y >= b.y - eps and a.x + a.w <= b.x + b.w + eps and a.y + a.h <= b.y + b.h + eps


def _apart(a: Any, b: Any) -> bool:
    return a.x + a.w <= b.x or b.x + b.w <= a.x or a.y + a.h <= b.y or b.y + b.h <= a.y


def assert_map(anatomy: IdeaAnatomy) -> None:
    """Every block is on the map, holds its label, and has room of its own; a block
    drawn inside another lies inside it and clear of its label."""
    by_id = {r.id: r for r in anatomy.regions}
    assert len(by_id) == len(anatomy.regions), "region ids repeat"
    assert 5 <= len(by_id) <= 40, f"{len(by_id)} blocks: a map has 5 to 40"
    parents = {r.parent for r in anatomy.regions if r.parent}
    assert parents <= set(by_id), f"unknown parents: {parents - set(by_id)}"
    for r in anatomy.regions:
        assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", r.id), f"{r.id}: ids are kebab-case"
        assert r.w > 0 and r.h > 0, f"{r.id} has no area"
        assert r.x >= 0 and r.y >= 0 and r.x + r.w <= anatomy.width and r.y + r.h <= anatomy.height, f"{r.id} is off the map"
        assert r.label.strip() and r.description.strip(), r.id
        assert r.kind in anatomy.kind_labels, f"{r.id}: kind {r.kind!r} has no name in kind_labels"
        room = label_box(r, r.id in parents, False)
        assert fit(r.label, *room, MAX_LABEL, MIN_LABEL), f"{r.id}: the label {r.label!r} does not fit its block"
        if r.grid:
            assert len(r.grid) == 2 and min(r.grid) >= 1 and r.grid[0] * r.grid[1] <= 400, f"{r.id}: grid {r.grid}"
            assert r.id not in parents and r.gauge == "none", f"{r.id}: a grid leaves no room for blocks or a gauge"
            assert min(cell_size(r, True)) >= 0.7, f"{r.id}: its cells are too small to see"
        if r.parent:
            p = by_id[r.parent]
            assert p.parent is None, f"{r.id}: blocks nest one deep"
            assert _inside(r, p), f"{r.id} is not inside {p.id}"
            assert r.y >= p.y + 3.0, f"{r.id} covers the label of {p.id}"
    for i, a in enumerate(anatomy.regions):
        for b in anatomy.regions[i + 1:]:
            if a.parent == b.parent:
                assert _apart(a, b), f"{a.id} overlaps {b.id}"
    assert set(anatomy.kind_labels) == {r.kind for r in anatomy.regions}, "kind_labels names a kind the map does not use"
    assert anatomy.stats and anatomy.overview.strip() and anatomy.tagline.strip()


def assert_facts(anatomy: IdeaAnatomy) -> None:
    """Every fact says how it is known; a read one links the page and the day; every page is cited once."""
    assert len(anatomy.facts) >= 4, "too few facts to say where the numbers come from"
    for f in anatomy.facts:
        assert f.text.strip(), "an empty fact"
        if f.known in ("dell", "other"):
            assert f.source and urlparse(f.source.url).scheme == "https", f"{f.text[:50]!r}: no page"
            assert re.fullmatch(r"20\d\d-\d\d-\d\d", f.read_on), f"{f.text[:50]!r}: no date"
            if f.known == "dell":
                host = urlparse(f.source.url).hostname or ""
                assert host.endswith(("dell.com", "delltechnologies.com")), f"{host} is not Dell"
        else:
            assert f.source is None, f"{f.text[:50]!r}: a page on something nobody read"
    assert any(f.known == "dell" for f in anatomy.facts) or any(f.known == "other" for f in anatomy.facts)
    cited = {f.source.url for f in anatomy.facts if f.source}
    assert cited == {s.url for s in anatomy.sources}, "sources and facts disagree"


def assert_live_pictures(anatomy: IdeaAnatomy, *, at_least: int = 3) -> None:
    """A live picture is Dell's, on Dell's server, credited and linked; its outlines are real blocks, once each."""
    known = {r.id for r in anatomy.regions}
    for p in anatomy.live_pictures:
        url = urlparse(p.image_url)
        assert url.scheme == "https" and url.hostname in LIVE_PICTURE_HOSTS, f"{p.image_url}: not an allowed host"
        assert urlparse(p.page_url).scheme == "https" and p.page_label.strip() and "Dell" in p.credit
        assert p.width > 0 and p.height > 0
        ids = [s.region_id for s in p.hotspots]
        assert set(ids) <= known and len(ids) == len(set(ids)), f"{p.id}: outlines {ids}"
        assert len(ids) >= at_least, f"{p.id}: only {len(ids)} blocks are compared"
        for s in p.hotspots:
            assert len(s.points) >= 3 and all(0 <= x <= 1 and 0 <= y <= 1 for x, y in s.points), s.region_id


# --- the trace --------------------------------------------------------------

def _centre(r: Any) -> tuple[float, float]:
    return r.x + r.w / 2, r.y + r.h / 2


def assert_trace(trace: Sequence[IdeaState], anatomy: IdeaAnatomy, act_phase: str, *, moving_total: str = "") -> None:
    """Setup, then the act; every reading fits its block; every line joins two blocks;
    and the act keeps one ledger, with the same rows and the same total throughout.

    ``moving_total`` is a written reason for the few acts whose total does move."""
    by_id = {r.id: r for r in anatomy.regions}
    parents = {r.parent for r in anatomy.regions if r.parent}
    phases = [s.phase for s in trace]
    assert phases == [SETUP] * phases.count(SETUP) + [act_phase] * phases.count(act_phase), phases
    assert phases.count(SETUP) >= 2 and phases.count(act_phase) >= 4, "at least two steps of setup and four of the act"
    assert len({s.label for s in trace}) == len(trace), "step labels repeat; the tour pins steps by label"
    for s in trace:
        assert s.label.strip() and s.description.strip() and s.when.strip(), f"step {s.step}: label, description and when"
        assert s.active_regions, f"step {s.step} lights nothing"
        assert set(s.active_regions) <= set(by_id), f"step {s.step}: {set(s.active_regions) - set(by_id)}"
        assert len(s.label) <= 60, f"step {s.step}: the label is a title, not a sentence: {s.label!r}"
        seen = [k.region_id for k in s.looks]
        assert len(seen) == len(set(seen)) and set(seen) <= set(by_id), f"step {s.step}: looks {seen}"
        for k in s.looks:
            r = by_id[k.region_id]
            if k.text:
                assert r.id not in parents, f"step {s.step}: {r.id} holds other blocks, so a reading has no room in it"
                assert fit(k.text, *reading_box(r), MAX_READING, MIN_READING), (
                    f"step {s.step}: {k.text!r} does not fit in {r.id}")
                assert fit(r.label, *label_box(r, False, True), MAX_LABEL, MIN_LABEL), (
                    f"step {s.step}: with a reading under it, the label of {r.id} does not fit")
            if k.cells:
                assert r.grid, f"step {s.step}: {r.id} has no grid to colour"
                assert sum(c.count for c in k.cells) <= r.grid[0] * r.grid[1], f"step {s.step}: more cells than {r.id} has"
            if k.fill is not None:
                assert r.gauge != "none", f"step {s.step}: {r.id} has no gauge to fill"
        barred = [b.region_id for b in s.bars]
        assert len(barred) == len(set(barred)) and set(barred) <= set(by_id), f"step {s.step}: bars {barred}"
        for b in s.bars:
            r = by_id[b.region_id]
            assert not r.grid and r.gauge == "none" and r.id not in parents, f"step {s.step}: {r.id} has no room for a bar"
            assert not any(k.region_id == r.id and k.text for k in s.looks), f"step {s.step}: {r.id} has a bar, so a reading has no room in it"
            wide, beside, high = bar_rooms(r)
            assert sum(p.share for p in b.parts) <= 1 + 1e-6, f"step {s.step}: more in {r.id} than its bar holds"
            for p in b.parts:
                assert p.share * high < 1.6 or not p.label or fit(p.label, wide - 0.4, p.share * high, 1.5, 1.05, 2), (
                    f"step {s.step}: {p.label!r} does not fit its part of {r.id}")
            for m in b.marks:
                assert fit(m.label, beside, 3.2, 1.35, 1.05, 2), f"step {s.step}: {m.label!r} does not fit beside {r.id}"
            for o in b.outlines:
                assert o.start + o.share <= 1 + 1e-6 and fit(o.label, wide - 0.4, o.share * high, 1.5, 1.05, 2), (
                    f"step {s.step}: the outline {o.label!r} does not fit in {r.id}")
            at = sorted(m.at for m in b.marks)
            assert all((q - p) * high >= 3.0 for p, q in zip(at, at[1:])), f"step {s.step}: the limits of {r.id} are too close to name"
        for n in s.lines:
            assert n.source in by_id and n.target in by_id and n.source != n.target, f"step {s.step}: line {n.source} to {n.target}"
            a, b = by_id[n.source], by_id[n.target]
            assert _apart(a, b), f"step {s.step}: {a.id} and {b.id} touch or overlap; there is no gap to draw a line in"
    books = [s.ledger for s in trace if s.phase == act_phase]
    assert all(b is not None for b in books), "every step of the act keeps the ledger"
    first = books[0]
    for s, b in zip([s for s in trace if s.phase == act_phase], books):
        assert [r.label for r in b.rows] == [r.label for r in first.rows] and b.unit == first.unit and b.title == first.title, (
            f"step {s.step}: the ledger's rows changed")
        assert abs(sum(r.value for r in b.rows) - b.total) < 1e-6, f"step {s.step}: rows do not add to the total"
        assert all(r.value >= 0 for r in b.rows), f"step {s.step}: a negative row"
        if not moving_total:
            assert abs(b.total - first.total) < 1e-6, f"step {s.step}: the total moved from {first.total} to {b.total}"
    assert len({tuple(r.value for r in b.rows) for b in books}) > 1, "the ledger never changes, so it shows nothing"


def assert_colours(key: ColourKey, trace: Sequence[IdeaState], what_if: WhatIf | None = None) -> None:
    """The legend explains every colour the map uses, and a ledger row has the colour of the thing it counts.

    A row's colour has to be on the map on a step where the row is not zero;
    grey and hollow rows count what is not there, so the map need not show them."""
    used: set[str] = set()
    seen: dict[str, set[str]] = {}
    for s in trace:
        here = {k.tone for k in s.looks} | {c.tone for k in s.looks for c in k.cells} | {n.tone for n in s.lines} | {p.tone for b in s.bars for p in b.parts}
        used |= here
        for r in s.ledger.rows if s.ledger else []:
            seen.setdefault(r.label, set())
            if r.value > 0:
                seen[r.label] |= here
    assert used <= set(key.meanings), f"the map uses {sorted(used - set(key.meanings))} and the legend does not say what for"
    unused = set(key.meanings) - used - {"off"}
    assert not unused, f"the legend explains {sorted(unused)}, which the map never uses"
    assert all(0 < len(m) <= 48 for m in key.meanings.values()), "a meaning is a few words"
    rows = set(seen) | {r.label for c in (what_if.cells if what_if else []) for r in c.ledger.rows}
    assert rows == set(key.ledger), f"rows without a colour, or colours without a row: {sorted(rows ^ set(key.ledger))}"
    for label, there in seen.items():
        tone = key.ledger[label]
        assert tone in ("off", "rest") or not there or tone in there, f"{label!r} is {tone} in the ledger and never on the map"


def assert_story_in_what_if(trace: Sequence[IdeaState], what_if: WhatIf, same: dict[str, str]) -> None:
    """A step and the what-if answer for the same choices give the same ledger.

    ``same`` maps a step's label to a cell's key. Rows at zero are left out of the
    comparison: a what-if may have a row the story never needs."""
    assert same, "name at least one step that the what-if can reproduce"
    steps = {s.label: s for s in trace}
    cells = {c.key: c for c in what_if.cells}
    for label, key in same.items():
        assert label in steps and steps[label].ledger is not None, f"no step called {label!r} with a ledger"
        assert key in cells, f"{label!r}: the what-if has no answer {key!r}"
        told, answered = ({r.label: r.value for r in b.rows if r.value} for b in (steps[label].ledger, cells[key].ledger))
        assert told == answered, f"{label!r} says {told} and the what-if ({key}) says {answered}"


def assert_what_if(w: WhatIf) -> None:
    """Every combination is answered, every ledger adds up, and the answer depends on every knob."""
    from itertools import product

    assert 1 <= len(w.knobs) <= 3 and w.title.strip() and w.intro.strip()
    keys = ["-".join(map(str, p)) for p in product(*(range(len(k.options)) for k in w.knobs))]
    assert [c.key for c in w.cells] == keys, "a combination has no answer"
    assert len(keys) <= 160, f"{len(keys)} combinations is too many to ship"
    for k in w.knobs:
        assert 2 <= len(k.options) <= 9 and 0 <= k.default < len(k.options) and len(set(k.options)) == len(k.options), k.id
    for c in w.cells:
        assert c.headline.strip().endswith((".", "!")), f"{c.key}: the answer is a sentence"
        assert abs(sum(r.value for r in c.ledger.rows) - c.ledger.total) < 1e-6, f"{c.key}: rows do not add up"
        assert all(r.value >= 0 for r in c.ledger.rows), f"{c.key}: a negative row"
    said = {c.key: (c.headline, tuple(r.value for r in c.ledger.rows)) for c in w.cells}
    for i, k in enumerate(w.knobs):
        moved = False
        for key in keys:
            parts = key.split("-")
            for j in range(len(k.options)):
                other = "-".join([*parts[:i], str(j), *parts[i + 1:]])
                moved = moved or said[other] != said[key]
        assert moved, f"the knob {k.id} changes nothing"


# --- options and build sheets -------------------------------------------------

def assert_catalog(catalog: Iterable[Any], usecases: Iterable[Any], anatomy: IdeaAnatomy) -> None:
    regions = {r.id for r in anatomy.regions}
    options: dict[str, set[str]] = {}
    names: list[str] = []
    cats = list(catalog)
    assert len(cats) >= 5, "at least five categories"
    for cat in cats:
        assert cat.id not in options, f"category {cat.id} repeats"
        assert cat.blurb.strip() and cat.limits.strip() and len(cat.options) >= 2, f"{cat.id}: a blurb, a limit and two options"
        assert set(cat.region_ids) <= regions, f"{cat.id}: {set(cat.region_ids) - regions} not on the map"
        options[cat.id] = {o.id for o in cat.options}
        names += [o.id for o in cat.options]
        assert all(o.summary.strip() and o.details.strip() for o in cat.options), cat.id
    assert len(names) == len(set(names)), "option ids repeat"
    cases = list(usecases)
    assert len({u.id for u in cases}) == len(cases) >= 2, "two builds that decide the idea differently"
    for u in cases:
        assert len(u.narrative) >= 2 and u.config and u.outcomes, u.id
        for i in u.config:
            assert i.option_id in options.get(i.category_id, set()), f"{u.id}: {i.category_id}/{i.option_id}"
            assert i.qty >= 1 and i.rationale.strip()


def assert_tour(response: Any, trace: Sequence[IdeaState], anatomy: IdeaAnatomy, act_phase: str, signature: str,
                registry: dict[str, dict[int, str]]) -> None:
    """What every tour of this family has beyond ``twinkit.testing.assert_tour_invariants``."""
    steps = response.tour.steps
    ids = [s.id for s in steps]
    assert 6 <= len(steps) <= 8, f"{len(steps)} beats"
    sig = steps[ids.index(signature)]
    assert trace[sig.trace_cursor].phase == act_phase, "the signature beat pins a step of the act"
    assert sig.duration_ms == max(s.duration_ms for s in steps), "the signature beat is the longest"
    assert set(sig.region_ids) & set(trace[sig.trace_cursor].active_regions), "it lights what its trace step lights"
    asking = [s.id for s in steps if s.question is not None]
    assert len(asking) == 1 and ids.index(asking[0]) == ids.index(signature) - 1, "the question comes just before its answer"
    assert any(s.trace_cursor > sig.trace_cursor for s in steps[ids.index(signature) + 1:]), "a beat after it shows the price"
    boxes = {r.id: r for r in anatomy.regions}
    for s in steps:
        c = s.camera
        for rid in s.region_ids:
            r = boxes[rid]
            ix = max(0.0, min(r.x + r.w, c.x + c.w) - max(r.x, c.x))
            iy = max(0.0, min(r.y + r.h, c.y + c.h) - max(r.y, c.y))
            assert ix * iy >= 0.8 * r.w * r.h, f"{s.id}: {rid} is out of frame"
    q = steps[ids.index(asking[0])].question
    for text in [*(s.script for s in steps), q.prompt, q.explanation, *(c.text for c in q.choices)]:
        assert {1, 3, 5} <= set(registry[text]), f"not written at levels 1, 3 and 5: {text[:60]!r}"


def assert_prose(trace: Sequence[IdeaState], anatomy: IdeaAnatomy, registry: dict[str, dict[int, str]]) -> None:
    """Every step and every block is written at levels 1, 3 and 5, and the overview at all five."""
    for text in [*(s.description for s in trace), *(r.description for r in anatomy.regions)]:
        assert {1, 3, 5} <= set(registry.get(text, {})), f"not written at levels 1, 3 and 5: {text[:60]!r}"
    assert set(registry.get(anatomy.overview, {})) == {1, 2, 3, 4, 5}, "the overview is written at all five levels"
