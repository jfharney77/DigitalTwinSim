"""What there is to choose when settings are handed out, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("where", "Where a rule is said", "The choice this twin is about.", "The lowest layer wins, whoever wrote it", ["sheet-company", "sheet-group", "sheet-device", "sheet-person"],
             option("say-company", "For the whole company", "One entry.", "Reaches everyone who has nothing nearer."),
             option("say-group", "For a group of devices", "One entry for each group.", "Still one place to change later."),
             option("say-device", "For one device", "One entry for each device.", "Quick today. Somebody has to remember it next year."),
             option("say-person", "For one person", "One entry for each person.", "Goes with them to every desk.")),
    category("groups", "How groups are cut", "Groups can lie inside groups.", "Each device is in one place in the tree", ["sheet-group", "call-centre"],
             option("by-place", "By place", "A branch, a floor.", "Good for time zones, printers and networks."),
             option("by-task", "By task", "Call center, reception, warehouse.", "A reception group would replace all four exceptions in this twin.")),
    category("sending", "How a change goes out", "At once or in stages.", "Devices that already have it are skipped", ["field"],
             option("all-at-once", "To everyone at once", "Fast.", "A mistake is fast as well."),
             option("in-waves", "In waves", "Some groups first, then more.", "For new firmware and anything that could lock people out.")),
    category("cleaning", "Getting rid of old exceptions", "They don't go away by themselves.", "The bulk job is about devices and not about people", ["sheet-device", "reception"],
             option("one-by-one", "One by one", "On each device's page.", "The dot shows what differs. You have to know which page to open."),
             option("bulk-job", "All of them in some groups", "A scheduled job.", "It takes the good exceptions along with the bad."),
             option("no-exceptions", "Never make any", "Make a small group instead.", "More work on the day, and none a year later.")),
    category("home", "Where the program runs", "Your own server or Dell's cloud.", "The layers are the same in both", ["sheet-company"],
             option("own-server", "On your own server", "Everything stays in the house.", "Somebody has to look after it."),
             option("dell-cloud", "In Dell's cloud", "Nothing to install.", "The devices need a way out to it.")),
    category("freedom", "What people may set themselves", "The sixth layer.", "Whatever they set lies nearest to them", ["sheet-own", "manager"],
             option("free-little", "Language and brightness", "Harmless.", "Nothing here gets in security's way."),
             option("free-much", "Almost everything", "Fewer calls to the help desk.", "Then the last word on every setting is theirs.")),
]
