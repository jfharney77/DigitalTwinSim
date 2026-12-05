"""Geometry/data invariants for the M9825 rack elevation."""

from typing import get_args

from app.anatomy import (
    ANATOMY,
    CORES_PER_RACK,
    ENCLOSURES,
    ENCLOSURES_PER_RACK,
    M7725_CORES_PER_RACK,
    NODES_PER_RACK,
    SLEDS,
)
from app.models import HEAT_KINDS, LIQUID_KINDS, RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _branches_under(r):
    """Cold-plate branches lying just below ``r`` (within 3 units) and
    spanning its full width."""
    return [
        b for b in _of("coldplate")
        if b.x <= r.x and r.x + r.w <= b.x + b.w
        and 0 <= b.y - (r.y + r.h) <= 3
    ]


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
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS


def test_there_is_no_gpu_in_the_rack():
    """The one idea, drawn as an absence: density without GPUs. The model
    cannot express a GPU or a scale-up fabric, and no label names one."""
    forbidden = {"gpu", "accelerator", "nvlink", "nvswitch"}
    assert not forbidden & EXPECTED_KINDS
    for r in ANATOMY.regions:
        assert "gpu" not in r.label.lower(), r.id
        assert "gpu" not in r.id, r.id


def test_the_processors_are_the_biggest_heat_source_drawn():
    """Here the heat is CPU heat, and the drawing says so: the processors'
    combined area is larger than every other heat-producing kind's
    combined."""
    area = {k: sum(r.w * r.h for r in _of(k)) for k in HEAT_KINDS}
    assert area["cpu"] > sum(a for k, a in area.items() if k != "cpu")


def test_every_processor_sits_on_exactly_one_cold_plate_branch():
    """Every processor has its enclosure's branch directly beneath it,
    spanning its full width: that is where its heat goes."""
    cpus = _of("cpu")
    assert cpus
    for r in cpus:
        under = _branches_under(r)
        assert len(under) == 1, f"{r.id} does not sit on exactly one branch"
        assert under[0].id == f"branch-{r.id.rsplit('-', 1)[1]}"


def test_air_lane_parts_sit_on_no_branch():
    """Memory and I/O are in the air lane: no branch lies beneath them, so
    the ledger sends their heat to the rear door. If a later edit put them
    on a branch, the drawing and the engine's routing would disagree."""
    for r in ANATOMY.regions:
        if r.kind in HEAT_KINDS - LIQUID_KINDS:
            assert not _branches_under(r), f"{r.id} is drawn on a cold-plate branch"


def test_the_engine_routes_heat_the_way_the_map_is_drawn():
    from app.engine import ON_COLD_PLATE

    assert ON_COLD_PLATE == LIQUID_KINDS


def test_every_branch_runs_manifold_to_manifold():
    """Each branch starts at the supply manifold and ends at the return
    manifold, both within 2.5 units, and lies inside their vertical span:
    parallel feed, one branch per enclosure."""
    supply, ret = BY_ID["supply-manifold"], BY_ID["return-manifold"]
    assert supply.x + supply.w < ret.x, "supply is drawn left of return"
    for b in _of("coldplate"):
        assert 0 <= b.x - (supply.x + supply.w) <= 2.5, b.id
        assert 0 <= ret.x - (b.x + b.w) <= 2.5, b.id
        for m in (supply, ret):
            assert m.y <= b.y and b.y + b.h <= m.y + m.h, (b.id, m.id)


def test_the_rear_door_stands_behind_everything():
    """The second heat exit is drawn once, beyond the return manifold, and
    spans every enclosure: it serves the whole rack's air."""
    doors = _of("door")
    assert len(doors) == 1
    door, ret = doors[0], BY_ID["return-manifold"]
    assert door.x >= ret.x + ret.w
    for r in ANATOMY.regions:
        if r.kind in HEAT_KINDS:
            assert door.y <= r.y and r.y + r.h <= door.y + door.h, r.id
            assert r.x + r.w <= door.x, r.id


def test_two_sleds_per_enclosure_two_sockets_per_sled():
    for e in ENCLOSURES:
        for s in SLEDS:
            for rid in (f"cpu1-{s}-{e}", f"cpu2-{s}-{e}", f"mem-{s}-{e}", f"io-{s}-{e}"):
                assert rid in BY_ID, rid
    assert len(_of("cpu")) == len(ENCLOSURES) * len(SLEDS) * 2
    # The two sleds of an enclosure are drawn identically, side by side.
    for e in ENCLOSURES:
        for base in ("cpu1", "cpu2", "mem", "io"):
            a, b = BY_ID[f"{base}-a-{e}"], BY_ID[f"{base}-b-{e}"]
            assert (a.w, a.h, a.y, a.kind) == (b.w, b.h, b.y, b.kind)
            assert a.x + a.w <= b.x


