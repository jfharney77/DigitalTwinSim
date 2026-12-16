"""What the trace page shows beside the trace: the lane question, the layouts
against the wire, and the two rebuilds. Every number is computed."""

from __future__ import annotations

from . import lanes
from .bandwidth import (
    drive_side_gbps,
    drive_to_wire_ratio,
    ec_write_ceiling_gbps,
    per_drive_for_ratio,
    write_ceiling_gbps,
)
from .engine import (
    DRIVES,
    LOCAL,
    NETWORK,
    PER_DRIVE_GBPS,
    WIRE_GBPS,
    rebuild_hours,
    simulate,
)
from .ingest import client_write_ceiling_gbps, simulate_ingest
from .leveling import L
from .models import (
    IngestResponse,
    LaneQuestion,
    LaneReading,
    Layout,
    RebuildChoice,
    ScenarioInfo,
    SourceLink,
    WriteCeiling,
)
from .viz import INGEST_VIZ

INTRO_TITLE = "Twenty-four drives that outrun the wire"
INTRO = L(
    novice=(
        "A storage server hands data to other computers over a network. This "
        "one has 24 very fast drives, and together they can read about three "
        "times faster than the network can carry. So the network is what "
        "holds it back. Play the trace to see what the spare drive speed is "
        "good for: remaking the data of a drive that breaks."
    ),
    standard=(
        "A storage node's limit is not its flash. Twenty-four Gen5 drives can "
        "read 336 GB/s and 800 GbE carries 100 GB/s. Play a read burst, then "
        "a drive failure, and watch where the gigabytes go: off the drives, "
        "over their PCIe links, and onto the wire."
    ),
    expert=(
        "24x Gen5 U.2 against 800 GbE: 336 vs 100 GB/s. Ledger at drives, "
        "PCIe and wire through burst, failure and rebuild."
    ),
)

_LANE_STATEMENT = L(
    novice=(
        "Each drive and each card slot needs its own lanes into the "
        "processors. Counted up, 24 drives and five slots ask for 176 lanes. "
        "Dell's guide says up to 128. We do not know how Dell makes up the "
        "difference, so we do not draw the wiring."
    ),
    standard=(
        "24 drives at x4 are 96 lanes and five x16 slots are 80: 176, against "
        "the technical guide's \"up to 128 lanes of High Speed I/O\", which "
        "does not say whether it is per processor. This twin does not decide "
        "how the gap closes, and draws no topology."
    ),
    expert="96 + 80 = 176 lanes asked, \"up to 128\" offered. Open; not drawn.",
)


def lane_question() -> LaneQuestion:
    led = lanes.ledger()
    return LaneQuestion(
        drive_lanes=led.drive_lanes,
        slot_lanes=led.slot_lanes,
        asked=led.asked,
        offered=led.offered,
        short=led.short,
        decided=lanes.TOPOLOGY_DECIDED,
        statement=_LANE_STATEMENT,
        readings=[LaneReading(id=i, statement=s) for i, s in lanes.READINGS],
    )


def _layout(id_: str, name: str, drives: int, per_drive: float, basis: str) -> Layout:
    side = drive_side_gbps(drives, per_drive)
    return Layout(id=id_, name=name, drives=drives, drive_side_gbps=round(side, 1),
                  wire_gbps=WIRE_GBPS, ratio=round(drive_to_wire_ratio(side, WIRE_GBPS), 2),
                  basis=basis)


def layouts() -> list[Layout]:
    return [
        _layout("u2-rated", "24 U.2 at the drive's rated read", DRIVES, PER_DRIVE_GBPS,
                "Micron 9550 PRO rated 14 GB/s, as quoted by StorageReview."),
        _layout("u2-links", "24 U.2 at the PCIe link ceiling", DRIVES, float("inf"),
                "PCIe 5.0 x4 arithmetic: no drive can pass it."),
        _layout("e3s-links", "40 E3.S at the PCIe link ceiling", 40, float("inf"),
                "Offered on Dell's product page only; the technical guide's storage section lists just the 24 U.2 build, and where 160 drive lanes would come from is not explained."),
    ]


