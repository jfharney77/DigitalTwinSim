"""What there is to choose around a Dell Pro 14, seen from the day a port wears out."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("charging", "How it is charged", "The choice that decides how fast the ports wear.", "Either USB-C port charges, and so does the round socket", ["port-tb4", "port-usb", "power-socket"],
             option("usb-c-charger", "A 65 W charger with a USB-C plug", "The same plug as a dock.", "Every charge is one more plug in and out of a USB-C port."),
             option("barrel-charger", "A 65 W charger with a round plug", "Uses its own socket.", "Leaves the USB-C ports to the dock. The round socket is a spare part of its own too."),
             option("dock-charging", "Through a dock", "One cable for power, screens and network.", "The busiest life a port can have, at a shared desk.")),
    category("service", "Who comes when it breaks", "The module is a technician's part.", "The USB-C module is not on Dell's list of parts for owners", ["usb-module", "system-board"],
             option("mail-in", "Basic service, sent in", "Included for a year.", "The laptop is away while it is repaired."),
             option("onsite", "ProSupport with a visit", "A technician comes after a remote check.", "Dell's page says usually within one or two business days."),
             option("no-cover", "Out of warranty", "The owner pays for the part and the work.", "The part is small. The hours are those of a full teardown.")),
    category("processor", "Processors", "Soldered to the system board, so chosen once.", "Changing the processor means changing the board", ["system-board", "board-chips"],
             option("core-series", "Intel Core Series", "The cheaper boards.", "Dell has a removal page of its own for this board."),
             option("core-ultra", "Intel Core Ultra 200U", "The newer chips.", "The screw counts of this twin are for this board.")),
    category("memory-size", "Memory", "Clips and no screws.", "8 to 64 GB", ["memory"],
             option("one-module", "One module", "8, 16 or 32 GB.", "Leaves a place free on boards that have two."),
             option("two-modules", "Two modules", "Up to 64 GB.", "Two lift out in the same half minute.")),
    category("battery-size", "Battery", "Out in every deep repair.", "Taking it out resets the BIOS settings", ["battery"],
             option("wh45", "45 Wh", "The standard one.", "Also sold as a longer-lived version with three years of warranty."),
             option("wh55", "55 Wh", "About a fifth more.", "Its fastest charging needs a 90 W charger.")),
    category("display-type", "Screens", "14 inches, 1920 x 1200.", "The antenna wires run through it, so it comes off after the wireless card", ["hinges"],
             option("plain-screen", "Without touch", "300 or 400 nits.", "The lighter choice."),
             option("touch-screen", "With touch", "300 or 400 nits.", "Comes off by the same four hinge screws.")),
    category("reader", "Smart card reader", "An option on the silver case.", "Only with Core Ultra", ["palm-rest"],
             option("no-reader", "None", "The usual order.", "The removal order shown here."),
             option("with-reader", "Built in", "For offices that sign in with a card.", "Has its own removal page, which was not read for this twin.")),
]
