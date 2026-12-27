"""Which processor each slot is attached to, and what that does to a job.

Pure, like the engine: no FastAPI, no IO. The wiring is Dell's "Expansion card
specifications" table in the Installation and Service Manual (re-read
2026-12-12): GPU slots 21 to 28 on processor 0 and 29 to 36 on processor 1,
rear slots 1 to 4 on processor 1 and 6 to 9 on processor 0, the OCP slot (5)
and the BOSS-N1 slot (41) on processor 0.

Every count here is of *attachment*, not of measured paths. Dell's manual also
shows cable connectors for four PCIe switches but the twin has found no Dell
table saying which slot sits behind which, so no switch is modelled.

The slot orders are from "Expansion card installation guidelines" (same
manual, same date): the order in which Dell fills a part-full cage.
"""

from __future__ import annotations

from itertools import combinations

from .engine import GPU_SLOTS, POPULATIONS

#: Slot number to processor, for every slot in Dell's table.
SLOT_PROCESSOR: dict[int, int] = {
    **{n: 0 for n in range(21, 29)},
    **{n: 1 for n in range(29, 37)},
    **{n: 1 for n in (1, 2, 3, 4)},
    **{n: 0 for n in (6, 7, 8, 9)},
    5: 0,
    41: 0,
}

#: The job sizes the map offers.
JOB_SIZES = (2, 4, 8)

#: RC0-1: H200 NVL without a four-way bridge and the other double-wide cards.
_DW_ORDER = (25, 27, 29, 31, 21, 23, 33, 35)
#: RC0-4: two or six H200 NVL without a four-way bridge, or RTX Pro 6000.
_DW_ORDER_TWO_OR_SIX = (27, 29, 25, 31, 23, 33)
#: RC0-1, the L4.
_SW_ORDER = (25, 26, 27, 28, 29, 30, 31, 32, 21, 22, 23, 24, 33, 34, 35, 36)
#: RC0-3: four H200 NVL on a four-way bridge (or four Gaudi 3).
BRIDGED_FOUR = (21, 23, 25, 27)


def processor_of(slot: int) -> int:
    """The processor (0 or 1) a numbered slot is attached to."""
    try:
        return SLOT_PROCESSOR[slot]
    except KeyError:
        raise ValueError(f"the XE7740 has no slot {slot}") from None


def pair_counts(slots) -> tuple[int, int]:
    """``(same, cross)``: card pairs on one processor, and pairs split."""
    slots = tuple(slots)
    if len(set(slots)) != len(slots):
        raise ValueError(f"a slot is named twice in {slots!r}")
    pairs = [processor_of(a) == processor_of(b) for a, b in combinations(slots, 2)]
    return sum(pairs), len(pairs) - sum(pairs)


def place_job(population: str, cards: int) -> tuple[int, ...]:
    """Slots for a job in a full cage, with as few split pairs as possible:
    one processor's cards first, the other's only when those run out."""
    slots = POPULATIONS[population].slots
    if not 0 <= cards <= len(slots):
        raise ValueError(f"{population}: {cards} cards, the cage takes {len(slots)}")
    return tuple(sorted(slots, key=lambda n: (processor_of(n), n))[:cards])


def dell_order(population: str, cards: int) -> tuple[int, ...]:
    """The slots Dell's install order fills when only ``cards`` are fitted."""
    if not 0 <= cards <= POPULATIONS[population].cards:
        raise ValueError(f"{population}: {cards} cards")
    if population == "sw":
        order = _SW_ORDER
    else:
        order = _DW_ORDER_TWO_OR_SIX if cards in (2, 6) else _DW_ORDER
    assert set(order[:cards]) <= set(GPU_SLOTS)
    return tuple(sorted(order[:cards]))