def rebuilds() -> list[RebuildChoice]:
    out = []
    for mode, name in ((LOCAL, "Erasure-coded on this node"), (NETWORK, "Copied back over the network")):
        state = next(s for s in simulate(mode) if s.phase == "rebuild")
        out.append(RebuildChoice(
            id=mode, name=name, rebuild_gbps=state.rebuild_gbps,
            on_wire_gbps=state.rebuild_gbps_on_wire, client_gbps=state.client_gbps,
            hours=round(rebuild_hours(mode), 3),
        ))
    return out


def threshold_gbps() -> float:
    return round(per_drive_for_ratio(3.0, DRIVES, WIRE_GBPS), 1)


THRESHOLD_NOTE = L(
    standard=(
        "The ratio stays above 3 for any drive that reads faster than 12.5 "
        "GB/s. Below that, a slower drive or a lighter one, it does not."
    ),
    novice=(
        "If each drive read slower than 12.5 gigabytes a second, the drives "
        "would be less than three times as fast as the network."
    ),
)

DEFAULT_SCENARIO = "local-rebuild"
SCENARIO_MODES = {DEFAULT_SCENARIO: LOCAL, "network-rebuild": NETWORK}

INGEST_SCENARIO = "ingest"

_BASIS = L(
    standard=(
        "Bandwidth arithmetic only. The erasure code, the client demand and "
        "the network share are illustrative."
    ),
    novice="A calculation about speeds. The amounts asked for are made up as examples.",
)
_SOURCES = [SourceLink(
    label="StorageReview: 300 GB/s in 2U, the Dell PowerEdge R7725xd",
    url="https://www.storagereview.com/review/300-gb-s-in-2u-the-dell-poweredge-r7725xd-resets-expectations-for-storage-performance",
)]

SCENARIOS = [
    ScenarioInfo(
        id=DEFAULT_SCENARIO,
        name="Rebuild inside the box",
        summary=L(
            standard="The lost drive is rebuilt from erasure-coded pieces on this node. Nothing goes on the wire.",
            novice="The broken drive's data is remade from the other drives. The network is not used.",
        ),
        hero_metric="0 GB/s of rebuild on the wire",
        basis=_BASIS,
        sources=_SOURCES,
    ),
    ScenarioInfo(
        id="network-rebuild",
        name="Rebuild over the network",
        summary=L(
            standard="The lost data is copied back from another node, and the clients lose exactly what the copy takes.",
            novice="The data comes back from another server over the network, so people reading data get less.",
        ),
        hero_metric="client bandwidth given up to the rebuild",
        basis=_BASIS,
        sources=_SOURCES,
    ),
]

EXASCALE_PAGE_URL = "https://www.dell.com/en-us/infohub/articles/dell-exascale-storage-platform"
MICRON_BRIEF_URL = "https://micron.cn/content/dam/micron/global/public/products/product-flyer/9550-nvme-ssd-product-brief.pdf"

SCENARIOS.append(ScenarioInfo(
    id=INGEST_SCENARIO,
    name="Taking writes in",
    summary=L(
        standard="Every write is kept on two or three nodes, so on one shared network it crosses a node's wire that many times.",
        novice="Data being stored is copied to other servers too, so it uses the network more than once.",
    ),
    hero_metric="client write ceiling, GB/s",
    basis=L(
        standard=(
            "Bandwidth arithmetic for a balanced cluster. The copies, the write "
            "path and the demand are assumptions; no product's scheme is modelled."
        ),
        novice="A calculation about speeds, with a made-up cluster that copies everything it stores.",
    ),
    sources=[
        SourceLink(label="Dell: Exascale storage platform page, which names this server (read through a summariser)", url=EXASCALE_PAGE_URL),
        SourceLink(label="StorageReview: 300 GB/s in 2U, the review (drive write rating; read through a summariser)", url=_SOURCES[0].url),
        SourceLink(label="Micron: 9550 product brief, 9,000 MB/s write at 15.36 TB (seen in a search excerpt only)", url=MICRON_BRIEF_URL),
    ],
))

