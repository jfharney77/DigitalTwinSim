"""The builds the twin can show: which card sits in which slot, on which processor.

Plain data, pure. Slot numbers, riser names, processor assignments, slot
priority and maximum counts are from the R760xa Installation and Service
Manual, "Expansion card installation guidelines". Card and processor watts
are what ``watts_basis`` says they are.
"""

from __future__ import annotations

from typing import NamedTuple

#: Slot -> (riser, processor). Configuration 0-1 is the double-width one,
#: configuration 1 the single-width one.
DW_SLOTS: dict[int, tuple[str, int]] = {
    36: ("RF1A", 1), 38: ("RF1A", 1), 31: ("RF2A", 2), 33: ("RF2A", 2),
}
SW_SLOTS: dict[int, tuple[str, int]] = {
    35: ("RF1B", 1), 36: ("RF1B", 1), 37: ("RF1B", 1), 38: ("RF1B", 1),
    31: ("RF2B", 2), 32: ("RF2B", 2), 33: ("RF2B", 2), 34: ("RF2B", 2),
}
REAR_SLOTS: dict[int, tuple[str, int]] = {
    1: ("R1V", 1), 2: ("R1V", 1), 7: ("R4T", 2), 8: ("R4T", 2),
}

#: The order Dell says to fill slots in.
DW_PRIORITY = (31, 36, 33, 38)          # without GPU bridge
DW_BRIDGE_PRIORITY = (31, 33, 36, 38)   # with GPU bridge
SW_PRIORITY = (31, 35, 32, 36, 33, 37, 34, 38, 8, 2, 7, 1)

#: Maximum cards per configuration, as the manual's tables print them.
MAX_DW = 4
MAX_SW_A2 = 12


class Card(NamedTuple):
    id: str
    name: str
    watts: int
    watts_basis: str


DW350 = Card(
    "dw350", "350 W double-width card (H100 class)", 350,
    "estimate: the top of the front-GPU row in Dell's thermal matrix (<= 350 W); "
    "the manual's card table prints no wattage for NVIDIA cards",
)
A2 = Card(
    "a2", "NVIDIA A2 16 GB single-width card", 60,
    "estimate: a typical A2 board power; not read from a source for this twin",
)


class Fitted(NamedTuple):
    slot: int
    riser: str
    cpu: int
    card: Card
    front: bool   # in front of the processors, so they breathe its heat


class Supply(NamedTuple):
    id: str
    label: str
    rating_w: int   # per supply, at this input voltage


PSU_2800 = Supply("2800", "2 x 2800 W Titanium at 200-240 V", 2800)
PSU_2400_LOW = Supply("2400-lowline", "2 x 2400 W Platinum at 100-120 V", 1400)


class Build(NamedTuple):
    id: str
    label: str
    config: str          # "dw" | "sw"
    card: Card
    count: int
    bridge: bool
    cpu_tdp_w: int
    supply: Supply

    @property
    def slots(self) -> dict[int, tuple[str, int]]:
        """Every slot this configuration has, rear riser slots included."""
        front = DW_SLOTS if self.config == "dw" else SW_SLOTS
        return {**front, **REAR_SLOTS}

    @property
    def fitted(self) -> tuple[Fitted, ...]:
        if self.config == "dw":
            order = DW_BRIDGE_PRIORITY if self.bridge else DW_PRIORITY
        else:
            order = SW_PRIORITY
        slots = self.slots
        return tuple(
            Fitted(slot, slots[slot][0], slots[slot][1], self.card, slot not in REAR_SLOTS)
            for slot in order[: self.count]
        )


DEFAULT_BUILD = "dw4"

BUILDS: dict[str, Build] = {
    b.id: b
    for b in (
        Build("dw4", "Four double-width, no bridge", "dw", DW350, 4, False, 225, PSU_2800),
        Build("dw4-bridge", "Four double-width, bridged pairs", "dw", DW350, 4, True, 225, PSU_2800),
        Build("dw2", "Two double-width, no bridge", "dw", DW350, 2, False, 225, PSU_2800),
        Build("dw2-bridge", "Two double-width, bridged", "dw", DW350, 2, True, 225, PSU_2800),
        Build("dw4-lowline", "Four double-width on 120 V", "dw", DW350, 4, False, 225, PSU_2400_LOW),
        Build("sw12", "Twelve single-width A2", "sw", A2, 12, False, 225, PSU_2800),
    )
}


class Peers(NamedTuple):
    total: int          # unordered card pairs in an all-to-all
    cross_socket: int   # pairs whose two cards hang off different processors
    bridged: int        # pairs joined by a GPU bridge (both on one riser)


def peers(build: Build) -> Peers:
    """Count the pairs from the wiring. A bridge joins the two cards of one
    double-width riser, which are on one processor already, so it can never
    remove a cross-socket pair."""
    cards = build.fitted
    pairs = [(a, b) for i, a in enumerate(cards) for b in cards[i + 1:]]
    cross = sum(1 for a, b in pairs if a.cpu != b.cpu)
    bridged = (
        sum(1 for a, b in pairs if a.front and b.front and a.riser == b.riser)
        if build.bridge else 0
    )
    return Peers(len(pairs), cross, bridged)
