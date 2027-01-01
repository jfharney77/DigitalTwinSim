"""What there is to choose around storm control, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("limit", "The number", "The only thing one really has to decide.", "Dell's guide gives an example and no advice", ["limit"],
             option("measured", "Measured first", "Look at a normal week, then set it well above.", "The only way to know that no honest call is dropped."),
             option("thousand", "1,000 a second", "The number in Dell's example.", "Far above a quiet office. Check it on a network with much video."),
             option("very-low", "As low as possible", "Feels safe.", "Drops honest calls on a day without any storm.")),
    category("kinds", "What is counted", "Three kinds of calls, each with its own number.", "Each has to be set at each port", ["limit", "hall"],
             option("broadcasts", "Calls to everybody", "Broadcasts, the ones on this page.", "What a loop makes most of."),
             option("groups", "Calls to a group", "Multicast, such as video to many screens.", "Needs a much higher number, or the picture breaks up."),
             option("strangers", "Packets for unknown receivers", "The switch passes them to all as well.", "Rare on a normal day.")),
    category("action", "What happens above it", "Drop, close or tell.", "OS10 drops. The N series can do all three", ["dropped", "port-10"],
             option("drop", "Drop what is too much", "The port stays on.", "The storm goes on quietly behind it."),
             option("shut-port", "Turn the port off", "N series.", "The storm is gone, and so is everybody behind that port until somebody turns it on."),
             option("report", "Send a report", "N series.", "Somebody learns that a cable is wrong.")),
    category("first-net", "Preventing the loop itself", "Another function does that.", "Small desk switches often don't take part", ["spanning-tree"],
             option("with-tree", "Spanning tree on", "Closes one of two ways.", "The first net. Storm control is the second."),
             option("no-tree", "Without it", "Fewer things to set up.", "Then every wrong cable is a storm.")),
    category("ports", "Which ports", "Where a storm can come in.", "Off everywhere as delivered", ["port-1", "port-10"],
             option("desk-ports", "Every port to a desk", "Where people plug things in themselves.", "An American government security rule for OS10 switches asks for just this."),
             option("no-ports", "None", "As delivered.", "One cable is enough to stop everybody.")),
    category("after", "When the limit has worked", "Who takes the cable out.", "The counter never does", ["wrong-cable", "desk-switch"],
             option("somebody-looks", "Somebody looks at the counters", "Many dropped calls at one port show where to go.", "Has to be somebody's job."),
             option("nobody-looks", "Nobody does", "Nine of ten don't complain.", "The tenth has a bad network for months.")),
]
