"""What the Precision 7875 Tower twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Lanes wired to each slot, from the top of the board down.
SLOTS = {"slot-1": 8, "slot-2": 16, "slot-3": 8, "slot-4": 8, "slot-5": 16, "slot-6": 4}
DRIVE_LANES = 4
DRIVES = 4
SLOT_LANES = sum(SLOTS.values())
ALL_LANES = SLOT_LANES + DRIVES * DRIVE_LANES
CPU_LANES = 128

#: Dell's 7000 series: cores, cache in MB, base clock in GHz, dollars above the first one (page of 2026-12-27).
PROCESSORS = {
    "7945WX": (12, 76, 4.7, 0),
    "7955WX": (16, 80, 4.5, 410),
    "7965WX": (24, 152, 4.2, 1590),
    "7975WX": (32, 160, 4.0, 3110),
    "7985WX": (64, 320, 3.2, 7180),
    "7995WX": (96, 480, 2.5, 10460),
}
SMALL, LARGE = "7945WX", "7995WX"
#: What the case takes: this many graphics cards of this many watts.
CARD_LIMITS = [(2, 300), (1, 500)]

_SLOTS = ("Owner's Manual, internal slots",
          "https://www.dell.com/support/manuals/en-us/precision-t7875-workstation/precision_7875_tower_om/internal-slots?guid=guid-97d4d247-eb0a-422e-8b30-106fe824f763&lang=en-us")
_BOARD = ("Owner's Manual, system board callouts",
          "https://www.dell.com/support/manuals/en-us/precision-t7875-workstation/precision_7875_tower_om/system-board-callouts?guid=guid-8c8bf2ff-d799-49db-855a-e1afc7a9f4c3&lang=en-us")
_CPU = ("Owner's Manual, processor",
        "https://www.dell.com/support/manuals/en-us/precision-t7875-workstation/precision_7875_tower_om/processor?guid=guid-fc16090c-53af-40bd-98c0-91a0c4539e77&lang=en-us")
_SHOP = ("Precision 7875 Tower, Dell shop", "https://www.dell.com/en-us/shop/desktop-computers/spd/precisiontower7875")
_SHEET = ("Precision 7875 spec sheet", "https://i.dell.com/sites/csdocuments/Merchandizing_Docs/en/precision-7875-spec-sheet.pdf")
_QRG = ("AMD, Ryzen Threadripper PRO 7000 series quick reference guide",
        "https://www.amd.com/content/dam/amd/en/documents/partner-hub/threadripper/ryzen-threadripper-pro-7000-series-qrg.pdf")
_GUIDE = ("AMD, Threadripper PRO 7000 solution guide",
          "https://www.amd.com/content/dam/amd/en/documents/processor-tech-docs/solution-briefs/threadripperpro7000-solutionguide-ss.pdf")
_TPU = ("TechPowerUp, Threadripper PRO 7945WX", "https://techpowerup.com/cpu-specs/threadripper-pro-7945wx.c3362")

FACTS = [
    from_dell("Six slots: two x16, one of them Gen5 and one Gen4, one Gen5 x8, two Gen4 x8, and one more Gen4 x8 with only four lanes behind it. Four M.2 drives, two inside and two in "
              "bays at the front. The page ties no slot to a processor.", *_SLOTS, "2026-12-30"),
    from_dell("The order of the slots on the board, and the numbers on the picture.", *_BOARD, "2026-12-30"),
    from_dell("Twelve processors in two generations, 12 to 96 cores, all rated 350 W. The 12-core 7945WX has 76 MB of cache and starts at 4.7 GHz; the 96-core 7995WX has 480 MB and starts at "
              "2.5 GHz.", *_CPU, "2026-12-30"),
    from_other("AMD gives 128 lanes and 8 memory channels for the 7995WX and for every other model it lists there, down to 24 cores.", *_QRG, "2026-12-30"),
    from_other("AMD gives 8 memory channels for the 12-core 7945WX too.", *_GUIDE, "2026-12-30"),
    from_other("128 lanes from the 12-core 7945WX itself. Its cores sit on two small chips.", *_TPU, "2026-12-30"),
    from_dell("$4,958 with the 7945WX. The 32-core 7975WX adds $3,110 and the 7995WX $10,460. The newer 9000 series adds $130 to $1,870 more for the same number of cores. A stored copy of the page from 2026-12-27.", *_SHOP, "2026-12-30"),
    from_dell("Two graphics cards of 300 W or one of 500 W. Power supplies of 1,000 and 1,350 W. Eight memory slots, up to 2 TB.", *_SHEET, "2026-12-30"),
    worked_out(f"Lanes Dell brings out: 16 + 16 + 8 + 8 + 8 + 4 for the slots and 4 x 4 for the drives, {ALL_LANES} in all, of the processor's {CPU_LANES}."),
    worked_out("At their starting clocks, 96 cores at 2.5 GHz do 240 units of work while 12 at 4.7 GHz do 56.4: 4.3 times as much, if a job keeps every core busy."),
    illustrative("The twin counts four lanes for each M.2 drive, and a Gen5 lane is twice as fast as a Gen4 one. A graphics card of 300 W is two slots thick, so the cards in slots 2 and 5 cover slots 3 and 6."),
    from_other("On an earlier Threadripper PRO the 16-core processor got no more memory speed than one with half the channels, most likely because it has only two chiplets. No measurement on this machine was found.",
               "AnandTech, AMD Threadripper Pro review", "https://www.anandtech.com/show/16805/amd-threadripper-pro-review-an-upgrade-over-regular-threadripper/11", "2026-12-31"),
    illustrative("Dell doesn't say whether slot 3, 4 or 6 is the one with four lanes. The twin draws it as slot 6. The total is the same either way."),
]

#: What was built differently from product_specs/DellPrecision7875Tower.md, and why.
CHANGES = [
    "The spec left open which of slots 3, 4 and 6 has four lanes. Dell's slot table doesn't name it and the board page calls all three x8, so the twin draws it as slot 6 and says so.",
    "Two wide graphics cards cover the slots beside them, so the 12 lanes left over can't take a card in that build. The spec counted them as free. The ledger row reads "
    "\"Not in use\" and the two slots read \"covered\".",
    "A sixth step was added on what the money for the 96-core does buy: cores, cache, and more of the memory's speed. The figure of 4.3 times is the twin's own, from Dell's clocks.",
    "How much memory speed the 12-core reaches was not found measured, so it is in words with no number.",
]
