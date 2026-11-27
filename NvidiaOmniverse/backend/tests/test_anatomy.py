"""Geometry/data invariants for the Omniverse / OpenUSD composition map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.engine import ASSET, OWNER, ROOT, SUBLAYER_ORDER
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}
LAYER_KINDS = ("rootlayer", "sublayer", "asset")


def _by_kind():
    out: dict[str, list] = {}
    for r in ANATOMY.regions:
        out.setdefault(r.kind, []).append(r)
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


def test_every_layer_the_engine_composes_is_drawn():
    """The engine's layer ids are the map's region ids, so the trace can
    light exactly the files it read."""
    for lid in (ROOT, *SUBLAYER_ORDER, ASSET):
        assert lid in BY_ID, f"{lid} is composed by the engine and not drawn"
    drawn = {r.id for r in ANATOMY.regions if r.kind in LAYER_KINDS}
    assert drawn == {ROOT, *SUBLAYER_ORDER, ASSET}


def test_strength_is_position_never_size():
    """Every sublayer and the asset are the same box in one column. A map
    that drew the winning layer larger would be saying the file matters
    more, and the only thing that makes it win is where it is listed."""
    rows = [BY_ID[lid] for lid in (*SUBLAYER_ORDER, ASSET)]
    first = rows[0]
    for r in rows[1:]:
        assert (r.w, r.h) == (first.w, first.h), f"{r.id} is drawn a different size"
        assert r.x == first.x, f"{r.id} is out of the layer column"


def test_the_sublayers_are_drawn_in_the_engines_strength_order():
    """Top to bottom on the map is strongest to weakest in the resolver.
    The order is imported from the engine, not restated here."""
    ys = [BY_ID[lid].y for lid in SUBLAYER_ORDER]
    assert ys == sorted(ys) and len(set(ys)) == len(ys), (
        f"sublayer rows are not drawn in strength order: {ys}"
    )
    kinds = {BY_ID[lid].kind for lid in SUBLAYER_ORDER}
    assert kinds == {"sublayer"}


def test_the_referenced_asset_sits_below_the_stack_with_a_gap():
    """The asset is not a sublayer. It is reached across a reference, which
    is why it is weakest, so it is drawn beneath every sublayer and set
    apart by a wider gap than the sublayers keep between themselves."""
    asset = BY_ID[ASSET]
    assert asset.kind == "asset"
    rows = sorted((BY_ID[lid] for lid in SUBLAYER_ORDER), key=lambda r: r.y)
    lowest = rows[-1]
    gap_to_asset = asset.y - (lowest.y + lowest.h)
    gaps = [b.y - (a.y + a.h) for a, b in zip(rows, rows[1:])]
    assert gap_to_asset > 0
    assert all(gap_to_asset > g for g in gaps), (
        "the reference gap is no wider than the gap between sublayers"
    )


def test_the_root_layer_spans_its_sublayers_and_stops_short_of_the_asset():
    """The root layer holds the sublayer list, so its strip runs exactly
    the height of the sublayers; the asset is not on that list. It sits
    between the sublayers and the composition step, which opens it first."""
    root = BY_ID[ROOT]
    rows = [BY_ID[lid] for lid in SUBLAYER_ORDER]
    assert root.y == min(r.y for r in rows)
    assert root.y + root.h == max(r.y + r.h for r in rows)
    assert root.y + root.h <= BY_ID[ASSET].y
    resolver = _by_kind()["resolver"][0]
    assert rows[0].x + rows[0].w <= root.x, "the root strip sits right of its sublayers"
    assert root.x + root.w <= resolver.x, "composition opens the root layer first"
    assert len(_by_kind()["rootlayer"]) == 1


def test_each_tool_sits_beside_the_file_it_owns():
    """One author, one row. The owner map is the engine's; the map draws
    each tool at the same height as its layer and to its left. (The layout
    tool also owns the root layer, whose strip starts on a different row.)"""
    tools = {r.id for r in _by_kind()["tool"]}
    assert tools == set(OWNER.values())
    for lid in (*SUBLAYER_ORDER, ASSET):
        layer, tool = BY_ID[lid], BY_ID[OWNER[lid]]
        assert (tool.y, tool.h) == (layer.y, layer.h), (
            f"{tool.id} is not level with {lid}"
        )
        assert tool.x + tool.w <= layer.x, f"{tool.id} is not left of {lid}"
    sizes = {(BY_ID[t].w, BY_ID[t].h) for t in tools}
    assert len(sizes) == 1, "the authors are peers and are drawn as peers"


def test_authors_then_files_then_composition_then_the_stage():
    """Left to right is the direction data flows: nothing downstream of
    composition is drawn among the files."""
    resolver = _by_kind()["resolver"][0]
    stage = _by_kind()["stage"][0]
    for r in ANATOMY.regions:
        if r.kind in ("tool", *LAYER_KINDS):
            assert r.x + r.w <= resolver.x, f"{r.id} is not left of composition"
    assert resolver.x + resolver.w <= stage.x


def test_the_stage_spans_every_layer_and_no_layer_does():
    """The composed stage belongs to no one file, so it — with the
    composition step that produces it — is the only thing drawn across
    every layer row."""
    layers = [BY_ID[lid] for lid in (*SUBLAYER_ORDER, ASSET)]
    top = min(r.y for r in layers)
    bottom = max(r.y + r.h for r in layers)

    def spans(r) -> bool:
        return r.y <= top and r.y + r.h >= bottom

    spanning = {r.id for r in ANATOMY.regions if spans(r)}
    assert spanning == {"resolver", "stage"}
    assert len(_by_kind()["stage"]) == 1 and len(_by_kind()["resolver"]) == 1


def test_the_runtime_is_above_and_the_storage_below():
    """What reads the stage is over everything; where the files sit is
    under everything; both run the full width, because neither belongs to
    one author."""
    runtime = _by_kind()["runtime"][0]
    storage = _by_kind()["storage"][0]
    for r in ANATOMY.regions:
        if r.id in (runtime.id, storage.id):
            continue
        assert runtime.y + runtime.h <= r.y, f"{r.id} is not below the runtime"
        assert r.y + r.h <= storage.y, f"{r.id} is not above the storage"
        assert runtime.x <= r.x and r.x + r.w <= runtime.x + runtime.w
    assert (runtime.x, runtime.w) == (storage.x, storage.w)


def test_kinds_are_expected_set():
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            assert "NVIDIA product image" in p.credit


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]
