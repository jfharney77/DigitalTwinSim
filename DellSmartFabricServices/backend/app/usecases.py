"""One network where everything is known, and one that has grown for fifteen years. Illustrative."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("three-racks", "Three racks full of VxRail", "An insurer runs its programs on 24 servers of one kind, and nothing else hangs on these switches.",
         ["At 500 settings a rack this network needs 1,500. The switches make 1,485 of them. The administrator types 15 on the first day.",
          "After that a broken server is a matter for whoever carries the new one in. It is recognised at the cable, and nobody has to find someone who knows the network.",
          "Two things go on the calendar. The settings are saved after every change, and before VxRail is moved to version 8 somebody reads Dell's note, because the switches and VxRail may have to be uncoupled first."],
         [item("mode-choice", "smartfabric", 1, "Nothing here is unusual."), item("machines", "vxrail", 24, "All of them are recognised."), item("odd-ones", "do-without", 1, "There aren't any."),
          item("size", "more-racks", 1, "Three racks, and more switches to join them."), item("changes", "vcenter", 1, "The server team does it."), item("backup", "saved", 1, "After every change.")],
         [("Made by the switches", "1,485 of 1,500"), ("Typed on the first day", "15"), ("Typed for a new server", "nothing")]),
    case("grown-network", "A network that has grown for fifteen years", "A hospital has servers of four makes, a telephone system from 2009 and devices nobody dares to touch.",
         ["Of the 500 settings in this rack, perhaps 200 are there because some device needed it. In SmartFabric mode those couldn't be typed. One small switch wouldn't be enough either, because the odd devices are everywhere.",
          "This hospital should stay in ordinary mode. It costs days of typing and some mistakes, and it can do everything.",
          "When the new hall is built, with servers of one kind, that one can start in SmartFabric mode on switches of its own. The two networks then meet at one cable."],
         [item("mode-choice", "full-switch", 1, "Too many exceptions."), item("machines", "others", 30, "Four makes."), item("machines", "legacy", 12, "Telephones and measuring devices."),
          item("odd-ones", "mode-off", 1, "Never turned on here."), item("size", "one-rack", 1, "The rest later."), item("changes", "web-page", 1, "Only for the new hall."), item("backup", "saved", 1, "Every night.")],
         [("Settings that couldn't be made", "about 200 of 500"), ("Better choice", "ordinary mode"), ("New hall", "SmartFabric mode, by itself")]),
]
