"""What there is to choose around a Pro Rugged 10, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("module", "What goes in the bay", "The choice this twin is about.", "One module in a tablet, chosen when ordering", ["bay", "module-scanner", "module-blank", "module-headset", "module-usb", "module-network"],
             option("scanner", "Barcode scanner", "Reads codes on boxes and shelves.", "For a warehouse or a delivery round. It leaves network cables to an adapter and dry weather."),
             option("network", "Network socket", "1 gigabit, for a cable.", "For technicians at cabinets and machines. No page read says how tight it is with a cable in it."),
             option("headset", "Headset socket", "For a headset with a wire.", "A Bluetooth headset does the same without the bay, if the workplace allows radio."),
             option("usb", "USB socket", "One more USB-A.", "For a stick or a tool with its own cable."),
             option("blank", "Blank plate", "Nothing.", "Saves the price of a module. Think first about whether that will still be right in two years.")),
    category("covers", "The covers at the side", "What keeps water out of the other sockets.", "Tight only when they have clicked shut", ["sockets", "weather"],
             option("dry-use", "Open, with an adapter", "Does almost anything.", "Only in the dry. Dell warns against bending a cover further than 180 degrees."),
             option("wet-use", "Shut", "The tablet is sealed.", "The side sockets are out of use.")),
    category("around", "Ways round the bay", "Devices that need no socket.", "They need charging and a radio link", ["week"],
             option("bt-scanner", "A separate scanner over Bluetooth", "Leaves the bay free for the network socket.", "One more thing to carry, charge and lose. Often the cheapest answer."),
             option("camera", "The camera at the back", "11 megapixels, with a scanning app.", "Fine for a few codes. The twin doesn't count it for sixty."),
             option("second-tablet", "A second tablet", "Another bay.", "From $3,134.09 and another kilogram.")),
    category("size", "Size", "The two sisters.", "Only the larger one has a second bay", ["tablet", "screen"],
             option("ten-inch", "Pro Rugged 10", "One bay, from 1.04 kg.", "The one to hold in one hand."),
             option("twelve-inch", "Pro Rugged 12", "A second bay at the side.", "That bay takes an HDMI socket and nothing else, so it doesn't help this week's work. From $3,561.19.")),
    category("energy", "Batteries", "Two in the tablet.", "Changed one at a time", ["battery-1", "battery-2"],
             option("two-batteries", "The pair it comes with", "36 Wh together.", "Enough for a shift only if the screen isn't at full brightness all day."),
             option("spares", "Spare batteries", "Swapped while it runs.", "The usual way through a long day.")),
    category("carry", "Holding it", "How it is carried and parked.", "A dock brings its own sockets", ["tablet"],
             option("vehicle-dock", "Vehicle dock", "Holds and charges it in a van.", "Cables can stay plugged into a dock indoors, which takes some of the load off the side sockets."),
             option("keyboard", "Keyboard", "Dell's own is sealed to IP66 as well.", "It adds weight and no further bay.")),
]
