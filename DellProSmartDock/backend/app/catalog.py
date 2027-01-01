"""What there is to choose around a smart dock, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("dock-kind", "Kind of dock", "The choice this twin is about.", "Only a smart dock can be updated with no laptop there", ["dock", "radio", "remote-manager"],
             option("smart-sd25", "Smart dock, USB-C (SD25)", "Has its own Wi-Fi and management chip.", "$299.99 on Dell's page of 2026-12-16."),
             option("smart-thunderbolt", "Smart dock, Thunderbolt", "The same management on a faster cable (SD25TB4, SD25TB5).", "For laptops with Thunderbolt and many pixels to drive."),
             option("wired-dock", "Wired dock", "No radio. Updated through a laptop.", "For places that do not allow devices with Wi-Fi.")),
    category("enrolment", "How a dock is introduced", "Needed once for each smart dock.", "The Wi-Fi settings must be in the console first", ["laptop", "lan-socket", "ethernet"],
             option("by-pc", "Through a registered PC", "The laptop runs two Dell programs and the dock is cabled to it.", "Happens by itself where people dock."),
             option("by-lan", "Through a network cable", "The network's DHCP or DNS tells the dock where to register.", "No laptop, but somebody sets up the network and plugs in each dock."),
             option("not-enrolled", "Not at all", "The dock works as a dock.", "The console never sees it.")),
    category("schedule", "When updates run", "A rule set in the console.", "The dock must be powered and in reach of Wi-Fi", ["console", "status-light"],
             option("at-night", "On a schedule", "For example Sunday at 02:00.", "Nobody is working at the desk."),
             option("at-check-in", "When a dock checks in", "Sooner, and at any hour.", "Someone may be using the dock.")),
    category("network-safety", "Letting docks onto the network", "900 docks are 900 devices.", "Three outbound paths through the firewall", ["wifi", "firewall"],
             option("own-network", "A Wi-Fi network for devices only", "Docks are kept apart from people's laptops.", "One more network to run."),
             option("same-network", "The staff Wi-Fi", "Nothing new to set up.", "A dock that is broken into would sit beside the laptops.")),
    category("laptop-power", "Power for the laptop", "What the one cable gives.", "180 W adapter in all", ["power-chip", "laptop-cable", "power-in"],
             option("dell-laptop", "A Dell laptop", "Up to 130 W.", "Enough for most office machines."),
             option("other-laptop", "Another maker's laptop", "Up to 96 W.", "A large workstation may charge slowly.")),
    category("desk", "What hangs on the dock", "Up to four displays.", "All of it shares one USB-C cable", ["hdmi", "displayport", "usb-c", "usb-a", "screens"],
             option("two-screens", "Two screens and a keyboard", "The common desk.", "Well inside what the cable carries."),
             option("four-screens", "Four screens", "The most the dock allows.", "What each can show depends on the laptop.")),
]
