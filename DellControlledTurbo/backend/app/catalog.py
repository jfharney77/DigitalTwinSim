"""What there is to choose around Controlled Turbo, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("mode", "How the processor runs", "The choice this twin is about.", "Changed in the BIOS, with a restart", ["turbo", "controlled", "bar"],
             option("free", "As delivered, turbo free", "The most work in a day.", "The speed follows the load, and so do the answers."),
             option("held", "Controlled Turbo", "One speed at any load.", "The extra speed for a few cores is gone."),
             option("no-turbo", "Turbo off", "Even too, on any server.", "Gives up 14 of the example's 40 steps in place of 6.")),
    category("margin", "Room below", "How far under the all-core speed.", "One, two or three steps, with a licence for the server", ["licence", "heat"],
             option("no-margin", "None", "No licence needed.", "On a hot day the processor may still slow down."),
             option("one-step", "One step", "Some room for heat.", "3% slower in the example."),
             option("three-steps", "Three steps", "The most the licence offers by name.", "9% slower in the example.")),
    category("work", "The work", "Decides whether the setting is worth anything.", "Dell advises it for low latency", ["cores", "now"],
             option("low-latency", "Answers that must not be late", "Trading, control of machines.", "The late answers count and the average doesn't."),
             option("many-small", "Many small requests", "A web server or a database.", "The average counts. Dell's guide leaves the setting off for databases."),
             option("one-long", "One long calculation", "Uses one core for hours.", "Up to 18% longer in the example."),
             option("ai", "AI work", "Dell's guide turns the setting on here too.", "Many cores work together there and wait for the slowest.")),
    category("processor", "The processor", "How far the two speeds lie apart.", "The guide has the setting only in its tables for Intel processors", ["cores", "speed"],
             option("wide-gap", "Few fast cores", "A high top speed for a few.", "There is more to give up."),
             option("narrow-gap", "A high all-core speed", "What to look for if the setting will be on.", "The figure to compare is the all-core turbo and not the top speed.")),
    category("room", "The room", "Heat can still move the clock.", "No setting switches that off", ["heat"],
             option("cool-room", "Cool, with fans at full speed", "The held speed really is held.", "Loud, and costs power."),
             option("warm-room", "Warm", "Saves cooling.", "Take a step or two of room, or test on the hottest day.")),
    category("proof", "How to find out", "Dell gives no figure for the gain.", "The trial licence runs for 30 days", ["before", "now"],
             option("measure-late", "Measure the latest answers", "One in a thousand, before and after.", "The average will look worse, and that is expected."),
             option("trust-it", "Turn it on and hope", "Quick.", "You may pay for evenness that your work never lacked.")),
]
