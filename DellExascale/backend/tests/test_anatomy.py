"""Geometry/data invariants for the Exascale data-path map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
DATA_SERVERS = ["ds1", "ds2", "ds3", "ds4"]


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


def test_regions_do_not_touch():
    """Blocks keep at least one unit of clear space between them. Edge-to-edge
    blocks read as one merged shape once their strokes are drawn (the fourth
    data server once sat flush on the management band)."""
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            apart = (
                a.x + a.w + 1 <= b.x
                or b.x + b.w + 1 <= a.x
                or a.y + a.h + 1 <= b.y
                or b.y + b.h + 1 <= a.y
            )
            assert apart, f"{a.id} touches {b.id}"


def test_every_region_described():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id


def test_data_server_symmetry():
    """Every data server is the same size and kind, each paired with its own
    media — a parallel file system scales by repeating one building block."""
    by_id = {r.id: r for r in ANATOMY.regions}
    first = by_id["data-ds1"]
    for d in DATA_SERVERS:
        srv, media = by_id.get(f"data-{d}"), by_id.get(f"media-{d}")
        assert srv is not None and media is not None, f"missing pair for {d}"
        assert srv.kind == "dataserver" and media.kind == "media"
        assert srv.w == first.w and srv.h == first.h


def test_metadata_sits_off_the_data_path():
    """The metadata server is drawn above the horizontal band the data
    servers occupy — architecturally beside the data path, not on it. The
    geometry is the lesson, so the test guards it."""
    by_id = {r.id: r for r in ANATOMY.regions}
    mds = by_id["metadata"]
    for d in DATA_SERVERS:
        srv = by_id[f"data-{d}"]
        assert mds.y + mds.h <= srv.y, (
            "metadata server must sit above the data-server band"
        )


def test_topology_counts():
    kinds = {}
    for r in ANATOMY.regions:
        kinds.setdefault(r.kind, []).append(r.id)
    assert len(kinds["metadata"]) == 1, "exactly one metadata server"
    assert len(kinds["dataserver"]) == 4
    assert len(kinds["media"]) == 4
    assert len(kinds["client"]) == 1
    assert len(kinds["management"]) == 1
    # File, object, and block engines all present — the unified rack.
    assert sorted(kinds["protocol"]) == [
        "protocol-block", "protocol-file", "protocol-object",
    ]


def test_kinds_are_expected_set():
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds <= EXPECTED_KINDS
    # The map should exercise every kind the model defines.
    assert kinds == EXPECTED_KINDS


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_camel_case_wire_format():
    # Spot-check the alias generator end to end.
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]


def test_flow_paths_are_on_the_map_and_read_a_real_trace_field():
    """future_enhancements/11: the moving markers follow data, and the rate
    behind each path is a trace field that exists, is a number, never goes
    negative, is above zero somewhere and is zero somewhere (so the no-flow
    drawing is reachable)."""
    from app.engine import simulate
    from twinkit.flow import flow_path_problems

    trace = simulate()
    assert len(ANATOMY.flow_paths) == 16
    assert flow_path_problems(
        ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace
    ) == []
    for path in ANATOMY.flow_paths:
        assert min(getattr(s, path.rate_field) for s in trace) == 0, path.id
        assert path.rate_key in trace[0].model_dump(by_alias=True), path.id


def test_flow_starts_when_the_stripes_do():
    """Nothing moves while the client is still asking the metadata server
    where the stripes live; the markers start on the step the data servers
    start streaming."""
    from app.engine import simulate

    for state in simulate():
        assert (state.throughput_gbps > 0) == (state.data_servers_streaming > 0)


def test_no_flow_marker_crosses_a_block_label():
    """A block's label is a line near its top edge, or a vertical line down
    its centre when the block is tall and narrow. Every hop stays clear of
    both in every block it touches."""
    def inside(r, x, y):
        return r.x <= x <= r.x + r.w and r.y <= y <= r.y + r.h

    for path in ANATOMY.flow_paths:
        for x, y in path.points:
            for r in ANATOMY.regions:
                if not inside(r, x, y):
                    continue
                assert y - r.y >= 4.5, (path.id, r.id)  # the line near the top
                if r.h > r.w:  # and the vertical line a tall block may use
                    assert abs(x - (r.x + r.w / 2)) >= 1.5, (path.id, r.id)
