"""What the SafeSupply Chain twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The delivery in this story: made-up numbers.
PALLETS = 10
BOXES_ON_A_PALLET = 50
PCS = PALLETS * BOXES_ON_A_PALLET
#: Pallets unpacked on the busy Friday before anybody thought of the seals.
UNPACKED_UNSEEN = 7

_SHEET = ("Dell SafeSupply Chain data sheet",
          "https://www.delltechnologies.com/asset/en-nz/solutions/business-solutions/technical-support/dell-safesupply-chain-datasheet.pdf")
_PAPER = ("Dell, Supply Chain Security", "https://www.delltechnologies.com/asset/en-ie/solutions/business-solutions/legal-pricing/dell-supply-chain-security.pdf")

FACTS = [
    from_dell("\"Dell tamper-evident tape added to seal the system box.\" \"Dell tamper-evident pallet seals added before shipping to final destination.\"", *_SHEET, "2026-12-30"),
    from_dell("The seals and the wiped drives are paid extras, ordered together with business PCs, and are offered in North America only.", *_SHEET, "2026-12-30"),
    from_dell("The sheet says nothing about numbers on these seals, and nothing about what to do when one is broken.", *_SHEET, "2026-12-30"),
    from_dell("Drives can be wiped before delivery by the American standard NIST SP 800-88. A drive that can't be wiped is destroyed.", *_SHEET, "2026-12-30"),
    from_dell("Beside the seals Dell offers a comparison of the parts in a PC with a list from the factory. Its cloud form is offered worldwide.", *_SHEET, "2026-12-30"),
    from_dell("On trucks loaded for one customer Dell describes a further seal: a numbered bolt on the doors, \"verified by the customer upon arrival\".", *_PAPER, "2026-12-30"),
    worked_out("10 pallets of 50 boxes are 500 PCs. With both seals a look takes 10 pallet seals, and 50 box tapes for each pallet that was opened. With box tape alone it takes all 500."),
    illustrative("The delivery of 10 pallets, the one that was opened, the seven unpacked unseen, and the way over a port and customs."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellSafeSupplyChain.md, and why.
CHANGES = [
    "In step 4 the spec says that customs had looked under the wrapping. A seal can't tell who it was, so the twin says that it may have been customs and that nobody will know.",
    "The pallet's own seal stays broken on the map after the boxes are found whole. Only the row in the ledger changes, from an open question to settled.",
    "The panel has a choice the spec did not have, box tape without pallet seals, because it shows what the outer seal is good for: 60 looks and not 500.",
    "Open: whether the pallet and box seals carry numbers. Dell's sheet doesn't say. Dell does describe numbered bolts on truck doors, which is a different seal.",
]
