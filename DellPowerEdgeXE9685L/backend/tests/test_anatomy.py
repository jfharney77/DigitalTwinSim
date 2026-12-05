"""Geometry/data invariants for the XE9685L server floorplan."""

from typing import get_args

from app.anatomy import ANATOMY
from app.engine import liquid_cooled_ids
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
GPUS = [f"g{i}" for i in range(1, 9)]
GPU_IDS = {f"gpu-{g}" for g in GPUS}
COLD_PLATE_KINDS = {"gpu", "cpu", "nvswitch"}
BY_ID = {r.id: r for r in ANATOMY.regions}
SUPPLY = BY_ID["coolant-supply"]
RETURN = BY_ID["coolant-return"]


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


def test_eight_identical_gpus_in_two_rows():
    gpus = [r for r in ANATOMY.regions if r.kind == "gpu"]
    assert {r.id for r in gpus} == GPU_IDS
    first = gpus[0]
    for r in gpus[1:]:
        assert r.w == first.w and r.h == first.h, f"{r.id} differs in size"
    assert len({r.y for r in gpus}) == 2 and len({r.x for r in gpus}) == 4


def test_every_cold_plated_part_sits_between_supply_and_return():
    """The lesson in space: the supply band is above and the return band
    below every GPU, processor and NVLink switch, and spans them."""
    assert SUPPLY.x == RETURN.x and SUPPLY.w == RETURN.w
    for r in ANATOMY.regions:
        if r.kind in COLD_PLATE_KINDS:
            assert SUPPLY.y + SUPPLY.h <= r.y and r.y + r.h <= RETURN.y, r.id
            assert SUPPLY.x <= r.x and r.x + r.w <= SUPPLY.x + SUPPLY.w, r.id


def test_nothing_air_cooled_is_drawn_inside_the_loop():
    """The converse: no other region so much as touches the box between the
    bands, so what the engine finds there by geometry is exactly the
    cold-plated kinds."""
    x0, x1 = SUPPLY.x, SUPPLY.x + SUPPLY.w
    y0, y1 = SUPPLY.y + SUPPLY.h, RETURN.y
    for r in ANATOMY.regions:
        if r.kind in COLD_PLATE_KINDS or r.kind == "coolant":
            continue
        disjoint = r.x + r.w <= x0 or x1 <= r.x or r.y + r.h <= y0 or y1 <= r.y
        assert disjoint, f"{r.id} ({r.kind}) sits inside the liquid loop"
    inside = liquid_cooled_ids(ANATOMY)
    assert inside == {r.id for r in ANATOMY.regions if r.kind in COLD_PLATE_KINDS}


def test_there_are_fans_and_they_span_the_chassis():
    """This is not the fanless XE8812: two fan banks, one per tray, stand in
    front of everything but the drive bay and together cover the chassis
    height, because air still passes through all of it."""
    fans = [r for r in ANATOMY.regions if r.kind == "airflow"]
    assert {r.id for r in fans} == {"fans-cpu", "fans-gpu"}
    assert sum(r.h for r in fans) >= 0.9 * ANATOMY.height
    fan_rear = max(r.x + r.w for r in fans)
    for r in ANATOMY.regions:
        if r.kind in {"airflow", "storage"}:
            continue
        assert fan_rear <= r.x, f"{r.id} is not downstream of the fans"
    bay = BY_ID["nvme-bay"]
    assert all(bay.x + bay.w <= r.x for r in fans), "drives sit at the intake"


def test_the_fan_banks_line_up_with_their_trays():
    """Six fans for the processor tray, six for the GPU tray: each bank
    shares its rows with the parts it is named for."""
    cpu_fans, gpu_fans = BY_ID["fans-cpu"], BY_ID["fans-gpu"]
    for r in ANATOMY.regions:
        if r.kind == "cpu":
            assert cpu_fans.y <= r.y and r.y + r.h <= cpu_fans.y + cpu_fans.h, r.id
        if r.kind == "gpu":
            assert gpu_fans.y <= r.y and r.y + r.h <= gpu_fans.y + gpu_fans.h, r.id


def test_the_nvswitch_sits_between_the_gpus_and_the_rear():
    sw = BY_ID["nvswitch"]
    for g in (r for r in ANATOMY.regions if r.kind == "gpu"):
        assert g.x + g.w <= sw.x
    for n in (r for r in ANATOMY.regions if r.kind == "network"):
        assert sw.x + sw.w <= n.x


def test_twelve_slots_as_eight_nics_and_four_more():
    """Dell's twelve PCIe slots: one NIC per GPU, paired by id suffix and
    drawn uniformly at the rear, plus one block for the other four."""
    net = [r for r in ANATOMY.regions if r.kind == "network"]
    nics = [r for r in net if r.id.startswith("nic-")]
    assert {r.id for r in nics} == {f"nic-{g}" for g in GPUS}
    first = nics[0]
    for r in nics:
        assert r.w == first.w and r.h == first.h and r.x == first.x
    others = [r for r in net if not r.id.startswith("nic-")]
    assert [r.id for r in others] == ["extra-slots"]
    assert "4" in others[0].label


def test_the_gpu_field_dominates_the_server():
    area: dict[str, float] = {}
    for r in ANATOMY.regions:
        area[r.kind] = area.get(r.kind, 0.0) + r.w * r.h
    gpu_area = area.pop("gpu")
    for kind, a in area.items():
        assert gpu_area > a, f"{kind} ({a}) out-draws the GPU field ({gpu_area})"


def test_expected_shared_counts():
    count = lambda kind: sum(1 for r in ANATOMY.regions if r.kind == kind)
    assert count("cpu") == 2 and count("coolant") == 2 and count("airflow") == 2
    for kind in ("nvswitch", "memory", "board", "storage", "power", "management"):
        assert count(kind) == 1, kind


def test_kinds_are_expected_set():
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            assert p.url.startswith("/"), "no external photo URLs"


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_the_seventy_percent_is_labelled_as_dells():
    """The capture figure is the vendor's, and the copy says so wherever a
    stat quotes it."""
    quoting = [s for s in ANATOMY.stats if "70%" in s.value]
    assert quoting
    for s in quoting:
        assert "Dell" in s.value, s.label


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    from app.engine import rack_arithmetic, simulate

    state = simulate()[-1].model_dump(by_alias=True)
    for key in ("liquidWatts", "airWatts", "liquidSharePercent", "coolantRiseC",
                "fanPercent", "gpusInDomain", "nicsUp", "coolantLpm"):
        assert key in state, key
    rack = rack_arithmetic(simulate()[-1]).model_dump(by_alias=True)
    for key in ("gpusPerRack", "serversPerRack", "rackUnitsOfServers",
                "rackLiquidWatts", "rackAirWatts", "airCooledGpusInSameUnits"):
        assert key in rack, key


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
