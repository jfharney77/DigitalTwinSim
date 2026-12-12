"""The PCIe lane ledger of the 24-drive build, and the gap nobody has closed.

Pure. The twin counts what is asked for against what Dell's guide offers and
**does not decide how the difference is made up**: it records the readings and
draws no topology (``TOPOLOGY_DECIDED`` is False until a Dell block diagram or
AMD's two-socket lane figure has been read and cited).
"""

from __future__ import annotations

from dataclasses import dataclass

DRIVES = 24
LANES_PER_DRIVE = 4
X16_SLOTS = 5            # Dell's product page: "up to five" (it lists six)
LANES_PER_SLOT = 16
GUIDE_LANES = 128        # technical guide: "Up to 128 lanes of High Speed I/O"

#: StorageReview's account of its review unit, read through a summariser. A
#: reviewer's statement, not Dell's or AMD's.
REVIEW_TOTAL_LANES = 160
REVIEW_SLOTS = 4

TOPOLOGY_DECIDED = False


@dataclass(frozen=True)
class LaneLedger:
    drive_lanes: int
    slot_lanes: int
    asked: int
    offered: int
    short: int


def ledger(drives: int = DRIVES, slots: int = X16_SLOTS, offered: int = GUIDE_LANES) -> LaneLedger:
    drive_lanes = drives * LANES_PER_DRIVE
    slot_lanes = slots * LANES_PER_SLOT
    asked = drive_lanes + slot_lanes
    return LaneLedger(drive_lanes, slot_lanes, asked, offered, max(0, asked - offered))


#: (id, statement). None of them is adopted.
READINGS: tuple[tuple[str, str], ...] = (
    ("switches", "PCIe switches on the drive backplane share fewer processor lanes among the drives. StorageReview says its unit has no switch."),
    ("shared", "Not every slot and drive has lanes at once: some slots are shared with drives or left out of a 24-drive build."),
    ("per-socket", "The guide's 128 lanes mean per processor, with fewer links between the two processors."),
    ("review", "StorageReview's account: 160 lanes, 96 to the drives and 64 to four rear slots, one inter-processor link from each processor given up for them. It does not cover the fifth slot Dell's product page offers."),
)
