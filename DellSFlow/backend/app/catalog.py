"""What there is to choose around sFlow, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("system", "The switch's software", "Two systems of Dell, two habits.", "They differ threefold at 100G", ["taker"],
             option("os10", "SmartFabric OS10", "One rate for every port: 1 in 32,768.", "The one drawn here. Can be set from 4,096 to 65,535."),
             option("sonic", "Enterprise SONiC", "A rate for each speed.", "1 in 10,000 at 10G, 1 in 100,000 at 100G. Dell advises leaving it alone.")),
    category("rate", "How many are looked at", "More samples cost the switch work and give an answer sooner.", "Samples are taken inside the switch", ["taker", "answer"],
             option("few", "The usual rate", "Enough for a busy line.", "1,000 samples in 26 seconds on a full 10 Gb/s line."),
             option("many", "The most OS10 allows, 1 in 4,096", "Eight times as many samples.", "A quiet line is known eight times sooner. Watch whether the switch keeps up; no figure for that was found.")),
    category("strip-length", "How much of the packet", "The strip that is cut off.", "64 to 256 bytes on OS10", ["strip"],
             option("usual-strip", "128 bytes", "The addresses and the kind of service.", "Enough to say who and what."),
             option("long-strip", "256 bytes", "More of the content.", "Twice the load on the way to the collector, and more of what people wrote.")),
    category("collector", "Who counts", "The switch only sends. Something has to add up.", "Two at most", ["collector"],
             option("one-collector", "One collector", "A program on an ordinary server.", "It isn't part of the switch and has to be chosen."),
             option("two-collectors", "Two collectors", "Both get the same samples.", "One can be down.")),
    category("other-way", "What a sample can't answer", "For questions about one visitor.", "Sampling is of no use here", ["full-copy", "stranger"],
             option("mirror", "Copy one port in full", "Every packet of one line.", "Needs another port of the same speed, so it is used for an hour and not for a year."),
             option("logs", "Logs of the firewall or the server", "Every knock at the door is written down there.", "The place to look for a visitor who came once.")),
]
