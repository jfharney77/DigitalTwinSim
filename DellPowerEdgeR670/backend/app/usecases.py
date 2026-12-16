"""Three ways an R670 gets bought, as data. Representative scenarios, not
Dell customer accounts; every lane and GB/s figure comes from
``engine.order``. Workloads and NIC rates are illustrative."""

from __future__ import annotations

from .engine import order
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

_STORE = order(20, 2, "rc5", 2, 1)
_AI = order(20, 2, "rc6", 2, 2, "aligned")
_AI_STRIPED = order(20, 2, "rc6", 2, 2, "striped")
_DB = order(16, 0, "rc5", 2, 1)

USE_CASES: list[UseCase] = [
    UseCase(
        id="scale-out-storage-node",
        title="A scale-out storage node",
        summary="Every bay full, one network card: the network is the ceiling.",
        narrative=[
            L(
                novice=(
                    "A storage cluster wants as much flash as it can fit in a "
                    "unit of rack. It takes all 22 drives and one network card."
                ),
                standard="Twenty-two E3.S drives behind one OCP card on Riser Config 5.",
                expert="22 E3.S, RC5, one NIC.",
            ),
            L(
                novice=(
                    f"The drives could read {_STORE.drive_ceiling_gbps:.1f} gigabytes a second at "
                    f"most, but the card sends at most {_STORE.network_ceiling_gbps:.0f}, and half "
                    f"of that crosses between the processors first."
                ),
                standard=(
                    f"Drive ceiling {_STORE.drive_ceiling_gbps:.1f} GB/s against "
                    f"{_STORE.network_ceiling_gbps:.0f} GB/s of network; "
                    f"{_STORE.cross_socket_gbps:.0f} GB/s crosses UPI."
                ),
                expert=f"{_STORE.drive_to_network_ratio:.1f}x oversubscribed at the NIC; {_STORE.cross_socket_percent:.0f}% cross.",
            ),
        ],
        config=[
            UseCaseItem(category_id="front", option_id="e3s-20-2", qty=1, rationale="Most flash per unit."),
            UseCaseItem(category_id="riser", option_id="rc5", qty=1, rationale="Dell's default."),
            UseCaseItem(category_id="processors", option_id="xeon-6780e", qty=2, rationale="Illustrative: many cores for erasure coding."),
        ],
        outcomes=[
            Stat(label="Lanes", value=f"{_STORE.lanes_demand} of {_STORE.lanes_supply}"),
            Stat(label="Served (ceiling)", value=f"{_STORE.served_gbps:.0f} GB/s"),
            Stat(label="Crosses UPI", value=f"{_STORE.cross_socket_gbps:.0f} GB/s"),
        ],
    ),
    UseCase(
        id="two-nic-ai-data-node",
        title="A two-NIC AI data node",
        summary="A card on each processor, each serving its own drives: twice the network and nothing crosses.",
        narrative=[
            L(
                novice=(
                    "A training cluster reads data as fast as it can. This "
                    "node takes Riser Config 6 so it can hold a network card "
                    "on each processor."
                ),
                standard="Riser Config 6 puts a second OCP slot on processor 1.",
                expert="RC6, NIC per socket.",
            ),
            L(
                novice=(
                    f"The software has to make each card send its own "
                    f"processor's drives' data. Then nothing crosses, and the "
                    f"node can send {_AI.network_ceiling_gbps:.0f} gigabytes a "
                    f"second at most. With the data spread over every drive, "
                    f"{_AI_STRIPED.cross_socket_gbps:.0f} of those would cross."
                ),
                standard=(
                    f"{_AI.network_ceiling_gbps:.0f} GB/s of network, "
                    f"{_AI.cross_socket_gbps:.0f} GB/s across UPI with socket-aligned "
                    f"placement ({_AI_STRIPED.cross_socket_gbps:.0f} GB/s if the data "
                    f"is striped); {_AI.lanes_demand} of {_AI.lanes_supply} lanes."
                ),
                expert=f"{_AI.served_gbps:.0f} GB/s, 0 cross aligned ({_AI_STRIPED.cross_socket_gbps:.0f} striped), {_AI.lanes_demand}/176 lanes.",
            ),
        ],
        config=[
            UseCaseItem(category_id="front", option_id="e3s-20-2", qty=1, rationale="All the flash."),
            UseCaseItem(category_id="riser", option_id="rc6", qty=1, rationale="The second OCP slot."),
            UseCaseItem(category_id="processors", option_id="xeon-6787p", qty=2, rationale="Illustrative: fast cores for the data loader."),
        ],
        outcomes=[
            Stat(label="Network ceiling", value=f"{_AI.network_ceiling_gbps:.0f} GB/s"),
            Stat(label="Crosses UPI, aligned", value=f"{_AI.cross_socket_gbps:.0f} GB/s"),
            Stat(label="Crosses UPI, striped", value=f"{_AI_STRIPED.cross_socket_gbps:.0f} GB/s"),
        ],
    ),
    UseCase(
        id="database-node",
        title="A database node with spare lanes",
        summary="Sixteen drives leave lanes for accelerator cards.",
        narrative=[
            L(
                novice="A database server needs fewer drives and room for cards. Sixteen drives leave lanes over.",
                standard="Sixteen front E3.S drives and Riser Config 5 leave lanes spare on both processors.",
                expert="16 E3.S, RC5.",
            ),
            L(
                novice=f"The order uses {_DB.lanes_demand} of the {_DB.lanes_supply} lanes.",
                standard=f"{_DB.lanes_demand} of {_DB.lanes_supply} lanes, {_DB.lanes_spare} spare.",
                expert=f"{_DB.lanes_demand}/{_DB.lanes_supply} lanes.",
            ),
        ],
        config=[
            UseCaseItem(category_id="front", option_id="e3s-16", qty=1, rationale="Enough flash for the working set."),
            UseCaseItem(category_id="riser", option_id="rc5", qty=1, rationale="Full-height slots for cards."),
            UseCaseItem(category_id="processors", option_id="xeon-6787p", qty=2, rationale="Illustrative."),
        ],
        outcomes=[Stat(label="Lanes spare", value=f"{_DB.lanes_spare}")],
    ),
]