def test_the_enclosures_are_identical():
    """Four drawn enclosures of 36, each drawn identically."""
    first = ENCLOSURES[0]
    for r in ANATOMY.regions:
        if not r.id.endswith(f"-{first}"):
            continue
        base = r.id[: -len(first)]
        for e in ENCLOSURES[1:]:
            twin = BY_ID[f"{base}{e}"]
            assert (twin.x, twin.w, twin.h, twin.kind) == (r.x, r.w, r.h, r.kind), twin.id


def test_the_rack_arithmetic():
    """72 nodes is the M7725's published maximum, carried over; the core
    counts follow from it."""
    assert ENCLOSURES_PER_RACK * len(SLEDS) == NODES_PER_RACK == 72
    assert CORES_PER_RACK == 72 * 2 * 256 == 36_864
    assert M7725_CORES_PER_RACK == 27_648
    assert 27_000 <= M7725_CORES_PER_RACK < 28_000, "Dell rounds this to 27K"
    assert CORES_PER_RACK * 3 == M7725_CORES_PER_RACK * 4, "a third more cores"


def test_power_on_top_and_the_plant_below_the_enclosures():
    suffixes = tuple(f"-{e}" for e in ENCLOSURES)
    rows = [r for r in ANATOMY.regions if r.id.endswith(suffixes)]
    top = min(r.y for r in rows)
    bottom = max(r.y + r.h for r in rows)
    for kind in ("power", "management"):
        for r in _of(kind):
            assert r.y + r.h <= top, r.id
    for kind in ("cdu", "facility"):
        for r in _of(kind):
            assert r.y >= bottom, r.id


def test_expected_shared_counts():
    assert len(_of("manifold")) == 2
    assert len(_of("coldplate")) == len(ENCLOSURES)
    for kind in ("cdu", "facility", "power", "management", "door"):
        assert len(_of(kind)) == 1, kind


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://"), s.url


def test_the_announced_status_is_stated():
    """Announced with a stated availability window; the twin does not claim
    it is shipping."""
    status = next(s.value for s in ANATOMY.stats if s.label == "Status")
    assert "Announced" in status and "2H 2026" in status
    assert "shipping" not in status.lower()
    assert "second half of 2026" in ANATOMY.overview


def test_unpublished_figures_are_labelled_as_the_twins_own():
    """Dell has not published nodes or cores per rack for the M9825. Wherever
    the twin's 72 and 36,864 appear in the stats and overview, they are
    labelled as an assumption and as the twin's arithmetic."""
    by_label = {s.label: s.value for s in ANATOMY.stats}
    assert "Not published" in by_label["Nodes per rack"]
    assert "Not published" in by_label["Cores per rack"]
    assert "twin's arithmetic" in by_label["Cores per rack"]
    assert "36,864" in ANATOMY.overview
    assert "this twin's arithmetic" in ANATOMY.overview
    assert "has not published" in ANATOMY.overview


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]


def test_flow_paths_are_on_the_map_and_read_a_real_trace_field():
    """The moving markers follow data: the rate behind each path is a trace
    field that exists, is a number, never goes negative, is above zero
    somewhere and is zero somewhere (so the no-flow drawing is reachable)."""
    from app.anatomy import ANATOMY
    from app.engine import simulate
    from twinkit.flow import flow_path_problems

    trace = simulate()
    assert ANATOMY.flow_paths
    assert flow_path_problems(
        ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace
    ) == []
    for path in ANATOMY.flow_paths:
        assert min(getattr(s, path.rate_field) for s in trace) == 0, path.id
        assert path.rate_key in trace[0].model_dump(by_alias=True), path.id


def test_no_flow_path_runs_through_the_middle_of_a_region_it_crosses():
    """A region's label is drawn at its centre. No path segment may pass
    within the middle third of a region's height and width at once, so a
    moving marker never sits on a label."""
    from app.anatomy import ANATOMY

    def crosses(a, b, r):
        cx0, cx1 = r.x + r.w / 3, r.x + 2 * r.w / 3
        cy0, cy1 = r.y + r.h / 3, r.y + 2 * r.h / 3
        for i in range(21):
            t = i / 20
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if cx0 < x < cx1 and cy0 < y < cy1:
                return True
        return False

    # Regions that only frame other regions and carry no centred label.
    frames: set[str] = set()
    for path in ANATOMY.flow_paths:
        for a, b in zip(path.points, path.points[1:]):
            for r in ANATOMY.regions:
                if r.id in frames:
                    continue
                assert not crosses(a, b, r), (path.id, r.id)
