"""What there is to choose around the Integrated Rack Controller, and what each choice does in the first two minutes of a leak."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("clock-setting", "What the clock is set to", "The choice this twin is about.", "0 to 300 seconds", ["clock"],
             option("clock-0", "0 seconds", "A dry floor.", "Every server stops in the middle of its work. Right when nobody would use the time."),
             option("clock-as-needed", "As long as the slowest server needs", "A clean stop.", "Measure it on a quiet day and add a little."),
             option("clock-300", "300 seconds", "The longest there is.", "Costs nothing while the console works. When it doesn't, 2.5 liters at this story's leak.")),
    category("console-link", "Who uses the time", "The clock only helps if somebody does something with it.", "Both signals need Dell's programming interface", ["console"],
             option("scripted", "A program that shuts the servers down", "Reports when all are off.", "It can also start the count again. Dell's page names no limit to that, so build one in."),
             option("no-console", "Nobody", "Then set the clock to 0.", "Any other time only lets it drip.")),
    category("orders", "What the controller does itself", "From version 1.1 on it can switch servers off.", "Servers have to be added to it and allowed to be controlled", ["controller", "servers"],
             option("valves-only", "Close the valves", "The default on the guide's page about policies.", "What this page shows."),
             option("force-off", "Close them and force the servers off", "The default on the guide's page about shutdowns, for servers it manages.", "Protects them from heat. The work in progress is lost all the same."),
             option("graceful", "Close them and ask the servers to shut down", "Gentler.", "Dell's page doesn't say which comes first, the valves or the servers.")),
    category("sensors", "What feels the leak", "Under the servers or inside them.", "Wet or dry, and no amount", ["rope"],
             option("rope-sensor", "Rope in the rack", "Connected straight to the controller.", "Finds what runs down to it."),
             option("in-server", "Sensors inside each server", "Reported over the network, from version 1.1 on.", "Finds the leak earlier and names the server.")),
    category("cooling", "Where the cooling unit is", "Decides whether there is a valve to close.", "Chosen with the rack", ["valves", "pipes"],
             option("in-row", "In the row, for several racks", "The controller closes the valves and sends the orders.", "What this page shows."),
             option("in-rack", "Inside the rack", "It only sends the orders to the servers.", "Then most of this page doesn't apply.")),
    category("wet-floor", "Being ready for the water", "Whoever sets the clock above 0 has decided to get wet.", "Liters are the time multiplied by the leak", ["rope", "tray"],
             option("tray-drain", "Trays and a drain under the rack", "For a liter or two.", "Check that the water can't reach the next rack."),
             option("person", "Somebody who comes and looks", "In every case.", "The valves are closed, and the rack stays dark until the joint is mended.")),
]
