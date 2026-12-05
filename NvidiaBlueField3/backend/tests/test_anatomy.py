"""Geometry/data invariants for the BlueField-3 map. The drawing carries the
lesson, so the lesson is pinned here: one boundary, the host strictly on one
side of it, the DPU's own computer strictly on the other, the packet pipeline
between the host and every network port, and the operator's path to the card
nowhere near the host's side."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}
LINK = BY_ID["pcie-link"]
OWN_COMPUTER = ["arm-cores", "dpu-memory", "dpu-os", "dpu-bmc"]


def _zone(zone: str):
    return [r for r in ANATOMY.regions if r.zone == zone]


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


def test_kinds_are_expected_set_and_there_is_one_of_each():
    kinds = [r.kind for r in ANATOMY.regions]
    assert set(kinds) == EXPECTED_KINDS
    assert len(kinds) == len(set(kinds)), "every kind is drawn exactly once"


def test_zones_partition_the_map():
    assert {r.zone for r in ANATOMY.regions} == {
        "host", "platform", "boundary", "dpu", "outside",
    }
    assert {r.id for r in _zone("host")} == {
        "tenant-workload", "host-os", "host-cpu", "host-memory",
    }
    assert [r.id for r in _zone("boundary")] == ["pcie-link"]
    assert [r.id for r in _zone("platform")] == ["platform-bmc"]
    assert {r.id for r in _zone("dpu")} == {
        "emulated-devices", *OWN_COMPUTER, "hw-pipeline", "network-ports", "oob-port",
    }
    assert {r.id for r in _zone("outside")} == {"datacenter-network", "operator-control"}


# --- the boundary -----------------------------------------------------------


def test_the_boundary_is_drawn_and_the_sides_are_separate():
    """Every host region lies strictly left of the link and every DPU region
    strictly right of it, with a visible gap either side."""
    for r in _zone("host"):
        assert r.x + r.w < LINK.x, r.id
    for r in _zone("dpu"):
        assert r.x > LINK.x + LINK.w, r.id


def test_the_link_is_the_thinnest_shape_and_nothing_goes_round_it():
    """Thin, because it is a connection and not a place; taller than
    everything, so no region on either side has a way past its ends."""
    assert LINK.w == min(r.w for r in ANATOMY.regions)
    for r in ANATOMY.regions:
        assert LINK.y <= r.y and r.y + r.h <= LINK.y + LINK.h, r.id


def test_the_dpu_is_a_whole_computer_on_its_own_side():
    """The one idea, in kinds: a processor, memory, an operating system and
    a management controller, all right of the link, none of them the host's."""
    kinds = {BY_ID[rid].kind for rid in OWN_COMPUTER}
    assert kinds == {"armcores", "dpumemory", "dpuos", "dpubmc"}
    for rid in OWN_COMPUTER:
        assert BY_ID[rid].zone == "dpu"
        assert BY_ID[rid].x > LINK.x + LINK.w
    # ...and the host has the matching parts on its own side.
    assert {r.kind for r in _zone("host")} == {"workload", "hostos", "hostcpu", "hostmemory"}


def test_the_pipeline_sits_between_the_host_and_every_network_port():
    """The host has no path to the network that misses the pipeline: left
    to right it is link, devices the host sees, pipeline, ports, network,
    and the pipeline covers the ports' full height."""
    seen, pipe, ports, net = (BY_ID[i] for i in (
        "emulated-devices", "hw-pipeline", "network-ports", "datacenter-network"))
    assert LINK.x + LINK.w < seen.x
    assert seen.x + seen.w <= pipe.x
    assert pipe.x + pipe.w <= ports.x
    assert ports.x + ports.w <= net.x
    assert pipe.y <= ports.y and ports.y + ports.h <= pipe.y + pipe.h
    # the devices the host sees span the pipeline too: nothing reaches the
    # ports from the link without meeting both.
    assert seen.y <= pipe.y and pipe.y + pipe.h <= seen.y + seen.h


def test_the_devices_the_host_sees_are_the_dpus_nearest_face():
    """Everything else on the card is behind them."""
    seen = BY_ID["emulated-devices"]
    for r in _zone("dpu"):
        if r.id != seen.id:
            assert r.x >= seen.x + seen.w, r.id


def test_the_operators_path_never_touches_the_hosts_side():
    """Operator, out-of-band port and the DPU's controller are all right of
    the link, in that order from the outside in, and share a row."""
    op, oob, bmc = (BY_ID[i] for i in ("operator-control", "oob-port", "dpu-bmc"))
    assert LINK.x + LINK.w < bmc.x
    assert bmc.x + bmc.w <= oob.x and oob.x + oob.w <= op.x
    assert max(bmc.y, oob.y, op.y) < min(bmc.y + bmc.h, oob.y + oob.h, op.y + op.h)
    for r in _zone("outside"):
        assert r.x > max(d.x + d.w for d in _zone("dpu")) - 1e-9, r.id


def test_the_management_port_is_apart_from_the_data_ports():
    """Out-of-band means a different socket: the two do not touch."""
    ports, oob = BY_ID["network-ports"], BY_ID["oob-port"]
    assert ports.y + ports.h < oob.y


def test_the_servers_controller_is_on_the_hosts_board_but_outside_the_host_outline():
    """It is left of the link because it is part of the server; it is below
    the host outline because the tenant does not own it; and it is not part
    of the DPU."""
    bmc = BY_ID["platform-bmc"]
    assert bmc.x + bmc.w < LINK.x
    host_bottom = max(r.y + r.h for r in _zone("host"))
    assert bmc.y > host_bottom
    assert bmc.zone not in {"host", "dpu"}


