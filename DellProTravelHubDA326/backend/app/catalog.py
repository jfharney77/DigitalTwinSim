"""What there is to choose around a DA326, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("charger", "Which charger to pack", "The choice this twin is about.", "The hub keeps at least 15 W and passes on 100 at most", ["charger", "controller"],
             option("dell-130", "Dell's 130 W", "Up to 100 W for the laptop.", "Dell's figure. The heaviest one to carry."),
             option("other-100", "100 W of another make", "Up to 85 W for the laptop.", "Dell's figure. Enough for most thin laptops."),
             option("small-65", "The laptop's own 65 W", "About 50 W for the laptop.", "Inferred. Fine straight into the laptop, short through the hub.")),
    category("path", "Where the charger goes", "Hub or laptop.", "One cable or two", ["direct", "charger-port"],
             option("through-hub", "Into the hub", "One cable for everything.", "The hub's share comes off."),
             option("straight-in", "Into the laptop", "Nothing is kept back.", "Takes a second USB-C socket on the laptop. The hub then lives on the laptop's battery.")),
    category("screens", "Screens", "HDMI and DisplayPort.", "One 6K, or two 4K", ["hdmi", "displayport"],
             option("one-screen", "One screen", "Up to 6K at 60 Hz.", "A projector or a monitor. It has its own plug and takes little from the hub."),
             option("two-screens", "Two screens", "4K each.", "The laptop has to be able to drive both.")),
    category("devices", "What else is plugged in", "All of it lives on the hub's share.", "The hub warns before an overload, says Dell", ["usb-a-slow", "usb-a-fast", "usb-c-data", "network"],
             option("light", "Mouse, keyboard, network", "Little power.", "Unplugging them brings the laptop nothing above Dell's figure."),
             option("disk", "A portable disk", "The hungriest of the usual things.", "The hub shifts power by use, so the laptop may get less while it runs.")),
    category("laptop", "The laptop's appetite", "On the label of its own charger.", "Full speed, slower, or not at all", ["laptop", "charging"],
             option("thin", "Thin, 65 W", "Full speed from about 60.", "Happy with a 100 W charger behind the hub."),
             option("strong", "Strong, 130 W and more", "Wants more than the hub can pass on.", "Give it its own charger, and leave the hub to the sockets.")),
    category("instead", "Hub or dock", "The other way to get sockets.", "Weight against watts", ["hub"],
             option("travel-hub", "This hub", "3.30 ounces, in a pocket.", "Lives on your charger."),
             option("plain-hub", "A hub without a charger's socket", "Cheaper.", "Always charge the laptop directly."),
             option("dock", "A dock with its own supply", "Its share doesn't come out of the laptop's.", "Stays on the desk. Has a brick of its own.")),
]
