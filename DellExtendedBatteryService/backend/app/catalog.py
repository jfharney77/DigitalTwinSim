"""What there is to choose around the Extended Battery Service, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("term", "How long the service runs", "It follows on from the battery's own warranty.", "Never beyond the fourth year", ["strip"],
             option("one-year", "One year", "Covers month 13 to 24.", "For a laptop that is worked hard and replaced early."),
             option("two-years", "Two years", "Covers month 13 to 36.", "The usual match for a laptop kept three years."),
             option("three-years", "Three years", "Covers month 13 to 48.", "One battery for all three. One of Dell's pages says this kind has to be bought with the laptop."),
             option("no-service", "No service", "You buy a battery if you need one.", "One dealer lists a 51 Wh battery at $112.49, less than three years of the service.")),
    category("first-battery", "The battery in the laptop", "It decides when the ordinary warranty ends.", "The kind can't be changed by a replacement", ["battery"],
             option("ordinary-battery", "Ordinary battery", "One year of warranty.", "The service adds up to three."),
             option("long-life-battery", "Long-life battery", "Three years of warranty.", "The service adds at most one, and the fourth year is again the end.")),
    category("purchase", "When it is bought", "The only date the owner decides.", "Until the first year is over", ["shop"],
             option("with-the-laptop", "With the laptop", "On the same order.", "Nothing to remember later."),
             option("in-the-first-year", "Later in the first year", "Dell's terms allow it.", "Nobody reminds you, and after month 12 it isn't sold.")),
    category("proof", "How wear is shown", "Without it there is no new battery.", "The terms give no percentage", ["check"],
             option("firmware-sign", "A sign from the laptop", "The firmware or the data it sends calls the battery poor.", "It comes by itself."),
             option("diagnostic", "A test", "Run with Dell's support.", "Dell decides on the result.")),
    category("old-battery", "The old battery", "It has to leave the house.", "Never in the household waste", ["new-battery"],
             option("send-back", "Send it back", "Dell takes it.", "The usual way."),
             option("dispose", "Dispose of it yourself", "The terms allow that too.", "At a place that takes batteries.")),
]
