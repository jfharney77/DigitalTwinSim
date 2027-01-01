"""What there is to choose when the monitor is plugged in, and who feels the finger then."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("wiring", "How a computer is connected", "The choice this twin is about.", "Touch needs the USB-C port in every case", ["hdmi", "displayport", "usb-c", "cable"],
             option("one-cable", "One USB-C cable", "Picture, touch and charging together.", "The computer's own USB-C socket has to be able to send a picture."),
             option("hdmi-usb", "HDMI and a USB cable", "For a computer without such a socket.", "Two cables, and both to the same computer. The HDMI cable isn't in the box."),
             option("dp-usb", "DisplayPort and a USB cable", "The same with an office PC.", "Both cables are in the box."),
             option("picture-only", "HDMI or DisplayPort alone", "A normal monitor.", "Nobody feels a tap.")),
    category("system", "System on the computer", "What listens at the far end.", "Android, iOS and iPadOS are not supported", ["pc", "right"],
             option("windows", "Windows 10 or 11", "Ten fingers.", "Nothing to install."),
             option("mac", "macOS", "Ten fingers.", "Needs an extra driver for more than one."),
             option("linux", "Linux", "Three fingers.", "Enough to tap and to scroll.")),
    category("charging", "A laptop on the USB-C port", "The monitor asks what it is for.", "Up to 90 W", ["usb-c", "right"],
             option("show-and-charge", "Show it and charge it", "You see what you touch.", "The simple way."),
             option("only-charge", "Only charge it", "The PC stays on the screen.", "By our reckoning your taps then go to the laptop. Dell's guide doesn't say.")),
    category("hub-use", "The monitor's own sockets", "USB and network.", "They work for the computer on the USB-C port and for no other", ["hub"],
             option("keyboard-there", "Keyboard and mouse in the monitor", "Tidy.", "They follow the finger to the other computer."),
             option("keyboard-pc", "Keyboard and mouse in the PC", "They stay with the PC.", "Better at a desk with two computers.")),
    category("posture", "How it stands", "The stand tilts back to 60 degrees.", "Low and flat is easier on the arm", ["glass"],
             option("upright", "Upright", "To look at.", "An arm held up gets tired within minutes."),
             option("laid-back", "Tilted far back", "To sign, draw and tap.", "Takes more room on the desk.")),
    category("switching", "Two computers at one desk", "The monitor has no switch for this in its guide.", "Its one way out can only lead to one computer", ["usb-c", "pc", "right"],
             option("move-cable", "Move the USB-C cable", "Costs nothing.", "Somebody has to remember it every time."),
             option("own-charger", "Charge the laptop from its own charger", "The PC keeps the USB-C port.", "The simplest cure for the fourth step."),
             option("other-monitor", "A monitor with a built-in switch", "Moves picture and USB together.", "Check that it moves touch as well.")),
]
