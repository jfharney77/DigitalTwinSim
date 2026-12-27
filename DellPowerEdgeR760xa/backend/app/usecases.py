"""Three illustrative builds and why each riser choice follows."""

from __future__ import annotations

from .builds import BUILDS
from .exchange import DEFAULT_GB, exchange_time
from .leveling import L
from .models import Stat, UseCase, UseCaseItem


def _item(category: str, option: str, qty: int, rationale: str) -> UseCaseItem:
    return UseCaseItem(category_id=category, option_id=option, qty=qty, rationale=rationale)


def _seconds(build_id: str, algorithm: str) -> str:
    return f"{exchange_time(BUILDS[build_id], DEFAULT_GB * 1e9, algorithm):.2f} s"


USE_CASES: list[UseCase] = [
    UseCase(
        id="finetune",
        title="Fine-tuning on four cards",
        summary="Four double-width cards in bridged pairs, in one 2U box.",
        build_id="dw4-bridge",
        narrative=[
            L(standard="A team adapts a language model to its own documents. The job holds a copy of the work on each of four cards and combines their results after every step.",
              novice="A team teaches an existing language program about its own documents. Four graphics cards share the work and compare notes after every step.",
              expert="Data-parallel fine-tune, all-reduce across 4 GPUs."),
            L(standard="Bridges join each riser's pair. Four of the six card pairs still cross between processors, so software that combines results within a riser first and then across keeps the slow path short.",
              novice="Connectors join each neighbouring pair of cards. Cards on opposite sides still talk through the two main processors, so well written software shares within a pair first.",
              expert="Hierarchical collectives: intra-riser first; 4/6 pairs still cross."),
            L(standard="The order matters more than the bridge. A ring taken in slot order waits on its PCIe hops and runs no faster for the bridges; pair first, then across, takes under half as long at the links' peak rates.",
              novice="How the cards take turns matters more than the connectors. Passing pieces round in a circle ignores them; sharing with the connected neighbour first makes the exchange less than half as long, at best.",
              expert="Flat ring ignores the bridge; pair-first under half of ring at peak rates."),
        ],
        config=[
            _item("dw-risers", "dw-gpu", 4, "Four cards is the chassis maximum."),
            _item("dw-risers", "dw-bridge", 2, "One bridge for each riser's pair."),
            _item("processors", "cpu-225", 2, "Both sockets are needed to reach both risers."),
            _item("power", "psu-2800", 2, "One unit still carries the load."),
        ],
        outcomes=[Stat(label="Added to processor inlet", value="about 17 K (estimate)"),
                  Stat(label="Card pairs crossing sockets", value="4 of 6"),
                  Stat(label=f"One {DEFAULT_GB:.0f} GB exchange, at best",
                       value=f"{_seconds('dw4-bridge', 'pair-first')} pair-first, "
                             f"{_seconds('dw4-bridge', 'ring')} ring")],
    ),
    UseCase(
        id="pair",
        title="A model split over two cards",
        summary="Two bridged cards on one processor.",
        build_id="dw2-bridge",
        narrative=[
            L(standard="A service splits one model over two cards, which exchange data on every request.",
              novice="One model is too large for one card, so two cards each hold half and pass data back and forth for every question.",
              expert="Two-way model-parallel serving."),
            L(standard="With the bridge the manual fills slots 31 and 33, both on processor 2, so no pair crosses sockets. Without it the fill order is 31 then 36, one card on each processor.",
              novice="With the connector fitted, both cards go on the same side and belong to the same processor. Without it, the manual's order puts them on opposite sides.",
              expert="31,33 same socket; 31,36 split."),
        ],
        config=[
            _item("dw-risers", "dw-gpu", 2, "Enough memory for the model."),
            _item("dw-risers", "dw-bridge", 1, "Keeps the pair on one riser."),
            _item("processors", "cpu-225", 2, "The second socket still feeds rear networking."),
        ],
        outcomes=[Stat(label="Card pairs crossing sockets", value="0 of 1"),
                  Stat(label=f"One {DEFAULT_GB:.0f} GB exchange, at best",
                       value=f"{_seconds('dw2-bridge', 'ring')} bridged, "
                             f"{_seconds('dw2', 'ring')} without"),
                  Stat(label="Added to processor inlet", value="about 8.5 K (estimate)")],
    ),
    UseCase(
        id="many-small",
        title="Many small models",
        summary="Twelve A2 cards, one job each.",
        build_id="sw12",
        narrative=[
            L(standard="A site runs a dozen small vision models, one per camera group. The cards never exchange data, so their split across processors costs nothing.",
              novice="A site runs a dozen small programs that watch camera pictures, one on each card. The cards never need to talk to each other.",
              expert="12 independent inference streams; no peer traffic."),
            L(standard="Only the eight front cards preheat the processors, about 6 K at full load against 17 K for four large cards, on this twin's airflow estimate.",
              novice="Only the eight front cards warm the air for the main processors, far less than four big cards would.",
              expert="~6 K vs ~17 K rise, same Q estimate."),
        ],
        config=[
            _item("sw-risers", "sw-a2", 12, "The configuration's maximum."),
            _item("processors", "cpu-225", 2, "Six cards on each."),
            _item("power", "psu-2800", 2, "Far under one unit's rating."),
        ],
        outcomes=[Stat(label="Cards", value="12"),
                  Stat(label="Added to processor inlet", value="about 6 K (estimate)")],
    ),
]
