"""What there is to choose around the check, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("licence", "The licence", "Without it no list is made.", "Goes on the order. iDRAC10 Enterprise and Datacenter include it", ["signed-list", "factory"],
             option("with-licence", "Order it with the server", "Dell records and signs the parts while it builds.", "Look first whether your iDRAC licence includes it already."),
             option("without-licence", "Leave it out", "The server is the same.", "There is no list to compare with.")),
    category("route", "The way it reaches you", "Who opens the crate first.", "Dell's 1.5 guide covers servers shipped straight to the buyer", ["road", "rack"],
             option("direct", "Straight from Dell", "Nobody has a reason to open it on the way.", "Any mismatch is a serious one."),
             option("reseller", "Through a reseller who adds parts", "The memory or the drives go in at the shop.", "It shows mismatches on the first day.")),
    category("program", "Where the check runs", "The same comparison, started in different places.", "Keep the program near the iDRAC's own version", ["check", "board"],
             option("from-idrac", "From the iDRAC's own pages", "On newer iDRAC versions.", "Nothing to install on the server."),
             option("from-app", "The downloaded program", "Runs on Linux or on a Windows started from a stick.", "Good for a server that has no system on it yet.")),
    category("order", "Minding the order", "What to say about parts that only trade places.", "Needs --enforceorder", ["memory", "drives"],
             option("ignore-order", "Ignore it", "The parts are the same, so it is a match.", "The usual choice."),
             option("mind-order", "Mind it", "A module in another slot counts as a mismatch.", "Shows that someone had the lid off.")),
    category("moment", "When to run it", "Dell calls it an acceptance test.", "Before any hardware or firmware is changed", ["rack", "today-list"],
             option("on-arrival", "Once, on arrival", "What it was made for.", "All you need to do is keep the report."),
             option("again-later", "Again, every year", "Shows every part changed since the factory.", "Only readable with a log of repairs beside it.")),
    category("record", "Keeping track of repairs", "The part Dell does not sell.", "Someone has to do it for years", ["log"],
             option("keep-log", "Write down every new part", "Date, slot and serial number.", "Turns a mismatch into a repair or a question."),
             option("no-log", "Don't", "Saves a minute at every repair.", "After a year nobody can say which mismatch is harmless.")),
    category("other-guards", "Other guards", "They cover what a list of parts can't.", "None of them replaces the comparison", ["server"],
             option("seals", "Seals on the crate", "Show at a glance that a crate was opened.", "A careful thief brings new seals."),
             option("lid-switch", "The switch under the lid", "Notes when the server was opened.", "Says when, and not what was changed.")),
]
