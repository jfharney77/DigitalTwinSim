"""What the PowerScale F210 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The story's boxes, in TB. Illustrative, close to Dell's largest 61 TB.
NODE_TB = 60
PLACES = 8
#: Dell's smallest cluster.
FEWEST = 3
#: At the usual level two pieces in every set are protection, and a set grows by two pieces a box until it is 16 + 2 wide.
PROTECTION_PIECES = 2
WIDEST_SET = 18
#: The level that stands two whole boxes failing has no entry in Dell's table below five boxes.
FEWEST_FOR_TWO = 5

#: Dell's table of 2026-12-30: share of the raw room that protection takes, in percent, by number of boxes.
TABLE_ONE = {3: 33, 4: 25, 5: 20, 6: 17, 7: 14, 8: 12.5, 9: 11, 10: 11}
TABLE_TWO = {5: 40, 6: 33, 7: 29, 8: 25, 9: 22, 10: 20}

_READ = "2026-12-30"
_SHOP = ("PowerScale F210, US product page", "https://www.dell.com/en-us/shop/ipovw/powerscale-f210")
_SHEET = ("PowerScale all-flash nodes, spec sheet H15963", "https://www.delltechnologies.com/asset/tr-tr/products/storage/technical-support/h15963-ss-powerscale-all-flash-nodes.pdf")
_TABLE = ("Dell Info Hub, OneFS Protection Overhead", "https://www.dell.com/en-us/infohub/articles/unstructured-data-quick-tips-onefs-protection-overhead")
_BEST = ("Dell Info Hub, PowerScale OneFS Best Practices", "https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-best-practices")
_TINY = ("Dell Info Hub, OneFS Small File Storage Efficiency for Archive", "https://www.dell.com/en-us/infohub/articles/powerscale-onefs-small-file-storage-efficiency-for-archive-1")

FACTS = [
    from_dell("One rack unit high, four NVMe drives, 7.7 to 61 TB raw in each box, and 3 to 252 boxes in a cluster.", *_SHOP, _READ),
    from_dell("At most 286 watts for each box at 25 °C.", *_SHEET, _READ),
    from_dell("Dell's table for the level \"+2d:1n\", which stands two drives or one box failing: protection takes 33% with 3 boxes, 25% with 4, 20% with 5, 17% with 6, 14% with 7, 12.5% with 8, "
              "and 11% with 9, 10 or 12.", *_TABLE, _READ),
    from_dell("For the level \"+2n\", which stands two boxes failing: 40% with 5 boxes, 25% with 8, 20% with 10. The table has no entry for 3 or 4 boxes.", *_TABLE, _READ),
    from_dell("Dell calls the percentages \"a very rough guide\". They \"will vary across different datasets, depending on quantities of small files\".", *_TABLE, _READ),
    from_dell("The best level depends on the boxes, and the system marks the one it advises as \"Suggested\". The article advises \"+2d:1n\" for Dell's boxes built in a chassis and calls levels of this "
              "kind a good fit for dense flash boxes. It doesn't name the F210.", *_BEST, _READ),
    from_dell("Small clusters of 3 to 7 boxes should keep 15 to 20% of their room free, so that a lost box can be made good.", *_BEST, "2026-12-19"),
    worked_out("Three boxes of 60 TB are 180, and a third is 60. Four are 240, and a quarter is 60. Eight are 480, and an eighth is 60. So up to nine boxes the set-aside is always one box's "
               "worth. From the tenth on it grows again, because the sets stop getting wider."),
    from_dell("Files smaller than 128 KB are kept as whole copies and not cut into pieces. In Dell's example a file of 24 KB takes 72 KB with its copies. So millions of small files take far more than the table says.", *_TINY, "2026-12-31"),
    illustrative("60 TB in each box, the rack with eight places, the days, and the two buyers. Dell's promise of a data reduction of 2 to 1 is left out."),
]

#: What was built differently from product_specs/DellPowerScaleF210.md, and why.
CHANGES = [
    "A step was added in which one of the three boxes fails, so that the reader sees what the set-aside is for before a fourth box arrives.",
    "The spec asked where the rule ends. Dell's table answers it: at nine boxes protection takes 11%, and it stays at 11% for ten and twelve. The \"try it yourself\" panel goes to ten boxes.",
    "The spec sheet is cited from another of Dell's country pages, because the address in the spec no longer opens.",
    "Which level Dell suggests for the F210 today is still open. The twin says so in its facts.",
    "The colored band is drawn at one end of every box. On the real drives the pieces are spread out, and the twin says so.",
]
