"""What the SN5600D twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

SWITCHES = 4
#: Typical watts of one switch with copper cables; the same for the SN5600 and the SN5600D.
SWITCH_W = 940
NEED_W = SWITCHES * SWITCH_W
OWN_SUPPLIES = 2
#: Kilograms.
SN5600_KG, SN5600D_KG = 23.5, 18.5
#: Dell's 33 kW shelf: six supplies.
SHELF_SUPPLIES, SHELF_SUPPLY_W = 6, 5500
#: What everything else on the bar draws in the story.
REST_W = 18_000

_INTRO = ("NVIDIA SN5000 hardware manual, Introduction", "https://networking-docs.nvidia.com/sn5000hw/introduction")
_SPEC = ("NVIDIA SN5000 hardware manual, Specifications", "https://networking-docs.nvidia.com/sn5000hw/specifications")
_FRU = ("NVIDIA SN5000 hardware manual, FRU Replacements", "https://networking-docs.nvidia.com/sn5000hw/fru-replacements")
_TRAY = ("NVIDIA SN5000 hardware manual, SN5600D OCP 21-inch Adapter Tray",
         "https://networking-docs.nvidia.com/sn5000hw/sn5600d-ocp-21-adapter-tray-installation-instructions")
_SHEET = ("Dell PowerSwitch SN5610 spec sheet, at a reseller", "https://cdn.blueally.com/netsolutionworks/datasheets/powerswitch-sn5610-spec-sheet.pdf")
_RACK = ("Dell PowerEdge XE9712 technical guide",
         "https://www.delltechnologies.com/asset/en-au/products/servers/technical-support/poweredge-xe9712-technical-guide.pdf")
_DGX = ("NVIDIA DGX GB200 user guide, Hardware", "https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html")
_SHOP = ("Dell shop, PowerSwitch SN5600D", "https://www.dell.com/en-us/shop/ipovw/powerswitch-sn5600d")

FACTS = [
    from_other("In NVIDIA's table the SN5600 has two power supplies and the SN5600D has none: it \"is powered by a DC busbar assembly\". Both have four fans, 64 cages of "
               "800 Gb/s and 51.2 Tb/s.", *_INTRO, "2026-12-30"),
    from_other("940 W typical with copper cables for both. The SN5600D takes 48 volts, from 40 to 60, and weighs 18.5 kg against 23.5 kg. The SN5600 takes 220 to 240 V from "
               "the wall. The SN5610 weighs 26.9 kg and draws 900 W with copper cables and 2,080 W with 64 optical modules.", *_SPEC, "2026-12-30"),
    from_other("The chapter on changing power supplies \"does not apply to the SN5600D system which is powered by a DC busbar\". On the others \"either unit may be extracted "
               "without bringing down the system\". The SN5600D runs with one of its four fans out.", *_FRU, "2026-12-30"),
    from_other("It fits a 19-inch rack of NVIDIA's MGX kind, and a 21-inch open rack with an adapter tray. The last step is to see that \"the busbar connection is fully plugged\".",
               *_TRAY, "2026-12-30"),
    from_dell("Dell's 33 kW power shelf holds six supplies of 5,500 W that feed the bar of the rack. The guide says nothing about spares.", *_RACK, "2026-12-30"),
    from_other("A rack full of GPUs has more than one shelf: NVIDIA's own has eight, each with six supplies of 5.5 kW, on one bar structure.", *_DGX, "2026-12-30"),
    from_other("The SN5610 has four supplies, of which two may fail. For the SN5600D Dell's data sheet gives \"2 (1+1 redundant)\" supplies and a bar input of 40 to 60 volts in the same column. It also gives the 160 MB buffer. "
               "On the supplies this twin follows NVIDIA, who says the same in two places.", *_SHEET, "2026-12-30"),
    from_dell("Sold through Dell's sales desk, with no price shown.", *_SHOP, "2026-12-30"),
    worked_out("Four switches at 940 W need 3,760 W. With 18,000 W for the rest of the rack the bar carries 21,760 W, which is four supplies of 5,500 W. Six in the shelf leave two to spare."),
    illustrative("Four switches in one rack, 18,000 W for everything else on the bar, one shelf, and which parts fail. A shelf asked for more than it can give is taken to shut "
                 "down, and the bar with it."),
    illustrative("The two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellPowerSwitchSN5600D.md, and why.
CHANGES = [
    "The spec left open whether this model has supplies, because Dell's data sheet and NVIDIA's manual disagree. A second chapter of NVIDIA's manual, on changing parts, says again that it "
    "has none, so the twin follows NVIDIA and shows Dell's line beside it. Dell should still be asked before an order.",
    "The spec's shelf had no real number of supplies. Dell's guide to the XE9712 rack describes one with six of 5,500 W, so the twin uses that. That the SN5600D is sold for that very rack is not "
    "stated in the guide.",
    "Whether two bars can feed one switch was not found. NVIDIA's table of sizes speaks of one \"busbar plug\", so the twin draws one bar and says so.",
    "No picture is compared: the only ones of the rear are NVIDIA's, and the pages here show Dell's pictures only.",
]
