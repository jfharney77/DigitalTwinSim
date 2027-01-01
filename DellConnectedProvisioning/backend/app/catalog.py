"""What there is to choose around a laptop that is loaded before it ships."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("loading", "Where the programs are loaded", "The choice this twin is about.", "Has to be made with the order", ["bench", "table"],
             option("in-factory", "In Dell's factory", "Connected Provisioning.", "Only the personal part is left for the first morning."),
             option("at-home", "At the employee's table", "The laptop fetches everything itself.", "Costs the employee time and costs the company nothing extra."),
             option("fixed-image", "One finished copy for all", "Dell loads a complete image instead.", "Quick to load, and out of date sooner. Somebody has to keep it up.")),
    category("manager", "The company's management service", "It decides what goes onto which PC.", "Dell loads what this service tells the laptop", ["factory-line", "home-line"],
             option("intune", "Microsoft Intune with Autopilot", "The six months come from here.", "An expired laptop needs its old record deleted first."),
             option("other-manager", "Another service", "Dell works with more than one.", "Ask its maker how long a prepared laptop may wait.")),
    category("common", "What everybody gets", "Loaded in the factory.", "Meant for the device and not for a person", ["drive"],
             option("full-set", "All common programs", "6.5 GB in this story.", "The more is common, the shorter the first morning."),
             option("small-set", "Only the first few", "The laptop is ready sooner in the factory.", "The rest comes over the home line, while people already work.")),
    category("personal", "What one person gets", "Comes at the first sign-in.", "Can't be loaded before the person is known", ["table", "home-line"],
             option("light-personal", "Settings and one or two programs", "Half a gigabyte in this story.", "A minute or two on an ordinary line."),
             option("heavy-personal", "Large programs for a few people", "Drawing or film programs, for example.", "Give those people a group of their own, so that the factory can load it.")),
    category("waiting", "Time on the shelf", "The clock starts when the box is closed.", "Six months, says Microsoft", ["shelf", "calendar"],
             option("straight-home", "Sent straight to the person", "A week or two.", "The way the service pays."),
             option("small-stock", "A few spares, oldest first", "Write the date on the box.", "Use them up before the sixth month."),
             option("big-stock", "A cupboard full, just in case", "Nobody looks at the dates.", "Order these without the service.")),
    category("check", "Knowing what is too old", "The box doesn't show it.", "Dell's pages don't mention a limit", ["shelf", "calendar"],
             option("date-label", "A date on each box", "Costs a pen.", "Written on the day of delivery, with the sealing date from the order."),
             option("portal", "Dell's order portal", "TechDirect shows each order and its state.", "Somebody has to look."),
             option("no-check", "Nothing", "The usual state of a cupboard.", "The new employee finds out.")),
]
