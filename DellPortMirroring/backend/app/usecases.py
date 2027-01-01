"""A clinic that nearly changed the wrong thing, and a bank that keeps a fast port free. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("clinic", "A clinic that looks for lost packets", "Pictures from the scanner arrive slowly every morning at ten, and a technician records the line.",
         ["The technician mirrors the scanner's line, 10 Gb/s, to a free port of 10 Gb/s. At ten o'clock the line carries eight in each direction, and the recording lacks more than every third packet. The report says: the network loses packets, change the cable.",
          "The cable is fine. Sixteen gigabits of copies were sent to a port that takes ten, and the missing 37.5% were thrown away there. The port's own counters, which show no errors, would have said so in a minute.",
          "The pictures come from the scanner's side, so it is enough to copy the incoming direction. Eight gigabits fit into ten. It costs nothing, and the recording can be trusted as far as it goes. The answers of the servers aren't in it."],
         [item("direction-choice", "copy-in", 1, "The pictures run one way."), item("port-speed", "same-speed", 1, "Enough for one direction."), item("sources", "one-source", 1, "Only the scanner's line."),
          item("recorder", "laptop", 1, "For one morning."), item("instead", "own-counters", 1, "First of all."), item("model", "other-model", 1, "No S4100 pair here.")],
         [("Holes before", "37.5%"), ("Holes after", "none"), ("Not recorded", "the way back")]),
    case("bank", "A bank that has to record both sides", "A bank must be able to show both sides of certain connections, on a line that is full at midday.",
         ["Half a conversation is of no use here, and a recording with holes is worse. At full load the line makes 20 Gb/s of copies. The bank keeps a port of 25 Gb/s free on the switch, and a server that can write as fast.",
          "That is a dear way to watch a line of 10. A 25 Gb/s port that could carry a server of its own is tied up for as long as the recording runs. If one line is to become four, the sum has to be made again: 80 Gb/s of copies for one way out.",
          "A customer who only wants to know who fills the line shouldn't buy any of this. Samples tell them that, and no port is given up."],
         [item("direction-choice", "copy-both", 1, "Both sides are needed."), item("port-speed", "faster", 1, "25 for a line of 10."), item("sources", "one-source", 1, "One line for each way out."), item("recorder", "capture-server", 1, "It has to keep up."),
          item("model", "other-model", 1, "Dell advises against S4100 pairs.")],
         [("Copies at full load", "20 Gb/s"), ("Room", "25 Gb/s"), ("Given up", "one fast port")]),
]