_PATH_NOTE = L(
    standard=(
        "The path drawn is an assumption: the node a client writes to forwards "
        "the other copies, and writes are spread evenly. If clients wrote every "
        "copy themselves the ceiling would be the same, with nothing sent out. "
        "Dell's page for one platform built on this server (Exascale, running "
        "PowerScale OneFS, read through a summariser) lists mirroring and "
        "erasure coding and a separate back-end network of two 400 GbE cards; "
        "it does not say how a write travels."
    ),
    novice=(
        "We assume the server that receives the data passes the copies on to "
        "the others. No page we read says how the real storage software does "
        "it. One Dell system built on this server gives the copies a second "
        "network of their own."
    ),
    expert=(
        "Forwarding assumed; client fan-out gives the same ceiling. Dell's "
        "Exascale page: 2 x 400 GbE back end, write path not stated."
    ),
)

_DRIVE_NOTE = L(
    standard=(
        "Drive writes are set against 10 GB/s a drive, StorageReview's figure "
        "(Micron's product brief, seen only in a search excerpt, says 9 for "
        "this capacity). The review measured 182 GB/s of local sequential "
        "writes across all 24: with two copies and a replica network the "
        "drives would have to write 200, so on a real unit they might give out "
        "before the wire does."
    ),
    novice=(
        "Each drive is rated to store about 10 gigabytes a second. Reviewers "
        "measured less than that in total, so with a second network the drives "
        "themselves might become the slow part."
    ),
    expert=(
        "10 GB/s rated per drive (brief excerpt: 9). Measured 182 GB/s local "
        "writes, under the 200 needed by 2x on a replica net."
    ),
)


def write_ceilings() -> list[WriteCeiling]:
    """Client writes a node can take, by protection, from the network alone."""
    def row(id_: str, name: str, ceiling) -> WriteCeiling:
        return WriteCeiling(id=id_, name=name, shared_gbps=round(ceiling(True), 1),
                            separate_gbps=round(ceiling(False), 1))

    return [
        row("copies-2", "2 copies", lambda s: write_ceiling_gbps(WIRE_GBPS, 2, s)),
        row("copies-3", "3 copies", lambda s: write_ceiling_gbps(WIRE_GBPS, 3, s)),
        row("ec-client", "8+2 erasure code, split by the client",
            lambda s: ec_write_ceiling_gbps(WIRE_GBPS, 8, 2, s, client_splits=True)),
        row("ec-node", "8+2 erasure code, split by the receiving node",
            lambda s: ec_write_ceiling_gbps(WIRE_GBPS, 8, 2, s, client_splits=False)),
    ]


def ingest_response(copies: int, network: str) -> IngestResponse:
    ceiling = client_write_ceiling_gbps(copies, network)
    rate = f"{round(ceiling, 1):g}"
    times = {2: "twice", 3: "three times"}[copies]
    where = "on the same network" if network == "shared" else "on a network of their own"
    return IngestResponse(
        trace=simulate_ingest(copies, network),
        viz=INGEST_VIZ,
        intro_title="A write crosses the wire more than once",
        intro=L(
            standard=(
                f"Reads leave this node once. Here each write is kept {times} "
                f"on different nodes, with the copies {where}: the node takes "
                f"{rate} GB/s of client writes, against 100 GB/s of reads."
            ),
            novice=(
                f"Handing data out uses the network once. Storing it is "
                f"different, because it is kept {times} on different servers, "
                f"with the copies {where}. This server can store new data at "
                f"{rate} gigabytes a second and hand it out at 100."
            ),
            expert=f"{copies}x, {network}: write {rate} GB/s vs read 100.",
        ),
        copies=copies,
        network=network,
        read_ceiling_gbps=WIRE_GBPS,
        write_ceiling_gbps=round(ceiling, 1),
        ceilings=write_ceilings(),
        path_note=_PATH_NOTE,
        drive_note=_DRIVE_NOTE,
    )
