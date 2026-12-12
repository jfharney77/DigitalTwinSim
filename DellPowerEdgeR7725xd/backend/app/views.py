"""What the trace page shows beside the trace: the lane question, the layouts
against the wire, and the two rebuilds. Every number is computed."""

from __future__ import annotations

from . import lanes
from .bandwidth import (
    drive_side_gbps,
    drive_to_wire_ratio,
    per_drive_for_ratio,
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
from .leveling import L
from .models import LaneQuestion, LaneReading, Layout, RebuildChoice, ScenarioInfo, SourceLink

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
