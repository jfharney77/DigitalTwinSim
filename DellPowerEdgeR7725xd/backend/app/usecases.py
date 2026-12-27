"""Three jobs for a storage node, as data. Representative, not Dell customer
accounts; every figure is from the trace or marked illustrative."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem


def _config(*items: tuple[str, str, int, str]) -> list[UseCaseItem]:
    return [UseCaseItem(category_id=c, option_id=o, qty=q, rationale=r) for c, o, q, r in items]


USE_CASES: list[UseCase] = [
    UseCase(
        id="object-storage-node",
        title="One node of a software-defined store",
        summary="A node in an object or file cluster that must keep serving while a drive is rebuilt.",
        narrative=[
            L(
                standard=(
                    "The storage software erasure-codes data and rebuilds a lost "
                    "drive on its own. Because the drives can read far more than "
                    "the network sends, a rebuild that stays inside the node "
                    "takes nothing from clients. One that fetches data from other "
                    "nodes takes it straight out of their share."
                ),
                novice=(
                    "The storage software keeps spare pieces of all the data. "
                    "When a drive breaks it can remake the data from pieces on "
                    "the other drives. That uses spare drive speed, not the "
                    "network, so the people reading data notice nothing."
                ),
            ),
        ],
        config=_config(
            ("drives", "u2-24", 1, "The full row of bays."),
            ("network", "two-400g", 1, "Dell's 800 GbE a node."),
            ("compute", "epyc-9005", 2, "The rebuild arithmetic runs on the processors."),
        ),
        outcomes=[Stat(label="Drive side over wire", value="3.36"),
                  Stat(label="Rebuild traffic on the network", value="0 GB/s when it stays in the node")],
    ),
    UseCase(
        id="block-target",
        title="A shared block target over the network",
        summary="The drives served to other servers over NVMe over Fabrics.",
        narrative=[
            L(
                standard=(
                    "StorageReview ran this on its review unit, with more network "
                    "than the twin draws: four dual-port 200 GbE cards. It "
                    "reports about 314 GB/s read locally and about 160 GB/s over "
                    "the network, which is the same shape as this trace."
                ),
                novice=(
                    "Reviewers measured their own unit, with more network cards "
                    "than we draw. The drives could read about twice as fast as "
                    "what actually got out over the network."
                ),
            ),
        ],
        config=_config(
            ("drives", "u2-24", 1, "Twenty-four drives to share."),
            ("network", "two-400g", 2, "More cards narrow the gap, if the slots have lanes."),
        ),
        outcomes=[Stat(label="Measured, local reads", value="about 314 GB/s (StorageReview)"),
                  Stat(label="Measured, over the network", value="about 160 GB/s (StorageReview, 1.6 Tb/s of cards)")],
    ),
    UseCase(
        id="scan-in-place",
        title="Scanning the data where it lies",
        summary="Software that reads everything and sends back only answers.",
        narrative=[
            L(
                standard=(
                    "A filter, a checksum scrub or an index build reads far more "
                    "than it returns. Run on the node itself, it can use the "
                    "drive bandwidth no client can reach: 236 GB/s while the "
                    "wire is full, if the processors keep up, which this twin "
                    "does not model."
                ),
                novice=(
                    "Some jobs read a lot of data but send back very little. Run "
                    "on this server, they can use the drive speed the network "
                    "could never carry."
                ),
            ),
        ],
        config=_config(
            ("drives", "u2-24", 1, "Everything scanned is local."),
            ("compute", "epyc-9005", 2, "Cores do the reading and filtering."),
        ),
        outcomes=[Stat(label="Unreachable by clients", value="236 GB/s at saturation")],
    ),
]
