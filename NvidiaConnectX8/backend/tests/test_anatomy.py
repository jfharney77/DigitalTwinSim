"""Geometry and data invariants for the ConnectX-8 path map. The map's job
is to show where the bytes go, so the tests pin the three things the drawing
claims: the RDMA path is the hardware row, the kernel and host RAM are off
it, and the socket path has to leave the row to reach them."""

from __future__ import annotations

from typing import get_args

from app.anatomy import ANATOMY, LINK_GBPS, RDMA_PATH, SOCKET_PATH
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}
KERNEL_SIDE_KINDS = {"hostmemory", "kernelstack", "control"}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def test_region_ids_unique_and_kinds_all_exercised():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_regions_inside_the_map_and_not_overlapping():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id
    regs = ANATOMY.regions
    for i, a in enumerate(regs):
        for b in regs[i + 1:]:
            apart = (
                a.x + a.w <= b.x or b.x + b.w <= a.x
                or a.y + a.h <= b.y or b.y + b.h <= a.y
            )
            assert apart, f"{a.id} overlaps {b.id}"


def test_two_servers_one_link():
    """Every kind but the link appears exactly twice, once per server; the
    link once."""
    for kind in EXPECTED_KINDS - {"link"}:
        assert len(_of(kind)) == 2, kind
        assert {r.id[-2:] for r in _of(kind)} == {"-a", "-b"}, kind
    assert [r.id for r in _of("link")] == ["wire"]


def test_the_servers_are_mirror_images():
    """Server B is server A reflected about the centre line: same kinds,
    same sizes, same rows. Neither end is privileged."""
    for a in ANATOMY.regions:
        if not a.id.endswith("-a"):
            continue
        b = BY_ID[a.id[:-2] + "-b"]
        assert (a.kind, a.w, a.h, a.y) == (b.kind, b.w, b.h, b.y), a.id
        assert abs(b.x - (ANATOMY.width - a.x - a.w)) < 1e-9, a.id
        assert a.x + a.w <= ANATOMY.width / 2 <= b.x, a.id


def test_the_link_is_the_only_region_that_crosses_the_centre():
    mid = ANATOMY.width / 2
    crossing = [r.id for r in ANATOMY.regions if r.x < mid < r.x + r.w]
    assert crossing == ["wire"]
    wire = BY_ID["wire"]
    assert abs((wire.x + wire.w / 2) - mid) < 1e-9


def test_the_rdma_path_is_the_hardware_row_and_nothing_else():
    """The one idea, in geometry. The RDMA path's regions share one row
    (same top and height), read strictly left to right without overlap, run
    from GPU memory to GPU memory, and every region in that row is on the
    path."""
    path = [BY_ID[rid] for rid in RDMA_PATH.region_ids]
    assert {(r.y, r.h) for r in path} and len({(r.y, r.h) for r in path}) == 1
    for left, right in zip(path, path[1:]):
        assert left.x + left.w <= right.x, (left.id, right.id)
    assert path[0].kind == path[-1].kind == "gpumemory"
    assert [r.kind for r in path] == [
        "gpumemory", "pcie", "nic", "link", "nic", "pcie", "gpumemory",
    ]
    row_y = path[0].y
    in_row = {r.id for r in ANATOMY.regions if r.y == row_y}
    assert in_row == set(RDMA_PATH.region_ids)


def test_the_kernel_and_host_ram_sit_off_the_data_path():
    """Every kernel-side region (host RAM, the TCP/IP stack, the RDMA
    control path) lies strictly above the hardware row, with a visible gap,
    and none of them is on the RDMA path."""
    row_y = BY_ID[RDMA_PATH.region_ids[0]].y
    for r in ANATOMY.regions:
        if r.kind in KERNEL_SIDE_KINDS:
            assert r.y + r.h < row_y, r.id
            assert r.id not in RDMA_PATH.region_ids, r.id


def test_user_space_is_above_the_kernel():
    """Three rows, top to bottom: user space, kernel, hardware."""
    apps_bottom = max(r.y + r.h for r in _of("application"))
    kernel_top = min(r.y for r in ANATOMY.regions if r.kind in KERNEL_SIDE_KINDS)
    kernel_bottom = max(r.y + r.h for r in ANATOMY.regions if r.kind in KERNEL_SIDE_KINDS)
    hardware_top = min(r.y for r in _of("gpumemory"))
    assert apps_bottom < kernel_top < kernel_bottom < hardware_top
    assert len({(r.y, r.h) for r in ANATOMY.regions if r.kind in KERNEL_SIDE_KINDS}) == 1


