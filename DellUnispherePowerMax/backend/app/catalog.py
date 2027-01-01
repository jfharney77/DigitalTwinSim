"""What there is to choose around ranks on a PowerMax, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("ranks", "The rank", "The choice this twin is about.", "Aims are from Dell's paper of 2019", ["unisphere", "bookings", "shop", "archive"],
             option("diamond", "Diamond, Platinum or Gold", "0.6, 0.8 or 1 ms.", "Served as fast as possible, and the others are held back for them."),
             option("silver", "Silver", "3.6 ms.", "Never answered faster than that on average."),
             option("bronze", "Bronze", "7.2 ms.", "Never answered faster than that on average, and the first to wait in this twin."),
             option("optimized", "Optimized", "No aim.", "Takes what it can get. Dell advises against mixing it with the ranks above.")),
    category("groups", "What goes into a group", "A rank belongs to a whole group of volumes.", "Everything in a group shares its rank", ["bookings", "shop", "archive"],
             option("by-application", "One group for each application", "The rank says who matters.", "The database's own log can be a group of its own if it needs to be quicker."),
             option("by-customer", "One group for each customer", "The rank is what they pay for.", "This is what the floors of Silver and Bronze are for.")),
    category("floors", "The floor under Silver and Bronze", "A slowest and a fastest answer.", "Whether it can be switched off wasn't found", ["gate-silver", "gate-bronze"],
             option("sell-by-rank", "Useful when ranks are sold", "The cheap rank feels cheap every day.", "Nobody complains when the array fills up later."),
             option("nobody-pays", "A cost when nobody pays", "The array waits on purpose.", "A firm with one budget may prefer Gold for everything that isn't Diamond.")),
    category("signs", "Signs and alarms", "Unisphere judges each ranked group.", "It looks back four hours and two weeks", ["unisphere", "needle"],
             option("stable-sign", "Stable", "Both in order.", "Checked again every 30 minutes."),
             option("marginal-sign", "Marginal", "One of the two is out of its band.", "A bad morning, or the end of a bad fortnight."),
             option("critical-sign", "Critical", "Both are out of their band.", "Ranks have done what they can. Look at the size of the array.")),
    category("memory", "Faster memory in the array", "Storage-class memory beside the flash drives.", "Shorter aims for two ranks only", ["array"],
             option("with-scm", "With storage-class memory", "Diamond 0.4 ms, Platinum 0.6.", "The other aims stay as they are."),
             option("flash-only", "Flash drives only", "Diamond 0.6 ms, Platinum 0.8.", "The aims used in this twin.")),
    category("size", "The size of the array", "What the ranks divide.", "Ranks never add to it", ["array"],
             option("room-to-spare", "Room for the busiest hour", "Ranks almost never act.", "The most expensive way, and the quietest."),
             option("room-for-diamond", "Room for the high ranks", "The low ones wait when it gets busy.", "Works for as long as the low ranks can afford to wait.")),
]