def test_the_dpu_is_drawn_as_big_as_the_host():
    """A second computer, not an accessory: its regions cover at least the
    area the host's do."""
    area = lambda rs: sum(r.w * r.h for r in rs)  # noqa: E731
    assert area(_zone("dpu")) >= area(_zone("host"))


# --- sources and honesty ----------------------------------------------------


def test_no_product_photos_ship():
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_sources_include_the_datasheet_the_modes_and_the_bulletin():
    urls = " ".join(s.url for s in ANATOMY.sources)
    assert "datasheet-nvidia-bluefield-3-dpu" in urls
    assert "modes+of+operation" in urls
    assert "dpf-zero-trust" in urls
    assert "a_id/5815" in urls
    # Sources added by the 2026-11-27 verification pass.
    assert "datasheet-nvidia-bluefield" in urls.replace("datasheet-nvidia-bluefield-3-dpu", "")
    assert "mlxprivhost" in urls and "bf3dpu" in urls
    assert "product-security" in urls and "bluefield-4-dpu-datasheet" in urls
    assert "bluefield-4" in urls
    for s in ANATOMY.sources:
        assert s.url.startswith("https://") and s.label.strip()


def test_the_overview_names_the_mode_at_every_level():
    """The zero belongs to Zero Trust mode, and the copy says so in every
    register."""
    from app.leveling import LEVELS, leveled

    for level in LEVELS:
        assert "Zero Trust mode" in leveled(ANATOMY, level).overview, level


def test_the_overview_gives_bluefield_4_its_status_and_does_not_overclaim():
    from app.leveling import LEVELS, leveled

    for level in (3, 4, 5):
        text = leveled(ANATOMY, level).overview
        assert "BlueField-4" in text and "announced" in text.lower(), level
    for level in LEVELS:
        text = leveled(ANATOMY, level).overview.lower()
        assert "unbreakable" not in text and "tamper-proof" not in text


def test_the_dpu_os_region_names_the_bulletin_and_the_fixed_version():
    text = BY_ID["dpu-os"].description
    assert "CVE-2026-65094" in text and "25.10.6" in text and "mlxprivhost" in text


def test_sourced_stats_are_labelled_and_unpublished_ones_say_so():
    values = {s.label: s.value for s in ANATOMY.stats}
    assert "Not published" in values["Cores each task needs, packet counts"]
    assert values["Arm cores (NVIDIA)"].startswith("Up to 16")
    assert "Announced" in values["BlueField-4 (NVIDIA)"]
    assert "no general-availability notice" in values["BlueField-4 (NVIDIA)"]
    # The current (July 2025) datasheet, not the 2021 launch edition.
    assert values["On-board memory (NVIDIA)"] == "32 GB DDR5"
    assert values["Network ports (NVIDIA)"].startswith("1 or 2")
    assert "illustrative" in BY_ID["host-cpu"].description


def test_the_memory_figure_is_the_current_datasheets_everywhere():
    """NVIDIA's July 2025 datasheet and user guide give DPU models 32 GB. The
    2021 launch datasheet's 16 GB may appear only where it is named as the
    older figure."""
    from app.leveling import LEVELS, leveled

    assert "32 GB" in BY_ID["dpu-memory"].label
    for level in LEVELS:
        text = leveled(ANATOMY, level).overview
        assert "16 GB" not in text, level
    assert "32 GB" in leveled(ANATOMY, 3).overview
    assert "2021" in BY_ID["dpu-memory"].description


def test_flow_paths_are_on_the_map_and_read_a_real_trace_field():
    """future_enhancements/11: the moving markers follow data, and the rate
    behind each path is a trace field that exists, is a number, never goes
    negative, is above zero somewhere and is zero somewhere."""
    from app.engine import simulate
    from twinkit.flow import flow_path_problems

    trace = simulate()
    assert [p.id for p in ANATOMY.flow_paths] == ["forwarded", "dropped"]
    assert flow_path_problems(
        ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace
    ) == []
    for path in ANATOMY.flow_paths:
        assert min(getattr(s, path.rate_field) for s in trace) == 0, path.id
        assert path.rate_key in trace[0].model_dump(by_alias=True), path.id


def test_the_flow_rates_are_the_packet_ledger_step_by_step():
    """Each step's flow is that step's batches, and the steps add up to the
    running totals the counters show."""
    from app.engine import simulate

    forwarded = dropped = 0
    for s in simulate():
        assert s.packets_forwarded_at_step == sum(
            b.count for b in s.batches if b.verdict == "forward"
        )
        assert s.packets_dropped_at_step == sum(
            b.count for b in s.batches if b.verdict == "drop"
        )
        forwarded += s.packets_forwarded_at_step
        dropped += s.packets_dropped_at_step
        assert (forwarded, dropped) == (s.packets_forwarded, s.packets_dropped)


def test_dropped_packets_stop_in_the_pipeline_and_forwarded_ones_reach_the_ports():
    """The picture's claim: the dropped path ends inside the pipeline block,
    the forwarded path ends on the network ports' edge, and no path point is
    in a block the packets do not pass (the Arm cores, the DPU's memory)."""
    by_id = {p.id: p for p in ANATOMY.flow_paths}
    pipe, ports = BY_ID["hw-pipeline"], BY_ID["network-ports"]
    x, y = by_id["dropped"].points[-1]
    assert pipe.x < x < pipe.x + pipe.w and pipe.y < y < pipe.y + pipe.h
    x, y = by_id["forwarded"].points[-1]
    assert x == ports.x and ports.y < y < ports.y + ports.h
    assert by_id["dropped"].points[0] == by_id["forwarded"].points[0]
    start = BY_ID["host-os"]
    x, y = by_id["forwarded"].points[0]
    assert start.x < x < start.x + start.w and start.y < y < start.y + start.h
