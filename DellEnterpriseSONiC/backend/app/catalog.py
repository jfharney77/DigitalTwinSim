"""What there is to decide when running SONiC, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("repair", "How a fault is mended", "The choice this twin is about.", "Dell's own list of what may be restarted in service was not found; ask for it", ["bgp", "pmon", "swss", "syncd", "database", "table"],
             option("one-part", "Restart or replace one part", "Seven of the ten, while the traffic runs.", "While the part for routes is away, the chip follows an old map."),
             option("chip-part", "Restart swss, syncd or the database", "Mends what the other way can't reach.", "The packets stop until the table is written."),
             option("whole-switch", "Restart the whole switch", "Everything is fresh afterwards.", "The packets stop, for seconds or for minutes.")),
    category("restart", "How the whole switch restarts", "Three ways.", "Dell's edition checks the versions before it allows the quicker two", ["software", "hardware"],
             option("cold", "Cold", "Everything from the beginning.", "Minutes without traffic."),
             option("fast", "Fast", "The chip is set up anew, quickly.", "About 25 to 30 seconds without traffic."),
             option("warm", "Warm", "The chip keeps its table.", "No gap, if both versions allow it and the bundles use the slow timer.")),
    category("neighbours", "Agreement with the neighbours", "What they do while the part for routes is away.", "Both sides have to be set up for it", ["bgp", "packets-out"],
             option("wait", "They wait", "They keep this switch's routes for a set time.", "If the switch is really dead, they notice later."),
             option("no-wait", "They don't", "They look for another way at once.", "A short restart then moves the traffic twice.")),
    category("bundle", "Dell's bundle", "The software is sold in three.", "Which functions are in which is on Dell's spec sheet", ["software", "mgmt-framework"],
             option("enterprise", "Enterprise", "For a company's own halls.", "Support comes from Dell."),
             option("cloud", "Cloud", "For large halls run by programs.", "Compare the list of functions before you choose."),
             option("edge", "Edge", "For smaller switches outside the halls.", "Look up whether your model is on the list.")),
    category("edition", "Whose SONiC", "The project is open to everybody.", "The container rules here come from the public project", ["software"],
             option("dell-edition", "Dell's edition", "Tested on Dell's switches, with support and a management part.", "You pay for it and follow Dell's versions."),
             option("community", "The public one", "Free.", "You test it yourself, and nobody answers the telephone.")),
    category("second-way", "A second way for the packets", "What helps when a table is empty.", "Needs a second switch", ["packets-in", "packets-out"],
             option("two-switches", "Two switches for each server", "One can stop at any time.", "Then the whole switch can be restarted in daytime too."),
             option("single", "One switch", "Half the price.", "Every stop is felt.")),
]
