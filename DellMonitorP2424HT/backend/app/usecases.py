"""Two buyers: one desk with one PC, and one that is shared. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("reception", "A reception desk with one PC", "Visitors sign in on a touch screen that hangs on a small desktop PC.",
         ["The PC has DisplayPort and flat USB sockets. The person who sets it up connects the picture, sees that it is perfect and closes the cupboard. The next morning nobody can sign in. The second cable was in the box all the time.",
          "With DisplayPort and USB both going to the same PC there is nothing left that could go wrong. There is one computer, so picture and finger always end at the same place. Tilted back, the screen is easy to sign on."],
         [item("wiring", "dp-usb", 1, "Both cables are in the box."), item("system", "windows", 1, "Nothing to install."), item("hub-use", "keyboard-there", 1, "There is only one computer."), item("posture", "laid-back", 1, "For signatures.")],
         [("Taps that arrive", "all"), ("Cables", "2")]),
    case("shared-desk", "A shared desk with a PC that stays", "A design office has a desk where a PC runs all day on HDMI and people come with laptops to be charged.",
         ["This is the fourth step of the story, every day. Somebody plugs in a laptop for power, tells the monitor to leave the PC on the screen, and touches a button. The PC feels nothing, and on the closed laptop something may have been clicked.",
          "This office should not buy the monitor for this desk without trying it first with two computers. The cheap cure is a rule: the PC keeps the USB-C port, and laptops bring their own charger. Then the monitor's best feature, one cable for a visitor's laptop, is gone from this desk.",
          "If visitors are to use the screen with a single cable as well, a monitor with two ports to computers and a switch between them is the better choice. And before planning a whole floor, the office should ask whether this model can still be had. In the United States Dell lists it as unavailable."],
         [item("wiring", "hdmi-usb", 1, "For the PC, with the USB cable always in place."), item("system", "windows", 1, "On the PC."), item("switching", "own-charger", 1, "The PC keeps the port."), item("switching", "other-monitor", 1, "If visitors are to use the screen."),
          item("hub-use", "keyboard-pc", 1, "So that they don't change sides."), item("posture", "upright", 1, "Mostly to look at.")],
         [("With a laptop on the port", "taps go astray"), ("With its own charger", "taps arrive"), ("Try before buying", "yes")]),
]
