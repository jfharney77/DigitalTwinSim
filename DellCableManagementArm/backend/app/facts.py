"""What the cable management arm twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Dell's depths for the sliding rails of an R760, in millimeters.
DEPTH_WITH_ARM = 895
DEPTH_WITHOUT = 766
ARM_DEPTH = DEPTH_WITH_ARM - DEPTH_WITHOUT
#: The cables of each server in this story: two for power, one for management, seven for the network.
CABLES = 10
POWER_CORDS = 2
#: What has to come off an arm mounted on the right before the outer supply is free: tray, two halves of the arm, one bracket.
PIECES_RIGHT = 4
#: On the left it is the tray, once the arm has been swung aside.
PIECES_LEFT = 1

_ARM = ("Dell, 2U Cable Management Arm 770-BDSK", "https://www.dell.com/en-us/shop/p/APD/770-BDSK/")
_RAILS = ("Dell, 2U B21 Sliding Rails 770-BFGM", "https://www.dell.com/en-us/shop/p/APD/770-BFGM/")
_PAPER = ("Dell, R730 and R730xd Cabling White Paper", "https://i.dell.com/sites/doccontent/shared-content/data-sheets/Documents/R730_R730xd_Cabling_White_Paper.pdf")
_MATRIX = ("Dell, Rail Sizing and Rack Compatibility Matrix",
           "https://www.delltechnologies.com/asset/en-us/services/services-for-isg-products/announcements-communications/dell-technologies-enterprise-systems-rail-sizing-and-rack-compatibility-matrix.pdf")
_FAN = ("Dell, How to Replace Fan for PowerEdge R740", "https://www.dell.com/support/contents/en-us/videos/videoplayer/how-to-replace-fan-for-poweredge-r740/6079783018001")
_FANS = ("Dell, PowerEdge: How to Remove and Install Cooling Fans", "https://www.dell.com/support/kbdoc/en-us/000234366/poweredge-how-to-remove-and-install-cooling-fans-and-assembly")
_OLD = ("Dell PowerEdge R720xd Owner's Manual, page 56, at ManualsLib", "https://www.manualslib.com/manual/391354/Dell-Pe-R720xd.html?page=56")
_R760 = ("Dell PowerEdge R760 Installation and Service Manual, page 291, at ManualOwl", "https://www.manualowl.com/m/Dell/PowerEdge-R760/Manual/696980?page=291")
_LAYOUT = ("Dell, Direct from Development, New PSU Layout", "https://dl.dell.com/manuals/common/Direct_from_Development_-_New_PSU_Layout.pdf")

FACTS = [
    from_dell("With the arm you can \"extend the system from the rack for service without powering down or disconnecting the cables\". Without it the server \"must be powered down and all cables "
              "disconnected\" first. The paper is for the R730, a server of 2014.", *_PAPER, "2026-12-30"),
    from_dell("On a right-hand arm the outer supply is free only after the tray, both halves of the arm and a bracket are off. Dell recommends the side away from the supplies. Too much slack in the arm can "
              "jam and damage cables.", *_PAPER, "2026-12-30"),
    from_dell("The rails of an R760 are 766 mm deep without the arm and 895 mm with it. The arm can block power strips at the back, and in some racks it has to come off before the rear door will close.",
              *_MATRIX, "2026-12-30"),
    from_dell("Sliding rails let a server come all the way out of the rack. Fixed rails usually don't, and no arm fits them.", *_MATRIX, "2026-12-30"),
    from_dell("The arm costs $61.34 as a kit and is listed for the R750, R760, R770 and others.", *_ARM, "2026-12-30"),
    from_dell("The sliding rails cost $119. The arm goes on the left or the right without tools.", *_RAILS, "2026-12-30"),
    from_dell("On an R740 the fans can be changed while the server is on, one at a time.", *_FAN, "2026-12-30"),
    from_dell("Dell's general steps for changing a PowerEdge fan begin with the power cable off, so ask the guide for your own server.", *_FANS, "2026-12-30"),
    from_other("An older Dell manual allows five minutes with the lid off while the server runs.", *_OLD, "2026-12-30"),
    from_other("The R760's own manual says to unlatch the arm and lift it away if it is in the way of a power supply.", *_R760, "2026-12-30"),
    from_dell("With the 15th generation of PowerEdge servers Dell moved the two supplies apart, \"one on each side of the chassis\". Before that both were on one side.", *_LAYOUT, "2026-12-31"),
    worked_out("With a supply on each side, one of them is behind the arm on whichever side it hangs."),
    worked_out("895 less 766 is 129 mm of arm behind the server. Ten cables off and on again are 20 moves of the hand."),
    illustrative("Two servers with ten cables each: two for power, one for management, seven for the network. The two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellCableManagementArm.md, and why.
CHANGES = [
    "The question on the tour is now how many cables come off server A, because it stands right before the beat that answers it. The spec's question about the power supply became the beat after that.",
    "The spec says that an R760's fans can be changed while it runs. Dell's steps for the R760 and its general steps start by switching off; its page for the R740 allows it running. So the story "
    "names no model, the text says so, and the panel has both ways.",
    "The arm's price, open in the spec, was found: $61.34 in Dell's shop.",
    "Two servers stand side by side on the map, each with a place in the rack and a place in front of it, because the blocks can't slide.",
    "Open: how many cables fit into the arm, and whether it holds back warm air. No Dell page read says either.",
]
