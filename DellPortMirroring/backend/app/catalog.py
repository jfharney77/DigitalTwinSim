"""What there is to choose around a mirrored port, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("direction-choice", "What is copied", "The setting with three places.", "Both directions need twice the room of one", ["direction", "lane-in", "lane-out"],
             option("copy-both", "Both directions", "The whole conversation.", "Needs a port twice as fast as the line to be safe."),
             option("copy-in", "Only incoming", "Questions without answers.", "Never more than the line's own speed, so a port of the same speed is enough."),
             option("copy-out", "Only outgoing", "Answers without questions.", "The same arithmetic the other way round.")),
    category("port-speed", "The port for the copies", "Where the recorder is plugged in.", "It can do nothing else meanwhile", ["copy-port"],
             option("same-speed", "As fast as the line", "Usually free and at hand.", "Complete up to half load. Above that the recording has holes."),
             option("faster", "Faster than the line", "25 Gb/s for a line of 10.", "Takes both directions at full load. A fast port is kept busy with watching.")),
    category("sources", "How many lines are watched", "One session can have several sources.", "All of them share the one way out", ["lane-in", "copy-port"],
             option("one-source", "One line", "The simple case.", "The arithmetic on this page."),
             option("several-sources", "Several lines", "Everything in one recording.", "Add up every line, both ways, before you trust it.")),
    category("recorder", "The computer that writes", "It has to keep up as well.", "A slow disk makes holes too", ["recording"],
             option("laptop", "A laptop with a fast adapter", "Quick to fetch.", "Good for a quiet line. Look whether it reports packets it couldn't write."),
             option("capture-server", "A server made for recording", "Writes at the speed of the port.", "Dearer than the port it hangs on.")),
    category("instead", "Without copying everything", "Other ways to find out.", "Each shows less than a full copy", ["direction", "recording"],
             option("samples", "One packet in thousands", "The switch sends samples, as with sFlow.", "Tells who fills the line. Doesn't show a single conversation."),
             option("own-counters", "The counters of the port", "The switch counts packets and errors on each port.", "The quickest way to check whether the line itself loses anything. Look there before you believe a hole in a recording.")),
    category("model", "The switch", "Mirroring isn't harmless on every model.", "Dell names the S4112, S4128 and S4148", ["copy-port", "servers"],
             option("other-model", "Another PowerSwitch, such as an S5200", "Mirroring as described.", "Dell's own advice for pairs that have to be watched."),
             option("s4100-pair", "An S4100 in a VLT pair", "Better not.", "The link between the two can go down, and then real traffic is lost. There is no lasting repair, says an article that Dell changed in February 2026.")),
]
