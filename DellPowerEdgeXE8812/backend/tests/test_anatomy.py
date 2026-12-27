"""Geometry/data invariants for the XE8812 rack elevation."""

from typing import get_args

from app.anatomy import ANATOMY, BOARDS, BOARDS_PER_RACK, GPUS_PER_BOARD
from app.models import HEAT_KINDS, RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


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


def test_there_is_no_fan_and_no_air_path():
    """The one idea, drawn as an absence: no region of any fan or air kind
    exists, the model cannot even express one, and no label mentions a fan.
    A drawing with a fan in it would be arguing with Dell's own description
    of the platform as fanless."""
    forbidden = {"fan", "fans", "air", "cooling", "airflow"}
    assert not forbidden & EXPECTED_KINDS, "the model defines an air-cooling kind"
    for r in ANATOMY.regions:
        assert r.kind not in forbidden, r.id
        assert "fan" not in r.label.lower(), f"{r.id} is labelled as a fan"


def test_every_heat_producing_region_sits_on_a_cold_plate_branch():
    """Every GPU, CPU and NIC sits directly on a cold-plate branch: the
    branch lies just below it (within 3 units), in the same row, and spans
    its full width. There is nowhere else for its heat to go, and the
    drawing must say so."""
    branches = _of("coldplate")
    assert branches
    for r in ANATOMY.regions:
        if r.kind not in HEAT_KINDS:
            continue
        under = [
            b for b in branches
            if b.x <= r.x and r.x + r.w <= b.x + b.w
            and 0 <= b.y - (r.y + r.h) <= 3
        ]
        assert len(under) == 1, f"{r.id} does not sit on exactly one cold-plate branch"


def test_every_branch_runs_manifold_to_manifold():
    """Each branch starts at the supply manifold and ends at the return
    manifold, both within 2.5 units, and lies inside their vertical span:
    parallel feed, one branch per board."""
    supply, ret = BY_ID["supply-manifold"], BY_ID["return-manifold"]
    assert supply.x + supply.w < ret.x, "supply is drawn left of return"
    for b in _of("coldplate"):
        assert 0 <= b.x - (supply.x + supply.w) <= 2.5, b.id
        assert 0 <= ret.x - (b.x + b.w) <= 2.5, b.id
        for m in (supply, ret):
            assert m.y <= b.y and b.y + b.h <= m.y + m.h, (b.id, m.id)


def test_the_nvlink_strip_spans_its_own_four_gpus_and_nothing_else():
    """The scale-up domain is four GPUs wide, and the drawing says so: each
    board's NVLink strip covers exactly that board's four GPUs horizontally
    and stops short of its CPUs and SuperNICs."""
    for b in BOARDS:
        nv = BY_ID[f"nvlink-{b}"]
        gpus = [BY_ID[f"gpu{g}-{b}"] for g in range(1, GPUS_PER_BOARD + 1)]
        assert nv.x == min(g.x for g in gpus)
        assert nv.x + nv.w == max(g.x + g.w for g in gpus)
        cpu, nic = BY_ID[f"cpu-{b}"], BY_ID[f"nic-{b}"]
        assert cpu.x + cpu.w < nv.x, f"{nv.id} reaches the CPUs"
        assert nv.x + nv.w < nic.x, f"{nv.id} reaches the NICs"


def test_the_boards_are_identical():
    """Four drawn boards of the 36 in a rack, each drawn identically: every
    per-board region has the same size and x on every board."""
    assert BOARDS_PER_RACK * GPUS_PER_BOARD == 144
    assert len(_of("gpu")) == len(BOARDS) * GPUS_PER_BOARD
    first = BOARDS[0]
    for r in ANATOMY.regions:
        if not r.id.endswith(f"-{first}"):
            continue
        base = r.id[: -len(first)]
        for b in BOARDS[1:]:
            twin = BY_ID[f"{base}{b}"]
            assert (twin.x, twin.w, twin.h, twin.kind) == (r.x, r.w, r.h, r.kind), twin.id


def test_power_on_top_and_the_plant_below_the_boards():
    """Power and management across the top, the coolant plant across the
    bottom, the boards between: the rack reads as a circuit."""
    boards_top = min(r.y for r in ANATOMY.regions if r.id.endswith(tuple(f"-{b}" for b in BOARDS)))
    boards_bottom = max(r.y + r.h for r in ANATOMY.regions if r.id.endswith(tuple(f"-{b}" for b in BOARDS)))
    for kind in ("power", "management"):
        for r in _of(kind):
            assert r.y + r.h <= boards_top, r.id
    for kind in ("cdu", "facility"):
        for r in _of(kind):
            assert r.y >= boards_bottom, r.id


def test_expected_shared_counts():
    assert len(_of("manifold")) == 2
    assert len(_of("coldplate")) == len(BOARDS)
    assert len(_of("sensor")) == len(BOARDS)
    for kind in ("cdu", "facility", "power", "management"):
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


def test_the_announced_status_is_stated():
    """Announced, not shipping: the stats and overview say so."""
    status = " ".join(s.value for s in ANATOMY.stats)
    assert "2027" in status and "Announced" in status
    assert "2027" in ANATOMY.overview


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]


def test_flow_paths_are_on_the_map_and_read_a_real_trace_field():
    """future_enhancements/11: the moving markers follow data. The rate
    behind each path is a trace field that exists, is a number, never goes
    negative, is above zero somewhere and is zero somewhere (so the no-flow
    drawing is reachable)."""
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


def test_no_flow_line_runs_through_the_middle_of_a_labelled_block():
    """A marker must not sit on a region's label. Labels are drawn about a
    block's centre, so no segment may pass within a line's width of the
    centre of any block it crosses."""
    for path in ANATOMY.flow_paths:
        for (x1, y1), (x2, y2) in zip(path.points, path.points[1:]):
            for r in ANATOMY.regions:
                cx, cy = r.x + r.w / 2, r.y + r.h / 2
                if x1 == x2:
                    crosses = r.x < x1 < r.x + r.w and min(y1, y2) < r.y + r.h and max(y1, y2) > r.y
                    off = abs(x1 - cx)
                else:
                    assert y1 == y2, "flow segments are axis-aligned"
                    crosses = r.y < y1 < r.y + r.h and min(x1, x2) < r.x + r.w and max(x1, x2) > r.x
                    off = abs(y1 - cy)
                if crosses:
                    assert off >= 1.5, (path.id, r.id, off)