def test_the_socket_path_has_to_leave_the_row_on_both_servers():
    """The counterfactual shares both endpoints, the adapters and the link
    with the RDMA path, and differs only by climbing into host RAM and the
    kernel stack — once up on each server."""
    row_y = BY_ID[RDMA_PATH.region_ids[0]].y
    socket = [BY_ID[rid] for rid in SOCKET_PATH.region_ids]
    assert socket[0].id == RDMA_PATH.region_ids[0]
    assert socket[-1].id == RDMA_PATH.region_ids[-1]
    assert set(RDMA_PATH.region_ids) <= set(SOCKET_PATH.region_ids)
    detour = [r for r in socket if r.y != row_y]
    assert [r.kind for r in detour] == [
        "hostmemory", "kernelstack", "kernelstack", "hostmemory",
    ]
    assert [r.id[-1] for r in detour] == ["a", "a", "b", "b"]
    for r in detour:
        assert r.y + r.h < row_y


def test_no_path_visits_the_rdma_control_block():
    """The control path sets data paths up; no payload byte goes through it
    on either route."""
    for path in ANATOMY.paths:
        assert all(BY_ID[rid].kind != "control" for rid in path.region_ids), path.id


def test_paths_are_published_and_resolve():
    assert [p.id for p in ANATOMY.paths] == ["rdma", "socket"]
    for path in ANATOMY.paths:
        assert path.label and path.description
        assert all(rid in BY_ID for rid in path.region_ids)


def test_labels_fit_and_descriptions_exist():
    for r in ANATOMY.regions:
        assert r.label and len(r.description) > 80, r.id


def test_the_link_rate_is_the_published_one():
    assert LINK_GBPS == 800


def test_photo_is_local_and_credited():
    """The map's visual is this project's own schematic. A region may carry a
    photograph from the image pipeline (images.json, photos.lock.json): a
    local file, always credited."""
    assert ANATOMY.photo is not None
    assert ANATOMY.photo.url.startswith("/") and "//" not in ANATOMY.photo.url
    assert "not an NVIDIA product image" in ANATOMY.photo.credit
    for r in ANATOMY.regions:
        if r.photo is not None:
            assert r.photo.url.startswith("/photos/"), r.id
            assert r.photo.credit.strip(), r.id


def test_sources_are_listed_and_the_datasheet_is_nvidias_own_copy():
    """The November 2026 verification pass read every listed source as raw
    text (VERIFICATION.md). The datasheet is cited at NVIDIA's own address,
    not at the reseller mirror the first build read it from."""
    assert len(ANATOMY.sources) >= 5
    for s in ANATOMY.sources:
        assert s.url.startswith("https://")
        assert "search excerpt" not in s.label and "mirror" not in s.label
    datasheets = [s for s in ANATOMY.sources if "ConnectX-8 SuperNIC datasheet" in s.label]
    assert len(datasheets) == 1
    assert datasheets[0].url.startswith("https://resources.nvidia.com/")


def test_the_root_complex_limitation_is_attributed_to_nvidia():
    for sfx in ("a", "b"):
        d = BY_ID[f"pcie-{sfx}"].description
        assert "same upstream PCIe root complex" in d and "NVIDIA" in d


def test_the_flow_path_follows_the_rdma_route_and_reads_the_trace():
    """future_enhancements/11: the moving markers follow the RDMA path's own
    regions, in order, and their rate is a trace field that is zero outside
    the data phases and the link rate inside them."""
    from app.anatomy import RDMA_PATH
    from app.engine import simulate
    from app.scenarios import simulate_registration_fails
    from twinkit.flow import flow_path_problems

    trace = simulate()
    assert len(ANATOMY.flow_paths) == 1
    assert flow_path_problems(
        ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace
    ) == []
    (path,) = ANATOMY.flow_paths
    by_id = {r.id: r for r in ANATOMY.regions}
    assert len(path.points) == len(RDMA_PATH.region_ids)
    for (x, y), rid in zip(path.points, RDMA_PATH.region_ids):
        r = by_id[rid]
        assert r.x < x < r.x + r.w and r.y < y < r.y + r.h, rid
        # Below the label, which the map prints 2.6 units under the top edge.
        assert y > r.y + r.h / 2, rid
    # No point lies inside a block of the socket path that is host memory.
    host = [r for r in ANATOMY.regions if r.kind in {"hostmemory", "kernelstack"}]
    for x, y in path.points:
        assert not any(r.x <= x <= r.x + r.w and r.y <= y <= r.y + r.h for r in host)
    assert path.rate_key in trace[0].model_dump(by_alias=True)
    rates = [getattr(s, path.rate_field) for s in trace]
    assert min(rates) == 0 and max(rates) > 0
    # Nothing moves in the trace where the registration is refused.
    assert all(getattr(s, path.rate_field) == 0 for s in simulate_registration_fails())
