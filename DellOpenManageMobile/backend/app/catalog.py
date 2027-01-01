"""What there is to choose around a phone at the server, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("panel", "The front panel", "Chosen with the server.", "Dell sells the radio with many servers, not with all", ["radio", "button"],
             option("with-radio", "With Quick Sync 2", "Radio, button and lamp.", "An extra on the order. On the R770 the plain panel is the default."),
             option("without-radio", "Without", "A plain panel.", "Cheaper, and the trolley is the only way without a network.")),
    category("allowed", "What a phone may do", "The owner's setting for the radio.", "Set once on each server or by a profile", ["setting"],
             option("read-write", "Read and write", "Everything the signed-in user may do.", "Needed to give a new server its address."),
             option("read-only", "Read only", "Health, parts and the log.", "Enough for a look in the night. It can't set an address."),
             option("disabled", "Nothing", "The button does nothing.", "For halls that allow no phones. Then don't pay for the radio.")),
    category("reading", "Reading without a password", "A second setting.", "Changes always need the server's password", ["setting", "phone"],
             option("ask-to-read", "Ask before reading too", "A password for everything.", "Nobody can press the button and read the log."),
             option("free-to-read", "Read without a password", "Press the button and look.", "Quick, and open to every visitor who is let into the hall.")),
    category("sleep", "Falling asleep", "How long the radio stays awake unused.", "2 to 60 minutes, or until somebody presses the button again", ["button", "reach"],
             option("short-sleep", "After a few minutes", "The safer choice.", "Press again if the walk took longer."),
             option("no-sleep", "Never by itself", "The timer is switched off.", "Whoever forgets it leaves a radio awake.")),
    category("first-day", "The first address", "Four ways for a new server.", "One of them has to happen before the desk can help", ["rack", "phone", "trolley", "network-box"],
             option("by-phone", "Phone at the server", "Press, sign in, type.", "One visit to each server, and no cable."),
             option("by-trolley", "Screen and keyboard", "Plug in, type, unplug.", "Always works. Slow over twenty servers."),
             option("by-network", "The network hands it out", "Nobody goes there.", "Needs a management network that is ready before the servers are.")),
    category("daily", "Every other day", "The same app has a second way.", "Over the network the radio plays no part", ["desk", "network-box"],
             option("app-remote", "The app over the network", "Servers and alerts on the phone.", "Needs a way into the management network, for example a VPN."),
             option("browser", "A browser at a desk", "The usual way.", "Works for as long as the network does.")),
]
